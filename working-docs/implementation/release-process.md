---
Created: 2026-10-22
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Release process

How a licenseid release is cut, as done for 0.5.0 (2026-10-22, PRs #85
to #95) and 0.6.0 (2026-10-27, PRs #96 to #101), and what went wrong on
the way. The developer tags and publishes; an
agent prepares and checks.

## Order

A release with many merged changes is reviewed as a whole first:
[pre-release-review.md](pre-release-review.md).

1. Merge every PR meant for the release. Entries for them go into the
   release's own `CHANGELOG.md` section (opened by the preparation PR), not
   into `[Unreleased]`: the tag does not exist yet.
2. Preparation PR: bump `__version__` in `src/licenseid/__init__.py`;
   `version`, `dateModified` and `datePublished` in `codemeta.json`; the
   section heading and date in `CHANGELOG.md`; the version in the Citation
   block and the BibTeX of `README.md` (they are not generated).
   `CITATION.cff` follows from `codemeta.json` by workflow. A dev version is
   written in PEP 440 normal form (`0.9.0.dev0`), as METADATA keeps the
   version as written (`0.9.0-dev.0` would show there). The same PR bumps
   the licenseid version the docs show (the JSON and the field table of
   `docs/resolve.md`), and rereads each entry of `TIME_BOUND` in
   `tests/test_docs_status.py`: still true, raise its version; else reword
   the sentence and drop the entry. `test_docs_status.py` and
   `test_docs_examples.py` fail until both are done.
3. Wait for CI on the merge commit on `main` (unit tests, build wheels, lint,
   type checking). Tag `v<version>` on that commit and publish the GitHub
   release; publishing starts `pypi-publish.yml`, which builds with
   `LICENSEID_REQUIRE_BUNDLE=1` and checks that the wheel and the sdist hold
   the pinned SPDX list (see "The SPDX list a release ships"). The same run
   fails when the wheel or the sdist has another version than the tag: one
   tag, one version.
4. Watch the publish run. Then install from PyPI in a clean environment
   and run `licenseid update` (see below).
5. Check that the PyPI page and the release list the wheel and the sdist.

If the release is published on another day than the one in the files, change
the dates in `codemeta.json` and `CHANGELOG.md` before tagging.

## Checks before the tag

- Pitloom and licenseid depend on each other: licenseid's build runs
  Pitloom's hook, and Pitloom imports licenseid. A release that renames or
  removes a public name (0.7.0: `resolve`, `AggregatedLicenseMatcher`,
  `LicenseMatch`) breaks every Pitloom whose `licenseid` requirement has no
  upper bound, and with it licenseid's own isolated build once the release
  is on PyPI. Before the tag: a Pitloom release that caps `licenseid` below
  the new version (or reads the new names) is on PyPI, and
  `.github/requirements-release.txt` pins Pitloom and licenseid to a pair
  that imports, and `build-system.requires` floors Pitloom at that release,
  so a build from the sdist without the pins cannot pick an older Pitloom
  (0.7.0: Pitloom 0.21.2). The wheel's SBOM check runs in its own
  environment for the same reason (`build.yml`).
- A new `trove-classifiers` release can fail `tests/test_trovenames.py`
  (a new `License ::` classifier): decide each new entry in
  `src/licenseid/trovenames.py` and `tests/trove_golden.py`.
- `main` CI is green on the commit to tag. Scorecard
  (`Scorecard supply-chain security`) can fail on GitHub's GraphQL
  (`githubv4.Query: Something went wrong`) while the code is fine: re-run it.
- `data` branch: the pinned bundle answers at
  `https://raw.githubusercontent.com/bact/licenseid/refs/heads/data/spdx/format-1/v<BUNDLE_VERSION>.json.gz`.
  Since 0.9.2 it holds the licence templates and since 0.10.2 the
  exception texts (additive keys, same format); after a change of the
  build, run `spdx-bundle.yml` once with `rebuild` ticked, and check that
  the file's SHA-256 is `BUNDLE_SHA256`.
  The release build downloads it (never `latest.json`) and fails without it
  (`LICENSEID_REQUIRE_BUNDLE=1`). The branch must exist before the first
  build: `build.yml` also requires the bundle, and failed with a 404 until
  the branch was pushed.
- `update --source compact` from a clean throwaway `HOME` builds a database
  (about 18 MB with builds 10 to 12, the texts in a plain table; 24.4 MB
  with the coded texts of build 6; 21.4 MB with the core texts of
  0.9.2; about 17 MB before them, 24.6 MB before XML was dropped).
- Build the wheel and sdist as the release does, with a local copy of the
  pinned bundle (any other is refused):
  `LICENSEID_BUNDLE=<bundle> LICENSEID_REQUIRE_BUNDLE=1 uv build`. Both must
  hold `spdx-bundle.json.gz` (1,350,608 bytes for 3.29.0 since 0.10.2,
  with the exception texts; 1,327,781 from 0.9.2; 980,375 before the
  templates). The sdist holds
  only its allowlist (`only-include` in `pyproject.toml`, pinned by
  `tests/test_sdist_contents.py`): list it with `tar -tzf` and look for
  anything new. Build with `--python 3.10`: a local 3.14 could not resolve
  Pitloom's build dependency `onnxruntime` (2026-10-29). Install the wheel in a
  fresh venv and run `env -i HOME=<scratch> licenseid update --source packaged`:
  it must build the database with no network.
- The SPDX list the release ships is the pin (next section). If SPDX
  released since and the release is to ship the new list, raise the pin and,
  in the same PR, refresh the ID snapshot
  `tests/fixtures/license-list/spdx-license-ids.json`, which has the
  `license_list_version` of the packaged bundle, from a database `update`
  built (query in `tests/fixtures/README.md`) and run
  `tests/test_looseid.py`: its drift guard is the only check on CI that no
  two IDs of the new list share a loose-ID key (PR #96). A failure there
  means `versionkey.version_key` needs a rule, not that the snapshot should
  stay old.
  Refresh `tests/fixtures/license-list/spdx-exception-ids.json` with it
  (`SELECT exception_id, name, is_deprecated, superseded_by FROM exceptions
  ORDER BY exception_id`, in the file's format) and set the new
  `license_list_version` and `release_date` in both files. The database must
  be a build v2 or later (`StandardML-NJ` names `SMLNJ`). Refreshing means
  re-pinning the resolver corpus and the PyPI sample
  (`tests/fixtures/resolver_parity.tsv`, `pypi_values_2026-10*.tsv`): run
  `tests/test_resolver_sample.py`, whose guard lists every answer that moved.
  The sample is regenerated (`tools/pypi_licence_sample/README.md`, `export`).
  The parity file has no generator: re-pin it by hand at the boundary. Take
  the new answer columns from the code, keep `expected_0_7_0` and `why`, then
  update the `# rows:` line (count and SHA-256 of the lines after the header
  row; `tests/test_resolver_parity.py` checks both). Do it once, when the
  release's fixtures are frozen, and list what moved in `EXPECTED_CHANGES`
  or retire the entry. Bump `Last-Modified` of the files you touch.
- `pytest tests/ --run-benchmark` on the release commit: the benchmarks
  (accuracy, long inputs, linear time) do not run on every commit (PR #121).
  Or run the `Accuracy` workflow by hand with `full` ticked: it runs every
  benchmark, and the full accuracy sweep takes about an hour.
- `python -m tools.cli_matrix --db <copy> --check` when the CLI, exit codes or
  input handling changed since the last run (see `AGENTS.md`).
- Claims in the notes and the README match the code: they were checked by
  running the command, not by reading the text. One claim was caught that
  way (the roadmap said the CLI could not send a lone surrogate; an
  argument of invalid UTF-8 can).
- The doc tests (`tests/test_docs_*.py`, item 57) run what can run on the
  fixture databases. By hand, on a wheel built for the release and installed
  with `env -i HOME=<scratch>`: each block marked `docs-example: skip` (the
  examples of `python-api.md` that need the List texts), and each `bash`
  instruction
  the tests ignore (`pipx install`, `licenseid update` from the network, the
  scripts of `cli.md`). A claim that depends on the install (a packaged
  bundle in a wheel, none in an editable install) is checked on that wheel.
- Review habits for the docs, which no test holds: a sentence that promises
  behaviour (`always`, an error type, a warning) names an example a test
  runs; a reason in a table row names its source and was checked against it;
  each rule has one home in `docs/`, and other pages link to it rather than
  restate it.

## The SPDX list a release ships

`BUNDLE_VERSION` and `BUNDLE_SHA256` in `hatch_build.py` pin it: the hook
downloads `v<BUNDLE_VERSION>.json.gz` from the `data` branch, and ships it
(or a `LICENSEID_BUNDLE` file, or the file in an unpacked sdist) only if its
version and SHA-256 are the pin's. Before the pin, the hook shipped whatever
`latest.json` named on the day of the build, so one tag could build
different wheels. After the build, the hook reads the bundle back from the
wheel and the sdist (`finalize`, which deletes an artefact that fails), and
`build.yml` and `pypi-publish.yml` check both again apart from the hook
(`scripts/check_dist_bundle.py dist`). `LICENSEID_REQUIRE_BUNDLE=1`, set in
both, fails a build that would ship no snapshot, `LICENSEID_BUNDLE=skip`
included; without it a developer build warns and ships none.

Raise the pin in a pull request before the tag, when the release is to ship
a newer list and its compact bundle is published (`spdx-bundle.yml`):

1. Take `licenseListVersion` and `sha256` from `latest.json` while it names
   that version (or hash the downloaded `v<ver>.json.gz`).
2. Set both in `hatch_build.py`.
3. Refresh the ID snapshots and re-pin the resolver fixtures as in "Checks
   before the tag": `tests/test_releasebuild_pin.py` fails while the
   snapshots hold another version.

Keep the pin when no new list is wanted: a release does not have to ship the
latest SPDX list, and `licenseid update` fetches a newer one.

Rules of the hook and of tests of the packaged list (they bind as those of
`AGENTS.md`, which kept one line of them on 2026-12-24):

- `hatch_build.py` imports the standard library only. It puts the bundle in
  the wheel and the sdist (`src/licenseid/data/`, gitignored), steered by
  `LICENSEID_BUNDLE=skip|<path>` and `LICENSEID_REQUIRE_BUNDLE=1`; a CI job
  that only installs the package sets `skip`.
- An editable install ships none; only an unpacked sdist (it has `PKG-INFO`)
  uses that folder.
- The `offline` fixture hides the packaged bundle.
  `listindex.packaged_index()` keeps one per process; `offline` and
  `release_fakes.ship` forget it (`listindex.reset_packaged_index`).
- The hook repeats URLs and names of `spdx_source` and `spdxdata`, which it
  cannot import: `tests/test_hatch_build.py` holds the copies equal.
- Raise `BUNDLE_VERSION` and `BUNDLE_SHA256` with the snapshots in
  `tests/fixtures/license-list/` (`tests/test_releasebuild_pin.py`);
  `scripts/check_dist_bundle.py` checks `dist/`.

## Traps seen

- An outside review after the last planned merge of 0.6.0 found four bugs,
  one a wrong licence from `detect(text="GPL-2.0-only+")` that the seeded
  tests could not show (#101). Before the tag, probe each new input shape on
  a full database built by `update`, against the last release.
- The release planned as 0.5.1 became 0.6.0 after its preparation PR was
  open: a new public API (`resolve()`) is a minor release.
  Rename the version in docs and comments too, not only in the three
  version files.
- A fix PR after the preparation PR goes into the open release section;
  merge its entry with the related one (`[#99], [#101]`), and keep Keep a
  Changelog's section order (Removed before Fixed).
- A local tool older than CI: ruff did not report import order (I001) that CI
  did. Run `ruff check --select I`.
- The mocked test `offline` fixture hides the packaged bundle; only a built
  wheel shows what a user gets. An editable install ships none.
- Windows timing and mtime tests are flaky at the edges: a cache "99 days old"
  against 100 (mtime rounding) and tarball bytes that differ by gzip's mtime
  (`release_fakes.tarball` fixes it with `GzipFile(mtime=0)`).
- A fixed timing limit near the measured time fails on a busy machine: 10x
  headroom (`test_short_tag.py` was 0.5 s, now 5 s; the quadratic bug it
  guards took 7 s).
- A script that edits a file by `index()` must search from the position of
  its anchor, or it matches an earlier copy; flake8 `F811` (redefinition)
  showed the damage. Restore with `git checkout` and redo.
- Never type a PR number before the PR exists; add the `[#N]` link after.
- Before 0.9.0 five verifiers found drift between the docs and the code that
  no test saw: a docs-only PR ran no test (`lint.yml` and `test.yml` skip
  Markdown). `docs.yml` now lints every Markdown file and runs the doc tests
  on such a PR (item 57).
- Names for sources were decided late, after the confusion showed in release
  notes ("bundle" meant both the download and the file in the wheel). Write the
  release notes before the tag, and rename while nothing is released: it was
  one PR (#95) because no old name was public yet.
- Speed gate against the last release (0.9.0): run `python -m
  benchmarks.speedgate` alone, with an A/A twin of the old release (noise
  floor), and nothing else on the machine. macOS background tasks (Shortcuts,
  Siri actions) lifted the load to 18 mid-run, and one case never ran (load over
  4 for 15 minutes): read the A/A column before any ratio, and rerun a missing
  case alone. 0.9.0 shipped slower than 0.8.4 on most cases (hints +36 to 45%,
  tags +57%, FTS +12%), a maintainer decision (2026-11-18): precision and rules
  first, speed later.
- A charsnap diff of two trees shows the version string on every row: strip
  it before counting moved answers (19,457 false differences).
- Worktree layers: snapshot each layer with `git add -A; git write-tree`;
  a writer works in a plain `git archive` copy with `PYTHONPATH` set to that
  copy (`src`, `tests`, copy root) and hands back a `diff -ruN` patch.
- 0.10.0: run `pytest tests/ --run-benchmark` before the preparation PR,
  not after it. One benchmark (`test_all_pairs_read_as_or`) had failed on
  every tag since 0.8.4; run a failing benchmark on the last tag before
  blaming the release (PR #250). Search `working-docs/design/` for the
  test's name too: this one was roadmap item 63 already, and a fix was
  proposed without it.
- A large PR gets the label `test-all-os` before its CI is read: the first
  full run of PR #249 failed 25 tests on Windows and one on Linux that
  20,300 local passes had not shown (`cross-platform.md`, "Found by the
  first full run of PR #249").
- A flag of the CLI matrix that stops flagging is read before its baseline
  line goes: the nine locale flags of item 2 passed because an import
  became lazy, and the crash had moved to `AND` and `OR` values. A cell
  that reaches the defect replaced them (`E2-109`).
- Minutes after publishing, `uv pip install licenseid==<version>` said "no
  version" from a cached index, with `--refresh-package` too; `--refresh`
  saw it. Check PyPI's JSON first.
- The CITATION workflow adds a commit to the preparation branch: pull
  before another local commit.
  The runs of that commit wait for approval (`action_required`), and the
  green runs of the commit before it no longer count (0.10.1, PR #299).
- Examples that pass do not make a page true. Before 0.10.1 every example
  of `docs/expression-canonicalisation.md` gave its stated result while
  its rules described 0.9.0. A line-by-line audit of seven pages (each
  sentence with its example and the boundary it implies, the code read
  behind each rule) corrected about 60 statements and found seven code
  gaps (PR #310). Do it before the preparation PR, one agent a page, and
  from a built wheel too: an editable install has no packaged List, so the
  `update` and fallback claims went unrun.
- `main` moved between the last full CI read and the tag of 0.10.1 (a
  README pull request and two direct commits). The tagged commit changed
  only the README, ran no unit tests and failed the Markdown lint. Read
  the CI of the commit the tag will take; a draft release that targets
  `main` tags its tip at publication.
- The speed gate was skipped for 0.10.1 by the maintainer; the release
  notes claim no speed. None is recorded for 0.10.2 and 0.10.3 either
  (`working-docs/paper-notes/results-0-10-2-3.md`): run the next one against
  the last tag that had a run.

## Reasons behind rules of AGENTS.md

`AGENTS.md` states these rules without their reasons (cut on 2026-12-24
to keep that file under its size limit). The reasons, by its sections:

- **Exit codes.** A failing standard error is pointed at the null device
  because Python flushes it again at exit, and a flush that fails there
  turns every status into 120.
- **Diagnostics.** `console.emit` writes bytes because the text layer of
  Windows writes `\r\n`, which breaks `awk` in Git Bash. Tests simulate
  Windows with `TextIOWrapper(..., newline="\r\n")`
  (`tests/test_output_encoding.py`). A test of "once per process" makes one
  call a block: in one block Python's own registry hides a repeat from the
  same line.
- **Reading input.** SPDX data files stay strict UTF-8: a Latin-1 fallback
  would hide a corrupt download.
- **Database.** No `PRAGMA mmap_size`: a file cut by another program (`cp`,
  `truncate`) under a mapped page kills the process with SIGBUS, no message
  ([cross-platform.md](cross-platform.md)). No `LIKE` or `GLOB` pattern from
  input: over 50,000 bytes SQLite refuses the pattern, which read as a
  broken database
  ([database-readiness-gate.md](database-readiness-gate.md)). A FIFO given
  as `--db` hangs a read-only open.
- **Lint.** CI's ruff is newer than a local one, so run `ruff check
  --select I` too. pylint runs twice because R0801 compares files within
  one run. `mypy` with the tree root on `PYTHONPATH` counts a module found
  in `benchmarks/` as installed and drops its errors.
- **Testing.** `with sqlite3.connect()` only commits; it does not close.
  A second `autospec=True` patch over the `offline` mock fails on Python
  3.14. A shared-cache memory database dies with its last connection, hence
  the keep-alive connection of `make_memory_db_path`. BSD `sed -i` fails
  and leaves a mutant unapplied, which then passes for a survivor. Windows
  caps the length of an environment variable, and `PYTEST_CURRENT_TEST`
  holds the test ID, hence `conftest.MAX_TEST_ID`. A mutant runs with the
  tests and the golden runs of its own copy.
- **User docs.** The blocks `test_docs_examples` runs: `$ licenseid`,
  `licenseid ...  # result`, Python, `resolve()` JSON, and the worked
  examples of `docs/resolve-flow.md`. `docs/lists.md` holds the lists
  `resolve()` reads (`ALIASES`, `TITLES`, `TROVE_NAMES`, the `resolveurl`
  and `resolveslash` tables, `VERSIONED_NAMES`) and the named rules (T1 to
  T3, P1 to P3), each table read from its code object and each rule linked
  to its function.
- **Environment.** Without `UV_PROJECT_ENVIRONMENT`, uv makes a `.venv`.
  The label is made once with `gh label create test-all-os`.
