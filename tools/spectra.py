"""Spectral line calculations, standard library only: the physics behind lines/ (tools/lines.py uses it).

As a library:

    import spectra
    spectra.hydrogen_like(2, 3)               # H-alpha, vacuum nm
    spectra.hydrogen_like(3, 4, ion='He II')  # ionized helium 468.6, vacuum nm
    spectra.vacuum_to_air(656.4607)           # air nm (above 200 nm)
    spectra.air_to_vacuum(656.2794)           # vacuum nm
    spectra.from_levels(0.0, 16973.368)       # vacuum nm from two level energies in cm^-1
    spectra.doppler(656.2794, 30.0)           # seen from a source receding at 30 km/s
    spectra.redshift(121.5667, 3.0)           # at redshift z = 3

From the command line:

    python3 tools/spectra.py hydrogen 2 3 [--ion "He II"]   one line, vacuum and air
    python3 tools/spectra.py series 2 [count] [--ion ...]    a series (2 is Balmer), its first lines and its limit
    python3 tools/spectra.py air 656.4607                   vacuum to air
    python3 tools/spectra.py vacuum 656.2794                air to vacuum
    python3 tools/spectra.py levels 0 16973.368             two level energies (cm^-1) to a wavelength
    python3 tools/spectra.py shift 656.2794 --kms 30        Doppler shift (positive: moving away)
    python3 tools/spectra.py shift 121.5667 --z 3           redshift
    python3 tools/spectra.py --selftest

The physics:
- Hydrogen-like (one-electron) levels: Dirac's energies averaged over each level's sublevels with weight 2j+1, with
  the reduced mass of electron and nucleus. The Lamb shift is left out, so hydrogen's lines are good to a few parts
  per million and ionized helium's to about ten.
- Constants are CODATA 2022.
- Air wavelengths use the IAU standard of Morton (2000, ApJS 130, 403), from Birch and Downs (1994), above 200 nm;
  air to vacuum uses N. Piskunov's inverse, as VALD's documentation gives it.
- The Doppler shift is the relativistic one along the line of sight.
"""
import math, sys

RINF = 10973731.568157e-2     # Rydberg constant, cm^-1 (CODATA 2022)
ALPHA = 7.2973525643e-3       # fine-structure constant (CODATA 2022)
C_KMS = 299792.458            # speed of light, km/s (exact, by the SI definition)
IONS = {'H I': (1, 1836.152673426), 'He II': (2, 7294.29954171)}   # Z, nuclear mass in electron masses (CODATA 2022)
SERIES = {1: 'Lyman', 2: 'Balmer', 3: 'Paschen', 4: 'Brackett', 5: 'Pfund', 6: 'Humphreys'}


def level(n, Z=1, M=IONS['H I'][1]):
    """Energy of level n (cm^-1, measured from the ionization limit, so negative): Dirac's energies averaged over the
    sublevels with weight 2j+1; reduced mass M/(1+M) for a nucleus of M electron masses."""
    scale = M / (1 + M) * 2 * RINF / ALPHA ** 2
    tot = w = 0.0
    for l in range(n):
        for j in (l - 0.5, l + 0.5):
            if j < 0:
                continue
            k = j + 0.5
            f = 1 / math.sqrt(1 + (Z * ALPHA / (n - (k - math.sqrt(k * k - (Z * ALPHA) ** 2)))) ** 2) - 1
            tot += (2 * j + 1) * f * scale; w += 2 * j + 1
    return tot / w


def hydrogen_like(n_lower, n_upper=None, ion='H I', Z=None, M=None):
    """Vacuum wavelength (nm) of the line between levels n_lower and n_upper of a one-electron ion; n_upper None gives
    the series limit. ion is 'H I' or 'He II', or give Z and M (nuclear mass in electron masses) for any other."""
    if Z is None or M is None:
        Z, M = IONS[ion]
    top = 0.0 if n_upper is None else level(n_upper, Z, M)
    return 1e7 / (top - level(n_lower, Z, M))


def from_levels(e_lower, e_upper):
    """Vacuum wavelength (nm) from two level energies in cm^-1."""
    return 1e7 / abs(e_upper - e_lower)


def vacuum_to_air(vac_nm):
    """Air wavelength (nm) for a vacuum wavelength; below 200 nm returns the vacuum wavelength unchanged."""
    if vac_nm <= 200:
        return vac_nm
    s2 = (1e4 / (vac_nm * 10)) ** 2
    return vac_nm / (1 + 8.34254e-5 + 2.406147e-2 / (130 - s2) + 1.5998e-4 / (38.9 - s2))


def air_to_vacuum(air_nm):
    """Vacuum wavelength (nm) for an air wavelength; below 200 nm returns it unchanged."""
    if air_nm <= 200:
        return air_nm
    s2 = (1e4 / (air_nm * 10)) ** 2
    return air_nm * (1 + 8.336624212083e-5 + 2.408926869968e-2 / (130.1065924522 - s2) + 1.599740894897e-4 / (38.92568793293 - s2))


def doppler(wl_nm, v_kms):
    """Wavelength seen from a source moving along the line of sight at v_kms (positive: away), relativistic."""
    b = v_kms / C_KMS
    return wl_nm * math.sqrt((1 + b) / (1 - b))


def redshift(wl_nm, z):
    return wl_nm * (1 + z)


def selftest():
    """Checks with known answers, each of which fails if the code it covers breaks."""
    bad = []
    def ok(c, msg):
        if not c: bad.append(msg)
    # H-alpha against Kurucz's averaged levels (gf0100.all: 82259.105 and 97492.302 cm^-1)
    ha = hydrogen_like(2, 3); kz = from_levels(82259.105, 97492.302)
    ok(abs(ha - kz) / kz < 5e-6, f'H-alpha {ha:.5f} vs Kurucz levels {kz:.5f}')
    # the Rydberg formula's limit: the reduced-mass Rydberg wavelength, as the fine structure vanishes
    lim = hydrogen_like(1, None); bohr = 1e7 / (RINF * IONS['H I'][1] / (1 + IONS['H I'][1]))
    ok(abs(lim - bohr) / bohr < 2e-5, f'Lyman limit {lim:.5f} vs Bohr {bohr:.5f}')
    # air and vacuum: [O III] 500.7 (SDSS: air 500.6843, vacuum 500.8239) and a round trip
    ok(abs(vacuum_to_air(500.8239) - 500.6843) < 2e-4, '[O III] vacuum to air')
    ok(abs(air_to_vacuum(500.6843) - 500.8239) < 2e-4, '[O III] air to vacuum')
    for w in (300.0, 500.0, 1000.0, 5000.0):
        ok(abs(air_to_vacuum(vacuum_to_air(w)) - w) < 2e-5, f'round trip at {w} nm')
    ok(vacuum_to_air(150.0) == 150.0, 'no air wavelength below 200 nm')
    # Doppler: zero speed changes nothing, 30 km/s shifts by about one part in 10,000, and z = 3 quadruples
    ok(doppler(500.0, 0) == 500.0 and abs(doppler(500.0, 30) - 500.0 * (1 + 30 / C_KMS)) < 1e-4, 'Doppler')
    ok(redshift(121.5667, 3) == 121.5667 * 4, 'redshift')
    for b in bad:
        print('FAIL', b)
    print(f"{'FAIL' if bad else 'PASS'}: spectra self-test")
    return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    if a[0] == '--selftest':
        return selftest()
    ion = a[a.index('--ion') + 1] if '--ion' in a else 'H I'
    if a[0] == 'hydrogen':
        v = hydrogen_like(int(a[1]), int(a[2]), ion)
        print(f'{ion} {a[1]}-{a[2]}: vacuum {v:.4f} nm' + (f', air {vacuum_to_air(v):.4f} nm' if v > 200 else ''))
    elif a[0] == 'series':
        n1 = int(a[1]); count = int(a[2]) if len(a) > 2 and not a[2].startswith('--') else 6
        name = SERIES.get(n1, f'n={n1}') if ion == 'H I' else f'{ion} n={n1}'
        for n2 in list(range(n1 + 1, n1 + 1 + count)) + [None]:
            v = hydrogen_like(n1, n2, ion)
            print(f"{name} {n2 if n2 else 'limit':>5}: vacuum {v:11.4f} nm" + (f'   air {vacuum_to_air(v):11.4f} nm' if v > 200 else ''))
    elif a[0] == 'air':
        print(f'{vacuum_to_air(float(a[1])):.4f}')
    elif a[0] == 'vacuum':
        print(f'{air_to_vacuum(float(a[1])):.4f}')
    elif a[0] == 'levels':
        v = from_levels(float(a[1]), float(a[2]))
        print(f'vacuum {v:.4f} nm' + (f', air {vacuum_to_air(v):.4f} nm' if v > 200 else ''))
    elif a[0] == 'shift':
        w = float(a[1])
        if '--z' in a:
            print(f'{redshift(w, float(a[a.index("--z") + 1])):.4f}')
        else:
            print(f'{doppler(w, float(a[a.index("--kms") + 1])):.4f}')
    else:
        print(__doc__); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
