---
Created: 2026-08-19
Last-Modified: 2026-11-30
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
| Locals | ≤15 | 21 | 21 (`textentries.read_raw_entries`); next 20 (`clidetect.detect_command`) |
| Nesting | ≤5 | 5 (at target) | 4 (`nameindex`, `spdx_source`, `detector`, `variants`, tests and tools) |
| Branches | ≤12 | 9 (config) | 9 (`clidetect.detect_command`, `variants._replaced`, `ranking`, a test, a script, a tool) |
| Returns | ≤6 | 6 (at target) | 6 |
| Statements | ≤50 | 35 (config) | 35 (`tests/test_update_matrix.py::test_update_matrix`) |
| McCabe | ≤10 | 10 (at target) | 10 (`tests/test_readers_case.py::_folded`, `tools/cli_matrix/judge.py::_stream_flags`, `scripts/generate_fixtures.py::_run_types`) |
| Cognitive | ≤15 | 24 | 24 (`variants._replaced`); next 23 (`clidetect.detect_command`), 22 (`tests/test_harness_golden_cli.py`) |
| Module lines | soft 400-500 / hard 800 | 707 (config) | 707 (`detector.py`); next `database.py` 682 |

Each ceiling is an exact ratchet again. Cognitive to 23 needs
`variants._replaced`; Locals to 20 needs `textentries.read_raw_entries`;
module lines to 682 needs `detector.py` under that.

Files over 600 lines (`git ls-files`, `wc -l`; the four names of `AGENTS.md`
are one file; generated outputs left out), 2026-11-30:

| Lines | File |
| --- | --- |
| 1,268 | `CHANGELOG.md` (one file by design) |
| 908 | `AGENTS.md` (also `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) |
| 797 | `working-docs/implementation/tech-debt-resolved-0-9.md` |
| 775 | `working-docs/implementation/whole-texts.md` |
| 707 | `src/licenseid/detector.py` |
| 700 | `working-docs/implementation/declared-value-resolver-0-7.md` |
| 682 | `src/licenseid/database.py` |
| 681 | `tests/test_variant.py` |
| 680 | `working-docs/paper-notes/results-and-findings.md` |
| 678 | `working-docs/paper-notes/ai-sessions-recent.md` |
| 674 | `tests/test_cli_matrix_judge.py` |
| 657 | `tests/test_clear_cache.py` |
| 649 | `src/licenseid/resolveleaf.py` |
| 645 | `tests/test_namehits.py` |
| 633 | `tests/conftest.py` |
| 630 | `src/licenseid/variants.py` |
| 626 | `working-docs/design/tech-debt-roadmap-reading.md` |
| 624 | `tests/test_cli_matrix.py` |
| 616 | `tests/test_markers_structured.py` |
| 612 | `tests/harness_changes_grams.py` |

`AGENTS.md` (908) is over the hard limit, and nothing checks it: item 2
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

908 lines on 2026-11-30, 747 on 2026-11-18: it grows by a rule a week, and
every agent session reads all of it. The file-size rule covers all files;
no test or linter checks Markdown length, so nothing stopped it.

- **Fix**: a decision by the maintainer. Options: move the module map
  (about 110 lines, the part that changes with every split) to
  `working-docs/implementation/README.md` or a `docs/development.md`
  section and keep a pointer; or move rationale sentences that the rule does
  not need into `working-docs/`.
- Impact 2, Risk 2, Effort 3.

## Out of scope for now

- `clidetect.detect_command` (cognitive 23, 20 locals on 2026-11-30) is the
  next holder of two ceilings once `variants._replaced` and
  `textentries.read_raw_entries` are taken apart.
