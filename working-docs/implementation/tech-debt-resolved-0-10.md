---
Created: 2026-11-26
Last-Modified: 2026-12-07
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

## Item 80: Pitloom's findings 2 to 10 on the contract (2026-12-02)

From Pitloom (2026-11-28; its `upstream-issues.md`, each finding with a
reproducer, last checked on 0.8.4). All findings are built or documented,
in PRs #257, #284, #286 and #287; what they left open is items 83, 84 and
85 of the roadmap.

- 2, white space: it is Unicode's `White_Space` (`exprtokens.WHITE_SPACE`),
  and a declared value is one line: a line break inside it is refused,
  `line break: U+XXXX` (`resolver.line_break`, `tests/test_line_breaks.py`;
  PR #284). `detect()` keeps reading a break as a space: an input's lines are
  its layout. On fixture values with a break, the rule in every reader moved
  1,783 of 3,582 `detect()` answers; in `resolve()` alone, none.
- 3, `coverage` above 1: capped at 1 in the public result; see "Item 80,
  finding 3" above (PR #257).
- 4, messages naming `--db`: one line for the CLI and the API
  (`dbverdict.ACTION`, `datadir.default_db_path`,
  `tests/test_default_db_path.py`), which names `--source packaged` too; an
  API caller is told `pass db_path to LicenseDetector` or `pass db`.
- 5, when a database warning is given: the caller's warnings filter is the
  switch (`warning.kept`, `warning.again`); documented in
  `docs/python-api.md`, "Warnings".
- 6, List names of deprecated IDs: `resolve()` reads them as the ID
  (`listlookup.ids_named`, `tests/test_deprecated_names.py`; PR #286). On List
  3.29.0, 14 names that were refused are read and 5 moved from the prose rule
  to `listed_name`. Decided by the maintainer: `detect()` keeps its guess
  (`AGPL-3.0-only`, `variant not stated`) through `ruleread.detect_read` on
  `listlookup.NamesInUse`. Base against branch on 688 distinct values and
  267,683 `detect()` calls: no `detect()` result moves. Left: items 83, 84.
- 7, `trust: none`: `docs/resolve.md` says what to do with each value; a
  compound's trust is its weakest operand's (`resolvertypes.weakest_trust`,
  `tests/test_resolver_trust.py`; no `trust` moved on 637 distinct values).
  Left: item 85.
- 8, `components` empty: documented, a component is named only when it took
  part in the reading (`docs/resolve.md`, "Operands and components").
- 9, the database as a black box: `get_metadata()`,
  `get_all_names_and_ids()` and `get_license_details()` are documented as
  the stable read API (`docs/python-api.md`, "Reading the database";
  `tests/test_database_read_api.py`).
- 10, a non-ASCII space before "or later": the `whitespace` step is given
  (`resolveleaf._single`, `tests/test_grant_spaces.py`; PR #287); 120 of
  3,915 values gain it, nothing else moves. Left: item 85.

## Item 81: a licence file that is one `SPDX-License-Identifier` line (2026-11-28)

Pitloom asked whether `read_license_text`, or a helper, should return the
expression of a licence file that holds only that line. Answered: in
Pitloom. `detect()` already reads it: the one line `SPDX-License-Identifier:
MIT OR Apache-2.0` gives `Apache-2.0 OR MIT`, method `tag`, `exact` true, and
Pitloom can take a `tag` answer as the stated expression. The example is in
`docs/python-api.md`, run by `tests/test_docs_examples.py`. Nothing left for
licenseid.

## Item 46: closed leftovers (2026-12-02)

The two `test_db_ready` failures that depended on the SQLite version
(`wal_copy_without_wal`, 6 cases; `damaged_fts_shadow_table`, 2 cases) pass
since PR #294 (merged 2026-12-02).

A paragraph repeated round a licence text (two copies, the MIT text, two
more gave TekHVC first, 0.61, in 0.7.0) answers the text: gone on `main`
(72 cases, checked 2026-12-02), pinned by 9 rows of
`tests/test_whole_text_first.py` (PR #304).

## Items 57, 75, 78, 85: closed leftovers (2026-12-02)

- 57: the MPL-2.0 `SAME_TEXT` example of `docs/output.md` runs as a test,
  on a fixture of its own, `tests/fixtures/license-text-docs/` (PR #301);
  the shared long-text fixture stays as it is (the MPL-2.0 text in it
  moved 79 golden answers).
- 75: `tools.cli_matrix` asks each interpreter whether its licenseid ships
  the packaged bundle; cells D4-001, D4-002 and D8-003 carry both
  expectations (`Cell.with_bundle`), so a wheel and an editable install get
  one verdict (PR #303).
- 78: `popular=` is no longer passed at the Tier 0 call (PR #300); no
  answer moved on 2,089 golden inputs.
- 85, the bundle's `invalid` warning: given at each call under a filter
  that says `always`, once per process otherwise, as the database's
  warnings (`listindex.packaged_index`, `warning.again`; PR #302).
- 85, line breaks on real values: counted on the local sbomminbench sample
  (9,825 non-empty declared values of npm, PyPI, crates, NuGet, Maven, gem,
  composer and Hugging Face records, 2026-12-02): none under 30 words has a
  line break inside; the 51 that have one are licence texts pasted into a
  PyPI `License` field (166 to 588 words), matched as text. The refusal
  loses nothing there.
- 85, the three reader points and the field (PR #305): the trust of one
  value is the weakest of its steps' (`resolvecompound.trust_of`); every
  `White_Space` character but a line break reads as a space, folded once
  in `resolver._read`, with one `whitespace` step (`_as_written`), neutral
  for trust and `exact`; a manifest with a `license` field that holds a
  line break gives no field answer, whatever the length
  (`ruleread.broken_field`, `declared_values`); a tag reads a List name
  written with a no-break space or a tab. Measured: 711 values written
  with U+0020 equal in every field, 7,612 white-space variants equal to
  their U+0020 form but for the step, 2,791 manifests and the golden
  unmoved. What is left: item 85.

## Item 86: a GNU notice answered with another version's text (2026-12-03)

Found by item 71's measurement
([`licence-headers-evidence.md`](../design/licence-headers-evidence.md)).
Two changes:

- A text match of a GNU licence (GPL, LGPL, AGPL) that no GNU notice of the
  input grants is held back (`noticegrants.held_to_notice`, before the
  floor of `firsttext`), so the notice's own reading (`markers`) answers. A
  licence text (`is_pure`) is left alone: it names other versions in its own
  terms. The grant is `gplheaders.header_grants`', not `grantsubject.grants`,
  which loses the family at "either version".
- `gplheaders` reads a notice across the comment marks of a wrapped line
  (`General Public\n * License v2`, `either version\n * 2`): most kernel and
  Python notices are wrapped so, and were read as no grant.

Measured on `main` and the branch (List 3.29.0; answer at 0.85; right is the
licence of the truth, its form aside):

| Set | Base: right, wrong, none | Branch |
| --- | --- | --- |
| The 79 List headers as given | 47, 17, 15 | 49, 15, 15 |
| The 79 cut | 43, 21, 15 | 45, 18, 16 |
| Real blocks with an SPDX tag (304) | 77, 16, 211 | 122, 3, 179 |
| GNU notices, version in the words (514) | 488, 7, 19 | 509, 2, 3 |

An adversarial review found two right answers lost, both a misread grant
now holding a text back: the GPL appendix's "Gnomovision version 69" read as
a grant (an exact GPL-2.0 tail lost its answer), and `AGPL-1.0` (Affero's,
not GNU's) dropped for its "GPL version 3". So only the versions the FSF
published count, an exact match stays, and a version's "v" starts a word or
follows "GPL". No answer moved from right; the golden did not move. The
rule alone fixed 14 wrong answers; the comment marks the rest (PR #317).
Left: the GFDL headers (no GNU notice reader reads them) and the two 3.0
headers of item 73.

## Item 73: a GNU notice without "or later" gives no answer (2026-12-06)

`markers` read the `GPL-3.0-only` and `AGPL-3.0-only` headers right, but
its candidate scored 0.88, floored at 0.95 of that (0.836) against the text
match: under the 0.85 bar, no answer. A notice that grants one version
("version 3", "v2.0", "V3") now scores 0.90 (floor 0.855); "or later" stays
at 0.92 (`markers._header_score`).

Measured on `main` and the branch (List 3.29.0; answer at 0.85):

| Set | Base: right | Branch |
| --- | --- | --- |
| The 79 List headers as given | 49 | 51 |
| The 79 cut | 45 | 47 |
| Real blocks with an SPDX tag (304) | 122 | 150 |
| GNU notices, version in the words (514) | 509 | 510 |

No answer moved from right and no wrong one was added (3 wrong in the tagged
blocks, unchanged). Of all 3,019 real blocks, 43 go from no answer to one;
the 9 cairo blocks are a dual LGPL-2.1 and MPL-1.1 notice and answer
`LGPL-2.1-only` alone, as its "or later" form did before (left to item 69).
sbomminbench: of 199 distinct declared values and 11 GNU packages, none
moved; of 1,704 licence files from 1,762 Cargo, npm and gem archives, one
(zscheduler's "LGPL V3" notice) goes from no answer to `LGPL-3.0-only`,
right. In the golden, five mixed-content files (two GPL-2.0 READMEs, two
LGPL-3.0 ones, a kernel file) go from 0.836 to 0.855 and answer their ID
(`tests/harness_changes_notice.py`); the kernel file's is `GPL-2.0-only`
without its `Linux-syscall-note`, which only its tag gives (the harness
database reads none; the real one answers the tag).

Review: an "only" read where other words may grant more stays at 0.88
(`HeaderGrant.doubted`): a phrasing no reader reads right after the version
("version 3 or greater", "or above", "or higher", "and later", "3+") or a
"dual licensed" input (the MIT text beside a GPL-3.0 notice gave
`GPL-3.0-only` alone). The 3,019 real blocks and the golden do not move.

Follow-up (2026-12-07): the 9 cairo blocks and Debian's cairo copyright
sentence ("version 2.1 or the Mozilla Public License (MPL) version 1.1")
answered `LGPL-2.1-only` alone at 0.855, half of a dual licence. A grant is
now also doubted where another licence is offered as the choice right after
the version (`gplheaders._RE_CHOICE`): "or", optionally "at your option",
"under the terms of" and an article, then a name that starts with a capital
and ends in "License" within seven words. Before the "or" it skips "as
published by the Free Software Foundation" and a short name in brackets
(`(the "LGPL")`). A GPL, LGPL or AGPL name is no other licence (each is a
grant of its own); the GNU Free Documentation License is one. Nor is "or
(at your option) Version 3 of this License" (the same licence). "or (at your
option) any later version" is an "or later" grant, never doubted.

Measured base against branch (List 3.29.0, answer at 0.85). The corpus was
rebuilt by the method of
[`licence-headers-evidence.md`](../design/licence-headers-evidence.md) in
another container (Ubuntu 24.04: its Python installations, `/usr/include`,
`/usr/lib`, `/usr/share`, `/opt`), so its counts differ from the 3,019:

| Set | Base: right, wrong, none | Branch |
| --- | --- | --- |
| The 79 List headers as given | 51, 15, 13 | 51, 15, 13 |
| The 79 cut | 47, 18, 14 | 47, 18, 14 |
| Real blocks with an SPDX tag (374) | 123, 2, 249 | 123, 2, 249 |

Of all 2,152 distinct real blocks, the rule fires on 9, the cairo blocks (13
files): each goes from `LGPL-2.1-only` at 0.855 to no answer (0.836). No
other answer moved. Of 833 Debian `copyright` files, the rule fires on the 4
cairo ones; none moved (each answers `MPL-1.1` by its full MPL text). The
golden did not move.

An adversarial review found no grant of one licence doubted but the capital
"Version 3" above, now excluded; the rule matches nowhere in the List's
texts, headers and exceptions. Left: the doubt lowers only the notice's
candidate, so a short notice the text tier reads as the GPL header still
answers `-only` ("version 2 as published by the Free Software Foundation, or
the MIT License": 0.866; with "or the Mozilla Public License version 1.1":
0.942), as on `main`; and a clause between the version and the choice (the
kernel's "Version 2, available from the file COPYING ..., or the OpenIB.org
BSD license") or a choice with no "License" word ("or MPL-1.1") is not read.

## Item 47, short GNU notices (2026-12-06)

A short input (under 30 words) ran no notice reader, only the declared
ones, and one under 10 words no text match: `Licensed under the GNU Lesser
General Public License v2.1` and `GNU General Public License, either version
2.0 or later` gave no answer. The GNU notice reader read the right grant in
most of them.

Now a short input that is one GNU notice and nothing else
(`gplheaders.sole_grant`) gets that notice's candidate
(`MarkerDetector.detect_short`): one licence of a version published under
that name (no "Lesser" 2.0), every number its version, no "+" and no grant
that PR #319 doubts ("and later"), every other word one of a few notice words
("licensed", "under", "released", "terms", "version"...) or its short name
(`(LGPL)`). Under 10
words only the notice answers (`noticegrants.short_notice`): the text match
of one sentence finds it inside other texts (`3D-Slicer-1.0` 0.9 for
`Licensed under the GNU General Public License v2.0`).

A first version, which read any GNU grant of a short input, answered 9 of
30 made-up values wrongly: a negation ("Not licensed under"), "Compatible
with", "with the Classpath exception", a second licence ("or the Artistic
License"), "v2.1+" as `-only`. The rule of the notice alone answers none of
them.

Measured on the branch of #319 and this one (List 3.29.0, answer at 0.85):

| Set | Moved | Right |
| --- | --- | --- |
| PyPI values (462) | 4, from no answer | 4 |
| sbomminbench declared values (199) | 1, from no answer | 1 |
| Real header blocks under 40 words (374) | 0 | - |
| Made-up values (30) | 1, from no answer | 1 |
| Item 47's GNU cases (15) | 8, from no answer | 8 |

The golden moves 4 `value` rows from no answer to their grant
(`tests/harness_changes_shortnotice.py`). The tests of the name tier showed
three rules the first version broke: a "Lesser" 2.0 names no licence, "only"
beside "or later" is no grant, and `Licensed under the GNU Affero General
Public License v3.0` (no answer, pinned) now answers `AGPL-3.0-only`.
Left: `GNU Lesser General Public License version 2.0 or later` still gives
`OSET-PL-2.1` by text (0.86), a GNU name in other words (`GNU General Public
License (Lesser) v2.0 or later` answers `GPL-2.0-only` by name), "v3+", and
the other leftovers of item 47.

Review: a second GNU name without a version (`GNU General Public License v3
and GNU Lesser General Public License`) gave half an answer, and "either
version 2" alone, the long notice cut short, `GPL-2.0-or-later`; both give
none now. "v2 or later" and "(GPLv2 or later)" were not read (the phrase ate
the version's digit) and now are. A word lowers to a notice word in ASCII
only. Left: "Library" as a word beside the GPL's name reads as a notice word
("GNU General Public License, Library, version 2" gives `GPL-2.0-only`). The
measured sets above do not move.

A second review found joiners read as notice words: "or any free software
license", "or any version", "or the later version", "v2.0-or-later" and "and
an option of your license" gave `-only`. "or", "and", "any", "at", "later",
"option", "your" and "license" are no notice words now: the grant phrases are
read off before the words are judged, so one left joins another licence or a
grant no reader reads.

A third review found an "or later" before the GNU name (`GPLv3 or later (GNU
General Public License v3)`) read off with the other phrases while the grant,
which reads only after the name, stayed `-only`; `GPL 2 or later (GNU General
Public License version 2)` answered `GPL-2.0-only` where #319 gave the
`-or-later` text match. A notice whose grant and phrases disagree gives no
answer now. Left: words inside the brackets of a phrase ("or (at your option,
the Artistic License) any later version") are not judged.

## Item 82: the first whole text of a file (2026-12-06)

Built in 0.10.1 (PRs #282, #290, #298): the floor on the score of the first
text found (`firsttext.with_floor`; `whole-text-first.md`, section 11).
What was left was the word to Pitloom on its second handoff of 2026-11-28,
items D1 to D3. Given to the maintainer to pass on, 2026-12-06 (the note to
paste is in [`../handoffs/pitloom.md`](../handoffs/pitloom.md)):

- D1, one whole text in a longer file, under 0.85: answered since 0.10.1.
  Read `EXPRESSION`. mdurl 0.1.2 and tqdm 4.70.1 answer `MIT` at score 1.0;
  `SIMILARITY` keeps its meaning (measured on the whole file: 0.6413,
  0.7248), so read `TEXTS`, not `SIMILARITY`, for whether the text is whole.
  ruff and sympy answer the same way.
- D2, several texts (`REASON=several texts`: numpy, mypy, librt,
  exceptiongroup): no answer, by design. In 26 such real files the first
  text was the wrong licence in 3, and the file does not tell a vendored
  text from the project's.
  Read `TEXTS`: its first ID is the text the file gives
  first. Prefer the licence the package states when `TEXTS` holds it, and do
  not take the first ID of a `NOTICE` file or of a list of third-party
  licences. The rule is in `docs/output.md` ("A caller that declares one
  licence"), published with 0.10.1.
- D3, certifi's `LICENSE` (an MPL-2.0 notice): answers `MPL-2.0` once PR
  #320 (item 69) is merged, in the release after it. An MPL notice with
  another licence named beside it gives no answer.

Open: a text that is neither first nor alone (pytype's vendored MIT text
first) has no rule; a rule must be measured on labelled real files first.
