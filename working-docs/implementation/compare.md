---
Created: 2026-12-29
Last-Modified: 2026-12-29
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Compare a text with one licence

`LicenseDetector.compare(text, license_id)` lists every difference in words
between a text and the List text of one licence. A caller (Pitloom's check
for altered licence texts) uses it after `detect()`. It is a prototype: the
names and keys may change until a release has it.

It states facts. Whether a difference matters is the caller's to judge, so
there is no score and no verdict, and `detect()` does not change.

## The result

`TextComparison` and `TextRun` (`comparetypes`) hold the keys.

| `status` | Meaning |
| --- | --- |
| `compared` | `runs` is a list; an empty one means no difference |
| `too long` | over 400,000 characters or 50,000 words |
| `limit reached` | the search met a limit of `textlocate` |
| `not located` | the text holds under half of the licence's words |
| `no text` | the database has no text of this licence |

`runs` is `None` for every status but `compared`.

| `place` | Where the run stands |
| --- | --- |
| `before`, `after` | outside the terms; an optional title or appendix is no term |
| `inside` | in the terms |
| `optional` | in a part the template marks optional |
| `variable` | in a replaceable part of the template |
| `unknown` | in a text whose optional parts we do not know |

A `filled` run has two more facts: `accepted` (the template's pattern takes
these words) and `open` (the pattern takes any words, so a restriction can
hide there). A sentence beside a holder's name is in the same run as the name:
where the name ends cannot be told. Two cases are told, and the words are an
`added` run:

- a sentence beside the List's own words of the part, unchanged;
- words in the place of a list mark (`1.`), for which the templates take any 20
  characters. Only another mark fills it, and it is never `open`.

`copyright` says that a run stands in a copyright notice, as a bounded pattern
reads it. It is never set where words of the licence are missing, but a filled
run may hold a restriction beside the name.

## Rules

- The runs rebuild the file: put each run in place of its licence words and the
  normalised file comes out. `tests/test_text_compare.py` checks it.
- `normalize.rewrites` is the one list of normalisation steps. `normalize_text`
  runs it, and `wordoffsets` runs it with positions.
- Of equal alignments, the one that starts at a sentence is taken
  (`textruns.settled`), so that an added sentence is one run.
- Optional parts are the words the stored core lacks, with the fewest cuts.

## Limits

- 42 texts have a core that is no word subsequence of the text, and 266 have no
  stored core. Their runs are `unknown`, never `inside`. For 250 of the 266 the
  template has no optional word; for 16 it has (Zlib, 0BSD and OFL-1.1 among
  them). Storing the ranges at `update` would settle all 308. It needs a new
  database build.
- What normalisation folds is not seen: case, punctuation, list numbers and the
  listed spelling variants.
- A moved paragraph is `missing` and `added`.
- A file that holds a licence twice is compared at its best copy.
- HTML has no positions: `start`, `end` and `file_text` are `None`.
- A long clause (170 words) beside the copyright line of a short licence can be
  several runs.

## Measurements

On the 3.29.0 List, one process:

- All 708 texts compared with themselves: no run.
- Optional words against the templates: 382 of 400 texts alike. The rest differ
  mostly by list numbers, which normalisation reads in one form only.
- 11 licences, 1,043 edits (words flipped, sentences dropped or added): every
  edit is seen but one that drops only a decorative box. Of 588 added
  sentences, 9 are split into several runs, all of them the Commons Clause.
- 771 comparisons on licence files of a Debian machine (copyright files,
  Python packages): the runs rebuild each file.
- Time: 1.3 ms for MIT, 9 ms for Apache-2.0, 29 ms for GPL-3.0, 0.2 s for a file
  of 246,000 characters.
