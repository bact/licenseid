---
Created: 2026-12-24
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results for 0.10.5 and 0.10.6: fewer guesses, choices that are only named

0.10.5 was released on 2026-12-24 (`v0.10.5`, PR #391); its changes to the code
are in the PRs from #365 to #390. 0.10.6 was prepared the same day and holds
PRs #392 to #401 and #403. Sources, unless another is named: `CHANGELOG.md` (sections
`[0.10.5]` and `[0.10.6]`); the PR bodies (`gh api
repos/bact/licenseid/pulls/N`); `working-docs/design/tech-debt-roadmap.md`
(roadmap) items 91 and 92. All comparisons are List 3.29.0, answer bar 0.85,
"base" is `main` at the time of the PR.

## Sets used

| Set | Size | Source of the size |
| --- | ---: | --- |
| Real header blocks | 3,019 | PR #376 |
| Real licence files | 1,013 | PR #376 |
| Linux 6.12 comment blocks | 403 | PR #376 |
| Heads, middles and tails of List texts | 3,849 | PR #380 |
| Whole List texts, lightly edited | 1,665 | PR #380 |
| Real texts of all kinds | 21,432 | roadmap item 91 |

The 21,432 texts hold the 3,019 headers, READMEs, headers and licence files
of 2,193 PyPI, npm and crates.io packages, and Linux and GNU headers. They
are not kept in the repository.

## 0.10.5: no answer where two licences fit

- **A text beside another licence's text** (PR #376). An Apache-2.0 notice
  and then the whole BSD-3-Clause text (python-dateutil) answered
  `Apache-2.0`, half of what the file grants. Now none. 25 of 1,013 licence
  files moved to none, all Debian `copyright` files of several licences; 1 of
  3,019 headers; 0 of 403 Linux blocks.
- **A fragment that several licences hold** (PR #380). The end of the
  LGPL-2.1 text answered `LGPL-2.0-only` at 1.0: both texts hold the words,
  and the sort order picked. Now none, unless the input names its licence.

| Set | Inputs | Moved, all to none |
| --- | ---: | --- |
| Heads, middles, tails of List texts | 3,849 | 1,070 (729 wrong, 341 right) |
| Real headers, licence files, Linux blocks | 4,435 | 0 |
| Whole texts, lightly edited | 1,665 | 0 |

The 341 right answers lost were right by sort order only.

Over the whole release, 5,781 texts were read by 0.10.4 and 0.10.5: 425
answers moved, each explained by a changelog entry, and none to another
licence (PR #391).

## 0.10.5: speed

- RapidFuzz 4.0.1, on Python 3.11 and later: a short text that quotes a long
  licence takes 0.04 s, not 0.52 s; the slowest of 13 slices of 3,000
  characters 0.05 s, not 0.58 s. On 2,958 made-up inputs and 1,487 fixtures
  every licence was the same and one score moved (PR #383).
- Kept answers, on request: 0.4 ms for a text met again, 53 ms without; 399
  calls, equal answers and warnings (PR #381). 31 % of the licence files in
  the wheels of the top 5,000 PyPI projects repeat one seen before (roadmap
  item 76).
- 20,000 real files (173 MB, the Software Heritage License Dataset sample):
  412 s in one process, 121 s in four; `licenseid detect LICENSE` 0.15 to
  0.17 s over five calls. One round, Python 3.13, Apple M4 (PR #391;
  main `README.md`; the method: `benchmarks/README.md`). 0.10.6 was not timed on
  them.

## 0.10.6: a choice of licences that are only named

0.10.4 took as parties only texts that the input holds, so "Dual-licensed
under the MIT License and the Apache License, Version 2.0" gave none. PR #398
takes a name that `resolve()` reads whole as one List licence; PR #399 reads
the forms of a README: Markdown and HTML links, and Rust's "Licensed under
either of" list.

| 21,432 real texts | PR #398 | PR #399 |
| --- | ---: | ---: |
| now the right pair | 81 | 120 |
| of these, half of the pair before | 13 | 2 |
| of these, wrong before | 0 | 1 |
| half before, now none | 2 | 0 |
| made wrong | 0 | 0 |

- dulwich: 29 of 34 file headers answer `Apache-2.0 OR GPL-2.0-or-later`. The
  other 5 have another line before the statement.
- 379 READMEs of packages that declare an `OR` and speak of a licence: 140
  answer it, 21 before. The other 239 by the form near the statement: a link
  or a badge, 111; plain text, 59; a list, 54; HTML, 15.

## 0.10.6: a word inside a word

Patterns without word edges matched `License` in `Sublicense:` and `Setup` in
`Setupware License` (PR #400). The second made an LGPL-2.1 text a README and
its answer `-or-later`. None of the 292 real texts the patterns can affect
moved: the defect was real, and its measured frequency nil.

## 0.10.6: a licence that a text denies

"Not licensed under the MIT License" answered `MIT` at 1.0. PR #401 reads the
words back from a named licence to a denial ("not", "no longer") or a past
("originally", "Before 1.1, Foo was").

| 21,432 real texts | |
| --- | ---: |
| deny or date a licence they name | 109 |
| hold any such wording | 656 |
| of the 656, answers moved | 1 (wrong before, none now) |

The one is an npm package's `MIT`. Python's argparse text, read as a whole
text, also loses a wrong `Apache-2.0` for a licence of "before (and including)"
an old version. (Both were read in the lead session; no PR names them.)

What matters more is the first version of the rule. It passed the same 656
texts with the same one change, and it lost right answers in sentences a
README may well hold ("MIT License. The logo is not covered by the MIT
License."; "supports up to 100 users and is licensed under the MIT License"
in the second version). Three tests of older rules and an independent review
found them, in two rounds; the sample did not. A comparison on real texts
bounds how often a rule acts, not whether it is right where it does.

## Negative results and limits

- New wrong answers, found by the release review with made-up READMEs before
  the release: a choice stated for "This project" stood although a later
  paragraph ended it ("As of version 2.0, foo is licensed under the
  GPL-3.0-only"), where 0.10.5 answered the later licence. Now none (PR #403).
  None was seen in the 21,432 texts, of which 1,273 state a choice, so neither
  the harm nor the fix is measured on real text. Some ends are still missed
  (roadmap item 91).
- A denial after the name ("The MIT License no longer applies") still
  answers. A few rare sentences lose a right answer (roadmap item 92).
- "[MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE)" with no words of a
  choice before it, or with "Licensed under" only, gives none.
- A choice of a named licence and "the BSD License" gives none: the name is no
  one licence.

## Threats

- The 21,432 texts come from popular packages and one container; whether a
  moved answer is right was judged by the lead or an agent, not by a second
  person.
- READMEs were chosen by a declared `OR`, so 140 of 379 is no rate for all
  READMEs.

## Gates

0.10.5: three independent reviews of all since 0.10.4, golden unchanged but
for listed rows, CLI matrix clean on Python 3.10 and 3.14, the full benchmark
on `main` (PR #391). 0.10.6: a full CI run on Linux and Windows for each of
PRs #398 to #401 and #403 (the last four: 23,700, 23,739, 23,893 and 24,564
tests passed on Windows); one independent review of all since 0.10.5; 4,603 of
the texts read by 0.10.5 and 0.10.6: 37 answers moved, 36 to a choice of two
licences and one wrong answer to none.
