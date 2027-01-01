---
Created: 2026-12-29
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Compare a text with one licence

`LicenseDetector.compare(text, license_id)` lists every difference in words
between a text and the List text of one licence. A caller (Pitloom's check
for altered licence texts) uses it after `detect()`. The user page is
`docs/compare.md`.

It states facts. Whether a difference matters is the caller's to judge, so
there is no score and no verdict, and `detect()` does not change.

## The result

`TextComparison` and `TextRun` (`comparetypes`) hold the keys.

| `status` | Meaning |
| --- | --- |
| `compared` | `runs` is a list; an empty one means no difference |
| `too long` | over 400,000 characters or 50,000 words |
| `limit reached` | the search met a limit of `textlocate` |
| `not located` | under half of the terms, or changes all over: not "not altered" |
| `no text` | the database has no text of this licence |

`runs` is `None` for every status but `compared`.

| `place` | Where the run stands |
| --- | --- |
| `before`, `after` | outside the terms; an optional title or appendix is no term, but the disclaimer of HPND is (`textruns._Places.in_last_terms`), and words in it are `optional` |
| `inside` | in the terms |
| `optional` | in a part the template marks optional; it can hold terms (LGPL-3.0, HPND) |
| `variable` | in a replaceable part of the template |
| `unknown` | in the terms or an optional part: the database cannot say |

A `filled` run has two more facts: `accepted` (the template's pattern takes
these words) and `open` (the pattern takes any words, so a restriction can
hide there). A sentence beside a holder's name is in the same run as the name:
where the name ends cannot be told. Three cases are told, and the words are
an `added` run:

- a sentence beside the List's own words of the part, unchanged;
- the last paragraph, where it runs into the terms ("Copyright 2024 Foo", an
  empty line, "No permission is hereby granted");
- words in the place of a list mark (`1.`), for which the templates take any 20
  characters. Only another mark fills it, and it is never `open`.

A part at the very end of a text (15 texts: the name in BSD-2-Clause-Views, the
"software" of MIT) has no matched word after it. It ends where a sentence or a
comment ends with its line, or at an empty line (`textcompare.next_break`): not
at a full stop within the line ("J. Random Hacker"). Before that rule a new name
was `missing` and `added`, with the words behind the licence in the same run
(Pitloom's finding: 7 of 6,352 licence files). As before the rule:

- the List's own words, however they are wrapped;
- a name with no such end within 50 words (`NAME_WORDS`), and HTML;
- a name in a paragraph of its own (hdparm), which may be missing.

Only the gaps after the last matched word are read, each once: a pattern run
over every gap of the file was quadratic on a run of full stops (40 s for
80,000).

PSF-2.0 showed two faults, both found by Pitloom (matplotlib and mplfinance put
their own name in it):

- The template's notice in clause 2 lists the years to 2006, the List text those
  to 2019. Such words are still a part to replace where the words beside it
  match, its name starts with `copyright` and its pattern takes the List's words
  (`templatevars._between`, build 14). Eleven licences gained parts, none lost
  one (HPND-sell-variant, MIT-Modern-Variant, Parity). Of 6,307 licence files
  no answer of `detect()` changed; one more text was named, rightly.
- "made to Python", the mark `4.` and "PSF is" are side by side. The paragraph
  after the mark is of the last of them, not of the terms
  (`textruns._runs_on`), so the three are one `filled` run. So it is in
  BSD-4-Clause (clause 4), and where the empty line stands between two parts that
  each take their words (BSD-Attribution-HPND-disclaimer). With one paragraph
  more the run is cut there and the rest is `added`. A sentence put inside
  clause 4, before the name, is in the `filled` run: it is `open`, to be read.

A notice or name taken out of a part whose pattern is `.*` is a `filled` run with
no file words, accepted: the template allows it.

`copyright` says that a run stands in a copyright notice, as a bounded pattern
reads it. Only a `filled` run, or an added run `before`, `after` or `optional`
behind the last fixed term, can have it. The pattern takes up to 25 words of the
line, so such a run may hold a restriction ("Copyright 2024 Foo. Commercial use
is prohibited."): read its words.

An optional part left out is `omitted`, and so are ten or more words from its
start or end: many files cut the Apache-2.0 appendix. So a file of LGPL-3.0 cut
before section 15 of its GPL-3.0 has only an `omitted` run. Words gone from a
part that the file keeps are `missing` or `replaced` (`textruns._left_out`):
matched words of the part on both sides, or under ten words at one of its ends;
the title, the first 8 words, may be shortened. Before that rule a "not" gone
from LGPL-3.0 (115 of 130 such words) or HPND (6 of 7) looked like a title left
out. Words added in the place of an omitted part are an `added` run, never
`replaced`: they may be a new term.

## Rules

- The runs rebuild the file: put each run in place of its licence words and the
  normalised file comes out. `tests/test_text_compare.py` checks it.
- `normalize.rewrites` is the one list of normalisation steps. `normalize_text`
  runs it, and `wordoffsets` runs it with positions.
- Of equal alignments, the one that starts at a sentence is taken
  (`textruns.settled`), so that an added sentence is one run.
- Under ten words of an optional part, with ten or more missing beside them, are
  no match but added words (`textruns.without_fragments`): "You may not use this
  file." also starts a sentence of the Apache-2.0 appendix. Longer ones match, and
  so do words of the title (the first 8 words). Of 6, 8, 10, 14 and 20 words,
  ten hides the fewest of about 1,700 added fragments (2%, none a restriction).
- Optional parts come from the templates. `update` stores them as word ranges
  (`optionalparts`; rows `textoptional` of `text_codes`, build 13). A same-text
  group has the parts that all its templates share.

## Limits

- `unknown` is left for stored codes that fail their check (the texts are then
  read from the rows, which hold no template) and for a licence with no usable
  template (none in the List).
- What normalisation folds is not seen: case, punctuation, list numbers and the
  listed spelling variants.
- A list mark is dropped only at the start of a line. Of 676 List texts of 40
  words or more wrapped again at 72 columns, 71 have a run `inside`, each one
  mark alone; the FSF's GPL-2.0 and GPL-3.0 files have one and two.
- A moved paragraph is `missing` and `added`.
- A file that holds a licence twice is compared at its best copy.
- HTML has no positions: `start`, `end` and `file_text` are `None`. Only the
  tags of HTML are dropped (`htmltags`): words in `<...>` and comments are
  shown. Attributes and the content of `<script>` and `<style>` are not.
- Edits spread evenly over a text defeat the search. With 20% of the words
  replaced at random, a quarter to a third of MIT, BSD-3-Clause and ISC copies
  are `not located`; with 5 or 10%, none.
- Words on the line of the first or last term are `inside` ("No permission is
  hereby granted"). After a line break, and in HTML, they are `before` or
  `after`: a caller must read those runs too.
- A long clause (170 words) beside the copyright line of a short licence can be
  several runs.

## Measurements

On the 3.29.0 List, one process:

- All 708 texts compared with themselves: no run.
- Optional words of all 708 texts are known: those of the templates, word by
  word.
- Deriving them from the stored core instead, with no new build, left 308 texts
  unknown (Zlib, 0BSD and OFL-1.1 among them). In Pitloom's run on 3,370 real
  files, 11 harmless Zlib files were flagged for that reason.
- The new build: 24 KB more (18.0 MB), `update` 0.5 s longer (6.0 s).
- 11 licences, 1,043 edits (words flipped, sentences dropped or added): every
  edit is seen but one that drops only a decorative box. Of 588 added
  sentences, 9 are split into several runs, all of them the Commons Clause.
- Pitloom's run on 3,407 real licence files: 3,383 compared, 24 `not located`
  (all right), no `unknown`; median 1.4 ms, 99th percentile 13 ms. Of 642 edits
  inside the terms, made without knowing the rules, its own rule with these
  runs misses 1; with its own aligner, 30. No fault was left on our side.
- 835 licence texts of a Debian machine: of the runs in an optional part, 211 are
  `omitted` and about 50 a real difference (GPL-2.0 has "a brief idea", the List
  "an idea") or the text of a neighbour licence.
- 771 comparisons on licence files of a Debian machine (copyright files,
  Python packages): the runs rebuild each file.
- Time: 1.3 ms for MIT, 9 ms for Apache-2.0, 29 ms for GPL-3.0, 0.2 s for a file
  of 246,000 characters.
