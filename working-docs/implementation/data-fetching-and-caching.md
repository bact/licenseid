---
Created: 2026-09-18
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Data fetching and caching

How `licenseid update` gets, caches and stores the SPDX License List, why, and
the traps found on the way.

- Fetch and cache (PR #51): `spdx_source.py`; sections "What it does" and
  "Rules to keep"
- The release as data, and the rows (PR #85): `spdxdata.py`, `records.py`,
  `database.py`; section "Store path"
- The order of sources (PR #90): `releasesource.py`; section "Source chain"
- Publishing the bundle: `spdx-bundle.yml`, `tools/build_bundle.py`
- The snapshot in the wheel: `hatch_build.py`
- The licence templates in the bundle: section "Templates in the bundle"
- The exception texts in the bundle: section "Exception texts in the bundle"

The caller is `LicenseDatabase.update_from_remote` in `database.py`.

## Terms

Three sources, named by where the data comes from (`update --source`, the
`Data sources:` line, the docs). Until 0.5.0 was released they were `bundle`,
`tarball` and `packaged`; "bundle" named both our download and the file in the
wheel, which are the same format and the same bytes, so the name did not say
which was meant.

- **compact**: our bundle of about 1.3 MB (JSON, licence texts and templates,
  exception texts, no XML), from the `data` branch via
  `raw.githubusercontent.com`.
- **upstream**: SPDX's own release tarball from `license-list-data` (about 49
  MB).
- **packaged**: the bundle shipped in the wheel and the sdist (also called
  "the snapshot" in this document).

"Bundle" stays the name of the file format (`spdxdata.SpdxData.from_bundle`,
`spdx-bundle-v<ver>.json.gz`, `spdx-bundle.json.gz`, `tools/build_bundle.py`),
so file names, diagnostic SUBJECTs and the `data` branch layout did not
change.

## What it does

`licenseid update` reads third-party sources and caches each in the database
directory (`~/.local/share/licenseid/` by default):

- version: the compact pointer `latest.json` or spdx.org `licenses.json` →
  `licenses.json` (both have `licenseListVersion` and `releaseDate`), 45
  days, `get_version_info`
- data, one of: the compact bundle → `spdx-bundle-v<ver>.json.gz`; the
  upstream `license-list-data` tarball → `spdx-data-v<ver>.tar.gz`; the
  packaged snapshot (no cache). Neither cached file expires.
- GitHub Innovation Graph CSV → `popularity.csv`, 75 days,
  `fetch_popularity_data`

The functions return where their data came from: `cache`, `remote`,
`stale cache`, `unavailable` or `packaged`; `update_from_remote` prints them
under `Data sources:` (the data line reads `compact (remote)`, `compact
(cache)`, `upstream (remote)`, `upstream (cache)` or `packaged`).

## Rules to keep

- **Fallback order**: valid cache, then one download, then (only with
  caching allowed) a stale cache, then an explicit `--version` or an error.
  `--no-cache` never reads cached data, not even as a fallback. The
  snapshot in the package is shipped data, not cache: `--no-cache` may use it.
- **Non-silent**: every deviation prints one `WARNING:` line to standard
  error through `console.warn()` (unusable cache, unusable download, stale
  data, bad counts), in the `LEVEL: SUBJECT: CONDITION` grammar from
  `AGENTS.md`, with the cache file name as the subject (for example
  `WARNING: popularity.csv: download failed: <error>; using stale cache`,
  one line per event). Progress goes to standard
  error through `console.status()`. Do not add a silent fallback.
- **Gentle**: identifying `User-Agent` (`user_agent()`), explicit timeouts,
  one attempt per source per run, no retry or backoff loop. Not added, on
  purpose: ETag / `If-Modified-Since`, a rate limiter (the expiry already
  gives about one request per source per update).
- **Only usable data is cached**: a response is written to the cache only if
  it parses to something usable (non-empty popularity map, a version file
  with a valid `licenseListVersion`, a bundle that `SpdxData` accepts). A CSV
  parse error yields no data, never a partial map.
- **Atomic writes**: every cache file goes through `_atomic_path` (unique
  temp file next to the target, `os.replace` on success, removed either way).
  `clear_cache_files` also removes orphaned `*.tmp` files.
- **Untrusted input**: a version (from `--version` or a downloaded
  `licenses.json`) must match `[A-Za-z0-9][A-Za-z0-9._-]*` before it reaches a
  file name or URL. `SpdxData.from_tarball` does not extract: it reads only
  `<root>/json/*.json`, `<root>/text/*.txt` and
  `<root>/template/*.template.txt`, so a member with an absolute or `..` name
  is never read. The tarball and the bundle share one check of
  the version, the release date and every licence and exception ID
  (`[A-Za-z0-9][A-Za-z0-9.+-]{0,99}`, no duplicates).
- **Self-healing**: a cached bundle (`spdx_source.get_bundle`) or tarball
  (`releasesource._read_tarball`) that cannot be read is removed, warned about
  (`cache unusable: ...; downloading`) and downloaded again in the same run;
  if it cannot be removed (Windows, held open) the error says `remove it and
  run 'licenseid update' again`; a local popularity cache that parses to
  nothing is re-downloaded once.

## Store path (PR #85)

- One object feeds the store: `SpdxData` (version, release date, licence and
  exception entries, `texts` and `templates` by licence ID,
  `exception_texts` by exception ID). `ReleaseChain`
  builds it from the bundle, the tarball or the snapshot; `database._store`
  stores it.
- `records.build_records` is pure: no file or database access. A licence
  with no text is dropped, unless deprecated; then it keeps a row without an
  index entry (pinned by `tests/test_update_characterization.py`, with a
  `# BUG:` note for the silent drop).
- The XML (`license-list-XML/`) is no longer read or stored: nothing used
  it. Its column, `xml_template`, always NULL, is gone since build 11, with
  the two other columns nothing filled. `update` runs `VACUUM`
  at the end, so an existing database shrinks (24.6 MB to 17.3 MB for 3.29.0);
  a failure is a `database: compact failed` warning.
- `from_tarball` reads the archive in one forward pass (`_scan_tarball`). A
  lookup of each text by name seeks back in the gzip stream, which
  decompresses from the start each time: 93 s instead of 1.5 s for 3.29.0
  (`test_a_tarball_is_read_forward_once` pins it). Whole store path, cached
  3.29.0 tarball: 14 s before PR #85, 7-10 s after.
- Text is read through `io.TextIOWrapper` (universal newlines), the same as
  `open(..., encoding="utf-8")`, so CRLF text gives the same fingerprint
  whichever way it was read.
- A tarball whose `licenses.json` has no valid `licenseListVersion` or a bad ID
  fails as `cache unusable`. Before, `update` stored a NULL version.
- Checked on the real 3.29.0 tarball (read-only): licences, search texts,
  exceptions and metadata equal those of a database built before the change.
  Fingerprints differed because of an older bug (PR #86), not this change:
  `fingerprint.py` sorted ties by set order, so the top 20 n-grams of a
  licence changed from process to process. Ties now sort by n-gram; three
  builds under different `PYTHONHASHSEED` values store identical rows
  (14,117 fingerprints). A database built earlier keeps its old rows until
  `update --force`.

## Source chain (`releasesource.py`)

`update --source auto|compact|upstream|packaged`, default `auto`. An explicit
source is the only one tried; `auto` falls back, one `WARNING:` per step whose
ACTION names the next source, e.g.
`spdx-bundle-v3.29.0.json.gz: download failed: HTTPError: 404 ...;
downloading spdx-data-v3.29.0.tar.gz`, then `spdx-data-v3.29.0.tar.gz:
download failed: ...; using packaged data v3.28.0`.

- **Version** (`auto`): the first valid cache of the two version files, then
  a download of `latest.json` and of spdx.org's `licenses.json` in turn, then
  (only with caching) the first stale cache, then the version of the
  packaged snapshot. Each file has its own cache: `latest.json` and
  `licenses.json` for 45 days each (SPDX releases every 3-6 months and the
  pointer follows within a week).
  `--source compact` reads only `latest.json`, `upstream` only spdx.org, so one
  never sees the other's answer. A version from the snapshot makes no
  network call, popularity included. A stale cache of the other file is
  reported as `using stale <file>`.
- **Data** (`auto`): a cached compact or upstream file of the target version first
  (cache before download across sources, so a forced re-run stays offline),
  then compact, upstream, packaged. The snapshot is used only if it
  exists, equals `--version` when one is given, and is not older than the
  database: a failed download never downgrades it.
- **Skip**: the database is already at the target version without `--force`,
  or a fallback produced the version the database already has (the snapshot
  is never stored twice). Popularity data is fetched after both checks, so a
  skip makes no popularity request.
- **`--source packaged` and a newer database**: refused unless `--force`
  (`spdx-bundle.json.gz: older than the database: v3.28.0 < v3.29.0; run
  'licenseid update --source packaged --force'`). An explicit `--version`
  naming the snapshot's version passes, as it does for the other sources.
- **Timeouts** are (connect, read): (10, 30) for the version files and
  popularity, (10, 60) for the compact bundle and the upstream tarball, so
  a black-holed host fails in seconds.
- **Bundle fetch**: one streamed request, `timeout=(10, 60)`; bytes are
  counted from `iter_content` and refused over 16 MiB; gzip's CRC is the
  integrity check (no hash on the client); cached atomically; a failed cache
  write is a warning. An unusable cache file is removed and the file fetched
  again in the same run.
- **One store path**: every source yields a `SpdxData`; `database._store`
  takes it; there is no other store entry point.
- **A valid `licenses.json` can answer `auto` before `latest.json` is
  fetched** (valid caches come before downloads, so a forced re-run stays
  offline). If the compact bundle of that version is not published yet, `auto`
  falls back to upstream.
- **New diagnostics**: SUBJECTs `latest.json`, `spdx-bundle-v<ver>.json.gz`,
  `spdx-bundle.json.gz` (the snapshot); ACTIONs `downloading <file>`,
  `using cached <file>`, `using packaged data v<ver>`, `using stale <file>`,
  `run 'licenseid update --source packaged --force'`; CONDITION `older than
  the database`.
- **Timings** (cached 3.29.0, best of three, read-only): tarball 49,400,135
  bytes, read 1.2 s, store 3.8 s; bundle 980,375 bytes (4,954,511 unzipped),
  read 0.04 s, store 2.7 s. The two databases match row for row. With the
  templates added: bundle 1,327,781 bytes (10,215,156 unzipped), read 0.04 s;
  tarball read 1.8 s; the two `SpdxData` are equal.
- **Tests**: `tests/release_fakes.py` serves a synthetic release (404 for any
  other URL); an autouse `offline` fixture makes `requests.get` fail and
  `packaged_bundle()` return `None`, so a test opts in. A tarball is valid
  gzip: a server fake that answers every URL with it hides a bundle failure.
- `tools/cli_matrix/launcher.py` answers `latest.json` and `.json.gz` with a
  404 and its `Resp` has `close()`.

## Publishing the bundle (`.github/workflows/spdx-bundle.yml`)

- Weekly cron (Tuesdays, 22:19 UTC) and manual run (`version` and `rebuild`
  inputs). A bundle lags SPDX by up to a week; `--source upstream` goes
  straight to SPDX.
- It reads SPDX's latest release, skips when
  `data/spdx/format-1/v<ver>.json.gz` exists (unless `rebuild` is ticked),
  else runs `tools.build_bundle` and pushes one commit to the orphan `data`
  branch. `tools.build_bundle` writes only the bytes that changed, and the
  publish step stops when nothing changed.
- The decision reads a checkout of `data`, never the raw URL (cached 5 min).
- The build installs the runtime dependencies listed in `pyproject.toml`, not
  a wheel (no Pitloom, Magika or onnxruntime), and runs with
  `PYTHONPATH=src`. A rebuild of a release is byte-identical to the one the
  same tree published.
- The push token reaches git only in the last step, never the build. Actions
  are pinned by SHA. The job runs only in `bact/licenseid`.
- Set up by hand: the orphan `data` branch, seeded with the 3.29.0 bundle by
  `tools.build_bundle --tarball`, protected from force-push and deletion. A
  scheduled workflow stops after 60 days without repository activity.
- Checked: a manual run found 3.29.0 already published and skipped the build;
  `licenseid update --source compact` from a clean `HOME`, behind a proxy that
  tunnelled only `raw.githubusercontent.com`, built the database. The build
  and push steps have not run in CI: the first release after 3.29.0 runs them.

## Packaged snapshot (`hatch_build.py`)

- A wheel runs no code at install time, so `licenseid update` cannot be part
  of `pip install`. The package carries a snapshot instead, and `update`
  falls back to it (see "Source chain").
- The hook adds the bundle to the wheel (`licenseid/data/spdx-bundle.json.gz`)
  and to the sdist (`src/licenseid/data/...`). A wheel built from an unpacked
  sdist finds the file in the tree and makes no request. It uses
  `force_include`: `artifacts` does not reach the sdist, because hatchling
  ships `.gitignore` in it and the file is ignored.
- The list is pinned: `BUNDLE_VERSION` and `BUNDLE_SHA256` in
  `hatch_build.py` (3.29.0 for 0.7.0). Until 0.7.0 the hook shipped whatever
  `latest.json` named on the day of the build, so one tag could build
  different wheels; `latest.json` is no longer read.
- Source: `LICENSEID_BUNDLE=<path>`, else the file in the tree of an
  unpacked sdist (it has `PKG-INFO`; a file left in a checkout is ignored, as
  it would ship stale), else `v<BUNDLE_VERSION>.json.gz` from the `data`
  branch (capped in size). Every source must be gzip, format 1, of
  `BUNDLE_VERSION` and of `BUNDLE_SHA256`, or it is not shipped. A redirect
  to http is refused. `skip` ships nothing. An editable install
  (`version == "editable"`; hatchling has no `dev_mode`) ships nothing
  either.
- After the build, `finalize` reads the bundle back from the wheel or the
  sdist and checks it against the pin; an artefact that fails is deleted, so
  a later `twine upload dist/*` cannot take it, and the build fails.
- A failed download, or a source that is not the pin, is a warning and a
  package without a snapshot, unless `LICENSEID_REQUIRE_BUNDLE=1`, which
  fails the build, and also fails `skip`. `build.yml` and `pypi-publish.yml`
  set it, so a pull request build and a release fail if the pinned bundle
  cannot be had. The jobs that only install the package set
  `LICENSEID_BUNDLE=skip` without it.
- Both workflows then run `scripts/check_dist_bundle.py dist`, apart from
  the hook: exactly one wheel and one sdist, each holding the bundle as a
  regular file of the pinned version and SHA-256, the pin read from
  `hatch_build.py` as data (`tests/test_releasebuild_dist.py`).
- Raising the pin: `release-process.md`, "The SPDX list a release ships".
- The build runs in an isolated environment with hatchling and Pitloom only,
  so the hook is standard library only and repeats constants of the
  package; `tests/test_hatch_build.py` checks they agree.
- Not in the SBOM: Pitloom reads the source tree, so the snapshot (third-party
  licence texts) is missing from the wheel's SBOM. Undecided.
- Checked by hand, before the pin: `uv build` with
  `LICENSEID_BUNDLE=<3.28.0 bundle>` gives an sdist and a wheel that carry
  the same bytes; the wheel in a clean venv ran `update --source packaged`
  and matched MIT with no network; `skip` ships nothing; an unreachable host
  warns, or fails with the require flag.

## Templates in the bundle

The text matcher needs each licence's core text (the text without its
optional parts), which only the template has (`template/<id>.template.txt`
in the tarball, with the `<<beginOptional>>` and `<<var>>` marks of the SPDX
matching guidelines). The bundle carries every licence template.

- **Additive key, no format bump**: each licence entry has a `template` key,
  a string or null (no template file). The format stays 1 and the URL stays
  `spdx/format-1/`: licenseid 0.9.1's reader ignores a key it does not know
  (tested: all 740 licences and their texts read from the templated 3.29.0
  bundle), so it keeps working, and one bundle serves every client. A format
  2 with its own URL and cache name was built first and dropped: two
  publishing paths (the old tools checked out beside this tree's) for no
  reader that needs the split. Exceptions carry no template.
  `SpdxData.templates` maps licence ID to template, as `texts` does; a
  licence with no template is absent. 3.29.0: 708 licences, 708 templates
  (the 32 without a text have none either).
- **Fail closed, by key presence**: `SpdxData.from_bundle` refuses a bundle
  with licences where no entry has a `template` key (`BundleError: no
  templates`), not by the format number, which cannot tell a bundle built
  before templates. An entry whose key is null is fine, as is one without
  the key beside entries that have it. The diagnostics:
  - downloaded: `spdx-bundle-v<ver>.json.gz: download unusable: no
    templates`, not cached; `auto` adds `; downloading spdx-data-v<ver>.tar.gz`
    and takes the upstream tarball, `--source compact` fails (exit 1).
  - cached (by 0.9.1, or before the rebuild): `cache unusable: no templates;
    downloading`, the file is removed and downloaded again.
  - shipped (`--source packaged`): `spdx-bundle.json.gz: invalid: no
    templates`; `auto` does not fall back to it; `resolve()`'s packaged list
    warns the same and has none. `hatch_build.py` ships only the pinned
    file, which has templates.
  A fallback to upstream for every pre-templates bundle was kept for `auto`:
  a wrong file at our URL is our publishing error, and the warning makes it
  visible while `auto` still gets the same data from SPDX.
- **Size**: 3.29.0 is 1,327,781 bytes gzipped (without templates: 980,375)
  and 10,215,156 bytes unzipped, under `MAX_UNZIPPED` (32 MiB) and
  `MAX_BUNDLE_BYTES` (16 MiB). Reading it takes 0.04 s, as before. SHA-256
  `e081c34add9e956357bd71cd2094a4110815a603234ef017775d6307ea271876`, built
  by `tools.build_bundle --tarball` from the cached 3.29.0 tarball.
- **One-time rebuild**: the published `format-1/v3.29.0.json.gz` has no
  templates, and the weekly run skips a release that exists. After the change
  is merged, run `spdx-bundle.yml` by hand with `version` 3.29.0 and
  `rebuild` ticked: it replaces the file and `latest.json` (new `sha256` and
  `size`). Until then `auto` warns and falls back to upstream, and the
  release build (`hatch_build.py`) fails on the old file. Later releases are
  built with templates by the weekly run.
- **Accepted**: the pin of the `v0.9.1` tag (`c739873755...`) no longer
  matches the published file, so a build from that tag fails; its published
  wheel is unaffected.
- **A database built before** has no templates in it: the change that stores
  what the matcher takes from them raises `dbschema.BUILD_VERSION`, so
  `update` rebuilds it.

## Exception texts in the bundle

Since build 12 the database keeps the text of each exception (table
`exception_texts`, normalised as `license_texts` is, in List order).
`exceptiontexts` reads it to name the exception texts a file holds
(`detect`'s `EXCEPTIONS`; roadmap item 70, resolved, in
[`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md)).

- **Additive key, no format bump**, as for templates: each exception entry
  of the bundle has a `text` key, a string or null. The format stays 1;
  licenseid 0.10.1 drops the key, as it drops a licence's `text` from the
  entry it keeps (checked: it reads the bundle with exception texts as the
  same `SpdxData` as the published one). `SpdxData.exception_texts` maps
  exception ID to text; the tarball gives them from `text/<ID>.txt`, the
  folder of the licence texts (`_of_ids` keeps each file under the list it
  belongs to).
- **Fail closed, by key presence**: `SpdxData.from_bundle` refuses a bundle
  with exceptions where no exception entry has a `text` key (`BundleError:
  no exception texts`), with the same diagnostics, fallbacks and cache
  removal as `no templates` above (one check, `_require_texts`).
  `resolve()`'s packaged list reads none and refuses none
  (`require_texts=False`). The tarball is not checked: SPDX ships a text
  for every exception.
- **Size**: 3.29.0 has 86 exceptions, every one with a text (87,264
  characters). A bundle built from the published 3.29.0 bundle with the
  texts from spdx.org's exception pages is 1,350,612 bytes (22,831 more)
  and 10,304,714 unzipped, and reads in 0.07 s; the database grows by
  110 KB (17,879,040 to 17,989,632 bytes).
- **Rebuild and pin, before the merge**: the published
  `format-1/v3.29.0.json.gz` has no exception texts, so `auto` warns and
  falls back to upstream, and a packaged snapshot of it is `invalid`. Run
  `spdx-bundle.yml` by hand on the branch, with `version` 3.29.0 and
  `rebuild` ticked; then raise `BUNDLE_SHA256` in `hatch_build.py` to the
  `sha256` of the new `latest.json`, in the same pull request. Clients
  before the change read the new file as before. Done on 2026-12-08 (run
  47991963474, from the tarball): 1,350,608 bytes, SHA-256
  `a7b024dcaab3cbd36c749aa24a0c9f56362596ecaada49ca1d9864b96ef1f43f`, 86 of
  86 exception texts.
- **A database built before** has no `exception_texts`: build 12 makes it
  `build v11 outdated`, and `update` rebuilds it.

## Traps and surprises

- A truncated `.tar.gz` raises a bare `EOFError`, not `tarfile.TarError`.
- A corrupted gzip CRC trailer is never noticed: tarfile stops reading at the
  end-of-archive marker. `gzip.BadGzipFile` is therefore not handled.
- `int(None)` (short CSV row) is a `TypeError`, not `ValueError`.
- A future-dated cache file makes `now - mtime` negative, which is less than
  any expiry, so it never expires; `is_cache_valid` allows 5 minutes of skew.
- `compute_idf_fingerprints` divided by zero for a one-license corpus
  (`log(1) = 0`); found only by the end-to-end update test.
- `licenseid.__version__` cannot be imported at module level in
  `spdx_source.py`: the package `__init__` imports `database`, which imports
  this module (pylint R0401). `user_agent()` resolves it at call time.
  `database.py` also imports `spdx_source` lazily to keep `requests` (about
  60 ms) off the match path.
- Never reach `licenseid.__version__` through package metadata: it lags in
  editable installs.
- `update_from_remote` with popularity `unavailable` still rebuilds the
  database, with baseline popularity scores. The `Data sources:` line and the
  warnings are the only signal.

## Validation against real data

The cached real files were used read-only to check the readers: the 3.29.0
tarball and the bundle built from it give databases that match row for row,
and `licenses.json` and the 29-license `popularity.csv` parse with no
warnings. Repeat this kind of check when changing a parser; never modify or
clear the real cache for it.

## Tests

- `tests/test_spdx_source.py`, `tests/test_spdx_source_cache.py`: fake
  `requests.get` via `conftest.fake_requests_get` (autospec), `tmp_path`
  caches, `capsys` for the warnings. No test may touch the network.
- `tests/test_database_update.py`: `update_from_remote` and the CLI `update`
  end to end on a small synthetic release built in memory (a tarball,
  `licenses.json`, one CSV); hostile member names tested one kind at a time
  (a combined archive let one check mask another).
- `tests/test_spdxdata.py`, `tests/test_update_characterization.py`: the
  `SpdxData` readers and what a small release becomes in the database.
- Simulate an older Python with a module flag, not by deleting a stdlib
  attribute (deleting `tarfile.data_filter` broke `tarfile` itself on 3.12+).
- `tests/test_hatch_build.py`, `tests/test_build_bundle.py`: the build hook and
  the bundle tool, with `urllib.request.urlopen` faked.
- Mutation check used to find weak tests: break a line, run the affected
  tests, restore. Clear `__pycache__` between mutants; a same-size mutant
  restored within the same second leaves a stale `.pyc` that looks like a
  failing baseline.

## Known gaps (deliberately not done)

- Timeouts are per read, not total, so a slow-drip download can run long.

## Detail moved from AGENTS.md (2026-12-03)

`AGENTS.md` kept the rule; this is the detail it gave, as written.

### Diagnostics: ACTION

- `ACTION`: the fallback taken (`using stale cache`, `using stale <file>`,
  `downloading`, `downloading <file>`, `using cached <file>`,
  `using packaged data v<ver>`, `counted as 0`, `using A, B`,
  `using <answer>`) or the command to run (`run 'licenseid update'` for an
  old database; for one not ready `run 'licenseid update', or offline
  'licenseid update --source packaged'`, `dbverdict.ACTION`, the same line
  in the CLI and the API; `pass --db`, to an API caller the parameter:
  `pass db_path to LicenseDetector`, `pass db`,
  `datadir.default_db_path`), on the same line as its cause.
