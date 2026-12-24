---
Created: 2026-12-02
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# A floor for the first text (item 82)

Status (2026-12-24): current; built 2026-12-02, released in 0.10.1
(PRs #282 and #290). It was section 11 of
[whole-text-first.md](whole-text-first.md) until 2026-12-24 and is still
cited as that; `under_found` and the first-text rule it names are those of
sections 1 and 10 there and of [whole-texts.md](whole-texts.md), section 9.

Built 2026-12-02 on `main` at `c263849`; plan and the first counts in
`working-docs/implementation/first-text-answer-plan.md` (its section 5.3). Chosen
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
