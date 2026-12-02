"""Check lines/lines.json against an independent list: the Atomic Line List v3 (P. van Hoof, CC BY 4.0,
https://linelist.pa.uky.edu/newpage/), queried once per line, one query a second.

    python3 tools/crosscheck_lines.py     writes lines/crosscheck.md

For each line it finds the nearest line of the same spectrum in the Atomic Line List within 0.1 nm (air above
200 nm, vacuum below) and records only the difference, ours minus theirs, in nm. It does the same against the
eight common lines in SDSS's table of air and vacuum wavelengths (https://sdss.org/dr18/tutorials/conversions).
Standard library only; needs the network. Its result is a record, not part of --check.
"""
import json, pathlib, re, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = 'https://linelist.pa.uky.edu/newpage/cgi-bin/qlines.cgi'


def query(center_a, species, air):
    form = [('wavl', f'{center_a:.3f}+/-1'), ('wave', 'Angstrom'), ('air', 'Air' if air else 'Vacuum'), ('radv', ''),
            ('rvtp', 'vrad'), ('wacc', ''), ('elmion', species), ('akival', ''), ('akitype', 'Aki'), ('akizero', 'incl'),
            ('abun', ''), ('depl', ''), ('elo', ''), ('ener', 'cm^-1'), ('ehi', ''), ('nmax', ''), ('type', 'All'),
            ('auto', 'Show'), ('form', 'spec'), ('form', 'type'), ('form', 'term'), ('form', 'angm'), ('jval', 'usej'),
            ('tptype', 'as_a'), ('form', 'ener'), ('mode', 'Plain'), ('mlin', '50')]
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(form).encode(), headers={'User-Agent': 'open-astro-data line check'})
    text = urllib.request.urlopen(req, timeout=120).read().decode('utf-8', 'replace')
    m = re.search(r'Atomic Line List version: (\S+)', text)
    return [float(x) for x in re.findall(r'^\s*(\d+\.\d+)\s', re.sub(r'<[^>]+>', '', text), re.M)], m and m.group(1)


def sdss():
    req = urllib.request.Request('https://sdss.org/dr18/tutorials/conversions', headers={'User-Agent': 'open-astro-data line check'})
    t = urllib.request.urlopen(req, timeout=120).read().decode('utf-8', 'replace')
    t = t[t.find('Common Transitions'):]
    out = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        c = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S)]
        if len(c) == 3 and re.fullmatch(r'\d+\.\d+', c[1]):
            out.append((c[0], float(c[1]) / 10))
    return out


SDSS_SPECIES = {'H-alpha': 'H I', 'H-beta': 'H I'}


def main():
    table = json.loads((ROOT / 'lines' / 'lines.json').read_text())['lines']
    rows, version, worst = [], None, 0.0
    for r in table:
        if r['upper'] == 'ionization limit':
            rows.append(f"| {r['id']} | {r['species']} | {r['vacuum_nm']} | a series limit, not a line: not compared | |"); continue
        air = r['air_nm'] is not None
        ours = r['air_nm'] if air else r['vacuum_nm']
        sp = r['species'].strip('[]')
        found, v = query(ours * 10, sp, air); version = version or v; time.sleep(1)
        if not found:
            rows.append(f"| {r['id']} | {r['species']} | {ours} | none within 0.1 nm | |"); continue
        near = min(found, key=lambda w: abs(w / 10 - ours)) / 10
        d = ours - near; worst = max(worst, abs(d))
        rows.append(f"| {r['id']} | {r['species']} | {ours} | {d:+.4f} | {'air' if air else 'vacuum'} |")
    srows = []
    for name, a in sdss():
        sp = SDSS_SPECIES.get(name, name)
        cand = [r for r in table if r['species'] == sp and r['air_nm'] and abs(r['air_nm'] - a) < 0.1]
        if cand:
            r = min(cand, key=lambda r: abs(r['air_nm'] - a))
            srows.append(f"| {r['id']} | {name} | {r['air_nm']} | {r['air_nm'] - a:+.4f} |")
    out = ['# Cross-check against the Atomic Line List and SDSS', '',
           f'Each line of lines.json against the nearest line of the same spectrum in the Atomic Line List {version} '
           '(P. A. M. van Hoof 2018, Galaxies 6, 63; CC BY 4.0; https://linelist.pa.uky.edu/newpage/), queried by '
           'tools/crosscheck_lines.py. Only the differences are kept here.', '',
           f'Largest difference: {worst:.4f} nm.', '',
           '| id | spectrum | ours (nm) | ours minus theirs (nm) | scale |', '|---|---|---|---|---|'] + rows + [
           '', '## Against SDSS', '', 'SDSS\'s table of air and vacuum wavelengths of common transitions '
           '(https://sdss.org/dr18/tutorials/conversions), air wavelengths.', '',
           '| id | SDSS name | ours, air (nm) | ours minus SDSS (nm) |', '|---|---|---|---|'] + srows
    (ROOT / 'lines' / 'crosscheck.md').write_text('\n'.join(out) + '\n')
    print(f'lines/crosscheck.md: {len(rows)} lines, largest difference {worst:.4f} nm')


if __name__ == '__main__':
    main()
