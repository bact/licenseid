---
Created: 2026-11-18
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Complexity refactors and ceiling history

What the complexity roadmap
([`../design/complexity-and-file-size-roadmap.md`](../design/complexity-and-file-size-roadmap.md))
recorded as done between 2026-08-19 and 2026-11-03, moved here on 2026-11-18
so the roadmap lists only what is left. Function and module names are those of
the time: `matcher.py` is now `detector.py` (the split below is the first
step), and the ceilings of that period are not today's (see the roadmap).

## How the ceilings were measured and moved

Measured 2026-08-19 via `pylint --disable=all --enable=too-many-<x>
--max-<x>=1`, `flake8 --max-complexity 1` and
`flake8 --max-cognitive-complexity 1` (needs `flake8-cognitive-complexity`,
run across all of `src/`, not a single file — a single-file scan
undercounted the true max on the first pass), and `wc -l src/licenseid/*.py`.
McCabe row re-measured 2026-09-18 after the `identifiers.py` fix landed;
Cognitive row re-measured 2026-09-18 after the `markers.py` fix below
landed. Whole table re-measured again 2026-09-18 after the `matcher.py`
fix below landed, this time also across `tests/` (not just `src/`) since
`.flake8`'s own `exclude` list doesn't exempt `tests/`, and `AGENTS.md`'s
documented `flake8 src/ tests/` command lints both — a stale
`src/`-only measurement would leave a ceiling that command immediately
fails on a file this pass never touched. That's how a test helper
(`run_accuracy_test`) ended up setting the Cognitive ceiling instead of
a `src/` function; several other rows (Args, Returns, Statements, Module
lines) were also already stale before this pass and are corrected here
as a drive-by, not something this refactor changed.
Branches, Statements and McCabe rows re-measured 2026-09-19 across `src/`
and `tests/`, after the CLI error handling moved into `exit_if_db_missing`
and `exit_no_input` and the two `--bold`/plain "no match" branches merged:
`cli.match` fell to McCabe 10, cognitive 20, 12 branches, so the Branches
ceiling dropped 15→13. Branches holders:
`matcher._apply_version_suffix_tiebreaker` and
`identifiers._normalize_expression`; the tie-breaker left the Branches
ceiling on 2026-09-21 (see the `matcher.py` split below), so
`identifiers` alone holds it. McCabe holders:
`matcher._apply_version_suffix_tiebreaker` and
`database._prepare_license_and_exception_records`; the tie-breaker left
the McCabe ceiling on 2026-09-20, when its nested sort key moved to the
module-level `ranking_key`, so `database` alone holds it. Module lines 944→942
(`matcher.py`, shorter JPype message). Then 942→935 when the Java tier
was removed (2026-09-19); `database.py` now holds it. Then 935→933 when
`get_default_db_path()` stopped creating the directory. Then 933→931 when
`_get_cache_path` was inlined, and 931→924 when the download cache file
names moved from `LicenseDatabase.clear_cache` into
`spdx_source.clear_cache_files`, beside the constants that name them. Then
924→926 when `clear_cache` grew the guard that keeps it off another
program's file. Then 926→921 when `get_all_names_and_ids` reused
`_cast_license_details` for its rows (PR #65), 921→915 when the
connection code moved to `dbconnection.py` (roadmap item 29), 915→913
when `_connect` was inlined, and 913→864 when the whole-table reads moved
to `dbcache.py` (roadmap item 37).

### Re-measured 2026-10-29 (after PR #132)

Tree `ed9d1b1` (0.7.0 work, before the rename). Measured across `src/` and
`tests/` with the project's own tools, each at ceiling 1 so that every
function is listed (the method of 2026-08-19; `pylint -j4` in one pass):

```shell
pylint --disable=all --enable=too-many-arguments,too-many-locals,\
  too-many-branches,too-many-return-statements,too-many-statements,\
  too-many-nested-blocks,too-many-positional-arguments \
  --max-args=1 --max-locals=1 --max-branches=1 --max-returns=1 \
  --max-statements=1 --max-nested-blocks=1 --max-positional-arguments=1 \
  src/ tests/
flake8 --max-complexity 1 --select C901 src/ tests/
flake8 --max-cognitive-complexity 1 --select CCR001 src/ tests/
pylint --disable=all --enable=too-many-lines --max-module-lines=1 src/ tests/
```

The roadmap's table showed these figures; no ceiling in the config changed.
Moved since the last table: Statements 38→37, Module lines 773→772 (the
config still says 773), and the holders of Args, Locals, Nesting and Returns,
which are new code (the resolver modules, `matcher._match_mixed_content`).

2026-11-02 (the 0.7.0 contract batch): `markers.py` went 772→774 with
the compound flags and back to 739 when they moved to `exprflags.py`; the
module-lines ceiling dropped from 773 to 739 to match. The CLI split
`cli.py` (658) into `cli.py`, `cliinput.py`, `clidetect.py` and
`cliupdate.py`, each under 300 lines.

2026-11-03 (the 0.7.0 review): `bsdclauses.py` (85 lines) took the BSD
clause reading out of `markers.py` (739→723, PR #148); the readers (PR #149)
brought it back to 738, level with `detector.py`, and the module-lines
ceiling went 739→738. `markers.py` still holds it.

### Re-measured 2026-11-30

Across `src/`, `tests/`, `scripts/`, `benchmarks/` and `tools/`, the trees
CI lints (the commands above with those five trees). The tables before
measured `src/` and `tests/`, so `tools/licence_sample/__main__.py::tally`
(cognitive 29) held the Cognitive ceiling unlisted. The refactors below
moved the ceilings: McCabe 12→10 (at target) and Branches 13→9 (under it);
Cognitive 29→24; Locals 22→21; module lines 734→707. Statements stays at
35, now held by `tests/test_update_matrix.py` alone.

## Refactors done

### Done: `identifiers.py::_normalize_single_id` (McCabe 23→11, cognitive 48→15)

Was both the single highest McCabe score in the repo *and* the
second-highest cognitive score, in one function: four sequential
lookup-with-fallback stages (DB mapping, hardcoded deprecated maps,
bare-ID conservative fallback, `+`-suffix stripping), each with its own
case-insensitive retry branch.

- **Fix applied**: extracted a shared `_lookup_case_insensitive(mapping,
  key)` helper, reused by all four blocks here plus the identical
  pattern in `_normalize_exception_id`. Pure refactor, no behaviour
  change; new tests lock in the case-insensitive branches
  (`tests/test_identifiers.py`). McCabe ceiling dropped 23→19 (repo's
  new max moved to `matcher.match`); Cognitive ceiling unchanged at 49
  since `markers._detect_gpl_headers` was already the top offender on
  that metric and this change didn't touch it.

### Done: `markers.py::_detect_gpl_headers` (McCabe 14→8, cognitive 49→20)

Was the single highest cognitive score in the repo, all in one 115-line
loop body: per-match version/or-later extraction, appendix and
terms-explanation suppression heuristics, family classification, and
font-exception candidate construction (DB-backed or synthetic), all
inline.

- **Fix applied**: extracted three cohesive helpers —
  `_resolve_gpl_or_later` (the suppression heuristics),
  `_classify_gpl_family`, and `_build_font_exception_candidate` — each
  replacing a self-contained chunk of the loop body with a single call.
  Pure refactor, no behaviour change. The stale
  `# pylint: disable=too-many-branches` pragma above the function is
  gone; it had been masking that the function sat at exactly 15
  branches (the ceiling itself), not the "roughly zero" an earlier
  investigation pass wrongly inferred from the pragma's absence of
  output — the actual post-refactor count is 7. Cognitive ceiling
  dropped 49→46 (new repo max is `matcher.match`, unaffected by this
  change); McCabe ceiling unaffected since this function was never the
  McCabe max.
- **New tests** (`tests/test_markers.py`) close a real gap —
  `_detect_gpl_headers` had zero direct unit tests before this — and
  two adversarial cases written while adding them exposed pre-existing
  bugs, initially pinned (not fixed) to keep the extraction a pure
  refactor, then fixed as a deliberate, separate follow-up in the same
  pass once confirmed:
  - the or-later lookahead window (`text[m.start():m.start()+1000]`)
    had no upper bound at the *next* match, so a nearby second grant's
    or-later phrasing could leak into an earlier plain grant's window.
    **Fixed**: the window is now also capped at the next GPL-family
    match's start (`test_gpl_headers_nearby_grants_dont_bleed`).
  - the appendix-suppression check only looked *forward* from the grant
    match for the `<one line to give the program's name...>`
    placeholder, but the real canonical GPL-2.0 appendix places that
    placeholder *before* the grant sentence — so the suppression never
    fired against actual upstream GPL boilerplate.
    **First fix attempt** (bidirectional, placeholder-only, 1000-char
    lookback) traded that false-negative for a new false-positive,
    caught by review: a document that merely *quotes* the placeholder
    elsewhere (e.g. contributor guidance) could suppress a real,
    separate, genuinely or-later grant nearby.
    **Fixed properly**: the check now requires the canonical
    placeholder → `Copyright (C) <year> <name of author>` → grant
    ordering (both anchors, in order), within a tighter 300-char
    backward window (the real GPL-2.0 appendix gap measures ~220 chars)
    (`test_gpl_headers_appendix_real_layout_suppressed`,
    `test_gpl_headers_appendix_placeholder_too_far_back_not_suppressed`,
    `test_gpl_headers_appendix_placeholder_without_copyright_not_suppressed`,
    `test_gpl_headers_appendix_copyright_before_placeholder_not_suppressed`).
    The analogous risk in the *terms-explanation* suppression (a
    bare proximity check, no structural anchor) was found to be the
    same bug class but was left unfixed — the anchor there is an exact,
    unusual legal sentence rather than a generic phrase, and the real
    GPL-2.0/3.0 text's own Section 9/14 wording doesn't actually
    trigger this path (see the docstring on
    `test_gpl_headers_terms_explanation_unrelated_grant_nearby`, which
    pins the residual risk rather than leaving it undiscovered).

`_detect_structured_format`, originally grouped with this item, wasn't
touched by this pass — see its own "Done" section below.

### Done: `matcher.py::match()` and `_get_candidates()`

`match()`: McCabe 19→6, cognitive 46→6. `_get_candidates()`: McCabe
13→1, cognitive 32→1.

Was the repo's top McCabe and cognitive offender in one 177-line
function (`match()`), plus a second, 135-line function
(`_get_candidates()`) with the same shape: a Tier-dispatch pipeline that
grew a branch per tier as tiers were added, with several independent
early-return short-circuits threaded through shared local state
(`target_text`, `request`, `is_pure`, `norm_input`, `words`,
`marker_candidates`, `marker_boosts`).

- **Fix applied**: extracted seven private helpers —
  `_try_explicit_id_match`, `_resolve_target_text`,
  `_build_match_context`, `_try_tier0_5_markers`,
  `_try_tier0_short_text`, and `_run_tier1_and_tier2` for `match()`
  (plus a new immutable `_MatchContext` dataclass carrying the
  request-scoped state that 3+ of those helpers need, since a plain
  6-argument signature would trip the repo's `max-args=5` ceiling and
  none of those values are cheaply derivable from each other, unlike
  the single-value case fixed in the `_detect_gpl_headers` pass); and
  `_search_candidates_by_length`, `_filter_candidates`,
  `_inject_hinted_candidates` for `_get_candidates()`. Pure refactor, no
  behaviour change — each independently-short-circuiting phase returns
  `T | None` (`None` = fall through, mirroring the
  `_build_font_exception_candidate` convention from the previous pass).
  All three `# pylint: disable=too-many-*` pragmas that previously sat
  on `match()` are gone — confirmed via a before/after pylint run
  (`--enable=too-many-locals,too-many-branches,too-many-return-statements
  --max-<x>=1` against a pragma-stripped copy) that they were genuinely
  needed before (27 locals/9 returns/19 branches, all over ceiling) and
  fire nowhere in the file after extraction.
- **New tests**: `tests/test_get_candidates.py` (16 tests, new file) —
  `_get_candidates()` had zero direct unit tests before this; closes
  real gaps around the head/tail retrieval word-count thresholds (exact
  100/101/200/201-word boundaries), the tail-only candidate cap
  (promoted from a function-local to the module-level `_TAIL_ONLY_CAP`
  constant so tests can reference it), head/tail dedup, the
  `only_spdx`/`only_common`/`exclude` filters, and hint injection.
  `tests/test_matcher.py` gained 3 tests for
  `_apply_version_suffix_tiebreaker`, which also had no direct coverage.
  All 19 were written and passed against the pre-refactor code first
  (the established characterization-test-first pattern), then
  reconfirmed unchanged after extraction; no pre-existing bugs surfaced
  this time.
- **Code-review follow-up**: a review of the extraction itself found no
  correctness bugs (faithful, mechanical refactor), but surfaced several
  cleanup items, all applied: `_MatchContext` is now `@dataclass(frozen=True)`
  (its docstring claimed immutability the plain dataclass didn't
  enforce); its `words: list[str]` field — redundant with `norm_input`,
  read only for its length — became `word_count: int`, computed once;
  the docstring now states explicitly why `marker_candidates`/
  `marker_boosts` live outside the context (they're a tier's *output*,
  not a fixed input, so mutating an otherwise-immutable context to hold
  them would be worse); the near-identical in-memory shared-cache SQLite
  DB fixture, previously copy-pasted across `test_matcher.py`,
  `test_markers.py`, and the new `test_get_candidates.py`, is now one
  `make_memory_db_path()` helper in `tests/conftest.py`; and the
  tiebreaker tests plus the `_get_candidates` word-count boundary tests
  were collapsed into `@pytest.mark.parametrize`d tests per this
  project's own testing convention. Consolidating that fixture also
  surfaced a real, separate, previously-latent bug: `LicenseDatabase(db_path)`
  called without keeping a reference opens its own keep-alive connection
  to the shared-cache in-memory DB, but since nothing then holds a
  reference to that `LicenseDatabase` instance, CPython deallocates it
  (and closes its connection) immediately — and if that was the *only*
  open connection at that instant, the shared-cache DB (schema and all)
  is dropped before the caller's own `sqlite3.connect()` line ever runs,
  reproduced standalone outside pytest. Fixed by opening the helper's
  own keep-alive connection *before* constructing `LicenseDatabase`, so
  at least one connection is alive continuously across the handoff.
  (The three original inline fixtures happened not to trip this — likely
  incidental frame-reference timing under pytest — so it was never
  observed until the fixtures were consolidated and re-tested standalone.)
- **File-size note**: this is an in-file extraction (new private methods
  on the same class) — it does not shrink `matcher.py`. The file grew
  846→944 lines (new `def`/docstring overhead), so the module-lines
  ceiling moved 921→944 to track it honestly. The 800-line hard target
  is **not** resolved by this pass; it was resolved on 2026-09-21 by
  splitting `matcher.py` (see "Done: `matcher.py` split" below).
- **Ceiling side-effects**: re-measuring across all of `src/` *and*
  `tests/` (not just `src/`, since `.flake8` lints both and `AGENTS.md`'s
  documented `flake8 src/ tests/` command would otherwise immediately
  fail on an untouched file) found several other table rows were already
  stale before this pass — see the table note above. The new
  Cognitive ceiling (29) is set by a test helper
  (`tests/test_accuracy.py::run_accuracy_test`), not a `src/` function;
  `markers.py::_detect_structured_format` was tied for the McCabe ceiling
  (13) at that point; it is fixed in the next "Done" section.

### Done: `markers.py::_detect_structured_format` (McCabe 13→6, cognitive 23→9)

Extracted `_detect_json_license`, `_detect_toml_license` and
`_detect_ini_license`; the orchestrator keeps the extension gating. The
inline TOML regex is now the class attribute `_RE_TOML_LICENSE_TABLE`,
`import configparser` moved to the module top, and the docstring no longer
claims YAML support (there is none).

- **Tests**: the function had none (`spdx_source.py` coverage was 20%).
  `tests/test_spdx_source.py` grew from 3 to 41 tests. New:
  `tests/test_spdx_source_cache.py` (39) for the `licenses.json` cache and
  `clear_cache`; `tests/test_database_update.py` (22) runs
  `update_from_remote` and the CLI `update` command end to end on a
  synthetic release and checks tarball extraction against each unsafe
  member kind, with and without the `data` filter;
  `tests/test_fingerprint.py` (4). `tests/test_database.py` gained 2.
  `requests.get` is replaced by an autospec'd fake
  (`conftest.fake_requests_get`), so nothing touches the network. The
  tests were written against the unrefactored code first; those for the
  bugs below were then flipped to regression tests.
- **Bugs found and fixed**:
  - A row missing `num_pushers` raised an uncaught `TypeError` and crashed
    `LicenseDatabase.update_from_remote`; it now counts as 0 and is reported.
  - A cache-write failure (missing or read-only cache directory) aborted the
    update after a successful download; it now warns and keeps the data.
  - The raw response was cached before parsing, so an error page was served
    as a valid cache for 75 days; only data that parses to a non-empty map
    is cached, and a local cache that parses to nothing is re-downloaded
    once and overwritten.
  - A non-UTF-8 cache file raised `UnicodeDecodeError` instead of falling
    back to a download.
  - The cache was written in place, so an interrupted write left a truncated
    file that parsed to partial data and looked fresh. All three caches
    (popularity CSV, `licenses.json`, SPDX tarball) are now written through
    `_atomic_path`: a unique temporary file, renamed on success and removed
    either way. The tarball had the worst version of this: an interrupted
    download left a partial file that every later run reused.
  - `get_version_info` had the same defects as the popularity fetch: an
    uncaught `OSError` on cache write, a crash on a corrupt cache
    (`UnicodeDecodeError`, or a non-object JSON value), and caching of a
    response with no `licenseListVersion`. It now follows the same order
    (valid cache, one download, stale cache unless `--no-cache`, then an
    explicit version or `RuntimeError`) and reports `cache`, `remote`,
    `stale cache` or `unavailable`.
  - A corrupt or truncated cached tarball failed every later run (a
    truncated gzip raised a bare `EOFError`); the update path (once
    `_process_and_store`, since removed) now deletes it and downloads it
    again.
  - `clear_cache` did not remove temporary files orphaned by a killed run.
  - A license list version (from `--version` or from a third-party
    `licenses.json`) went unchecked into a cache file name and a download
    URL (path traversal, CWE-22); versions are now limited to
    `[A-Za-z0-9][A-Za-z0-9._-]*`, and an invalid one from the network or the
    cache counts as an unusable response.
  - `tar.extractall` ran on a third-party tarball with no path checks
    (CWE-22); `spdx_source.extract_tarball` uses the `data` extraction
    filter, or an equivalent manual check on Pythons that lack it. PR #85
    removed it: `SpdxData.from_tarball` reads the archive in place.
  - `is_cache_valid` treated a future-dated file as valid forever (the age
    was negative); it is now invalid beyond a 5-minute clock-skew allowance.
  - `compute_idf_fingerprints` divided by zero for a one-license corpus
    (found by the new end-to-end update test); it now returns no records.
  - `LicenseDatabase.update_from_remote` reported the popularity source from
    the cache-validity check, not from where the data came from.
    `fetch_popularity_data` now returns `(map, source)` with source
    `cache`, `remote`, `stale cache` or `unavailable`, and the report uses
    it.
- **Predictable, non-silent fallbacks**: every deviation from the normal
  path prints a warning, and the `Data sources` report says where each input
  really came from (`cache`, `remote`, `stale cache`, `unavailable`).
  Rows with a missing or non-numeric `num_pushers` are counted and reported
  instead of silently becoming 0; a CSV parse error yields no data at all
  (never a partial map that then gets cached); an unusable cache or an
  unusable download says so before the next fallback. `--no-cache` now
  means what it says: it also disables the stale-cache fallback for both
  the popularity data and `licenses.json`.
- **Gentle fetching** (all three `requests.get` calls in the module go
  through `_http_get`): an identifying `User-Agent`
  (`licenseid/<version> (+repo URL)`, version read from
  `licenseid.__version__` at call time), explicit timeouts, a single attempt
  with no retry or backoff loop, and a stale cache file as the fallback
  when a download fails, so a flaky network neither zeroes popularity nor
  triggers repeated requests. Not added: conditional requests (ETag,
  `If-Modified-Since`) and a rate limiter; the 45/75-day cache expiry
  already limits this to about one request per source per update.
- **Ceilings**: McCabe 13→12. Cognitive stays 29
  (`tests/test_accuracy.py::run_accuracy_test`), module lines 944.

### Done: `matcher.py` split by responsibility (888 → 544 lines)

Pure move, no behaviour change (2026-09-21). `matcher.py` had grown to 888
lines, over the 800-line hard limit. The pieces that need no matcher state
moved to three modules, each taking the database (or nothing) as an argument:

- `ranking.py` (117 lines): `ranking_key`, `apply_version_suffix_tiebreaker`,
  `DEP_PENALTY`, `TIE_WINDOW`, `TIE_NUDGE`.
- `retrieval.py` (179): Tier 1, `get_candidates` and its three helpers,
  `TAIL_ONLY_CAP`.
- `shorttext.py` (87): Tier 0, `match_short_text`.

`AggregatedLicenseMatcher._get_candidates` and `_match_short_text` stay as
one-line methods over these: tests, `benchmarks/bench_single.py` (which
`hasattr`-guards them so it also runs against older branches) and the
mixed-content code call them. `_rank_candidates` stays in the class: it needs
`self.db` and `self.enable_popularity`, and a module function would take six
arguments, over the argument ceiling of 5.

The moved bodies are token-identical to the old ones apart from the
renames (`self.db` to `db`, leading underscores dropped), with one
deliberate exception: the tie-breaker loop now visits only the `-only`
member of a pair. It used to visit both and keep a `processed` set; a
mutation audit showed that bookkeeping could not change a result, and a
60,000-list differential test found no difference for unique IDs (only for
duplicate IDs in one list, which `match()` never produces). A before/after
run over 4,741 fixture and synthetic results is identical. The tie-breaker
now has 11 branches, so `identifiers._normalize_expression` (13) alone
holds the Branches ceiling; no ceiling number changed.

### Done: the holders of five ceilings (2026-11-30)

Pure refactors; every golden part is as before, and the `tools.cli_matrix`
cell set is the same, cell for cell (`build_cells()`, `PYTHONHASHSEED=0`).

- `identifiers.read_leading` (McCabe 12, cognitive 29): its loop body is
  the class `_Leading` (`read`, `_advance`, `result`). With `__slots__` it
  times as `main` within noise (a 20,000-operand chain, 5,000 brackets).
- `identifiers.py` (706 lines) split: the parser and its guard to
  `exprparse.py`, a tag's expression in canonical form
  (`normalize_identifier` and its helpers) to `idnormalize.py`, where
  `_normalize_expression` (13 branches) is three steps.
- `markers._detect_gpl_headers` (22 locals, 35 statements): the reading of a
  GNU notice moved to `gplheaders.py`, a pure reader (`header_grants`) the
  detector looks up; `markers.py` 734→614 lines.
  `MarkerDetector.resolve_license_value` (McCabe 11) builds its candidate
  in `_candidates_of`.
- Test and tool helpers: `run_accuracy_test`, `test_slash_corpus.texts`,
  `licence_sample.tally`, `cli_matrix.runner._drain` and two cell builders.

Then Cognitive 24→21 and Locals 21→19: `variants._replaced` decides each
result in `_stays` and `_decided_stays`; `clidetect.detect_command` prints
through `_echo_results` and `_show_top_diff`;
`textentries.read_raw_entries` reads through `_texts_by_rowid` and
`_entry_rows`; `test_harness_golden_cli` names the exit an answer calls
for in `_answer_exit`.

Then Cognitive 21→20: `benchmarks/speedgate/sets_core.fixture_cases` reads
each fixture in `_long_cases` and `_short_cases` (the seeded sample, its 568
cases, is the same: one SHA-256 of their JSON before and after),
`cli_matrix.cells.detect._add_sources` loops over `itertools.product` and
`cli_matrix.judge` counts results in `_result_count`.

### Done: two files under the hard limit (2026-12)

Items 2 and 4 of the roadmap of 2026-12-03, closed.

- `working-docs/design/tech-debt-roadmap-reading.md`: 799 lines on
  2026-12-02, 614 on 2026-12-03 once item 80, which is built, moved to
  [tech-debt-resolved-0-10.md](tech-debt-resolved-0-10.md); 531 on
  2026-12-24.
- `AGENTS.md`: 941 lines before 2026-12-02, 871 once the module map moved
  to [module-map.md](module-map.md), 889 on 2026-12-03, 815 on 2026-12-24
  and 723 after that day's reading: the rules of the readers went to
  [spdx-expression-reading.md](spdx-expression-reading.md), those of the
  packaged list and the reasons of other rules to
  [release-process.md](release-process.md), and rules stated twice were
  joined. No rule was dropped.
  `tests/test_agent_instructions.py` holds it to 800 lines.

### Done: the largest modules split (2026-12, after 0.10.5)

Pure moves: every function body is as it was, names aside.

- `dbcheck.py`, 707 to 519 lines: what a path or `file:` URI names is in
  `dbpath.py` (`_os_file` and `_has_own_vfs` are now `os_file` and
  `has_own_vfs`). Module lines ceiling 707 to 705.
- `markers.py`, 705 to 536 lines: a licence named under a heading, in
  a sentence or on the first line is read in `mentions.py`, functions of
  the database and the text; `markers` makes the candidates and scores. Of
  7,545 texts (fixtures, and names and texts of the List in eight shapes)
  every candidate is the same. Ceiling 705 to 704.
- `resolveleaf.py`, 668 to 316 lines: what a reading decided and its refusals
  (`resolvefound.py`), the listed ID a text names and its deprecation
  (`resolveid.py`), and the "or later" grant (`resolvegrant.py`). It keeps
  the "+", the WITH and the end marks.
- `database.py`, 693 to 575 lines: the functions through which the matching
  tiers read a database (`dbreads.py`). The class keeps opening, `update` and
  its public query methods.
- `detector.py`, 704 to 660 lines: the pair `--diff` shows (`textdiff.py`),
  and a short input without its tags (`matchcontext.without_tags`).
- `variants.py`, 664 to 374 lines: the variant a text or a name match
  answers (`variantsettle.py`). It keeps the option, its warnings and what a
  result states.
