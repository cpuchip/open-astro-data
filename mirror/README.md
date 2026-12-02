# The mirror: open data our work rests on

Copies of open data sets that our projects use, to be served at https://mirror.cpuchip.net. Each copy has a manifest:
every file's source, size, sha256 and fetch date, its license in the provider's own words, and the source's own hash
where the provider publishes one. Anyone can fetch the same data and check it against these manifests, or check the
mirror against its sources.

- [`sets.json`](sets.json): the sets with public source addresses: each file's URL, and the provider's hash where
  there is one.
- [`manifests/`](manifests/): one manifest per set, as the mirror holds it.
- [`../tools/mirror.py`](../tools/mirror.py): `list`, `fetch` (with a rate limit) and `verify`. Standard library only.

## The sets

| Set | Files | Size | License | Checked against |
|---|---|---|---|---|
| kurucz-gfall | 273 | 263 MB | None stated; public access (re3data: Public Domain) | nothing published; sha256 only |
| atomic-line-list-v3 | 2 | 34 MB | CC BY 4.0 (van Hoof 2018, Galaxies 6, 63) | nothing published; sha256 only |
| hyg-v4.4 | 2 | 14 MB | CC BY-SA 4.0 | the Git LFS sha256 and git blob id |
| catalina-blink-plates | 16 | 397 MB | "There are no restrictions on the use of this data." | each object's S3 ETag (MD5) |
| new-horizons-lorri-wolf359 | 26 | 10 MB | NASA mission data, CC0 by NASA's science data policy | the PDS Rings Node's MD5 list |
| jpl-de440 | 1 | 120 MB | NASA (JPL), CC0 by NASA's science data policy | NAIF's aa_checksums.txt |
| atlas-wolf359 | 7,498 | 859 MB | None stated; NASA-funded, archived at the PDS; read as public domain | nothing published (cutouts made on request) |
| arxiv-astro-ph-metadata | 2 | 205 MB | CC0 1.0 (arXiv's descriptive metadata) | nothing published |
| neowise-p1bs-parallax-fields | 605 | 25.2 GB | CC0 (IRSA: NASA-funded missions; NEOWISE is NASA's) | nothing published (query results made on request) |

The last three have no public address that serves the same bytes. The ATLAS cutouts were made on request by the PDS
Small Bodies Node's CATCH service, the arXiv metadata was harvested through arXiv's OAI-PMH interface, and the
NEOWISE files are the results of queries to IRSA's single-exposure source tables (each folder's fetch.json records
its query). Their
manifests record where each file came from.

The license, credit and notes of every set are in its manifest and in sets.json. A share-alike set (HYG) is mirrored
unchanged under its own license. Snapshots of the providers' terms pages are kept with the mirror as evidence but are
not served, since the pages' own text keeps its authors' rights.

## What is served

The mirror serves each set at `https://mirror.cpuchip.net/<set>/<version>/`, beside its MANIFEST.json and SHA256SUMS,
and re-reads every file in a daily scrub.

All nine data sets are served: jpl-de440, atomic-line-list-v3, new-horizons-lorri-wolf359, catalina-blink-plates,
arxiv-astro-ph-metadata, neowise-p1bs-parallax-fields, kurucz-gfall, atlas-wolf359 and hyg-v4.4. Kurucz and ATLAS state
no license and are served with their credits; HYG is share-alike and is served unchanged under CC BY-SA 4.0 with its
LICENSE file. Use each set's credit, from its manifest, when you use it.

## Using it

    python3 tools/mirror.py list
    python3 tools/mirror.py fetch catalina-blink-plates ./data --rate 5    # from the original sources, at most 5 MB/s
    python3 tools/mirror.py verify ./data/catalina-blink-plates mirror/manifests/catalina-blink-plates.json

`fetch` reports every file whose bytes don't match the provider's published hash, and exits with a failure. `verify`
re-hashes every file and, given a manifest, compares the copy with it. Both were tested by changing one byte of a fetched
file: `verify` and the source check each reported it.
