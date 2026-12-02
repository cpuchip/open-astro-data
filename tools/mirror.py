"""Fetch and verify the open data sets of mirror.cpuchip.net (mirror/sets.json), each with a manifest.

    python3 tools/mirror.py list                          the sets, their sizes and licenses
    python3 tools/mirror.py fetch <set> <dir> [--rate 5]  download a set into <dir>/<set>/ at most --rate MB/s, check
                                                          each file against the source's own hash where one exists,
                                                          write MANIFEST.json and SHA256SUMS
    python3 tools/mirror.py verify <dir>/<set> [manifest] re-hash every file; with a manifest (for example
                                                          mirror/manifests/<set>.json), also compare with it

A source hash is the provider's own: an S3 ETag (the MD5 of a single-part object), an MD5 list the archive
publishes, a Git LFS sha256 or a git blob id. Where a provider publishes none, the manifest says so, and the
mirror's sha256 is the only check. Standard library only.
"""
import datetime, hashlib, json, pathlib, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {'User-Agent': 'open-astro-data mirror tool'}


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def download(url, dest, rate_mb):
    """Stream url to dest, sleeping as needed so the average stays under rate_mb MB/s."""
    tmp = dest.with_name(dest.name + '.part'); t0 = time.monotonic(); n = 0
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, 'wb') as out:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            out.write(chunk); n += len(chunk)
            ahead = n / (rate_mb * 1e6) - (time.monotonic() - t0)
            if ahead > 0:
                time.sleep(ahead)
    tmp.rename(dest)


def etag(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method='HEAD'), timeout=120) as r:
        return (r.headers.get('ETag') or '').strip('"')


def source_check(f, b, sha):
    c = f.get('check')
    if c == 'etag-md5':
        e = etag(f['url']); return dict(kind='ETag (MD5)', value=e, matches=hashlib.md5(b).hexdigest() == e)
    if isinstance(c, dict) and 'md5' in c:
        return dict(kind='MD5 ' + c.get('from', ''), value=c['md5'], matches=hashlib.md5(b).hexdigest() == c['md5'])
    if isinstance(c, dict) and 'sha256' in c:
        return dict(kind='sha256 ' + c.get('from', ''), value=c['sha256'], matches=sha == c['sha256'])
    if isinstance(c, dict) and 'git_blob_sha1' in c:
        g = hashlib.sha1(b'blob %d\x00' % len(b) + b).hexdigest()
        return dict(kind='git blob sha1', value=c['git_blob_sha1'], matches=g == c['git_blob_sha1'])
    return None


def fetch(sid, outdir, rate):
    S = json.loads((ROOT / 'mirror' / 'sets.json').read_text())[sid]; root = outdir / sid; rows, bad = [], []
    for f in S['files']:
        dest = root / f['path']; dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            download(f['url'], dest, rate)
        b = dest.read_bytes(); sha = hashlib.sha256(b).hexdigest(); sc = source_check(f, b, sha)
        if sc and not sc['matches']:
            bad.append(f"{f['path']}: {sc['kind']} does not match")
        rows.append(dict(path=f['path'], url=f['url'], bytes=len(b), sha256=sha, source_hash=sc,
                         fetched=datetime.datetime.fromtimestamp(dest.stat().st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
    man = dict(set=sid, title=S['title'], license=S['license'], license_url=S['license_url'], credit=S['credit'], notes=S.get('notes', ''),
               made=now(), files=rows, total_bytes=sum(r['bytes'] for r in rows),
               source_hash_checked=sum(1 for r in rows if r['source_hash']), source_hash_failed=len(bad))
    (root / 'MANIFEST.json').write_text(json.dumps(man, indent=1) + '\n')
    (root / 'SHA256SUMS').write_text(''.join(f"{r['sha256']}  {r['path']}\n" for r in rows))
    for x in bad:
        print('FAIL', x)
    print(f"{sid}: {len(rows)} files, {man['total_bytes'] / 1e6:.1f} MB; source hashes checked {man['source_hash_checked']}, failed {len(bad)}")
    return 1 if bad else 0


def verify(setdir, manifest=None):
    bad, n = [], 0
    for line in (setdir / 'SHA256SUMS').read_text().splitlines():
        sha, path = line.split('  ', 1); n += 1
        p = setdir / path
        if not p.exists():
            bad.append(f'{path}: missing'); continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            bad.append(f'{path}: sha256 differs from SHA256SUMS')
    if manifest:
        want = {r['path']: r['sha256'] for r in json.loads(pathlib.Path(manifest).read_text())['files']}
        have = dict(reversed(l.split('  ', 1)) for l in (setdir / 'SHA256SUMS').read_text().splitlines())
        for path, sha in want.items():
            if have.get(path) != sha:
                bad.append(f'{path}: differs from {manifest}')
        for path in set(have) - set(want):
            bad.append(f'{path}: not in {manifest}')
    for x in bad:
        print('FAIL', x)
    print(f"{'FAIL' if bad else 'PASS'}: {setdir.name}, {n} files" + (f', compared with {manifest}' if manifest else ''))
    return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if not a or a[0] == 'list':
        sets = json.loads((ROOT / 'mirror' / 'sets.json').read_text())
        for k, v in sets.items():
            print(f"{k}: {len(v['files'])} files; {v['license'][:90]}")
        return 0
    if a[0] == 'fetch':
        rate = float(a[a.index('--rate') + 1]) if '--rate' in a else 5.0
        return fetch(a[1], pathlib.Path(a[2]), rate)
    if a[0] == 'verify':
        return verify(pathlib.Path(a[1]), a[2] if len(a) > 2 else None)
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main())
