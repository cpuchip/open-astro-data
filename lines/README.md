# Curated spectral lines (CC0)

67 lines that astronomy uses most: hydrogen's series, ionized helium, the strong lines of the Sun and stars (helium,
sodium, magnesium, potassium, calcium, iron, strontium, barium) and the forbidden lines of nebulae and the aurora
([O III], [O II], [O I], [N II], [S II], [Ne III]). Each has a vacuum wavelength, an air wavelength above 200 nm, its
two levels, and where its value came from.

- [`lines.csv`](lines.csv) and [`lines.json`](lines.json): the table.
- [`spec.json`](spec.json): the curated list itself, which line and why.
- [`kurucz-rows.txt`](kurucz-rows.txt): every row of Kurucz's files the table uses, copied as they are, with each
  file's sha256.
- [`crosscheck.md`](crosscheck.md): the table against two independent lists.

The table (lines.json, lines.csv, spec.json) is dedicated to the public domain under CC0. kurucz-rows.txt is Kurucz's
own rows, copied as his site gives them. No NIST Standard Reference Data is used. NIST copyrights its databases as
compilations, so the table is built from sources that don't.

## Where the values come from

| Kind | Lines | How |
|---|---|---|
| computed | 25 (hydrogen, ionized helium) | Worked out here. Each level n is the average of Dirac's energies over its sublevels, weighted by 2j+1, with the reduced mass of electron and nucleus. Constants: CODATA 2022 (Rydberg constant 10 973 731.568 157 m^-1, fine-structure constant 7.297 352 5643e-3, proton-electron mass ratio 1836.152 673 426, alpha particle-electron mass ratio 7294.299 541 71). The Lamb shift is left out. |
| kurucz | 29 | The wavelength R. L. Kurucz's line list (gfall, kurucz.harvard.edu) gives for the strongest line of that spectrum near the curated wavelength. His lists use laboratory wavelengths where they were better than computed ones. |
| levels | 13 (forbidden lines) | Kurucz's lists leave forbidden lines out, so these are computed here from the energies of the two levels as Kurucz's files give them. |

**Air wavelengths** use the IAU standard of Morton (2000, ApJS 130, 403), from Birch and Downs (1994):
n = 1 + 8.34254e-5 + 2.406147e-2 / (130 - s^2) + 1.5998e-4 / (38.9 - s^2), with s = 10^4 / vacuum wavelength in
Angstroms, and air = vacuum / n. For Kurucz's air wavelengths, vacuum comes from N. Piskunov's inverse of that formula,
as VALD's documentation gives it ("Air-to-vacuum conversion", https://www.astro.uu.se/valdwiki). Below 200 nm there is
only a vacuum wavelength.

The Kurucz line lists state no license. The site "provides up-to-date public access to my data and programs", and
re3data's record of them says Public Domain. Credit: R. L. Kurucz, kurucz.harvard.edu.

## How good the numbers are

The values were checked against two independent lists (tools/crosscheck_lines.py, results in crosscheck.md):

- **The Atomic Line List v3** (P. A. M. van Hoof 2018, Galaxies 6, 63; CC BY 4.0). Of 63 lines compared, 54 agree
  within 0.001 nm and 62 within 0.003 nm.
  - The series limits aren't lines and weren't compared.
  - The Atomic Line List returned no Sr II or Ba II lines.
- **SDSS's eight common lines** (https://sdss.org/dr18/tutorials/conversions):
  - [O III] 495.9 and 500.7 agree exactly.
  - [N II] agrees within 0.0004 nm.
  - H-alpha and H-beta are 0.0005 to 0.0007 nm short, the Lamb shift left out of the computed lines (about one part
    per million).

Known limits:

- **[S II] 671.6 and 673.1 are 0.0027 nm longer** than both SDSS and the Atomic Line List give. Kurucz's S II level
  energies differ slightly from theirs.
- **[Ne III] 386.9 is 0.032 nm shorter than the Atomic Line List's line.** The two lists put the upper level at
  25840.8 cm^-1 (Kurucz) and 25838.70 cm^-1 (van Hoof). This is not settled here.
- **Forbidden lines whose levels Kurucz gives to one decimal** ([N II], [O II], [Ne III]) are good to about 0.001 to
  0.003 nm. Treat their fourth decimal as rounding, not precision.
- **Ionized helium's 30.4 nm line** is about 11 parts per million short of the one from Kurucz's averaged levels:
  the Lamb shift again, larger for helium.
- **Helium's lines are multiplets.** The table gives the strongest component, and the note says where another
  component of comparable strength lies.
- **Lithium 670.8 is left out for now.** Kurucz splits it into hyperfine and isotope components, and the table
  doesn't combine them yet (spec.json "left_out").

## Calculating your own

[`tools/spectra.py`](../tools/spectra.py) holds the physics the table is built with, as a small library and a
command, standard library only:

    python3 tools/spectra.py hydrogen 2 3                 # H-alpha: vacuum 656.4607 nm, air 656.2794 nm
    python3 tools/spectra.py series 2 10                  # the Balmer series and its limit
    python3 tools/spectra.py hydrogen 3 4 --ion "He II"   # ionized helium's 468.6 nm line
    python3 tools/spectra.py air 656.4607                 # vacuum to air;  "vacuum" goes the other way
    python3 tools/spectra.py levels 0 16973.368           # two level energies (cm^-1) to a wavelength
    python3 tools/spectra.py shift 656.2794 --kms 30      # Doppler shift; --z 3 for a redshift
    python3 tools/spectra.py --selftest

The self-test checks H-alpha against Kurucz's levels, air and vacuum against SDSS's [O III] values, round trips, and
the Doppler shift. It was seen to fail with a wrong Rydberg constant, a wrong air formula and a reversed Doppler sign.

## Rebuilding

    python3 tools/lines.py fetch     # download Kurucz's files to .cache/kurucz and write kurucz-rows.txt
    python3 tools/lines.py           # build lines.json and lines.csv
    python3 tools/lines.py --check   # fail if the table is stale or an oracle fails
    python3 tools/crosscheck_lines.py   # needs the network; rewrites crosscheck.md

`--check` runs offline from kurucz-rows.txt. It holds two oracles:

- Every Kurucz wavelength must survive the trip to vacuum and back, and agree within 0.002 nm with the one from its
  own two levels.
- Every computed hydrogen-like line must agree with the one from Kurucz's averaged levels: 5 parts per million for
  hydrogen, 15 for ionized helium.

To add a line, add it to spec.json, then fetch and build.
