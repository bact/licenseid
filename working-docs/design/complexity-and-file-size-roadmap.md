---
Created: 2026-08-19
Last-Modified: 2026-12-03
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Complexity and file-size roadmap

See also: [`tech-debt-roadmap.md`](tech-debt-roadmap.md) for the rest of
the backlog. `AGENTS.md`'s Linting and formatting section and the
`pyproject.toml`/`.flake8` comments both point here.

## Why this exists

`AGENTS.md` states target complexity and size thresholds. The linter ceilings
in `pyproject.toml` (`[tool.pylint.design]`, `[tool.pylint.format]`) and
`.flake8` are **interim ratchets** set to the *exact* current repo maximum
where it exceeds the target, so any regression, even one point over the worst
offender, fails CI. `lint.yml` runs `pylint src/ tests/` and `flake8 src/
tests/` (since 2026-09-19). This doc is the backlog that has to shrink before
each ceiling can be tightened toward its target.

"Target" below is pylint's own built-in default for that option, checked
clean (`cd /tmp && pylint --generate-toml-config`) rather than assumed —
running it inside this repo silently reflects our own overrides instead
of pylint's real defaults, which is how an earlier pass of this doc ended
up quoting pitloom's Branches≤20/Statements≤80 as if they were standard;
pylint's actual defaults are 12 and 50.

Measured 2026-11-30 (after the refactors of
[`../implementation/complexity-refactors.md`](../implementation/complexity-refactors.md),
"Re-measured 2026-11-30") across `src/`, `tests/`, `scripts/`,
`benchmarks/` and `tools/`, the trees CI lints. The earlier tables measured
`src/` and `tests/` only, and missed a holder of the Cognitive ceiling in
`tools/`.

| Metric | Target (pylint default) | Ceiling (config) | Measured worst |
| --- | --- | --- | --- |
| Args | ≤5 | 5 (at target) | 5 (many functions) |
| Locals | ≤15 | 19 | 19 (`clidetect.detect_command`, `shorttext`, `benchmarks/bench_single_run.py`, two in `tools/pypi_licence_sample`); next 18 |
| Nesting | ≤5 | 5 (at target) | 4 (`nameindex`, `spdx_source`, `detector`, `variants`, tests and tools) |
| Branches | ≤12 | 9 (config) | 9 (`ranking`, `tests/test_readers_case.py::_folded`, a script, a tool) |
| Returns | ≤6 | 6 (at target) | 6 |
| Statements | ≤50 | 35 (config) | 35 (`tests/test_update_matrix.py::test_update_matrix`) |
| McCabe | ≤10 | 10 (at target) | 10 (`tests/test_readers_case.py::_folded`, `tools/cli_matrix/judge.py::_stream_flags`, `scripts/generate_fixtures.py::_run_types`) |
| Cognitive | ≤15 | 18 | 18 (`ranking`, `resolveleaf`, `templatevars`), 2026-12-03; next 17 (seven functions) |
| Module lines | soft 400-500 / hard 800 | 707 (config) | 707 (`dbcheck.py`, 2026-12-03); next `detector.py` 703 |

Each ceiling is an exact ratchet again. Cognitive went from 20 to 18 on
2026-12-03: helpers split out of two functions of `namehits`, one of
`namerules` and four of `tools/cli_matrix`, with no answer moved. To 17
it needs `ranking.py`, `resolveleaf.py` and `templatevars.py`, on the
matching path: run `tools.golden`. Locals to 18 needs five functions; module
lines to 703 needs `dbcheck.py` under that.

Files over 600 lines (`git ls-files`, `wc -l`; the four names of `AGENTS.md`
are one file; generated outputs and fixtures left out), 2026-12-03, on the
tree of the 0.10.1 release:

| Lines | File |
| --- | --- |
| 1,379 | `CHANGELOG.md` (one file by design) |
| 889 | `AGENTS.md` (also `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) |
| 797 | `working-docs/implementation/tech-debt-resolved-0-9.md` |
| 775 | `working-docs/implementation/whole-texts.md` |
| 707 | `src/licenseid/dbcheck.py` |
| 703 | `src/licenseid/detector.py` |
| 701 | `src/licenseid/database.py` |
| 700 | `working-docs/implementation/declared-value-resolver-0-7.md` |
| 681 | `tests/test_variant.py` |
| 680 | `working-docs/paper-notes/results-and-findings.md` |
| 679 | `tests/test_cli_matrix_judge.py` |
| 678 | `working-docs/paper-notes/ai-sessions-recent.md` |
| 668 | `src/licenseid/resolveleaf.py` |
| 658 | `tests/test_clear_cache.py` |
| 653 | `src/licenseid/variants.py` |
| 652 | `tests/conftest.py` |
| 645 | `tests/test_namehits.py` |
| 643 | `tests/test_speedgate.py` |
| 637 | `src/licenseid/markers.py` |
| 626 | `tests/test_cli_matrix.py` |
| 617 | `tests/test_markers_structured.py` |
| 615 | `tools/cli_matrix/judge.py` |
| 614 | `working-docs/design/tech-debt-roadmap-reading.md` |
| 612 | `tests/harness_changes_grams.py` |
| 605 | `tests/test_database_update.py` |

`AGENTS.md` (889) is over the hard limit, and nothing checks it: item 2
below. Within 100 lines of the limit: `tech-debt-resolved-0-9.md` (797),
`whole-texts.md` (775), `dbcheck.py` (707, the holder of the module-lines
ceiling since PR #294), `detector.py` (703; its own rule keeps it under 800),
`database.py` (701).

## Backlog, priority order

Priority = (Impact + Risk) × (6 − Effort), same scoring as the general
tech-debt roadmap. Refactors already done are in
[`../implementation/complexity-refactors.md`](../implementation/complexity-refactors.md).

### 1. `database.py` — split by responsibility (Priority 9)

701 lines on 2026-12-03 (682 on 2026-11-30), over the 500-line soft
limit. Record building moved to `records.py` and the SPDX release reader
to `spdxdata.py`
in PR #85. Left in the file: update orchestration and the query methods. Not
a complexity offender; a file-size problem only.

- **Fix**: move the `get_*`/`search_*` query methods to their own module,
  re-exported from `database.py`, if the file grows past the hard limit.
- Impact 1, Risk 1, Effort 2.

### 2. `AGENTS.md` is over the hard limit (Priority 12)

889 lines on 2026-12-03 (871 on 2026-12-02, after the module map moved to
`../implementation/module-map.md`; 941 before; 747 on 2026-11-18): it grows
by a rule a week, and
every agent session reads all of it. The file-size rule covers all files;
no test or linter checks Markdown length, so nothing stopped it.

- **Fix**: the module map is moved (2026-12-02); its import bounds and the
  `detect_read` rule stay. Left: move rationale sentences that a rule does
  not need into `working-docs/` (89 lines to go). Split it after the
  0.10.1 release.
- Impact 2, Risk 2, Effort 3.

### 3. `resolveleaf.py` nears the hard limit (Priority 8)

668 lines on 2026-12-03 (698 on 2026-12-02, 649 on 2026-11-30): PRs #286
and #287 each added a reader of the form of a grant. It holds a Cognitive
18 function too.

- **Fix**: move the grant readers (`_grant_form`, `_grant_to_licence`,
  `_before_grant_words`, the grant branch of `_single`) to a module of
  their own, `resolvegrant`, behind characterization tests
  (`tests/test_grant_spaces.py`, `tests/test_resolver_or_later_marks.py`).
- Impact 1, Risk 1, Effort 2.

### 4. The reading roadmap nears the hard limit (Priority 8)

`tech-debt-roadmap-reading.md` was 799 lines on 2026-12-02, about 170 of
them item 80, which is done. Done: item 80 moved to
`../implementation/tech-debt-resolved-0-10.md`; 614 lines on 2026-12-03.

- **Fix**: move the built findings of item 80 to
  `working-docs/implementation/` and leave a pointer, as resolved items go.
- Impact 1, Risk 1, Effort 2.

## Out of scope for now

- The holders left are developer tools and benchmarks (Cognitive), and
  `clidetect.detect_command`, whose twelve arguments are click's options
  (Locals): a split buys little until another function joins them.
