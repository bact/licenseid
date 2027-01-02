---
Created: 2026-08-19
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Implementation history — index

This directory is a chronological record of what was built, decided, and
why — not a user manual and not a roadmap. For planned/deferred work not
yet started, see [`../design/`](../design/). The rules that `AGENTS.md`
keeps in a line and sends a reader here for are in
[agent-rules.md](agent-rules.md), by the sections of `AGENTS.md`, and in
[name-rules.md](name-rules.md): those bind as `AGENTS.md` does.

## Find a note by subject

- Rules that bind, in full: [agent-rules.md](agent-rules.md).
- Modules, each with its job: [module-map.md](module-map.md).
- Releasing: [release-process.md](release-process.md), and for a release of
  many changes [pre-release-review.md](pre-release-review.md).
- Database: readiness and the write guard,
  [database-readiness-gate.md](database-readiness-gate.md); the tables,
  [plain-text-table.md](plain-text-table.md),
  [texts-per-candidate.md](texts-per-candidate.md),
  [gram-postings.md](gram-postings.md).
- Sources and caches of `update`:
  [data-fetching-and-caching.md](data-fetching-and-caching.md).
- Windows, paths and `file:` URIs: [cross-platform.md](cross-platform.md).
- CLI output: [terse-cli-output.md](terse-cli-output.md).
- Reading a declared value: the rules of the readers,
  [agent-rules.md](agent-rules.md#expression-readers), and how they came
  to be, [spdx-expression-reading.md](spdx-expression-reading.md); the
  resolver, [declared-value-resolver.md](declared-value-resolver.md) and
  [declared-value-resolver-0-7.md](declared-value-resolver-0-7.md), its
  decisions by number (F, D, Q, P; what `;` means is P81 to P88),
  [resolver-0-7-decisions.md](resolver-0-7-decisions.md), and the PyPI
  values behind it, [resolver-0-7-evidence.md](resolver-0-7-evidence.md);
  URLs,
  [licence-urls.md](licence-urls.md); families,
  [licence-families.md](licence-families.md); `variant`, `exact` and
  `evidence`, [item-52-variant-and-exact.md](item-52-variant-and-exact.md).
- The name tier: [name-rules.md](name-rules.md). Why Tier 0 ends at 30
  words: [accuracy-optimizations.md](accuracy-optimizations.md), section 7.
- A text compared with one licence (`compare()`): [compare.md](compare.md).
- Text matching: Tier 1, [gram-candidates.md](gram-candidates.md); Tier 2,
  [word-region.md](word-region.md); whole texts (`TEXTS`),
  [whole-texts.md](whole-texts.md), their template variables,
  [template-variables.md](template-variables.md), their use in ranking,
  [whole-text-first.md](whole-text-first.md), and the floor for the first
  text, [first-text-floor.md](first-text-floor.md); exception texts
  (`EXCEPTIONS`), [exception-texts.md](exception-texts.md); accuracy,
  [accuracy-optimizations.md](accuracy-optimizations.md).
- Why FTS5 was dropped: [speed-0-10-plan.md](speed-0-10-plan.md).
- Speed: the plan and the gates of 0.10.0,
  [speed-0-10-plan.md](speed-0-10-plan.md) and
  [speed-0-10-evidence.md](speed-0-10-evidence.md). The engine before
  0.10.0 and the paths tried and rejected:
  [matching-before-0-10.md](matching-before-0-10.md) and
  [matching-before-0-10-speed.md](matching-before-0-10-speed.md).
- A closed roadmap item:
  [tech-debt-resolved-index.md](tech-debt-resolved-index.md) says which
  of the seven logs holds it. Complexity refactors:
  [complexity-refactors.md](complexity-refactors.md).
- A plan that was built, kept for its measurements:
  [first-text-answer-plan.md](first-text-answer-plan.md),
  [texts-ranking-evidence-plan.md](texts-ranking-evidence-plan.md),
  [speed-0-10-plan.md](speed-0-10-plan.md).

## Current state (as of 2027-01-02)

- **0.11.4** (release prepared 2027-01-02): PRs #434 to #443; no new database
  build.
- **0.11.3** (released 2027-01-01): PRs #427, #428, #429 and #431;
  database build 14 (more replaceable parts: [compare.md](compare.md)).
- **0.11.2** (2026-12-31): PRs #418, #420 and #421; no new database build.
- **0.11.1** (2026-12-29): PRs #409 to #413.
- **0.11.0** (release prepared 2026-12-29): `LicenseDetector.compare()` and
  database build 13, PR #404: [compare.md](compare.md).
- Later releases: 0.9.3, 0.9.4, 0.10.0 (the new engine, PR #249: the 0.10.0
  rows of the chronology), 0.10.1 (PRs #256 to #306), 0.10.2 (PRs #312 to
  #335), 0.10.3 (PRs #338 to #348), 0.10.4 (PRs #353 to #356, 2026-12-23),
  0.10.5 (PRs #365 to #383) and 0.10.6 (PRs #398 to #403, both 2026-12-24) are
  in `CHANGELOG.md`; the roadmap items they closed are in
  [tech-debt-resolved-0-10.md](tech-debt-resolved-0-10.md) and its successors.
- **0.9.2** (release prepared 2026-11-24): PRs #237 to #239. `detect` on a
  licence text without its optional parts (Apache-2.0 without its appendix,
  LGPL-3.0 without the GPL-3.0 text) compares it with the licence's core
  text, and a second Tier 1 query reads past copyright lines (MIT under a
  long holder), PR #239: [accuracy-optimizations.md](accuracy-optimizations.md)
  section 12 and [matching-before-0-10.md](matching-before-0-10.md),
  section 2 (that query went in 0.10.0). The same PR adds `SAME_TEXT` and
  `REASON`, the
  templates in the compact bundle and database build 5. A run of end marks
  after an "or later" grant gives no answer, PR #238; the option matrix
  tests split in two, PR #237.
- **0.9.1** (released 2026-11-23, release PR #236): PRs #230 to #235, small
  fixes to what 0.9.0 left open: `detect` of an encoded "+" in a NuGet URL
  (#231); a bare `MIT++` warns, also at 10 words or more (#232, #234);
  `MIT or later.` is inexact (#233); the name tier refuses a hit beside a
  licence named whole without its grant (#235). PR #230 moved Tier 2
  scoring out of `detector.py` (no change in answers). The record is
  [tech-debt-resolved-0-9-1.md](tech-debt-resolved-0-9-1.md), section
  "0.9.1".
- **0.9.0** (released 2026-11-19, release PR #228): PRs #201 to #227, reviewed
  whole before the tag ([pre-release-review.md](pre-release-review.md)): a
  docs sweep, `detect()` reading a whole value once, three rounds of read-only
  review with batched fixes, then the results and lessons recorded and this
  preparation.
  PRs #201 to #206 are platform, CRLF and timing tests, CI and dependency
  updates; a database cut short by another program is
  `DatabaseNotReadyError`, PR #207; `detect()` on thousands of `License:`
  lines is faster, PR #208; `update` names a data directory it cannot make
  and refuses symlink loops as `unreadable`, PR #209; `detect()`
  options typed, PR #210; `exclude` and `hint` act on free text only, PR
  #211; `detect --variant`, the field `VARIANT_STATED` and `EXACT` by list,
  PR #212: [item-52-variant-and-exact.md](item-52-variant-and-exact.md).
  Then, one line each:
  - PR #213: roadmap cleanup (working-docs only).
  - PR #214: `docs/lists.md`, generated from the code
    (`tools/lists_page`); the `license_urls` evidence (item 55).
  - PR #215: the CLI matrix FIFO cell no longer hangs (item 56).
  - PR #216: `detect()` on a text with one very long word is fast (the
    full-text query cuts a word, `ftsquery`; both removed in 0.10.0).
  - PR #217: a cut ID (`Apache-1`, `MIT-`) gets no answer (item 54).
  - PR #218: scripts, benchmarks and tools are linted in CI (item 9).
  - PR #219: the name tier refuses a doubtful name: two licences, a cut
    version, `with <exception>`, a fragment, another ID, a glued dash
    (item 47).
  - PR #220: hidden characters inside quotes and TOML escapes are read; a
    reference's trailing dash (items 50, 51, 54).
  - PR #221: a grant followed by a dropped mark gets no answer.
  - PR #222: an "or later" grant counts for the licence it names.
  - PR #223: URL alias evidence is computed; the ID golden runs on the full
    List (leftovers of items 35, 46, 50, 53, 55).
  - PR #224: `hint` obeys `exclude`, `only_common`, `only_spdx`;
    `ToolInfo`, `DetectOptions` and `Variant` are exported (item 46).
  - PR #225: a tool's version grant is no grant for a name (B1c).
  - PR #226: a List name wrapped in marks, or a long wrapped name, gets no
    answer (item 50).
  - PR #227: review cleanups for hints and wrapped names.
  The record of #219 to #222 is
  [tech-debt-resolved-0-9.md](tech-debt-resolved-0-9.md), that of #223 to
  #227 [tech-debt-resolved-0-9-1.md](tech-debt-resolved-0-9-1.md).
- **0.8.4** (released 2026-11-09): "/" between List IDs reads as OR
  (`MIT/Apache-2.0`), `resolve()` reads corner brackets and two BSD aliases,
  and Tier 0 asks `resolve()` first, PRs #194, #195, #197.
- **0.8.3** (released 2026-11-09): `resolve()` reads a `licenses.nuget.org`
  expression URL, PR #188; `detect()` raises `TypeError` for an option of the
  wrong type, PR #190; a tag ID with a non-ASCII letter warns
  `input: invalid`, PR #191.
- **0.8.2** (released 2026-11-09): `detect` and `resolve` print the expression
  alone, `-v` for the record, `-V` for the version (breaking), PR #183;
  `detect(file_path=...)` words a missing file, PR #184; no exact answer for a
  "+" that is no operator in short texts, PR #186.
- **0.8.1** (released 2026-11-09): Trim control characters in licence ID,
  PR #181.
- **0.8.0** (released 2026-11-08): `resolve()`, `detect()`, a
  tag and a field read a licence URL as its licence (`urlkey.py`,
  `resolveurl.py`, category `license_url`; build v4 adds the `license_urls`
  table), PR #177: [licence-urls.md](licence-urls.md).
- **0.7.3** (released 2026-11-08): `resolve()` reads one rule for a name and a
  version (`Apache Version 2.0`, `Apache License (2.0)`,
  `Apache Software License 2.0`; `ASL 2.0` stays unresolved), PR #172.
- **0.7.2** (released 2026-11-06): `detect` reads a whole input with
  `resolve()` first (`resolvefirst.py`), and gives no text match for an
  input under 10 words that nothing reads (PR #161); `resolve()` reads a
  licence's own title and the BSD aliases (PRs #163, #165, #170).
- **0.7.1** (released 2026-11-05): `is-osi` and `is-fsf` answer a compound
  one operand decides (D8, PR #157); a dash between words beside a grant is
  a separator in every reader (D10), and a tag with a licence right after a
  mark gives no answer (PR #158).
- **0.7.0** (released 2026-11-03): the declared-value resolver reads compounds,
  quoted values, trove names, prose forms and `;` lists, and works with no
  database from the shipped list; `resolve()` keeps its 0.6.0 name and the old
  matcher is now `detect()` (`detector.py`); the CLI command is
  `licenseid resolve`, and `licenseid match` is gone (T10c). The
  `LicenseDatabase` handle refuses a file LicenseID did not build on every
  write (PR #151). The release is reviewed whole before the tag:
  [pre-release-review.md](pre-release-review.md). The record is
  [declared-value-resolver-0-7.md](declared-value-resolver-0-7.md); the
  items below are older and still hold unless it says otherwise.

- **Pipeline**: a whole input `resolve()` reads (0.7.2) → Tier 0.5 (marker
  detection: tags, then a manifest's `license` field) → Tier 0 (short-text
  ID/name shortcut) → Tier 1 (recall by stored word 3-grams since 0.10.0,
  [gram-candidates.md](gram-candidates.md); SQLite FTS5 before) → Tier 2
  (RapidFuzz ranking). Tier 0 first asks `resolve()` about a "+": a value
  under 30 words refused with a reason of that family
  (`resolvereason.is_plus_refusal`) skips the text tiers (2026-11-09, item
  44 of the tech-debt roadmap).
  The optional Tier 3 (Java `tools-java` validation) was removed on
  2026-09-19. `detector.py` holds the pipeline; Tier 1 is `retrieval.py`,
  Tier 0 is `shorttext.py`, and the sort order with the `-only` /
  `-or-later` tie-breaker is `ranking.py`. The split (2026-09-21) is in
  [complexity-refactors.md](complexity-refactors.md); the tie-breaker is in
  [accuracy-optimizations.md](accuracy-optimizations.md) section 10.
- **Deprecated ID handling**: DB-backed `superseded_by` redirect for
  unambiguous cases (e.g. `GPL-2.0+` → `GPL-2.0-or-later`). A bare
  ambiguous ID (`GPL-2.0`) declared as written stays so; a text match never
  answers one, but `-or-later` where the input grants later versions, else
  `-only` with a warning; `--variant` decides (item 52, PR #212; the
  `-only` fallback for every path is the older record of
  [accuracy-optimizations.md](accuracy-optimizations.md)).
- **Discriminative n-gram fingerprints**: precomputed at DB-build time,
  used as an additive tie-breaker in Tier 2 ranking.
- **Update path** (`spdx_source.py`): three cached third-party sources with
  a fixed fallback order, atomic writes and warnings on every deviation; see
  [data-fetching-and-caching.md](data-fetching-and-caching.md).
- **SPDX data as one object** (PR #85): `spdxdata.py` reads a release (tarball
  or bundle) into `SpdxData`, `records.py` builds the database rows from it.
  No XML is stored. Same document.
- **Release sources** (`releasesource.py`, PR #90): `update --source` picks
  `compact` (our bundle, about 1.3 MB, from `raw.githubusercontent.com`),
  `upstream` (SPDX's tarball) or `packaged` (the bundle shipped in the wheel);
  `auto` falls back in that order. The terms are defined in
  `data-fetching-and-caching.md`.
  `tools/build_bundle.py` builds the compact bundle and `spdx-bundle.yml`
  publishes it weekly to the `data` branch. Same document.
- **Packaged bundle** (`hatch_build.py`): a Hatch hook adds the
  compact bundle to the wheel and the sdist at build time. Raising its pin:
  [release-process.md](release-process.md); its rules:
  [agent-rules.md](agent-rules.md#database-the-packaged-bundle).
- **CLI matrix** (`tools/cli_matrix/`, added 2026-09-19): a manual harness
  that runs the real CLI in real shells, locales and stdio states and
  compares against a known-flags baseline. Run it before CLI, stream or
  database-path changes; usage in its README. It found the locale crash in
  `py-spdx-license` and the environment failures in the tech-debt roadmap.
  Not run in CI (it needs a real database). CI lints it with the rest of
  `tools/` (`ruff`, `pylint`, `flake8`, PR #218) and type-checks it.
- **Database readiness gate** (`dbcheck.py`, added 2026-09-20, PR #55):
  read commands refuse a database that is not ready with exit 2, and
  `update` and `clear-cache` refuse one LicenseID did not build. The traps
  behind it (blocking named pipes, path and URI spellings, `mode=ro` and
  WAL, foreign table names) are in
  [database-readiness-gate.md](database-readiness-gate.md).
- **SPDX expressions** (PR #61, 2026-09-28): one reader
  (`identifiers.leading_expression`), one resolver
  (`MarkerDetector.resolve_license_value`) and one judge of what `--id` may
  hold (`identifiers.is_simple_expression`); see
  [spdx-expression-reading.md](spdx-expression-reading.md).
- **Database lookups** (PRs #69 and #72, 2026-10-02): a `detect()` shares one
  SQLite connection among its lookups (`dbconnection.py`), and a lookup by
  licence ID reads each table's IDs once (`dbcache.py`), dropped when a
  rebuild changes `last_update_datetime`; see items 29 and 37 in
  [tech-debt-resolved.md](tech-debt-resolved.md).
- **Public result** (PR #68, 2026-10-02): every match has the same fifteen
  keys (`lists` since 0.7.0, `variant_stated` since 0.9.0, then `same_text`,
  `texts` and `exceptions`, and `clauses` since 0.11.4), built once by
  `result.public_result` at the exit of `detect()`; the score is capped to 0-1
  and `exact` tells results at 1 apart. Ranking reads the raw records. `--json`
  prints RFC 8785 JSON Lines; see item 22 in [tech-debt-resolved.md](tech-debt-resolved.md).
- **Open work**: for the full prioritised backlog, see
  [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md) and
  [`../design/complexity-and-file-size-roadmap.md`](../design/complexity-and-file-size-roadmap.md).

## Chronology

| Date | Doc | Status | Summary |
| --- | --- | --- | --- |
| 2026-04-28 | [matching-before-0-10.md](matching-before-0-10.md) | record (the engine replaced in 0.10.0) | Joined on 2026-12-24. Section 1: the first tuning (FTS5 query truncation, Tier 1 candidate limit 20→50, adaptive RapidFuzz rule selection, coverage-aware composite scoring). Section 2: what the FTS5 queries measured (word cap, head and tail, 20 terms, the notice-free head). Section 3: the speed plan of 2026-05-07 (fingerprints, `score_cutoff`, `mmap_size`) and what became of each part. |
| 2026-05-07 | [accuracy-optimizations.md](accuracy-optimizations.md) | implemented | Deprecated-ID normalisation semantics: DB-lookup-first, `-only` conservative fallback for ambiguous bare IDs. |
| 2026-05-07 | [accuracy-optimizations.md](accuracy-optimizations.md) section 7 | implemented | Diagnosed and fixed the `head_300` Tier 0/0.5 regression from the full-coverage benchmark: lowered Tier 0 threshold to 30 words, suppressed marker detection below that. |
| 2026-07-20 | [matching-before-0-10-speed.md](matching-before-0-10-speed.md) | record | Joined on 2026-12-24. Profile-driven sweep: DB index on `licenses.name`, removed redundant lookups, lazy imports (CLI cold start ~125ms → ~31ms). Tried and reverted: `score_cutoff` on `partial_ratio_alignment` ("Rejected"), the `mmap_size` pragma (SIGBUS), instance-level caching of a table. The lessons. Probe-anchored windowing, planned and never built (item 11). |
| 2026-09-18 | [data-fetching-and-caching.md](data-fetching-and-caching.md) | implemented (PR #51, #85, #90) | Third-party fetching in `spdx_source.py`, the `SpdxData` / `records.py` store path, the bundle source chain, its publishing workflow and the build hook for the snapshot: gentle requests, fallback order (`--no-cache` never uses stale data), atomic caches, version validation, safe tarball reading, self-healing corrupt caches, non-silent fallbacks; test patterns and traps. |
| 2026-09-20 | [database-readiness-gate.md](database-readiness-gate.md) | implemented (PR #55; one shape for 0.10.0) | The readiness gate and the write/delete guard: fail-open on read, fail-closed on write, the `unknown` condition between them; SQLite URI, path-spelling and file-type traps; test and process anti-patterns found over four review rounds. One shape: an older build is not ready (`build vN outdated`) and `update` rebuilds it from nothing. |
| 2026-09-28 | [spdx-expression-reading.md](spdx-expression-reading.md) | implemented (PR #61) | A tag's whole expression, `--id` narrowed to one license, "or later" as a grant; quadratic paths each fix added, timing against `main`, the slow deep parse on Python 3.10. |
| 2026-10-02 | [tech-debt-resolved.md](tech-debt-resolved.md) | record | The tech-debt roadmap's items resolved before 0.5.0: what each was and what was done, moved out of the roadmap to keep it under the size limit. |
| 2026-10-06 | [cross-platform.md](cross-platform.md) | record | The Windows work of PR #77: the 0.4.0 URI bug, the path and URI rules, how tests handle Windows, and what a real Windows run has and has not confirmed. |
| 2026-10-22 | [release-process.md](release-process.md) | implemented (0.5.0) | How a release is cut: order, checks before the tag, traps seen in 0.5.0 |
| 2026-10-27 | [declared-value-resolver.md](declared-value-resolver.md) | implemented (PR #97, 0.6.0 review) | `resolve()`: WITH, `LicenseRef-*`, malformed qualifiers, hidden characters, the declared "or later" reader on `OR_LATER_PHRASE`, and the build stamp that makes `update` rebuild an older database. |
| 2026-10-28 | [resolver-0-7-decisions.md](resolver-0-7-decisions.md) | record (0.7.0) | The decision log of the 0.7.0 resolver: the findings F1 to F11, D1 (the canonical order), Q1 to Q24, P1 to P203, the review of T0 to T4; T10 (`assumed_usage`) never built. Was `design/resolver-0-7-review.md`, with what is kept of `design/resolver-0-7-plan.md`. |
| 2026-10-28 | [resolver-0-7-evidence.md](resolver-0-7-evidence.md) | dated measurements | Declared licence values of PyPI (October 2026) and what `resolve()` read of them, 0.6.0 against 0.7.0. |
| 2026-10-30 | [pre-release-review.md](pre-release-review.md) | adopted (0.7.0) | Whole-release review before the tag: freeze, harness, read-only review, batched fixes, two gates |
| 2026-10-30 | [declared-value-resolver-0-7.md](declared-value-resolver-0-7.md) | implemented (0.7.0, PRs #106 to #152) | Compounds, quotes, drop guard, end marks, trove and prose forms, `;` lists, the packaged list and its cached choice, schema 2, the matcher to `detect` rename, sdist allowlist, Pitloom pin. The command is `licenseid resolve` (T10c). |
| 2026-11-08 | [licence-urls.md](licence-urls.md) | implemented (0.8.0, PR #177) | A licence URL read as its licence: one key (`urlkey`), the List's pages, `URL_ALIASES`, the NuGet expression path. |
| 2026-11-09 | [terse-cli-output.md](terse-cli-output.md) | implemented (0.8.2, PR #183) | `detect` and `resolve` print the expression alone, `-v` the record, `-V` the version; `--id-only` removed; `--json` unchanged; how goldens, the option matrix, the CLI matrix and the tests kept the record. |
| 2026-11-16 | [tech-debt-resolved-0-5.md](tech-debt-resolved-0-5.md) | record | The roadmap items resolved from 0.5.0 (2026-10-22) on, split from `tech-debt-resolved.md` at the size limit. |
| 2026-11-16 | [item-52-variant-and-exact.md](item-52-variant-and-exact.md) | implemented (PRs #211, #212) | `--variant`, `VARIANT_STATED`, `EXACT` by list not by trust, evidence and operand marks, `exclude`/`hint` on free text only; paths rejected, pinned cases, measures. |
| 2026-11-17 | [tech-debt-resolved-0-9.md](tech-debt-resolved-0-9.md) | record | The roadmap items resolved on 2026-11-17, split from `tech-debt-resolved-0-5.md` at the size limit. |
| 2026-11-18 | [tech-debt-resolved-0-9-1.md](tech-debt-resolved-0-9-1.md) | record | The roadmap items resolved from 2026-11-18 to 2026-11-26, split from `tech-debt-resolved-0-9.md` on 2026-12-24. |
| 2026-11-18 | [complexity-refactors.md](complexity-refactors.md) | record | The complexity refactors done between 2026-08-19 and 2026-11-03 (`identifiers`, `markers`, `matcher` splits, `spdx_source` tests and fixes) and how the lint ceilings were measured and moved; moved from the complexity roadmap. |
| 2026-11-23 | [accuracy-optimizations.md](accuracy-optimizations.md) section 12 | implemented (0.9.2, PR #239) | The core text of a licence for long inputs (Tier 2): the SPDX optional-text rule, the cut at nine tenths rejected, all 440 cores stored (build 5). |
| 2026-11-24 | [matching-before-0-10.md](matching-before-0-10.md) section 2 | implemented (0.9.2, PR #239), removed in 0.10.0 | A second Tier 1 head query without copyright notices (MIT under a long holder), with no cap of 25 and a top 10 gate. It was section 13 of `accuracy-optimizations.md`. |
| 2026-11-24 | [whole-texts.md](whole-texts.md) | implemented (0.9.3, PRs #241, #243) | The `TEXTS` field: the List texts an input holds whole, found by word-coded 5-gram anchors and one character ratio on the trimmed span; limits by counts, null past them. |
| 2026-11-26 | [template-variables.md](template-variables.md) | implemented (0.9.4, PR #247) | Item 64: the variable parts of a template (`<<var>>`) left out of the fit of a whole text where the input's words match their pattern; regions stored in build 7. |
| 2026-11-26 | [tech-debt-resolved-0-10.md](tech-debt-resolved-0-10.md) | record | The roadmap items resolved from 2026-11-26 to 2026-12-16 (item 64 first, older ones too), split from `tech-debt-resolved-0-9.md` at the size limit. |
| 2026-11-27 | [speed-0-10-plan.md](speed-0-10-plan.md), [speed-0-10-evidence.md](speed-0-10-evidence.md) | built (0.10.0, PR #249) | The plan of the 0.10.0 engine, its tasks T1 to T8 and its gates (sections 6.1, 6.2), and the measurements it started from. |
| 2026-11-27 | [gram-postings.md](gram-postings.md) | implemented (0.10.0 task T2, PR #249) | Word 3-gram postings of the List texts stored by `update` (build 8): one blob per gram, a stamp in the same transaction, used only when they are those of the rows, else built in memory and never written back; damage cases and measures. |
| 2026-11-27 | [gram-candidates.md](gram-candidates.md) | implemented (0.10.0 task T3, PR #249) | Tier 1 from the stored word 3-grams: filters first, none under 0.1, the first 3 and those within 0.05, at most 20; the bound of 50,000 grams; the FTS5 query, the notice-free query and the windowed search of mixed content removed; measures and moved answers. |
| 2026-11-27 | [word-region.md](word-region.md) | implemented (0.10.0 task T4, PR #249) | Tier 2 aligns a fragment where its word codes place it: accepted at 60, 4 words of padding, walls at the cut ends, growth, no alignment that its shared codes bar; measures, moved answers, the short-word inputs. |
| 2026-11-27 | [whole-text-first.md](whole-text-first.md) | implemented (0.10.0 task T5, PR #249) | The whole-text search runs first, on one candidate set an input (the top 20 by gram score and every text held at half, cores counted); one text found narrows Tier 2 to its group and three runner-ups, which rank under it or are left out; the guard; measures, the JSON-over-MIT files, item 68. |
| 2026-11-27 | [texts-per-candidate.md](texts-per-candidate.md) | implemented (0.10.0 task T6, PR #249) | A call reads the coded texts it searches and scores, in one transaction, each checked by its own SHA-256 in `text_code_checks` (build 9); damage builds the corpus in memory for that database; the store of loaded entries is filled under a lock; measures. |
| 2026-11-27 | [plain-text-table.md](plain-text-table.md) | implemented (0.10.0 task T7, PR #249) | The texts in a plain table, `license_texts` (build 10), the FTS5 table dropped: 28 to 18 MB; a file of 0.9.x is `outdated`, not `invalid`, and `update` drops its tables; the readiness verdict made once per call, the norm columns checked where they are read; the Versions and Storage alone gates. |
| 2026-11-28 | [texts-ranking-evidence-plan.md](texts-ranking-evidence-plan.md) | built (0.10.1, PRs #256, #257) | The plan and measures of `TEXTS` as ranking evidence (items 13, 68): rules A and B. |
| 2026-12-02 | [first-text-answer-plan.md](first-text-answer-plan.md) | built otherwise (0.10.1) | The plan for the first text of a file (item 82), with the counts on 500 real files; its section 5.3 was built. |
| 2026-12-02 | [first-text-floor.md](first-text-floor.md) | implemented (0.10.1, PRs #282, #290) | The floor for the first text: every ranked licence of the first text found scores at least its fit; the guard; the two mends for a declared value. Was section 11 of `whole-text-first.md`. |
| 2026-12-02 | [module-map.md](module-map.md) | record | What each module of `src/licenseid/` holds, by area; moved out of `AGENTS.md`. |
| 2026-12-03 | [name-rules.md](name-rules.md) | record | The rules of the name tier (`namehits`, `namerules`, `namegnu`): tied names, what drops a hit, what follows a drop, how to add a rule. |
| 2026-12-07 | [licence-families.md](licence-families.md) | implemented (PRs #323, #334, roadmap items 79, 87) | `family_of()` and `in_family()`: families by name and steward, named by trove classifier or List prefix; the decisions and the PyPI evidence. |
| 2026-12-08 | [exception-texts.md](exception-texts.md) | implemented (0.10.2, PRs #325 to #327) | Exception texts in a file (item 70): decisions D1 to D4, the paths rejected, and the count on 4,539 real licence files before D3. |
| 2026-12-16 | [tech-debt-resolved-0-10-3.md](tech-debt-resolved-0-10-3.md) | record | The roadmap items resolved from 2026-12-16 to 2026-12-23 (item 89 first, older ones too), split from `tech-debt-resolved-0-10.md` at the size limit. |
| 2026-12-24 | [tech-debt-resolved-0-10-5.md](tech-debt-resolved-0-10-5.md) | record | The roadmap items resolved from 2026-12-24 on: the closures of 0.10.5. New entries go here. |
| 2026-12-24 | [tech-debt-resolved-index.md](tech-debt-resolved-index.md) | index | Which of the seven logs holds each closed roadmap item. |
| 2026-12-24 | [agent-rules.md](agent-rules.md) | binding rules | The rules `AGENTS.md` keeps in a line, in full, by its sections, with the reasons; gathered from the ends of twelve notes. |
| 2026-12-29 | [compare.md](compare.md) | implemented (0.11.0, PR #404) | `LicenseDetector.compare()`: every difference in words between a text and one licence's List text, with its place and no verdict. |

Work not yet built lives under [`../design/`](../design/), not in this
table: this directory records what shipped, and the paths tried and
rejected.

## Notes removed on 2026-12-24

Read one with `git show v0.10.4:working-docs/<path>`.

| Note | What it was | Where its content is now |
| --- | --- | --- |
| `design/new-matcher.md` | The first sketch of the matcher (2026-04-28): FTS5 recall, a sliding window, similarity and coverage. Never built from it: the "Base + Delta" variant analysis (critical legal tokens, paragraph-level comparison) | `docs/how-it-works.md`; [gram-candidates.md](gram-candidates.md), [word-region.md](word-region.md) |
| `design/optimization-recommendation.md` | A benchmark analysis of May 2026 (runs `20260505T095558Z`, `20260507T120849Z`) with six recommendations. Built: the exact ID whatever its case, the deprecated-ID redirect, the marker boost from 0.85, the comment-prefix stripper, the head and tail query. Not built as proposed: head and tail scored apart, the head-and-tail re-ranking | [accuracy-optimizations.md](accuracy-optimizations.md), sections 1, 3, 5, 6, 7; the run data in `benchmarks/outputs/perf_eval_*_20260507T120849Z.json` |
| `design/probe-anchored-windowing-plan.md` | A plan to place a fragment by its probe (2026-07-20); never built, item 11 | [matching-before-0-10-speed.md](matching-before-0-10-speed.md), section 2 |
| `design/matching-rules-redesign.md` | Six areas of rules to decide (2026-10-02) | The three still open: [`../design/evidence-and-decision.md`](../design/evidence-and-decision.md). The three decided: `AGENTS.md` |
| `design/resolver-0-7-plan.md` | The plan of the 0.7.0 resolver | [resolver-0-7-decisions.md](resolver-0-7-decisions.md) (findings, D1, Q1 to Q9); [declared-value-resolver-0-7.md](declared-value-resolver-0-7.md) |
| `implementation/performance-optimization.md`, `speed-optimizations.md` | The first tuning and the speed plan of May 2026 | [matching-before-0-10.md](matching-before-0-10.md) |
| `implementation/speed-optimizations-round-2.md` | The speed sweep of July 2026 | [matching-before-0-10-speed.md](matching-before-0-10-speed.md) |
| `implementation/threshold-optimizations.md` | Why Tier 0 ends at 30 words | [accuracy-optimizations.md](accuracy-optimizations.md), section 7 |

## Conventions used across these docs

- Frontmatter: `Created`/`Last-Modified` dates plus SPDX tags on every
  file; some carry an additional `title`/`status` pair from an earlier
  convention.
- `status: planned` means proposed but not yet implemented at time of
  writing; check the Chronology table above for the current status, since
  a later doc may report the outcome without the original doc being
  updated in place.
