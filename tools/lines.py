"""The curated spectral line table: lines/spec.json in, lines/lines.json and lines/lines.csv out.

    python3 tools/lines.py fetch [cache_dir]   download Kurucz's files (default .cache/kurucz), write lines/kurucz-rows.txt
    python3 tools/lines.py                     build lines/lines.json and lines/lines.csv from spec.json and kurucz-rows.txt
    python3 tools/lines.py --check             rebuild in memory, fail if the committed files differ or an oracle fails

Standard library only. Three kinds of line (spec.json "from"):

- computed: hydrogen-like (one electron). Each level n is the average of Dirac's energies over its sublevels,
  weighted by 2j+1, with the reduced mass of the electron and the nucleus; constants are CODATA 2022. The Lamb shift
  is left out (a few parts per million at most).
- kurucz: the strongest line of that spectrum within 0.02 nm of "near" in R. L. Kurucz's line list (gfall), at the
  wavelength Kurucz lists (air above 200 nm; his lists use laboratory wavelengths where they were better than computed
  ones). Its vacuum wavelength above 200 nm uses N. Piskunov's inverse of the formula below, as VALD's documentation
  gives it: n = 1 + 8.336624212083e-5 + 2.408926869968e-2 / (130.1065924522 - s^2) + 1.599740894897e-4 /
  (38.92568793293 - s^2), s = 1e4 / air wavelength in Angstroms, vacuum = air * n.
- levels: a forbidden line, which Kurucz's lists leave out: the vacuum wavelength from the energies of its two levels
  as Kurucz's files give them.

Air wavelengths (above 200 nm only) use the IAU standard of Morton (2000, ApJS 130, 403), from Birch and Downs
(1994): n = 1 + 8.34254e-5 + 2.406147e-2 / (130 - s^2) + 1.5998e-4 / (38.9 - s^2), s = 1e4 / vacuum wavelength in
Angstroms, air = vacuum / n.

Oracles in --check: every kurucz line's vacuum wavelength must turn back into Kurucz's listed air wavelength under
Morton's formula to 0.00002 nm, and the wavelength from its two level energies must agree with the listed one to
0.002 nm; every computed line must agree with the one from Kurucz's averaged level energies to 5 parts per million
for hydrogen and 15 for ionized helium (the Lamb shift, left out here, is larger there).
"""
import csv, datetime, hashlib, io, json, math, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINES = ROOT / 'lines'
KURUCZ = 'http://kurucz.harvard.edu/linelists/gfall/'
RINF = 10973731.568157e-2       # Rydberg constant, cm^-1 (CODATA 2022)
ALPHA = 7.2973525643e-3         # fine-structure constant (CODATA 2022)
NUCLEUS = {'H I': (1, 1836.152673426), 'He II': (2, 7294.29954171)}   # Z, nuclear mass in electron masses (CODATA 2022)
FILE_OF = {'H I': 'gf0100.all', 'He I': 'gf0200.all', 'He II': 'gf0201.all', 'Li I': 'gf0300.all', 'Na I': 'gf1100.all',
           'Mg I': 'gf1200.all', 'Mg II': 'gf1201.all', 'K I': 'gf1900.all', 'Ca I': 'gf2000.all', 'Ca II': 'gf2001.all',
           'Fe I': 'gf2600.all', 'Sr II': 'gf3801.all', 'Ba II': 'gf5601.all'}
FIELDS = ['id', 'species', 'name', 'from', 'vacuum_nm', 'air_nm', 'lower', 'upper', 'log_gf', 'source', 'note']


def parse(row):
    """Kurucz's 160-column line format (see kurucz.harvard.edu/linelists.html)."""
    return dict(wl=float(row[0:11]), loggf=float(row[11:18]), code=row[18:24].strip(), e1=float(row[24:36]), j1=float(row[36:41]),
                lab1=' '.join(row[42:52].split()), e2=float(row[52:64]), j2=float(row[64:69]), lab2=' '.join(row[70:80].split()),
                iso=int(row[106:109] or 0) if row[106:109].strip() else 0)


def air(vac_nm):
    if vac_nm <= 200:
        return None
    s2 = (1e4 / (vac_nm * 10)) ** 2
    return vac_nm / (1 + 8.34254e-5 + 2.406147e-2 / (130 - s2) + 1.5998e-4 / (38.9 - s2))


def vacuum(air_nm):
    if air_nm <= 200:
        return air_nm
    s2 = (1e4 / (air_nm * 10)) ** 2
    return air_nm * (1 + 8.336624212083e-5 + 2.408926869968e-2 / (130.1065924522 - s2) + 1.599740894897e-4 / (38.92568793293 - s2))


def level(n, Z, M):
    """Energy of level n (cm^-1, from the ionization limit, negative): Dirac's energies averaged over the sublevels
    with weight 2j+1, reduced mass M/(1+M)."""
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


def computed(spec):
    Z, M = NUCLEUS[spec['species']]; n1, n2 = spec['n']
    e1 = level(n1, Z, M) - level(1, Z, M); e2 = (0 - level(1, Z, M)) if n2 is None else level(n2, Z, M) - level(1, Z, M)
    return e1, e2


def lvl(lab, j):
    return f'{lab} J={j:g}'


# ---- fetch: download Kurucz's files and keep the rows each line uses -------------------------------------------

def fetch(cache):
    spec = json.loads((LINES / 'spec.json').read_text())['lines']
    files = sorted({FILE_OF[s['species']] for s in spec if s['from'] in ('kurucz', 'computed')} | {s['file'] for s in spec if s['from'] == 'levels'})
    cache.mkdir(parents=True, exist_ok=True); head, body = [], []
    rows = {}
    for f in files:
        p = cache / f
        if not p.exists():
            p.write_bytes(urllib.request.urlopen(KURUCZ + f, timeout=600).read())
        b = p.read_bytes()
        head.append(f'# {f}\t{KURUCZ}{f}\tsha256 {hashlib.sha256(b).hexdigest()}\t{len(b)} bytes\tread {datetime.date.today()}')
        rows[f] = [r.rstrip('\n') for r in b.decode('ascii', 'replace').splitlines()]
    for s in spec:
        if s['from'] == 'kurucz':
            f = FILE_OF[s['species']]
            for i, r in enumerate(rows[f], 1):
                if r.strip() and 'CONTINUUM' not in r and abs(parse(r)['wl'] - s['near']) <= 0.02:
                    body.append(f"{s['id']}\t{f}\t{i}\tcandidate\t{r}")
        elif s['from'] == 'levels':
            f = s['file']
            for role in ('lower', 'upper'):
                lab, j = ' '.join(s[role][:2]), s[role][2]
                for i, r in enumerate(rows[f], 1):
                    if not r.strip():
                        continue
                    q = parse(r)
                    if (q['lab1'] == lab and q['j1'] == j) or (q['lab2'] == lab and q['j2'] == j):
                        body.append(f"{s['id']}\t{f}\t{i}\t{role}\t{r}"); break
                else:
                    raise SystemExit(f"{s['id']}: no level {lab} J={j} in {f}")
    for sp in NUCLEUS:   # Kurucz's averaged levels of H I and He II, for the computed lines' oracle
        f = FILE_OF[sp]
        for i, r in enumerate(rows[f], 1):
            if 'AVERAGE' in r and 'CONTINUUM' not in r and parse(r)['iso'] == 0:
                body.append(f"oracle:{sp}\t{f}\t{i}\taverage\t{r}")
    (LINES / 'kurucz-rows.txt').write_text('\n'.join(['# The rows of R. L. Kurucz\'s line lists (gfall) that tools/lines.py uses, '
                                                      'copied as they are: id, file, line number, role, row.'] + head + body) + '\n')
    print(f'lines/kurucz-rows.txt: {len(body)} rows from {len(files)} files')


# ---- build ----------------------------------------------------------------------------------------------------

def load_rows():
    out = {}
    for line in (LINES / 'kurucz-rows.txt').read_text().splitlines():
        if line.startswith('#'):
            continue
        key, f, i, role, r = line.split('\t', 4)
        out.setdefault(key, []).append((role, f, int(i), r))
    return out


def build():
    spec = json.loads((LINES / 'spec.json').read_text())['lines']; K = load_rows(); table, problems = [], []
    for s in spec:
        row = {k: None for k in FIELDS}; row.update(id=s['id'], species=s['species'], name=s['name'], note=s['why'])
        row['from'] = s['from']
        if s['from'] == 'computed':
            e1, e2 = computed(s); n1, n2 = s['n']
            row['lower'] = f'n={n1}'; row['upper'] = 'ionization limit' if n2 is None else f'n={n2}'
            row['source'] = 'Computed: Dirac energies averaged over sublevels (weight 2j+1), reduced mass; CODATA 2022 constants'
        elif s['from'] == 'kurucz':
            c = [(parse(r), f, i, r) for role, f, i, r in K.get(s['id'], []) if role == 'candidate']
            if not c:
                problems.append(f"{s['id']}: no Kurucz line within 0.02 nm of {s['near']}"); continue
            c.sort(key=lambda t: -t[0]['loggf']); q, f, i, r = c[0]
            if len(c) > 1 and c[1][0]['loggf'] > q['loggf'] - 0.5 and abs(c[1][0]['wl'] - q['wl']) > 0.002:
                row['note'] += f"; a second line of comparable strength lies at {c[1][0]['wl']:.4f} nm"
            e1, e2 = sorted((abs(q['e1']), abs(q['e2'])))
            lo, hi = ((q['lab1'], q['j1']), (q['lab2'], q['j2'])) if abs(q['e1']) < abs(q['e2']) else ((q['lab2'], q['j2']), (q['lab1'], q['j1']))
            row['lower'] = lvl(*lo) + f' ({e1:.3f} cm-1)'; row['upper'] = lvl(*hi) + f' ({e2:.3f} cm-1)'
            row['log_gf'] = q['loggf']; row['source'] = f'Kurucz gfall {f}, line {i}'
            listed = q['wl']; vac = vacuum(listed)
            if abs((air(vac) or vac) - listed) > 0.00002:
                problems.append(f"{s['id']}: {listed} nm does not survive the trip to vacuum and back")
            frm = 1e7 / (e2 - e1); frm = air(frm) or frm
            if abs(frm - listed) > 0.002:
                problems.append(f"{s['id']}: from levels {frm:.5f} nm, Kurucz lists {listed:.4f} nm")
            row['vacuum_nm'] = round(vac, 4); row['air_nm'] = listed if listed > 200 else None
            table.append(row); continue
        else:
            got = {role: (parse(r), f, i) for role, f, i, r in K.get(s['id'], [])}
            e = {}
            for role in ('lower', 'upper'):
                q, f, i = got[role]; lab, j = ' '.join(s[role][:2]), s[role][2]
                e[role] = abs(q['e1']) if (q['lab1'] == lab and q['j1'] == j) else abs(q['e2'])
                row[role] = lvl(lab, j) + f" ({e[role]:.3f} cm-1)"
            e1, e2 = e['lower'], e['upper']
            row['source'] = f"Computed from the two level energies in Kurucz gfall {got['lower'][1]}, lines {got['lower'][2]} and {got['upper'][2]}"
        vac = 1e7 / (e2 - e1)
        row['vacuum_nm'] = round(vac, 4); a = air(vac); row['air_nm'] = None if a is None else round(a, 4)
        table.append(row)
    for sp, (Z, M) in NUCLEUS.items():   # oracle: our levels against Kurucz's averaged levels
        kav = {}
        for role, f, i, r in K.get(f'oracle:{sp}', []):
            q = parse(r)
            for e in (abs(q['e1']), abs(q['e2'])):
                n = min(range(1, 60), key=lambda n: abs(level(n, Z, M) - level(1, Z, M) - e))
                kav.setdefault(n, e)
        for s in spec:
            if s['from'] == 'computed' and s['species'] == sp and s['n'][1] is not None:
                n1, n2 = s['n']
                if n1 in kav and n2 in kav:
                    ours = 1e7 / (level(n2, Z, M) - level(n1, Z, M)); theirs = 1e7 / (kav[n2] - kav[n1])
                    if abs(ours - theirs) / theirs > (5e-6 if sp == 'H I' else 15e-6):
                        problems.append(f"{s['id']}: ours {ours:.5f} nm, from Kurucz's averaged levels {theirs:.5f} nm")
                else:
                    problems.append(f"{s['id']}: Kurucz has no averaged level for n={n1} or n={n2} to check against")
    return table, problems


def render(table):
    j = json.dumps(dict(about='Curated spectral lines, CC0. Built by tools/lines.py from lines/spec.json; see lines/README.md.',
                        fields=FIELDS, lines=table), indent=1, ensure_ascii=False) + '\n'
    buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n'); w.writerow(FIELDS)
    for r in table:
        w.writerow(['' if r[k] is None else r[k] for k in FIELDS])
    return j, buf.getvalue()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'fetch':
        fetch(pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / '.cache' / 'kurucz'); return 0
    table, problems = build(); j, c = render(table)
    if '--check' in sys.argv:
        if (LINES / 'lines.json').read_text() != j or (LINES / 'lines.csv').read_text() != c:
            problems.append('lines.json or lines.csv is out of date: run python3 tools/lines.py')
        for p in problems:
            print('FAIL', p)
        print(f"{'FAIL' if problems else 'PASS'}: {len(table)} lines; Kurucz air wavelengths and hydrogen-like levels checked")
        return 1 if problems else 0
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    (LINES / 'lines.json').write_text(j); (LINES / 'lines.csv').write_text(c)
    print(f'lines/lines.json and lines.csv: {len(table)} lines')
    return 0


if __name__ == '__main__':
    sys.exit(main())
