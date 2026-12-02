---
Created: 2026-08-19
Last-Modified: 2026-12-02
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
| Cognitive | ≤15 | 20 | 20 (two in `namehits`, `namerules`, `resolveleaf`, `tools/cli_matrix/cells/detect.py`) |
| Module lines | soft 400-500 / hard 800 | 707 (config) | 707 (`detector.py`); next `database.py` 682 |

Each ceiling is an exact ratchet again. Cognitive to 19 needs four
functions of the name rules and the resolver, heuristic code that gets an
independent review of its diff; Locals to 18 needs five functions; module
lines to 682 needs `detector.py` under that.

Files over 600 lines (`git ls-files`, `wc -l`; the four names of `AGENTS.md`
are one file; generated outputs left out), 2026-11-30 (`AGENTS.md`,
`resolveleaf.py` and the reading roadmap on 2026-12-02):

| Lines | File |
| --- | --- |
| 1,268 | `CHANGELOG.md` (one file by design) |
| 941 | `AGENTS.md` (also `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) |
| 797 | `working-docs/implementation/tech-debt-resolved-0-9.md` |
| 775 | `working-docs/implementation/whole-texts.md` |
| 799 | `working-docs/design/tech-debt-roadmap-reading.md` |
| 707 | `src/licenseid/detector.py` |
| 700 | `working-docs/implementation/declared-value-resolver-0-7.md` |
| 698 | `src/licenseid/resolveleaf.py` |
| 682 | `src/licenseid/database.py` |
| 681 | `tests/test_variant.py` |
| 680 | `working-docs/paper-notes/results-and-findings.md` |
| 678 | `working-docs/paper-notes/ai-sessions-recent.md` |
| 674 | `tests/test_cli_matrix_judge.py` |
| 657 | `tests/test_clear_cache.py` |
| 645 | `tests/test_namehits.py` |
| 633 | `tests/conftest.py` |
| 630 | `src/licenseid/variants.py` |
| 624 | `tests/test_cli_matrix.py` |
| 616 | `tests/test_markers_structured.py` |
| 612 | `tests/harness_changes_grams.py` |

`AGENTS.md` (912) is over the hard limit, and nothing checks it: item 2
below. Within 100 lines of the limit: `tech-debt-resolved-0-9.md` (797),
`whole-texts.md` (775), `detector.py` (707; its own rule keeps it under 800).

## Backlog, priority order

Priority = (Impact + Risk) × (6 − Effort), same scoring as the general
tech-debt roadmap. Refactors already done are in
[`../implementation/complexity-refactors.md`](../implementation/complexity-refactors.md).

### 1. `database.py` — split by responsibility (Priority 9)

682 lines (re-measured 2026-11-30), over the 500-line soft limit. Record
building moved to `records.py` and the SPDX release reader to `spdxdata.py`
in PR #85. Left in the file: update orchestration and the query methods. Not
a complexity offender; a file-size problem only.

- **Fix**: move the `get_*`/`search_*` query methods to their own module,
  re-exported from `database.py`, if the file grows past the hard limit.
- Impact 1, Risk 1, Effort 2.

### 2. `AGENTS.md` is over the hard limit (Priority 12)

941 lines on 2026-12-02 (912 that morning), 747 on 2026-11-18: it grows
by a rule a week, and
every agent session reads all of it. The file-size rule covers all files;
no test or linter checks Markdown length, so nothing stopped it.

- **Fix**: a decision by the maintainer. Options: move the module map
  (about 110 lines, the part that changes with every split) to
  `working-docs/implementation/README.md` or a `docs/development.md`
  section and keep a pointer; or move rationale sentences that the rule does
  not need into `working-docs/`.
- Impact 2, Risk 2, Effort 3.

### 3. `resolveleaf.py` nears the hard limit (Priority 8)

698 lines on 2026-12-02 (649 on 2026-11-30): PRs #286 and #287 each added
a reader of the form of a grant. It holds a Cognitive 20 function too.

- **Fix**: move the grant readers (`_grant_form`, `_grant_to_licence`,
  `_before_grant_words`, the grant branch of `_single`) to a module of
  their own, `resolvegrant`, behind characterization tests
  (`tests/test_grant_spaces.py`, `tests/test_resolver_or_later_marks.py`).
- Impact 1, Risk 1, Effort 2.

### 4. The reading roadmap nears the hard limit (Priority 8)

`tech-debt-roadmap-reading.md` is 799 lines on 2026-12-02, about 170 of
them item 80, which is done.

- **Fix**: move the built findings of item 80 to
  `working-docs/implementation/` and leave a pointer, as resolved items go.
- Impact 1, Risk 1, Effort 2.

## Out of scope for now

- The holders left are developer tools and benchmarks (Cognitive), and
  `clidetect.detect_command`, whose twelve arguments are click's options
  (Locals): a split buys little until another function joins them.
