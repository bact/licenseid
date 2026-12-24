---
Created: 2026-11-27
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
title: "Whole text first (0.10.0 task T5)"
---

## Whole text first (0.10.0 task T5)

Status (2026-12-24): current. It covers how `detect()` uses the whole-text
search (`TEXTS`, [whole-texts.md](whole-texts.md)) to rank: the search
before Tier 2 and the narrowing (sections 1 to 9: task T5 of the 0.10.0
speed plan, `working-docs/design/speed-0-10-plan.md`, sections 3.1 steps 5
to 7 and 3.5; released in 0.10.0, PR #249), the runner-ups left out
(section 10: 0.10.1, PR #256) and the floor for the first text (section 11:
0.10.1, PRs #282 and #290). Each section is the record of its day; the
later one decides where two differ (section 10 replaces the `under_found`
rule of section 1).

Changed since (for 0.10.5, in `tech-debt-resolved-0-10-3.md`): a fragment
that the texts of several licences hold gives no answer (`textties`,
`REASON=several licenses fit`, PR #380), so a "tie ranked by ID" in the
measurements below may now be no answer; a text that holds one licence's
text whole and resembles another's gives `several texts` (PR #376), which
takes the answer from the two guarded files of section 6 (`83a1fcfd`,
`f3b34c66`).

Measurements of sections 1 to 9: built 2026-11-27 on the T4 tree
([word-region.md](word-region.md)); Apple M-series, Python 3.10, SPDX
License List 3.29.0; the speed gate harness (now `benchmarks/speedgate`; its
runs were kept outside the repository, in `.claude/speed-0-10`), side
`T5-1` against layer 10 (the T4 tree, side `L10`) and the 0.9.4 baseline,
and runs of the harness sets on both trees side by side in one session.

### 1. What was built

- `textcandidates.TextCandidates`: the whole-text search of one input. Made
  once a `detect()` or `texts()` call, it holds the input's gram score table
  (looked up at its first use), cuts the List's corpus to the texts
  `gramselect.searched` names, and keeps each search it makes. Every reader
  of `wholetexts.found_texts` asks it: the narrowing of Tier 2
  (`retrieval`), `markerfloor`, `firsttext`, `textnames` and
  `LicenseDetector.texts`. It is the one owner task T6 loads stored texts
  through.
- `gramselect.searched`: the texts searched are the first 20 of the
  unfiltered table by score and every other text `is_held` (the input
  holds half of its grams, or of its core's where that is smaller; the
  core's distinct grams are counted on its codes, once a process,
  `CodedText.gram_count`, and only asked of a text that falls short alone).
- Narrowing (`retrieval._narrowed`, `gramselect.narrowed`): over the none
  bar, the search runs with no answer; where it finds exactly one text,
  Tier 2 scores the members of that text's same-text group that the filters
  leave, then the first three other filtered texts by score that reach 0.1.
  Not when `gramselect.guarded` holds (another text of the unfiltered table
  shares more than 11/10 of the grams of the group's best member), nor when
  the filters took every member out.
- `ranking.under_found`: after the ranking, a runner-up scoring as high as
  the best member of the group or higher is left out (decision Q1).
- `variants` sorts with `ranking.ranking_key` (plan 3.4).
- Otherwise (no text, several, the guard, a filtered text) the selection of
  task T3, unchanged.

### 2. Decisions beyond the plan

- **A search an answer group, and one shortcut.** A search ranks the
  answer's group first among equal fits, so each answer group is a search
  of its own (`TextCandidates.found`). The search made before Tier 2 has no
  answer; it stands for the answer's when it found nothing or the answer's
  text alone (the prototype's rule). Measured: the answer's search equals
  the search with no answer on every input of six sets (section 4), several
  texts found included.
- **No search under the none bar.** Step 4 of the plan comes before step
  5: an input whose best gram score is under 0.1 has no candidate, so no
  search runs for Tier 2. `texts()` still searches it.
- **An empty set is no search.** A text held whole shares every gram with
  the input, so an input that shares none holds none: `found` gives None
  without encoding the input.
- **The guard reads the unfiltered table**, as `TEXTS` does: it judges the
  input, not the options.
- **A marker's or hint's candidate is no runner-up**: it is never left out
  by `under_found`.
- **`_rank_candidates` takes the search, not the input.** Its second
  argument is the `TextCandidates` of the input (the normalised input is
  `TextCandidates.norm_input`), so the ranking, `markerfloor` and the
  narrowing read one search and the signature keeps five arguments.

### 3. Measures

Side `T5-2` (the final tree), all sets, against 0.9.4 and layer 10. The
machine was busy through the run (load average 4 to 6, other sessions):
read the CPU seconds as ratios. Both trees run one after the other in one
session give the same-hour numbers.

| Gate (against 0.9.4) | T5-2 | Layer 10 |
| --- | --- | --- |
| Core CPU | 353.2 s to 22.4 s, 15.8 times | 23.1 s |
| Real file, median | 11.7 ms | 22.3 ms |
| Labels at 0.85 (agree, other, none) | 193, 14, 18 | 187, 20, 18 |
| Fixtures at 0.85, right and wrong | 418, 46 | 419, 45 |
| No class slower than 0.9.4 | worst 1.07 times | |
| `TEXTS` moved | 0 | |
| Memory, peak | 102 MB | |

Gates still failing, none from this task: one call (each of the eight
files 300 to 398 ms, task T6: the first search builds the corpus, about
100 ms, and the stored texts), the roadmap 68 file `f3b34c66` (219 ms, 213
on layer 10), the database size (28.1 MB, task T7), and fixtures at 0.85
by one case (the HPND fragment, section 5).

Against layer 10 (the harness, other hours): core 23.1 to 22.4 s, real
files 8.10 to 7.34 s, short 0.96 to 0.78 s; slower: many clean and
distorted 2 (32.8 to 39.5 s, 30.6 to 36.0 s: a second search for the
answer where several texts are found, section 7), `long:clean` 1.30 to
1.70 s (the search on an exact text), and one-process stress cases by
about 40 ms (the corpus built for the first search). Same hour, both trees
side by side: core 30.9 to 29.1 s, real 11.4 to 9.9 s (median 30 to 16 ms),
many 93.0 to 94.1 s, roadmap 3.27 to 3.00 s, cjk 0.58 to 0.56 s, options
1.10 to 1.23 s.

A search of a real file costs about 13 ms once the corpus is built (4.3 s
of 10.4 s profiled on the real files); the warm cost of an input that
finds nothing is unchanged.

### 4. The search reads the candidate set only

`TEXTS` from the candidate set (section 1) against `TEXTS` from a search of
the whole corpus, every input of each set, the same tree: core 847 inputs,
many 183, cjk 24, roadmap 120, prose 440, options 36; 0 differ. The
harness's own check (`TEXTS` of `many`, `cjk`, `roadmap` against layer 10)
reports 0 moved.

The shortcut of section 2 (the search with no answer stands for the
answer's when it found nothing or only the answer's group), against a
search for each answer: equal on all six sets (core: one text 1,425
searches, several 97, none 968; many: several 1,732, none 36, one 53).

### 5. Moved answers

Against layer 10 (the harness, and both trees side by side):

- **JSON over MIT: all cured.** The seven real files that answered `JSON`
  answer `MIT` (keys `752f3cb8`, `a0e4f502`, `2324a26e`, `fc82dcd3`,
  `778b25bb`, `c47bd870`, `65e8b901`; labels: MIT for five, `0BSD,
  BSD-3-Clause, CC0, MIT, Zlib` for `752f3cb8`, `MIT, PSF-2.0` for
  `a0e4f502`), and the numpy `LICENSE.md` of roadmap item 70. The text found
  is `MIT`; `JSON` scored above it as a runner-up and is left out.
- `real:0305317c` (label `BSD-3-Clause`): `BSD-3-Clause-HP` 0.9998 to
  `BSD-3-Clause` 0.9804, the text found.
- `short:HPND-sell-variant-MIT-disclaimer-rev:tail_300` (roadmap item 64):
  `HPND-sell-variant-MIT-disclaimer-rev` 1.0 (a four-way tie at 1.0) to
  `HPND-sell-variant` 0.9681. The fragment is the end of `HPND-sell-variant`'s
  core, which `TEXTS` already named on layer 10; the three that tied at 1.0
  are runner-ups at or above it and are left out. One fixture case at 0.85:
  right 419 to 418 against 0.9.4 (section 6).
- Rows under an answer: on 11 of 36 option inputs and 45 of 120 roadmap
  inputs the second and third rows change (runner-ups by gram score in
  place of the old selection); no other top answer moves there.
- `tools.golden`: no golden answer moves.

Runner-ups left out (`under_found`), counted over the sets: core 14 inputs
of 474 narrowed (the MIT and JSON files, `0305317c`, the HPND fragment),
roadmap 16 of 70 (the same files), prose 5 of 22 (READMEs scoring about
0.1, no answer), cjk 0 of 12, many 1 of 4 (`many:cores:2:1`, scores about
0.6, no answer).

### 6. Item 68 files

Real files with one text in `TEXTS`, layer 10 to this tree:

| Key | Label | Layer 10 | T5 |
| --- | --- | --- | --- |
| `752f3cb8` | 0BSD, BSD-3-Clause, CC0, MIT, Zlib | JSON 1.0 | MIT 0.9806 |
| `a0e4f502` | MIT, PSF-2.0 | JSON 0.8782 | MIT 0.8736 |
| `2324a26e` | MIT | JSON 0.9677 | MIT 0.9654 |
| `fc82dcd3` | MIT | JSON 0.9732 | MIT 0.9688 |
| `778b25bb` | MIT | JSON 1.0 | MIT 1.0 |
| `c47bd870` | MIT | JSON 0.9395 | MIT 0.9378 |
| `65e8b901` | MIT | JSON 0.8989 | MIT 0.8934 |
| `0305317c` | BSD-3-Clause | BSD-3-Clause-HP 0.9998 | BSD-3-Clause 0.9804 |
| `2e9aec16` | MIT | JSON 0.6969 | MIT 0.6888 |
| `aaf1f9bb` | MIT | JSON 0.6568 | MIT 0.6465 |
| `b87bd47e` | MIT | JSON 0.686 | MIT 0.673 |
| `e57d6584` | MIT, MPL-2.0 | JSON 0.7653 | MIT 0.7565 |
| `83a1fcfd` | (none) | LGPL-2.1-or-later 0.9187 | unchanged (guard) |
| `f3b34c66` | (none) | Apache-2.0 0.9187 | unchanged (guard) |

The four under 0.85 stay without an answer; their top row now names the
text found. `wcwidth` (`7bab96cb`) and `mypy_extensions` answer `MIT` on
both trees (0.9197 and 0.9641). No file moves against its label.

### 7. Findings left open

- **The second guard clause (decision Q6), measured, not built.** A clause
  that also fires where another text shares more grams than the group's
  best member and more than the grams it lacks: on core and roadmap it
  moves two answers back to layer 10's, `real:0305317c` (to
  `BSD-3-Clause-HP`, against its label) and the HPND fragment (to
  `HPND-sell-variant-MIT-disclaimer-rev`, the case's own ID); one gain and
  one loss, 0 `TEXTS` moved.
- **The shortcut always, measured, not built.** Reading the search with no
  answer for every answer (no second search on several texts): many 94.2 s
  to 70.2 s of CPU, 0 answers and 0 `TEXTS` moved of 183. It would undo the
  cost this task adds on several-text files (section 3).
- **UCL-1.0 distorted 10 and OLDAP-2.3 distorted 20**: no text found
  (`TEXTS` empty), so nothing here touches them (`TGPPL-1.0` 0.898; the
  `OLDAP-2.2` tie at 0.8832).
- **Golden short answers** (`Brian-Gladman-2-Clause` head 700:
  `Brian-Gladman-3-Clause-no-conversion` 0.8616; `pnmstitch` head 700:
  `BSD-1-Clause` 0.9067; `TCL` tail 1000: `SWL` 1.0, held whole; `Clips`
  tail 500: `NetCDF` 0.8742): no text found in any, so they do not move.
- **Alignment bound.** A runner-up whose fragment cannot be aligned
  (`similarity.alignment_affordable` false) is scored on the whole text and
  compared raw. Of the narrowed inputs, 27 core and 1 roadmap input had such
  a candidate; one left a runner-up out (`many:cores:2:1`, all under 0.7).
- **One call** (MIT and BSD-3-Clause files, 0.15 s): the first search of a
  process builds the corpus (about 100 ms); task T6 owns it.

### 8. Paths rejected

- Testing JSON over MIT on the packaged bundle or the long-text fixture
  database: neither holds the near MIT texts that tie with `JSON`. The test
  builds 28 IDs of the MIT family from the templates
  (`tests/template_texts.py`).
- A `Fraction` in the guard: about 2 ms an input; whole numbers instead.
- The `texts` search kept on `retrieval.Candidates`: it broke the equality
  of candidate sets; the detector keeps it.

### 9. Tests

- `tests/test_whole_text_rules.py`: the rules on made-up score tables
  (held at half, cores, the top 20, the guard at 11/10, the narrowing, the
  none bar, filters, `under_found`, `gram_count`, `variants`' order).
- `tests/test_whole_text_first.py`: through `detect()` and `texts()`: JSON
  over MIT, the guard, several texts, no text, the gram bound, the none bar,
  the shortcut, 22 texts joined (more than 20 searched), Han text. In
  `tests/platform_files.py`: it builds a database with `update` in a home
  of its own.
- Coverage of the new code: 100% of lines and branches
  (`textcandidates`, `firsttext`, `markerfloor`, `ranking`, `textnames`; the
  new lines of `gramselect`, `retrieval`, `textcorpus`, `variants`).
- Pins moved: `tests/test_detect_options_paths.py` (an input that holds
  MIT whole lists MIT and three runner-ups, `FOUND`, where it listed the
  top 3; with `only_spdx` off, Acme-MIT is the first runner-up) and
  `tests/test_option_matrix_variant.py` (one search, with no answer, where
  it found the answer's text alone).
- Mutation: 27 mutants of the new code, all killed (two survivors on the
  first run: a redundant clause of `guarded`, removed; the `!= 1` of
  `_narrowed`, killed by a test of two texts found).

### 10. Unnamed runner-ups are no results (after 0.10.0, items 13 and 68)

Built 2026-11-28 on release 0.10.0; plan and the prototype's measures in
`working-docs/design/texts-ranking-evidence-plan.md`.

- **The rule.** Where a member of the group is ranked, `ranking.under_found`
  leaves out every runner-up that nothing names, whatever it scores
  (section 1 left out only one scoring as high as the group's best). A
  verbatim Apache 2.0 file (rfc8785 0.1.4) answered `Apache-2.0` 1.0 with
  `Pixar` 0.9947 and `ImageMagick` 0.9871 beside it; it answers
  `Apache-2.0` alone. Decision Q1 of the 0.10.0 plan (a runner-up ranks
  under the text found) is replaced, for a runner-up nothing names, by the
  maintainer's decision of 2026-11-28.
- **A named runner-up keeps the rule of 0.10.0.** A runner-up whose ID a
  marker or `hint` names stays where it scores under the group's best.
  Names compare by `plusoperator.grant_stem`, case-folded, so a bare
  deprecated ID or either twin names both twins. The detector gives the
  IDs of the marker candidates and of `hint`.
- **Why (the review's findings on the first build, which left out every
  runner-up).** The steps after `under_found` read the lower rows:
  `variants` fills a bare deprecated marker row from its twins (with
  `License: GPL-1.0` above a `Dotseqn` text and `variant="as-written"`,
  the first result's similarity went from 0.5877 to 0.0), the tie-breaker
  reads a pair, and a declared licence that was one of the three runner-ups
  lost its row and its warning (`License: GPL-2.0-only` above an
  `Arphic-1999` text; `option: overridden by input` not given). Which
  declared licence stayed depended on the three slots.
- **Measured on the built tree** against the `under_found` of 0.10.0, one
  process, 1,704 speed gate inputs and 1,099 golden texts: the first
  result differs in no field on no input; no warning differs; every row
  kept is equal in every field; 587 gate inputs lose 1,684 rows and 311
  golden texts lose 881 (under `--top 3`: 1,077 and 561 rows). `tools.golden`
  moves nothing. A sweep of 125 List texts (every third, the first 125)
  under 80 shapes each (a `License:` or `Licensed under` line of eight
  IDs, hints, a grant sentence, the four `variant` values): 10,080 runs,
  6,660 lose rows, none differs in its first result, its warnings or a
  row kept.
- **Rejected: runner-ups not scored.** `narrowed` giving the group only is
  another rule: a look-alike that a marker also names then joins as the
  marker's candidate, which is never left out, at any score. 15 of 2,803
  inputs differ and one first row moves (the head of `X11`, `MIT` 0.9617
  to `X11` 1.0).
- **Rejected: every row `TEXTS` does not name.** Dropping marker rows too
  loses the labelled licence's row in three more real files.
- **Left open.** Tier 2 still scores the three runner-ups, about a tenth
  of the `core` CPU time; not scoring the unnamed ones needs the names
  before the scoring, and a measure. A look-alike the text itself names
  stays (`AGPL-3.0-only` 0.986 beside the `GPL-3.0` text, `BSD-4-Clause`
  beside `BSD-3-Clause-Attribution`).
- **Tests.** `tests/test_whole_text_alone.py` (the rfc8785 file and the
  four real texts of the Apache family, a twin, a licence the text names,
  a declared and a hinted runner-up, the CLI),
  `tests/test_whole_text_rules.py` (`under_found`). Mutants: 14, all
  killed.

### 11. A floor for the first text (after 0.10.0, item 82)

Built 2026-12-02 on `main` at `c263849`; plan and the first counts in
`working-docs/design/first-text-answer-plan.md` (its section 5.3). Chosen
by the maintainer on 2026-12-02, against the plan's recommendation of
documentation only.

- **The rule.** `firsttext.with_floor`, called once in
  `LicenseDetector._match_text` after Tiers 1 and 2 and `under_found`,
  before the tie-breaker and `variants`. Where the top is a text match,
  not exact, and its text is the first text the search finds
  (`markerfloor.found_in`), every ranked licence of that text scores at
  least `Found.fit`, and the rows are sorted again by
  `ranking.ranking_key`. `Found.fit` is the fit of the first kept span,
  `1 - distance / total` of `textlocate.Fit` (0.95 to 1, the variable parts
  left out): the number the search already has. Similarity and coverage
  stay as measured on the whole input: no field changes its meaning.
- **Scope.** The first text of several too (sympy: `BSD-3-Clause`, then
  `MIT`), as the first-text rule already lets such a top stand. A top that
  is not the first text gets nothing, and `settle_texts` refuses it as
  before: no answer comes from the search alone (the plan's kind (c):
  3 of 26 real files wrong).
- **The guard, not in the plan.** No floor where `gramselect.guarded`
  holds for the first text's group: another text shares more than 1.1
  times its word 3-grams with the input. It is the guard of the narrowing,
  read on the same unfiltered table; no new rule or number. It keeps the
  floor from a text found after texts the search could not confirm: of the
  13 made-up `many` files that answered a text that is not the file's first
  in the prototype, 11 keep their low score.
- **No other licence named, from the review.** No floor where a marker
  candidate of the input (a GNU notice, a `License:` line, a heading, a
  mention) is a licence that is not of the first text
  (`firsttext._names_another`): `License: BSD-3-Clause`, then the MIT
  text and a second grant, answered `MIT` at 1.0 without it. A licence
  the text itself names is exempt, read by the markers on the stored
  text and only where such a candidate exists: 31 List texts name another
  licence (the GNU GPL 3.0 the Affero GPL, the LGPL the GPL, MPL-2.0
  three), and their files would else never get the floor. Known hole: a
  GPL-2.0 notice before an LGPL-2.1 text is exempt too. Prose with no
  marker candidate ("licensed under either of the MIT license or the
  Apache License", then the MIT text and more) still answers `MIT`.
- **One lift, from the review of the release (2026-12-02).** The first
  build set every licence of the text under the fit to the fit. The lead
  a marker gave the declared member of a same-text group was then gone,
  and the tie sorted by ID: `License: GPL-3.0-or-later`, the GPL-3.0
  text and 2,500 more words answered `GPL-3.0-only` at 1.0 with `variant
  not stated` (0.10.0: `GPL-3.0-or-later` 0.9419, stated); also
  `OFL-1.1-RFN` to `OFL-1.1`, `GFDL-1.3-or-later` to
  `GFDL-1.3-invariants-only`, and a bare `GPL-2.0`, which 0.10.0 kept as
  written, to `GPL-2.0-only`. Now the licences of the text rise by what
  the top gains (`fit - (top - score)`, none above the fit), so the
  floor never changes their order, and what the tie-breaker and
  `variants` decide after it is what they decided in 0.10.0 on the same
  gaps. Two pins moved on the twin's score only (0.995 reads 0.9736).
- **Licence fields, from the same review.** A `License:` line gives a
  marker candidate only for one List ID or name, so `License: Apache
  2.0`, `License: MIT AND GPL-3.0-only`, a licence URL, `Licence:`,
  `License-Expression:`, a quoted `"license":`, `LicenseRef-Proprietary`
  or `Commercial`, then the MIT text and 400 words, answered `MIT` at
  1.0 (0.10.0: no answer). Now `firsttext._declares_another` reads each
  licence field of the input (`MarkerDetector.field_values`: the key
  `licen[sc]e`, also `-expression` and a closing quote, then `:` or one
  `=`; the value is the rest of the line up to the next field, the first
  256 distinct) with `resolve()`, the one reader of a declared value. No
  floor unless each operand it reads is the top result itself; a value
  it cannot read gives no floor (precision over recall: nothing says it
  is this licence). Not read: a value with no letter or digit, one of
  30 words or more (`SHORT_TEXT_WORDS`: text, as for Tier 0), and a
  field whose normalised words a text found holds (28 List texts have
  such a line, the EUPL's `Licence: this Licence.`; a later text's line
  too, or a file of fifteen List texts lost its right answer). Where
  another licence of the text is within `ranking.TIE_WINDOW` of the top
  (`ranking.tied`, shared with the tie-breaker) no field passes: the
  tie-breaker settles such a pair after the floor, and `Licence:
  LGPL-2.1-or-later`, which no marker reads, answered `LGPL-2.1-only`.
  The key is wider than `_RE_LICENSE_FIELD`, whose values become
  candidates and which was left as it is: reading `Licence:` there
  would make answers, a change of its own.
- **Holes left after it, known.** Nothing here reads prose: "Dual-licensed
  under MIT and GPL-3.0-or-later.", a `@license` tag, the MPL-2.0 Exhibit A
  and the EPL-2.0 notices, "Released under the BSD 3-Clause License",
  then another text and more, still answer that text (tqdm's file, a
  right gain, is its own terms and the MPL notice before the MIT text:
  a reader of that notice would take it). A mention or a first line
  that names the `-or-later` of a GNU text ("licensed under
  GPL-2.0-or-later.", then the GPL-2.0 text and more) answers `-only` at
  1.0: 0.10.0 gives the same answer for the same file without the words
  after it; the floor only carries it to the longer file. A trove
  classifier line is refused as a value that does not read, also where it
  names the text's licence. From the adversarial review of this change:
  a value on the line after its key (`License:`, then `Apache-2.0`; a
  YAML list) is a field with no value, and a heading `License:` above
  the text has the same shape; a value of 30 words or more that starts
  with an ID is text; keys in other spellings (`Licenses:`,
  `license_expression:`, `**License**:`, a full-width colon) are not
  keys. Each gives the floor as `main` did, where 0.10.0 gave no
  answer. The other way, a field that names the right licence in a form
  `resolve()` does not read (`License: Expat`, `License: MIT, Copyright
  (c) 2020`, a TOML table) gets no floor, and under the tie rule a field
  the markers do not read gets none for `LGPL-2.1-only` (twins 0.009
  apart) but one for `GPL-2.0-only` (0.026 apart): 0.10.0 gave no answer
  for either.
- **A span that names nothing first, from the review.** `Found.fit` is 0
  where the earliest kept span is a doubted one (`textdoubt`: two
  look-alikes fit it, it names neither): the text found is then not known
  to be the first. On the whole List the `AFL-2.1` text, then the
  `Apache-2.0` text, answered `Apache-2.0` at 1.0; now 0.7739.
- **No position rule, known.** The text found need not start the input:
  thirty paragraphs, the MIT text, thirty more answers `MIT` at 1.0 with
  a similarity of 0.02 (pinned,
  `test_a_text_in_the_middle_of_a_long_file_answers`). A first text of
  similar size with one word in forty changed is not found by the search,
  and the next text found then answers (16 of 519 made-up files in the
  review). A rule by position or share needs a number, and the guard
  already cuts the longer-text case.
- **Decided 2026-12-02: left as it is, for now.** The maintainer keeps
  "the first text found" without a position rule. Open, not settled: an
  answer may come to mean something else, "the file's own licence is the
  text at its start" and not "the file holds this one text whole and
  names no other licence". Before any change to that meaning, measure:
  count, on real files with labels, the answers each candidate rule
  (position, share of the input) would take away and which of them are
  right, base against branch.
- **Counted on outside files (2026-12-02, the plan's condition).** The
  maintainer allowed a download: the first 150 names of
  `lib/top-download.js` of `npm-high-impact` 1.13.0, each at its `latest`
  version, and the first 150 crates of the crates.io API by downloads
  (`max_stable_version`). From each tarball only the root files named
  `LICEN*`, `COPYING*`, `NOTICE*` and the manifest were kept, in a scratch
  folder, never in the repository: 430 files of 298 packages (149 npm,
  281 crates). Label: the manifest's `license` field read by `resolve()`
  (all 430 read). `origin/main` (`44aaff8`) against the branch merged
  with it, one database: 422 answers at 0.85 and 425; 3 gained (`lodash`,
  `readable-stream`, `string_decoder`: the MIT text, then a second
  grant), the label holds all three; none lost, none changed. The base's
  422 answers: the label holds all of them (the compound of `typenum`
  read by hand). The 5 files without an answer are the same on both
  sides (three `COPYING` files of prose, the terms of `ring`, one file
  of two texts). Top packages carry plain files: the floor moves 0.7 %
  of them.
- **Position and share, measured, no rule built (2026-12-02).** For each
  answer the floor gains, where the first span starts (words before it
  over the words of the input) and its share of the input. The 11 real
  gains (8 on this machine, 3 outside) are all right; the made-up sets
  give 31 right and the 2 wrong ones.

  | Rule | Real right taken | Made-up right taken | Wrong removed |
  | --- | ---: | ---: | ---: |
  | starts in the first 5 % | 6 of 11 | 5 of 31 | 1 of 2 |
  | starts in the first 10 % | 3 of 11 | 5 of 31 | 1 of 2 |
  | starts in the first 25 % | 2 of 11 | 5 of 31 | 1 of 2 |
  | starts in the first 50 % | 0 of 11 | 5 of 31 | 0 of 2 |
  | share at least 10 % | 1 of 11 | 5 of 31 | 0 of 2 |
  | share at least 25 % | 2 of 11 | 21 of 31 | 0 of 2 |
  | share at least 40 % | 2 of 11 | 21 of 31 | 1 of 2 |
  | share at least 50 % | 8 of 11 | 22 of 31 | 1 of 2 |

  No real file gives a wrong answer for a rule to remove. A real first
  text starts as late as 46 % (tqdm: its own terms, then the MIT text)
  and is as small as 6 % of the file (ruff: the MIT text, then 2,900
  words of bundled ones). The 5 made-up answers every position rule
  takes are READMEs that end with the MIT text. Every value that removes
  a wrong made-up answer takes at least 2 real right ones.
  Recommendation: no rule.
- **Measured for the two mends (2026-12-02)**, three sides in their own
  processes on one database of List 3.29.0: 0.10.0, `origin/main` at
  `8be2d77`, and the branch on it. The 499 licence files of this
  machine's Python environments, read in place (it has more than on the
  day of the first count): 11 answers gained on 0.10.0, the 8 of the
  first count among them, none lost or changed; against `main` no answer
  gained, lost or changed, and three files of pymdown-extensions score
  0.9342, not 1.0 (`License: [BSD](...)` lines for bundled parts: no
  floor, the marker's score as in 0.10.0). The speed gate sets against
  `main`: no answer and no row moved in `prose`, `many`, `cjk` and
  `roadmap`; the gains on 0.10.0 stand (25, 5, 3, 7, and 6 in `core`
  with its real files). The reviewer's probe sets against `main`: of
  1,440 inputs of the 14 same-text groups, the 242 that answered
  another member than the one declared answer the declared one, and 96
  with a `Licence:` field get no floor (0.10.0 answered none of them;
  in 62 `main` answered another member than the field's); of 52
  declaration lines beside the MIT text, 33 of the 39 gains are gone
  and 6 stay (a `@license` tag and two prose lines, each before and
  after); a `License:` URL beside six other texts no longer answers
  (16); a field `WITH` an exception no longer answers the plain licence
  (24). Three more sets (1,440, 3,525 and 1,740 inputs: tags and
  variants, every List text under filters, ordered pairs of texts):
  every row equal to `main`. Against 0.10.0 over all of them: no answer
  lost, none changed. Of the 192 gains of the group set, 24 are not the
  member named, each a mention or a first line, as recorded above.
  Time, `core` alone, best of six passes a side: 19.48 s and 19.44 s; no
  input over 1.1 times. The fields are read only where a floor would be
  given.
- **Before the variant is settled.** The floor is set before
  `settle_free_text`, so `variant not stated` is given for a lifted GPL
  text as for any text answer (`variants.ANSWER_SCORE` reads the final
  score). The search it asks for is the one `settle_texts` asks again and
  `TextCandidates` keeps.
- **Measured**, base (`c263849`) against the branch, each in its own
  process on one database (`update --source packaged`, List 3.29.0): the
  372 real licence files of this machine on that day and 1,368 speed gate
  inputs (`core` without its real files, `prose`, `many`, `cjk`,
  `roadmap`). No answer at 0.85 lost, none changed, `TEXTS` equal on every
  input. Counted again after the two conditions of the review. Answers
  gained:

  | Set | Gained | Of them |
  | --- | ---: | --- |
  | Real (372) | 8 | 5 the label holds, 3 unlabelled and right by hand |
  | `roadmap` (120) | 7 | the 4 files of item 68, sympy, 2 of numpy |
  | `prose` (473) | 25 | 5 READMEs, 15 source headers, 5 of two texts |
  | `many` (183) | 5 | 3 the file's first text, 2 not |
  | `cjk` (24) | 3 | re-wrapped `CC-BY-SA-2.1-JP`, right |
  | `core` fixtures (568) | 0 | |

  The eight real files are `b87bd47e` (mdurl), `e57d6584` and `0d190d38`
  (tqdm), `e5347d3a` (ruff), `a4bb1d83` (sympy), `2e9aec16`, `aaf1f9bb`,
  `50faca55`. The two `many` files that answer a later text: `ODbL-1.0`
  after an `APSL-1.2` text with 2 % of its words changed, and `OFL-1.1`
  for a file that starts with the `OFL-1.1-no-RFN` core. Rows that already
  answered and score higher now, same place: 51 real, 28 `roadmap`, 5
  `prose`, 8 `many`, 4 `core`, 3 `cjk`. The condition on a licence named
  took the floor from 12 inputs that had it, each a file of several
  licences whose later parts a heading or a mention names: 9 answered
  before the floor and still do, 3 are answers not gained (two `many`
  files and a numpy file, `Apache-2.0` first, 0.7784). One new warning
  (`variant not stated` on a gained LGPL answer); the top three change
  order on one
  input (the twin of a lifted `LGPL-3.0-only` moves above a look-alike).
- **Time.** The same number of searches (`core` with its real files: 855
  and 855; `prose` 268 and 268; `many` 367 and 368); CPU of two warm
  passes, best: `core` 19.10 s to 19.19 s, `many` 71.98 s to 72.35 s,
  `prose` 5.73 s to 5.76 s. The floor itself takes 6 ms of 19 s on `core`.
  Timed before the review's conditions. With them, the speed gate
  (`benchmarks.speedgate`, 2026-12-02): `origin/main` at `44aaff8`, the
  branch merged with it, and `origin/main` again as the A/A twin, one
  database each from the same file. `core` 19.8 s to 20.0 s (twin 19.7
  s); every kind within 0.9 to 1.1 times but `many:clean`, 32.8 s to 41.7
  s on a machine the report calls busy; timed again alone, twice a side,
  34.6 s and 31.0 s against 31.0 s and 31.7 s: no difference. Memory 99
  MB at the peak, `TEXTS` moved on no input, threads equal.
- **Golden.** One row moves, `short/Abstyles/tail_1500`, to a wrong answer
  on that database only (`tests/harness_changes_floor.py`): the slice is
  the whole `Abstyles` text, which holds
  `Linux-man-pages-copyleft-2-para` whole, and the long-text database has
  no `Abstyles` row for the guard to see. On the whole List the input is
  `Abstyles`, exact. A text that is not on the List and holds a List text
  whole answers that List text: roadmap item 77 is the same family.
- **Pins moved.** `tests/test_several_texts.py` (prose three times the MIT
  text, then the text, answers `MIT`; the record below the threshold is
  shown on a guarded input), `tests/test_marker_floor.py` (two BSD texts:
  the first answers where it ranked first), `tests/test_whole_text_first.py`
  (`MIT` 0.9594 reads 1.0), `tests/test_template_texts.py` (a corpus built
  in memory has no variable parts, does not find a filled-in first text,
  and gives it no floor: no answer there, `BSD-3-Clause` with the stored
  codes).
- **Rejected.** Similarity measured on the span (two fields change their
  meaning); a floor only under 0.85 (a caller's threshold inside the
  library); a guard by position (a number fitted to the count); the floor
  inside `_rank_candidates` (`under_found` would then keep a named
  runner-up that scored above the text found).
- **Gates run 2026-12-02**, on the branch merged with `origin/main` at
  `44aaff8` (a clean merge, made in a scratch tree; the branch itself is
  the maintainer's to update). Full suite: the 14 failures of this
  machine, no other; `tools.golden`: as the golden. `tools.cli_matrix
  --check` in a scratch `uv` environment, on a copy of a database of List
  3.29.0: 1,467 runs, no new flag (a first run flagged three `update`
  cells only because the scratch tree held a packaged bundle an editable
  install has not). Windows: the job of PR 282 at `994c3a0`, under
  `test-all-os`, ran `pytest tests/` whole, 20,384 passed. The
  benchmark tests (`--run-benchmark -m benchmark`): 52 passed. One
  independent adversarial review of the diff was made (the points above;
  its other findings were loose wording and missing tests, both mended).
- **A lower floor on a corpus built in memory: accepted.** The speed
  gate's damage check differed on one case: the ISC text with another
  holder line scores 0.9977 on the stored codes and 0.9633 where a damaged
  database makes the corpus in memory, in each of the 9 kinds that do so
  (0.9503 on both before the floor). The answer is the same; the fit is
  not, as a corpus built in memory has no variable parts to leave out. The
  same cause gives the fallback fewer answers (above). Measured again on
  2026-12-02 on `229e032` (the same text with prose after it, and with the
  holder in its body: 0.9650 to 0.9882 against 0.9977, the answer, the
  similarity and `TEXTS` the same) and accepted by the maintainer for
  good: the state is rare, fails towards no answer, and `licenseid update`
  ends it. Giving the fallback the variable parts needs them in the rows:
  a column and a new build, worth it only beside another change of the
  shape. The `Damage` gate now passes such a case and counts it
  (`gates.scored_lower`: the same rows, a lower score only on a row that
  is not exact, the top still an answer), and `docs/how-it-works.md` says
  it.
- **Tests.** `tests/test_first_text_floor.py`: the rule on a made-up
  search, the fit the search gives, and through `detect()` and the CLI
  (the mdurl, sympy and pytype kinds, a notice, the guard, a GPL text
  with its warning, a line naming another licence, a text in the middle
  of a file, `exclude` and `only_common`, the terse, JSON and `is-spdx`
  outputs). Mutants: 21, 20 killed; the one left (`guarded` asked with
  the first text alone, not its same-text group) changes nothing while
  the texts of a group share one row of grams.
  `tests/test_first_text_declared.py` for the two mends: the lift on a
  made-up search (a declared member, a bare deprecated ID, equal scores,
  a row above the top, the tie window at 0.01), the fields a text has,
  the reviewer's lines before and after the MIT text, a text's own field,
  the bound of 30 words and of 256 values, the CLI's exit 1. Mutants:
  32, all killed. One independent adversarial review of the diff; its
  findings are the holes above and the wording of the docs.
  Gates for the two mends, 2026-12-02, on `origin/main` at `8be2d77`:
  the full suite alone (the 14 failures of this machine, the same on
  `main`, no other), `tools.golden` (as the golden: no row moved),
  `tools.cli_matrix --check` (1,467 runs, no new flag; a scratch
  environment made by hand, since `uv sync` needs the network).
