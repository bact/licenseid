---
Created: 2026-08-19
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Complexity and file-size roadmap

Status (2026-12-24): open, kept current. It is the backlog behind the lint
ceilings; the refactors done are in
[`../implementation/complexity-refactors.md`](../implementation/complexity-refactors.md).

See also: [`tech-debt-roadmap.md`](tech-debt-roadmap.md) for the rest of
the backlog. The "Code health" section of `AGENTS.md` and the comments in
`pyproject.toml` and `.flake8` point here.

## Why this exists

`AGENTS.md` states target complexity and size thresholds. The linter ceilings
in `pyproject.toml` (`[tool.pylint.design]`, `[tool.pylint.format]`) and
`.flake8` are ratchets set to the exact current maximum of the repository
where it exceeds the target, so any regression, even one point over the
worst offender, fails CI. `lint.yml` runs `pylint src/ tests/`, `pylint
scripts/ benchmarks/ tools/` and `flake8` on the five trees. This file is
the backlog that has to shrink before each ceiling can move toward its
target.

"Target" below is pylint's own default for that option, read outside the
repository (`cd /tmp && pylint --generate-toml-config`): inside it the
command shows our overrides, not the defaults.

Measured 2026-12-24 across `src/`, `tests/`, `scripts/`, `benchmarks/` and
`tools/`, the trees CI lints, by running pylint and flake8 with each ceiling
one lower.

| Metric | Target (pylint default) | Ceiling (config) | Measured worst |
| --- | --- | --- | --- |
| Args | ≤5 | 5 (at target) | 5 (many functions) |
| Locals | ≤15 | 19 | 19, eight functions (`clidetect.detect_command`, `detector._match_text`, `gplheaders.header_grants`, `shorttext._ranked_names`, `spdxdata.SpdxData.from_tarball`, `benchmarks/bench_single_run.py`, two in `tools/pypi_licence_sample`) |
| Nesting | ≤5 | 5 (at target) | 4 (`nameindex`, `spdx_source`, `detector`, tests and tools) |
| Branches | ≤12 | 9 (config) | 9 (`detector._match_text`, `ranking`, `scripts/generate_fixtures.py`, `tests/test_readers_case.py::_folded`) |
| Returns | ≤6 | 6 (at target) | 6 |
| Statements | ≤50 | 35 (config) | 35 (`tests/test_update_matrix.py::test_update_matrix`) |
| McCabe | ≤10 | 10 (at target) | 10 (`choicematch.choice_result`, `detector._match_text`, `scripts/generate_fixtures.py::_run_types`, `tests/test_readers_case.py::_folded`) |
| Cognitive | ≤15 | 18 | 18 (`choicelines`, `ranking`, `resolveleaf`, `templatevars`); next 17 (in nine files) |
| Module lines | soft 400-500 / hard 800 | 707 (config) | 707 (`dbcheck.py` and `detector.py`); next `markers.py` 705 |

Each ceiling is an exact ratchet. Cognitive to 17 needs `choicelines.py`,
`ranking.py`, `resolveleaf.py` and `templatevars.py`, on the matching path:
run `tools.golden`. Locals to 18 needs eight functions; module lines under
707 needs both `dbcheck.py` and `detector.py` shorter.

Files of 600 lines or more (`wc -l`; the four names of `AGENTS.md` are one
file; generated outputs and fixtures left out), 2026-12-24, on the tree
after 0.10.4:

| Lines | File |
| --- | --- |
| 1,548 | `CHANGELOG.md` (one file by design) |
| 815 | `AGENTS.md` (also `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) |
| 797 | `working-docs/implementation/tech-debt-resolved-0-9.md` |
| 775 | `working-docs/implementation/whole-texts.md` |
| 747 | `working-docs/implementation/tech-debt-resolved-0-10.md` |
| 707 | `src/licenseid/dbcheck.py` |
| 707 | `src/licenseid/detector.py` |
| 705 | `src/licenseid/markers.py` |
| 700 | `working-docs/implementation/declared-value-resolver-0-7.md` |
| 689 | `src/licenseid/database.py` |
| 682 | `tests/test_cli_matrix_judge.py` |
| 681 | `tests/test_variant.py` |
| 680 | `working-docs/paper-notes/results-and-findings.md` |
| 678 | `working-docs/paper-notes/ai-sessions-recent.md` |
| 668 | `src/licenseid/resolveleaf.py` |
| 664 | `src/licenseid/variants.py` |
| 664 | `tests/conftest.py` |
| 659 | `tests/test_clear_cache.py` |
| 645 | `tests/test_namehits.py` |
| 643 | `tests/test_speedgate.py` |
| 637 | `tools/cli_matrix/judge.py` |
| 626 | `tests/test_cli_matrix.py` |
| 617 | `tests/test_markers_structured.py` |
| 612 | `tests/harness_changes_grams.py` |

`AGENTS.md` (815) is over the hard limit, and nothing checks it: item 2
below. Within 100 lines of the limit: `tech-debt-resolved-0-9.md` (797),
`whole-texts.md` (775), `tech-debt-resolved-0-10.md` (747), `dbcheck.py`
and `detector.py` (707; `detector.py` has its own rule to stay under 800),
`markers.py` (705), `declared-value-resolver-0-7.md` (700).

## Backlog, priority order

Priority = (Impact + Risk) × (6 − Effort), same scoring as the general
tech-debt roadmap. Refactors already done are in
[`../implementation/complexity-refactors.md`](../implementation/complexity-refactors.md).

### 1. `database.py` — split by responsibility (Priority 9)

689 lines on 2026-12-24, over the 500-line soft limit. Record building is
in `records.py` and the SPDX release reader in `spdxdata.py` (PR #85). Left
in the file: update orchestration and the query methods. Not a complexity
offender; a file-size problem only.

- **Fix**: move the `get_*`/`search_*` query methods to their own module,
  re-exported from `database.py`, if the file grows past the hard limit.
- Impact 1, Risk 1, Effort 2.

### 2. Nothing checks the size of `AGENTS.md` (Priority 20)

815 lines on 2026-12-24 (889 on 2026-12-03, 941 before the module map
moved to `../implementation/module-map.md`): every agent session reads all
of it. The file-size rule covers all files; no test or linter checks
Markdown length, so nothing stops it.

- **Fix**: move rationale sentences that a rule does not need into
  `working-docs/` (15 lines to go to the hard limit, about 300 to the soft
  one); a split by topic if that is not enough.
- Impact 2, Risk 2, Effort 3.

### 3. `resolveleaf.py` nears the hard limit (Priority 8)

668 lines on 2026-12-24, as on 2026-12-03: PRs #286 and #287 each added a
reader of the form of a grant. It holds a Cognitive 18 function too.

- **Fix**: move the grant readers (`_grant_form`, `_grant_to_licence`,
  `_before_grant_words`, the grant branch of `_single`) to a module of
  their own, `resolvegrant`, behind characterization tests
  (`tests/test_grant_spaces.py`, `tests/test_resolver_or_later_marks.py`).
- Impact 1, Risk 1, Effort 2.

### 4. Three records near the hard limit (Priority 8)

`tech-debt-resolved-0-9.md` (797) and `whole-texts.md` (775) are closed
records and grow no more. `tech-debt-resolved-0-10.md` (747) and
`declared-value-resolver-0-7.md` (700) are closed too; nothing new goes
into them (`tech-debt-resolved-0-10-3.md` takes the resolved items).

- **Fix**: none needed while they stay closed; split one by topic only if
  a reader has to add to it.
- Impact 1, Risk 1, Effort 2.

## Out of scope for now

- `clidetect.detect_command`, whose arguments are click's options
  (Locals), and the holders in developer tools and benchmarks: a split
  there buys little.
