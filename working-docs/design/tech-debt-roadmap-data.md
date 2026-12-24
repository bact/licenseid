---
Created: 2026-11-28
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Tech debt roadmap: data, environment, speed and docs

The open items on the database and its files, the environment (locale,
platform, concurrent calls), the cost of a call and the user docs. Split
from [`tech-debt-roadmap.md`](tech-debt-roadmap.md) on 2026-11-28 at the
size limit; that file explains the priority score and the item numbers
(shared by the three files, never reused) and links the resolved items.

## 2. `py-spdx-license` reads its data with the locale encoding — Priority 20

`py_spdx_license/ast.py` (v0.0.1) loads `data/licenses.json` and
`data/exceptions.json` at import time with `Path.open("r")` and no
`encoding`, so Python decodes the files with the locale's preferred
encoding. Both files are UTF-8 (JSON must be, RFC 8259), and
`licenses.json` holds non-ASCII text (`é` in `Licence Libre du Québec`,
the en dash `–` in `Data licence Germany – attribution – version 2.0`).

- **Symptom on a legacy locale**: `licenseid` cannot even start.
  `import licenseid.detector` imports `py_spdx_license`, and under
  `LC_ALL=ja_JP.eucJP` (macOS, checked on Python 3.10) every command dies
  with `UnicodeDecodeError: 'euc_jp' codec can't decode byte 0xe2 in
  position 103585` before any output. Other multibyte locales (cp932 on
  Windows, Big5, GBK) should fail the same way; not tested.
- **Silent variant**: a single-byte legacy encoding such as cp1252 (the
  Windows default in many Western locales) decodes without error and gives
  mojibake, for example `Data licence Germany â€“ attribution â€“ version
  2.0`. Seven license names are affected. `licenseid` uses only IDs and
  expressions from this package, so the visible effect there is none today,
  but the package's own `get_license()` data is wrong.
- **Not affected**: UTF-8 locales, `LC_ALL=C` (Python 3.7+ coerces it to
  UTF-8) and `PYTHONUTF8=1`. Python 3.15 makes UTF-8 the default
  (PEP 686), which hides the bug there.
- **Root cause**: missing `encoding="utf-8"` in two `open()` calls
  (`ast.py` lines 21 and 33). Pylint `unspecified-encoding` (W1514) and
  Python's `-X warn_default_encoding` flag exactly this.
- **Upstream fix** (report and send a pull request to
  `github.com/JPEWdev/py-spdx-license`): use
  `p.open("r", encoding="utf-8")`, or `json.loads(p.read_bytes())`, which
  lets the `json` module detect UTF-8 itself. Add a test that runs the
  import under `-X warn_default_encoding -W error`.
- **Workaround until a release**: `PYTHONUTF8=1`, documented in
  `README.md` (2026-09-28); vendoring the two JSON files was not chosen.
  Importing `py_spdx_license` lazily would only move the crash to marker
  detection, so it is not a cure.
- **Status (2026-09-28)**: upstream pull request
  <https://github.com/JPEWdev/py-spdx-license/pull/5> adds the encoding and
  a test (`tests/test_encoding.py`, import under `-X warn_default_encoding
  -W error::EncodingWarning`). With it, licenseid runs under `ja_JP.eucJP`.
  After a release, raise the minimum `py-spdx-license` version, drop the
  README section and close this item.
- **Status (2026-10-30)**: the pull request was still open and only 0.0.1 was
  on PyPI. 0.7.0 ships with the README workaround (the maintainer chose docs
  only over an import shim that would patch `Path.open` during the import,
  or a parser of our own); `licenseid detect` and `--version` fail the same
  way, at import.
- **Status (2026-11-18)**: the pull request was merged upstream on
  2026-11-10, and only 0.0.1 is on PyPI, so the floor stays and the README
  workaround stays (`docs/installation.md`).
- **Status (2026-11-28)**: 0.10.0 loads `py_spdx_license` where an
  expression is parsed (start-up time), so the crash moved, as the
  workaround note above said it would. Under `ja_JP.eucJP` (Python 3.10 and
  3.14) `--version`, a licence text, one ID, a name, a `WITH` expression, a
  tag with one ID and a predicate on one ID answer; `MIT OR Apache-2.0`,
  `MIT AND ISC` and a tag with `OR` die with the same traceback, exit 1.
  `docs/installation.md` says so.
- The CLI matrix flag of this item is `E2-109` (bash) in
  `tools/cli_matrix/baseline.txt`: `resolve 'MIT OR Apache-2.0'` under the
  eucJP locale, a cell added for 0.10.0. `E2-082` to `E2-090`, its flags up
  to 0.9.4, parse no `AND` or `OR` and pass now.
- Impact 2, Risk 3, Effort 2.

## 10. Environment failures in the database and the API — Priority 12

Found by running the CLI under odd environments (manual matrix, 2026-09-19).
Each case is outside the message grammar or hides a failure. The stream
and signal cases (closed streams, a closed pipe, an output write error,
Ctrl-C) were fixed on 2026-10-02 (`tech-debt-resolved.md`); a replaced
database in 0.4.2 (`database-readiness-gate.md`); a data directory `update`
cannot make, a `file://localhost/` path and symlink loops in PR #209
(2026-11-15, `tech-debt-resolved-0-5.md`), Ctrl-C during imports in PR #365.
The other two cases below are decided (2026-12-23).

- **A valid but read-only database** (a read-only mount, a root-owned
  install): every database licenseid writes is in WAL mode, and SQLite must
  create `-shm` beside it even to read. The readiness check gives no verdict
  for this (`_no_verdict`), so the failure now comes from the real open, as
  `database: unreadable: attempt to write a readonly database` (and no
  `run 'licenseid update'` hint, which could not help). Main crashed here
  too, in `LicenseDatabase`. Fix options: copy the file, or open it with
  `immutable=1` when the directory is not writable (safe then, since no
  `update` can be running there). **Decided 2026-12-23: closed as it is**
  (no `immutable=1`, below; a copy would be a second read path for files
  built before 0.4.2, a set that only shrinks). The message is SQLite's own
  and true, with no action. Pinned in `tests/test_decided_limits.py`.
- **Lock contention** (`database is locked`, for example the first `update`
  that switches a database to WAL, during a `detect`): the readiness check
  cannot tell a busy database from a hot rollback journal it may not replay,
  so it returns the condition `unknown`. A reader goes on and whatever opens
  the file next reports the failure, still worded `database: unreadable`;
  `update` and `--clear-cache` refuse, because a file they could not inspect
  may be anybody's and deleting one needs no lock at all. The probe waits
  `_BUSY_WAIT` (1 s), not SQLite's default 5 s, since the command that
  follows waits again. **Decided 2026-12-23: kept as `unreadable`.** The
  detail says `database is locked`, the exit code would be 2 either way and
  a read waits 5 s first; a new condition would widen the closed set for a
  state a script handles the same way (it retries), and "retry" is neither
  a fallback nor a command, so no ACTION fits. If wanted later: one branch
  in `dbcheck.lookup_error` and the list in `AGENTS.md`. Pinned by
  `test_locked_database_names_no_command`
  (`tests/test_lookup_database_errors.py`).
- **Ctrl-C during imports** (the first ~30 ms, before click runs): fixed
  2026-12-23 (PR #365). The console script is `clistart.main`, which imports
  the CLI inside a `try` and exits 130 quietly. Python's own start-up and
  `import licenseid` (a few names, no module of the CLI) stay outside it.
- **Decided 2026-12-02: no `immutable=1` to read a database.** A reader
  that another user (root, a package manager) updates under it gets torn
  reads, which is why `database-readiness-gate.md` dropped it; only a
  legacy WAL database on read-only media is affected (since 0.4.2 `update`
  leaves WAL). `immutable=1` is used only to judge a file that a read-only
  open cannot read (PR #294), never to answer from it.
- Impact 2, Risk 2, Effort 3.

## 57. Keep the user docs true to the code — Priority 15

Found by five verifiers that ran every example and table row of the user
docs before 0.9.0 (2026-11-19). No example was wrong, but the text drifted: a
sample warning no code prints (`download failed: timed out`), `--no-cache`
for `--cache/--no-cache`, "fix waiting upstream" after the merge, two pages
missing from the README, a `—` count column in `docs/lists.md` for rows read
as `listed_name`, a reason in a generated table false for 7 of 13 rows,
promises the code did not keep (`InvalidInputError` for a `Path`, `MIT++`
warns), line numbers of an old commit. Why it slips: a PR that changes only
docs runs no test (`test.yml` skips `docs/**`, `README.md`, `CHANGELOG.md`
but `resolve.md` and `lists.md`; `lint.yml` skips `**.md`), and markdownlint
runs in no workflow.

Built 2026-11-26 (one PR, from a plan of 2026-11-26 that measured each check
on the docs first):

- `.github/workflows/docs.yml` runs on any Markdown change: markdownlint-cli2
  over `**/*.md` (`.markdownlint-cli2.jsonc` leaves out `tests/fixtures/`) and
  the doc tests below with `test_lists_page.py` and `test_resolver_shapes.py`.
- `tests/test_docs_vocabulary.py`: each click option and choice in its
  section of `docs/cli.md`; each step kind, step detail (one example per
  detail, run) and reason condition that `resolve()` gives on the 627 values
  of the resolver fixtures and the worked examples in `docs/resolve.md`, and
  each documented reason given by `resolve()` (`tests/docs_reasons.py` holds
  a value for each the corpus lacks); the keys of the result types and of the
  `detect` record; the category table of `resolve-flow.md`; README links each
  page; relative links and anchors resolve.
- `tests/test_docs_numbers.py`: a table of numbers the prose states
  (`NUMBERS`) against their constants.
- `tests/test_docs_status.py`: line numbers and releases only on the two
  pages pinned to 0.9.0; `TIME_BOUND` (a sentence and the version it was last
  read for); one version in `__init__`, codemeta, CHANGELOG and README; the
  licenseid version the docs show.
- `tests/test_lists_page.py`: each row of `ALIASES` and `TITLES` reads with
  the category and `EXACT` its section states; a key a sample value equals is
  counted. Counting by step stays: it is what a row reads (`New BSD License`
  reaches `new bsd` through P1). The named-rule check was dropped: T1 and T2
  read only tables, and the page computes `EXACT`.
- `tests/test_docs_examples.py` with `tests/docs_blocks.py`: each fenced
  block that shows a result runs (22 blocks: console, `# result` lines,
  Python, `resolve()` JSON, an output block under a `run:` marker), and the 33
  worked examples of `resolve-flow.md`; a block it cannot run carries a
  `skip:` marker; `COUNTS` pins the blocks of each page. In
  `tests/platform_files.py`: it drives the CLI and the default database path.
- Drift fixed: `cli.md` predicates named no input, "no licences yet";
  `resolve-flow.md` missed `assumed_only` on the GNU URL row; the step-detail
  table of `resolve.md` had no example for four details.
- The review habits are in `release-process.md` ("Checks before the tag").

Leftovers: the docs no longer give Tier 1's 200 words; the `bash`
instructions (install, update from the network) are checked by hand before a
tag. The MPL-2.0 `SAME_TEXT` example of `output.md` runs since PR #301.

- Left by the line-by-line audit before 0.10.1 (2026-12-03, PR #310;
  `../paper-notes/ai-sessions-0-10-1.md`):
  - Done 2026-12-23: every claim about `update` and about `resolve()`'s
    fallback to the packaged List, run from a built wheel with the network
    (the compact bundle 1,350,608 bytes, the upstream tarball 49,400,135).
    All held but the build stamps of the sample lines (`current v11` for
    v12); `test_docs_numbers` now holds each to `dbschema.BUILD_VERSION`.
    Not run: what needs an older release installed (`invalid`, `update
    --force` refused), a shape a newer build cannot read, a delete the
    system refuses (run as root), and the `stat` per call of the kept
    choice.
  - Done 2026-12-23: `test_docs_status` holds each `docs/` page's
    `Last-Modified` to its last commit that changed more than that line
    (`tests/docs_dates.py`; `docs.yml` fetches the whole history). Not
    for `working-docs/`, which `docs.yml` tests no further.
  - Done 2026-12-23: the wording the audits left in `docs/resolve.md`
    (`lists` on a refusal, no `components` for an escaped NuGet path),
    `docs/output.md` (the `awk` example on an answered value, the `jq`
    line over `expansions`) and `docs/cli.md` (a deprecated List name as
    a whole input); the title rule in `AGENTS.md`; the renamed test case
    in `../implementation/tech-debt-resolved-0-10.md`
    (`release-process.md` no longer names `speed.py`).
- Impact 2, Risk 3, Effort 3.

## 75. Database leftovers of the 0.10.0 review — Priority 10

Found 2026-11-28 in the review of the 0.10.0 database. None changes an answer
of a normal call; "old" means 0.9.4 does the same.

- Fixed 2026-12-23 (PR #370): during `update`, for 0.5 to 1 s between the
  commit of the rows and the commit of the fingerprints and list version, a
  fresh open was refused as `empty; run 'licenseid update'`, and an
  interrupted update left the file so. The rows, the fingerprints and the
  version are now one transaction (`tests/test_update_transaction.py`).
- Fixed 2026-12-23 (PR #377): "one transaction a call" covered Tier 1 and the
  loading of entries only: the fingerprint hits and the `lists` metadata
  were read after the snapshot ended, so a rebuild in that gap could mix
  two builds in one call. `detect()` now reads the stamp at its start and
  at its end (`dbcache.ListTexts.stamp`); if an `update` landed, the call
  is matched once more in one read transaction (`onebuild.one_build`,
  `tests/test_one_build.py`). Not a transaction held through every call:
  in rollback-journal mode it would hold back an `update`'s commit through
  Tier 2. The warnings of the dropped pass are held back and not given
  (`warning.held`); a file is read once, before both passes. Left: the
  retry holds a read lock through Tier 2, so an `update` that commits then
  waits for it (its busy timeout, item 46); and the CLI's record of no
  answer (`clidetect._input_searches`: `TEXTS`, `EXCEPTIONS`) is read after
  `detect()`, in transactions of its own, so it can still see the next
  build.
- Fixed 2026-12-23 (PR #372): a kept detector whose file was replaced in place
  by a 0.9.x file answered names from it, and texts failed with
  `unreadable: no such table: license_texts`. A handle that only reads now
  judges its file again when `last_update_datetime` changes
  (`dbcache.TableCache`, `tests/test_replaced_database.py`). Left: a file
  put in place with the same stamp is not seen; a readable newer one is read
  without the `build vN newer` warning given at opening; another program's
  file reads `unreadable: no such table: db_metadata` (the stamp query fails
  before the verdict), not `invalid`.
- Decided 2026-12-23, kept: an outdated file in an install without the
  packaged bundle (editable, `LICENSEID_BUNDLE=skip`) makes `resolve` exit
  2; 0.9.4 warned and answered. With the wheel it falls back to the
  packaged list. Answering would need a reader of an older shape, which
  "one shape" forbids, and an older normalisation can give a doubtful
  answer; the line names the fix. Pinned by
  `test_resolve_reads_the_bundle_instead_as_for_an_empty_file`
  (`tests/test_older_database.py`).
- Decided 2026-12-23, not fixed: a text edited by hand without a new
  `last_update_datetime` is caught only when read (its coded copy fails its
  check), and its stale core text, word count and fingerprints stay beside
  it. A hand edit is outside the contract, and `COVERAGE` is now capped at
  1 (`result._capped`); a check at opening would hash every text in every
  process. Pinned in `tests/test_decided_limits.py`.
- Decided 2026-12-23, not fixed: the postings blobs carry no content check;
  swapped blobs keep the top answer, but the runner-ups and `TEXTS` can
  change. The options and their cost are in the gram postings note
  (`gram-postings.md`, "Decisions"). Pinned in
  `tests/test_decided_limits.py`.

Done when: each is fixed or decided not to be, with a test.

- A file with a hot journal that the read-only open could still judge
  (licenseid's own outdated file): the verdict of its recovered copy
  (`outdated`, `empty`, `newer`) is not used, the handle judges after its
  own rollback, as before PR #294. No wrong write follows
  (`database-readiness-gate.md`, "Left open"). Decided 2026-12-23: kept;
  the reason is there. Pinned in `tests/test_decided_limits.py`, which
  found that the handle `judged_database` opens did not judge after its
  rollback: `detect` and `is-*` answered from the outdated file. Fixed the
  same day (`LicenseDatabase._check_ready` judges a file it recovered).

Impact 2, Risk 3, Effort 4.

## 76. Repeated inputs: measure them, then keep their answers — Priority 15

Asked 2026-11-28, for after 0.10.0. A process that keeps licenseid loaded and
calls it on many packages meets the same input again and again: a declared
value (`MIT`, `Apache-2.0`), or a licence file that is the same byte for byte
(the Apache-2.0 or a GNU text). Each call pays in full. The speed gates of
0.10.0 measure distinct inputs only (`benchmarks/speedgate`), so they show
nothing of this.

First measure, do not guess: how often an input repeats, among the declared
values of `tools/pypi_licence_sample` (`fetch` keeps each package's value,
`analyze` the counts) and among the licence files of real manifests, and
what one repeated call costs now (`resolve()`, `detect(license_id=...)`,
`detect()` on a text).

Then, only if the share is high, keep answers by input. What a kept answer
must not change:

- Warnings. A call gives its `LicenseIdWarning`s each time (`variant not
  stated`, `deprecated ID`): a kept answer gives them again.
- The result. It is a mutable dict: a caller gets its own copy.
- The key: the input (its hash for a text), every option, `variant`, and
  the database's stamp, so `update` ends what was kept
  (`listsource.file_stamp` keys the choice of list so already).
- A bound by count and by size, and one behaviour under threads.

Not a `functools.cache` on the scorers: the memo of Tier 2
(`similarity._scored_once`) lives for one call on purpose. A cache of the
process keyed by the input and a licence text keeps every input it saw, and
two files that differ by a copyright line never meet in it. One CLI call
starts with nothing kept: this item is for the library.

Done when: the share of repeated inputs is in
`working-docs/paper-notes/`, and a cache is built with those four points
tested, or the item is closed with the numbers that say it does not pay.

Measured 2026-11-30 (`../paper-notes/results-0-10.md`, "how often a
declared value repeats"): 95 % of declared values in the PyPI sample repeat
one seen before, but a repeated `resolve()` or `detect(license_id=...)`
costs 0.2 to 0.6 ms, so a cache of declared values does not pay.

Measured 2026-12-23 (same note, "how often a licence file repeats"): of the
5,165 licence files in the wheels of the top 5,000 PyPI projects, 31.3 %
repeat one seen before byte for byte; they are mostly long texts, so a cache
by bytes would save 42 % of `detect()`'s time there (110 of 260 s, 21 ms a
file on average). About half is a few publishers' many packages: counted
once per family of names, 18 % of calls and 25 % of the time. Decided
(2026-12-24, the maintainer): build it, opt-in.

Built (`answercache`, `LicenseDetector(keep_answers=N)`): keyed by the
SHA-256 of the decoded text, what the file name says, every option and both
stamps; LRU by count, no answer over 64 KB of JSON, texts not kept, so no
bound on the input. The four points above are tested
(`tests/test_answer_cache.py`). On 133 List texts, pairs of texts and short
values under three sets of options: 399 answers and their warnings equal to
those without it; 53 ms on average for a first call, 0.4 ms for a repeat.
Left out: `licenseid.detect()`, whose detector the whole process shares, so
a switch there would act on every library in it; the CLI, one call a
process. The licence files are counted by `tools/pypi_licence_files`.

Impact 3, Risk 2, Effort 3.
