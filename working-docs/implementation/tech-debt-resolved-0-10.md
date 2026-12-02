---
Created: 2026-11-26
Last-Modified: 2026-12-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolved tech debt, from item 64 (2026-11-26)

Items of [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md)
resolved from item 64 on, split from
[`tech-debt-resolved-0-9.md`](tech-debt-resolved-0-9.md) at the size limit.

## Item 64: template variables in the search of whole texts (2026-11-26)

`TEXTS` compared a found text with the List text character by character, so a
copy that writes its own copyright holder or project name where the template
lets the text vary (SPDX matching guidelines B.3.3) lost 2 to 5 points on
those words. The look-alike rule (a hit under 0.98 doubted by a twin at 0.93)
or the 0.95 floor then refused the right name in all ten known cases (sympy,
numpy, lxml, prettytable, nodeenv, isodate, dill, json_flattener: BSD-3-Clause;
Pillow: MIT-CMU, X11). Built as option AKG of the plan: the variable parts are
left out of the fit of hits and look-alikes alike where the input's words
there match the part's `match` pattern, are at most 150 characters longer
than the List's words and sit between matched words; the key counts a fill
up to the length of its List words; two masked fits within 2 percent tie;
the look-alike rule stays. A review found the first key, the missing bound
and the missing tie; all three are fixed. A second review found a length
pre-filter that dropped a copy with short fills and a fill bound that kept a
longer text from doubting a shorter one inside it; both are fixed. Database
build 7 stores the
regions (0.34 MB). On 596 real files 22 names are gained
in 20 files, none lost, and no answer at 0.85 moves. Details, the CJK sweep
and the numbers:
[`whole-texts.md`](whole-texts.md), section 10.

## Item 13: Apache-2.0 and its look-alike `Pixar` (2026-11-28)

`Pixar` is `Apache-2.0` with another section 6. Pitloom found (on 0.9.4, and
it held on 0.10.0) that a verbatim Apache 2.0 file, rfc8785 0.1.4 `LICENSE`,
answered `Apache-2.0` 1.0 with `Pixar` 0.9947, `ImageMagick` 0.9871 and
`ECL-2.0` 0.9792 beside it, each row with `TEXTS=Apache-2.0`: a near tie it
left undecided when nothing else was stated. Built in PR #256 as rule A of
the maintainer's decision of 2026-11-28: where the search finds a text whole,
`ranking.under_found` leaves out every runner-up that nothing names; one a
marker or `hint` names (either twin) keeps the rule of 0.10.0 and stays under
the text found. The file answers `Apache-2.0` alone, and the List texts of
`Pixar`, `ImageMagick` and `ECL-2.0` each answer their own ID alone. Measured
on the built tree against 0.10.0, one process, 1,704 speed gate inputs and
1,099 golden texts: no first result differs in any field, no warning differs,
587 gate inputs lose 1,684 rows and 311 golden texts lose 881; `tools.golden`
moves nothing. Tests: `tests/test_whole_text_alone.py` (the rfc8785 file as
a fixture, a real `Pixar` text still `Pixar`), `tests/test_whole_text_rules.py`.
Plan: `../design/texts-ranking-evidence-plan.md`; as built:
[`whole-text-first.md`](whole-text-first.md), section 10.

## Item 68: `TEXTS` as ranking evidence (2026-11-28)

Left by item 59: on 25 of 596 real files `TEXTS` named one text and the top
row was a look-alike of it, under 0.85 or, in wcwidth's `LICENSE`, above it
(`JSON` 0.9238 over `MIT`). The 0.10.0 engine ranks a text found whole first
(task T5, [`whole-text-first.md`](whole-text-first.md), section 6), and
PR #256 leaves out the look-alikes nothing names beside it (item 13 above).
Read again on the tree of PR #256: of the 25 files, 17 answer the text found
at 0.85 or more and none a look-alike of it; wcwidth 0.2.13 answers `MIT`
0.9197 and mypy_extensions 1.1.0 `MIT` 0.9641 (Pitloom's C1 and C2); the two
Pillow files have no `TEXTS`. Of the 300 real files of the plan, 250 have one
text in `TEXTS`: 244 answer it at 0.85 or more. Closed by the maintainer on
2026-11-28 with its leftovers moved:

- To item 82: the 4 files whose top row names the text found under 0.85
  (`2e9aec16`, `aaf1f9bb`, `b87bd47e`, `e57d6584`: the MIT text and about as
  much again, coverage 1.85 to 2.21; `b87bd47e` and `e57d6584` are mdurl 0.1.2
  and tqdm 4.70.1, Pitloom's D1).
- To item 78: the 2 files that answer a licence a marker names, beside
  another text found (`83a1fcfd`: `LGPL-2.1-or-later` 0.9187, `TEXTS=NCL`;
  `f3b34c66`: `Apache-2.0` 0.9187, `TEXTS=BSD-3-Clause`, 211 ms).

Plan, measures and the rules rejected (rule B, runner-ups not scored):
`../design/texts-ranking-evidence-plan.md`, sections 3 and 9.

## Item 62: 100,000 `License:` lines on the test database (2026-11-30)

Found by `--run-benchmark` before 0.9.2: on its seeded in-memory database,
`test_100k_distinct_lines_detect_in_bounded_time` ran about 60 SQL
statements a `License:` line (2,000 lines: 119,000 statements) and took 25
minutes for 100,000 lines, against a bound of 30 s. Measured again on 0.10.0
(`main` at `008c4c4`) before any change: 100,000 lines take 1.1 s and 670
statements in all, 2,000 lines 278. The engine of 0.10.0 (PR #249) looks up
no field value past `candidates.FIELD_VALUES_READ`, and the names are read
once a generation (`dbcache`), so the test was right and the code is fixed.
`test_distinct_lines_cost_no_query_a_line` now holds the count in the normal
run: 20,000 lines under 1,000 statements, and under twice the count of
2,000 lines (a mutant that lifts the cap fails it).

## Item 65: concurrent first calls and the text corpus (2026-11-30)

Threads that made their first `detect()` call together each loaded the text
corpus (0.9.x). Since the engine of 0.10.0 the store of entries loads under
a lock and a call reads its candidates' entries only
(`../implementation/texts-per-candidate.md`). The count the item left open,
taken on the full database of List 3.29.0 with 8 threads that start one MIT
text at once behind a barrier: the head and the 33 entries are read once,
as by one thread alone; each thread reads only the ID index of `licenses`
and the rowids of `license_texts` again, 0.2 ms each. Nothing to fix:
`test_threads_that_start_at_once_load_the_head_once_and_no_entry_twice`
(`tests/test_texts_per_candidate.py`) holds the loads.

## Item 66: a misshaped optional table (2026-11-30)

A `text_codes` or `license_urls` table licenseid did not make (other columns,
or a view) failed `detect -v` and `--json` as `unreadable: no such column`,
and `update` could not repair it (0.9.x). Since 0.10.0 every table of the
build has one shape (`dbschema.has_shape`), and the notes showed it for
`text_codes`. Shown now for the two cases the item left open, on the full
database of List 3.29.0: `license_urls` as a view, and with other columns,
reads as `database: empty` in `detect -v` and `resolve` of a licence URL
(exit 2), and `update` builds it again, after which both answer. The two
shapes are rows of `NOT_OF_THIS_BUILD` in `tests/test_older_database.py`,
which every lookup, `update`, `clear-cache` and the threads test run.

## Item 80, finding 3: the public coverage is capped at 1 (2026-11-28)

`coverage` is the input's words over the words of the text compared, so it
passed 1 for any input longer than the licence: 1.0179 for a verbatim
Apache-2.0 file, 2.1059 for a file twice the MIT text, 263.8 for a README
(`../design/texts-ranking-evidence-plan.md`, section 7). Pitloom clamped
it. Built in PR #257: `result._capped`, called only by
`result.public_result`, gives the value at most 1, then rounded to 4
places; None stays None; no key changes. Every reader that ranks has the
raw value: the bonus from 0.95 to 1.05 (`similarity`), the limit of a
marker's floor above 1.05 (`markerfloor`), the copy between a bare ID's
twins (`variants`). Nothing in `src/`, `tools/`, `scripts/` or
`benchmarks/` read the public value but the text line and the JSON.

- No golden row moved (the full `tools.golden`). The two rows of
  `cli.jsonl` that held a coverage above 1 (`detect-several-texts`) had
  been replaced by `FIRSTTEXT_CLI_CHANGES`.
- `tools/cli_matrix/judge.py` refuses a `COVERAGE` above 1 in a record, as
  it refuses a score above 1.
- Tests: `tests/test_public_coverage.py` (the boundary written literally,
  a file of two texts, a notice in long prose, a fragment, the raw match
  unchanged). Six mutants killed: the cap removed, at 1.05, None read as
  1, a floor in place of the cap, the cap on the raw match, the cap in
  `similarity`.
- Found by the independent review, and kept as a documented limit: a
  notice in a long file reads 1 with an empty `TEXTS`. Apache's header
  alone has a coverage of 0.0539; after 300 sentences of prose the raw
  value is 2.311 and the public one 1. `docs/output.md` says that a
  coverage of 1 alone is no whole text.
- Left as it is: a negative value is not raised to 0 and NaN stays NaN; no
  path makes either.
