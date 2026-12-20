---
Created: 2026-12-20
Last-Modified: 2026-12-20
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results for 0.10.2 and 0.10.3: notices, choices, exceptions

Release 0.10.2 was tagged on 2026-12-10 (`v0.10.2`, merge `862ac50` of
PR #335; PRs #312 to #335, 97 commits that are not merges). Release 0.10.3 was
not tagged on 2026-12-20: its changes are PRs #336 to #346 (53 commits that
are not merges, `v0.10.2..origin/main` at `dfe152e`), listed under
`[Unreleased]` in `CHANGELOG.md`, with the docs pass PR #347 still open.

Sources, unless another is named: `CHANGELOG.md` (sections `[Unreleased]`
and `[0.10.2]`);
`working-docs/implementation/tech-debt-resolved-0-10.md` (cited below as
TDR-10, with line numbers) and `tech-debt-resolved-0-10-3.md` (TDR-103);
`working-docs/design/tech-debt-roadmap.md` (roadmap) items 91 and 92; the PR
bodies (`gh api repos/bact/licenseid/pulls/N`); the session transcript
`7f1c72b5` (2026-11-30 to 2026-12-20, cited `[7f1c72b5 timestamp]`, UTC).
All comparisons are List 3.29.0, answer bar 0.85, and, unless said, "base"
is `main` at the time of the PR, not the last tag.

## Sets used

The same few sets recur. None is in the repository except the golden, the
fixtures and the PyPI values; the others were built in the session's
container and are not kept.

| Set | Size | Source of the size |
| --- | ---: | --- |
| The List's standard licence headers, as given and cut | 79 | TDR-10:327 |
| Real header blocks with an SPDX tag | 304, later 474 | TDR-10:329, TDR-103:86 |
| All real header blocks of the container | 3,019 | TDR-10:598 |
| GNU notices with the version in words | 514 | TDR-10:330 |
| Distinct real GNU notice blocks | 791 | TDR-103:87 |
| Files naming a GNU licence in full ("prose") | 101 | TDR-103:88 |
| Files of the container that name the MPL | 1,117, later 1,113 | TDR-10:377, 471 |
| Distinct MPL notice windows | 704 | TDR-10:377 |
| PyPI licence values | 462 | TDR-103:89 |
| sbomminbench declared values (private) | 199 | TDR-10:601 |
| sbomminbench licence files (private) | 1,704 of 1,762 archives | TDR-10:602 |
| Licence files for the exception count | 4,539 | TDR-10:252 |
| Fixture files | 1,475 | TDR-103:274 |
| Licence files of installed packages | 232 | TDR-103:287 |
| List texts | 708 licences, 86 exceptions | TDR-103:171 |

Only counts from the private sbomminbench sets are given here.

## 0.10.2: what changed in detection

### A GNU notice answers the version it grants (PR #317, item 86)

A text match of a GNU licence that no GNU notice of the input grants is held
back, so the notice's reading answers; the notice reader also reads across
the comment marks of a wrapped line (TDR-10:310-345).

| Set | Base: right, wrong, none | Branch |
| --- | --- | --- |
| The 79 List headers as given | 47, 17, 15 | 49, 15, 15 |
| The 79 cut | 43, 21, 15 | 45, 18, 16 |
| Real blocks with an SPDX tag (304) | 77, 16, 211 | 122, 3, 179 |
| GNU notices, version in words (514) | 488, 7, 19 | 509, 2, 3 |

An adversarial review found two right answers lost by a misread grant (the
GPL appendix's "Gnomovision version 69"; Affero's `AGPL-1.0` read as GNU's),
both fixed before merge; no answer moved from right (TDR-10:336-344).

### An MPL notice (PR #320, item 69)

After twelve review rounds the reader was cut to its core (2026-12-07):
an MPL notice answers only when it is the whole input with lines a notice
header carries; Exhibit B answers `MPL-2.0-no-copyleft-exception`; an MPL
notice beside another licence's notice or text gives no answer in any tier
(TDR-10:551-578). `mplblock` went from 413 lines to 105 (TDR-10:562).

- Against `main`, the corpus moves only to no answer, all half answers: 21
  of 704 windows and 17 of 1,113 files (TDR-10:566-567); the thirteenth
  review, of the cut, removed three more half answers (TDR-10:577-578).
- certifi's `LICENSE`, the reason the reader was asked for, gives no answer
  in the cut, as on `main`; Pitloom was told to read the declared licence
  (TDR-10:564-565).
- Cost: about 1 ms of a `detect()` call of about 200 ms; 150 corpus files
  took 203.5 and 205.5 ms each on `main`, 193.9 and 190.0 ms on the branch
  before the cut [7f1c72b5 2026-12-07T22:12:50Z].

### Short GNU notices (PRs #319 and #322, items 73 and 47)

PR #322: a short input (under 30 words) that is one GNU notice and nothing
else gets that notice's candidate (`gplheaders.sole_grant`). A first
version read any GNU grant and answered 9 of 30 made-up values wrongly
(TDR-10:635-639).

| Set | Moved | Right |
| --- | ---: | ---: |
| PyPI values (462) | 4, from no answer | 4 |
| sbomminbench declared values (199) | 1, from no answer | 1 |
| Real header blocks under 40 words (374) | 0 | - |
| Made-up values (30) | 1, from no answer | 1 |
| Item 47's GNU cases (15) | 8, from no answer | 8 |

Source: TDR-10:646-652. In the release, only the "or later" grant of a short
notice answers: the "-only" part depended on PR #319, reverted below
(commit `9d03888`; `CHANGELOG.md` 0.10.2).

### Licence exceptions in a file (PRs #325 to #327, item 70)

The database (build 12) keeps the text of each of the 86 exceptions;
`detect` lists the exceptions whose whole text the input holds
(`EXCEPTIONS`); a licence text with an exception text at most 10 words from
it gives no answer, `REASON=exception text` (TDR-10:237-264).

- Measured before the refusal on 4,539 licence files (a private
  benchmark's packages and the 1,000 most downloaded PyPI projects): 12
  answers move, all `Apache-2.0` beside `LLVM-exception`, none of them
  right (TDR-10:252-255).
- Left open: an edited licence text that is not found whole keeps its
  answer beside an exception text (25 of 413 in a sweep of edited List
  texts, none in the corpus); answering `WITH` when the exception follows
  with no gap (12 of 12 right in the corpus) stays rejected until a need is
  measured (TDR-10:259-263).

### Licence families (PRs #323, #331 to #334, items 79 and 87)

`family_of()` and `in_family()`: a family is named by its trove classifier;
members are typed by hand, by List name stem and steward, with a package
count as evidence only (TDR-10:209-235). No accuracy figure applies.

## Negative result: the "-only" score, reverted before 0.10.2

PR #319 raised a GNU notice without "or later" from 0.88 to 0.90, so its
floor (0.95 times the score) went from 0.836 to 0.855, over the 0.85 bar
(TDR-10:580-614; PR #319 body).

- Its measurement: 79 headers as given 49 to 51 right, cut 45 to 47;
  tagged blocks (304) 122 to 150; GNU notices (514) 509 to 510; no answer
  moved from right and no wrong one was added; of 3,019 real blocks 43 went
  from no answer to one, all right but cairo's 9 halves of a dual notice;
  sbomminbench: none of 199 values moved, one of 1,704 licence files moved,
  to the right answer (PR #319 body; TDR-10:589-607).
- The release-candidate review of 2026-12-10 found that the notice reader
  paired any GNU name with any version number within 1,000 characters, so
  prose answered: "This file is NOT licensed under the GNU General Public
  License ... tested with Python version 3" gave `GPL-3.0-only` 0.855; an
  MIT README naming the GPL, then "install CMake version 3", 0.874; an FAQ,
  0.855; v0.10.1 gives none for each. Fifteen exception texts alone
  answered the licence they amend (`Qt-LGPL-exception-1.1` gave
  `LGPL-2.1-only`) [7f1c72b5 2026-12-10T06:50:35Z]; TDR-103:18-21, 98-99.
- Cause in the method: #319 was measured on licence header blocks only,
  never on prose that merely names the GPL [7f1c72b5 2026-12-10T06:50:35Z].
- Decision: revert the score for 0.10.2 and fix properly in 0.10.3 (see
  the session file). The revert, commit `9d03888`, changed one line of
  `markers._header_score` and ten tests that pinned 0.855; all 22,446 tests
  passed and the golden sets matched [7f1c72b5 2026-12-10T07:10:17Z].
- The release notes listed two known issues: a short GNU notice offering
  another licence may answer `-only`; a GNU notice without "or later"
  gives no answer [7f1c72b5 2026-12-10T07:15:57Z].

A rule measured only on the inputs it was written for had again not been
measured (compare `results-0-10.md`, negative result 1).

## 0.10.2 gates (lighter pass)

On the candidate, before the revert [7f1c72b5 2026-12-10T06:39:00Z]: full
suite on Python 3.10 22,446 passed, on 3.14 22,448; benchmarks with the
accuracy layers 52 passed; docs tests 283; sdist and wheel carry the pinned
3.29.0 bundle. `tools.cli_matrix` was not run: it refuses root and the
container could not create a user. The maintainer's run on macOS flagged 532
cells, none fixed; the lead suspected one setup cause (an old database or an
old installed licenseid), and the triage was still open on 2026-12-17
[7f1c72b5 2026-12-10T07:10:17Z, 2026-12-17T07:55:23Z]. No speed gate run
is recorded.

## 0.10.3: what changed in detection

### "-only" from a grant sentence (PR #338, item 89)

An "-only" grant scores 0.90 only where one sentence grants the licence to
the text, with only known words between name and version and after the
version, and nothing in the input doubting it (TDR-103:16-75). Measured on
`main` and the branch:

| Set | Base | Branch |
| --- | --- | --- |
| Real header blocks with an SPDX tag (474): right / wrong | 236 / 38 | 261 / 38 |
| GNU notice blocks (791): answered | 665 | 669 |
| Files naming a GNU licence in full (101): answered | 86 | 94 |
| PyPI licence values (462): answered | | 3 more |
| The List's 86 exceptions alone: answered | 3 | 3 |

Source: TDR-103:82-90. The PR body gives the 304 tagged blocks as 122 / 3 to
150 / 3, the same as #319's gain (PR #338 body). Every moved answer was read
by hand; the 15 exceptions that answered under #319 give none; the prose of
the 0.10.2 review gives none (TDR-103:92-108). Golden: two mixed-content
READMEs and four short values go from 0.836 to 0.855 (TDR-103:120-122).

Known risks, recorded: the notice's "it" is not read, so a notice quoted for
a dependency reads as the input's; an "or later" past 1,000 characters is
not seen (TDR-103:77-80).

### No half of a choice answers (PRs #340, #342, #343, #346; item 88)

A GNU notice or a name that is one half of a choice ("LGPL version 2.1 or
the Mozilla Public License version 1.1") answered that half; now no tier
answers (TDR-103:124-158). Measured base (item 89's branch) against branch
(TDR-103:163-172):

| Set | Moved |
| --- | --- |
| PyPI licence values (462) | none |
| Files naming a GNU licence in full (101) | one "dual-license model" file, `GPL-2.0-or-later` to none |
| GNU notice blocks (791) | none |
| Real header blocks with an SPDX tag (474) | none |
| List texts (708 licences, 86 exceptions) | none |
| Golden | none |

The follow-ups (#342, #343, #346) moved none of these sets either
(TDR-103:234-241, 257-259, 337-339). The effect is on made-up and reviewed
inputs, not on the corpus: the reviewer of the last #340 round noted that
the 791 blocks are mostly glibc headers, "weak evidence about other kinds
of notice" [7f1c72b5 2026-12-16T12:10:20Z].

### Popularity only through the score (PR #344, item 78)

The popularity term (`log10(max(1, n)) * 0.0001`) now comes after a
marker's floor, so the ranking step for popularity is gone. On the 1,475
fixture files with popularity on: no answer and no order moves; 44 floored
scores rise by at most 0.0007; the golden does not move (TDR-103:261-275).

### The CLI reads a file with its name (PR #345, item 78)

`detect <file>` and `is-*` now pass the file's name, as
`detect(file_path=...)` does. One public `LICENSE` file (an Apache-2.0
notice above the BSD-3-Clause text) answered `Apache-2.0` 0.9187 through the
CLI and nothing through the API; now nothing in both. On the 1,475 fixtures
the two paths answer alike; on 232 licence files of installed packages only
that file moves; seven others keep their answer a little lower
(TDR-103:277-290).

The pre-release review then found the name rule itself wrong (any
`LICENSE*` or `COPYING*` name turned off the grant and "only" readers), and
its fix a regression (the "How to Apply" notice inside a full GNU text);
both are told in `ai-sessions-0-10-2-3.md`. After both fixes: on 1,406
fixture inputs read as `COPYING`, 3 differ from the text alone, against 15
with the bare name rule (TDR-103:300-303); in the reviewer's set of about
3,300 cases, 55 answers differ from `main`, down from 115, mostly real
notices that now keep their stated grant [7f1c72b5 2026-12-17T16:34:42Z].

### Smaller fixes

- `REASON=several texts`, not `no match`, where no candidate stands and the
  input holds a text (TDR-103:204-212).
- `in_family()` gives `None` for a variant that shares its licence's text
  (`MPL-2.0-no-copyleft-exception` against MPL 2.0), where it gave a false
  `False` (TDR-103:213-219).
- "GPL v3 compatible" no longer drops the licence beside it; a choice after
  "v3 or later" is read (TDR-103:324-335).
- `LicenseDatabase` closes the connection of an in-memory database; about
  1,600 `ResourceWarning`s in the suite came from it (TDR-10:714-745).

## Negative result: the tie nudge stays

Roadmap item 91 listed a case where a text match under the bar (0.8145)
answered `GPL-3.0-or-later` at 0.874, blamed on the tie nudge
(`ranking.TIE_NUDGE` 0.005 in a window of 0.01). The change tried: keep the
preferred twin's score and lower only the other. Two tests of
`tests/test_filter_bar.py` and two of `tests/test_match_ordering.py`
failed: with `exclude=["AGPL-1.0-only"]`, the lone `AGPL-1.0-or-later` tied
`GPL-2.0-only` at 1.0 and won by ID, though the input grants nothing
[7f1c72b5 2026-12-17T14:29:41Z, 2026-12-17T14:29:47Z]. The lift was the
marker's confidence floor (0.92 times 0.95, 0.874), not the nudge; on the
1,475 fixtures the nudge never lifts a score over 0.85. The change was
reverted; the nudge stays (TDR-103:317-322; roadmap item 91, line 422)
[7f1c72b5 2026-12-17T14:53:59Z].

## Negative result: a fix dropped as unneeded

A branch from 2026-12-07 (two commits, never a PR) refused a GNU notice
that offers another licence. Rechecked on 2026-12-10 against `main`, it
changed none of 791 real GNU notice blocks (677 answered on both): the
real cairo files were already right through PR #320. It moved one short
isolated sentence and missed similar ones ("or the MIT License"), for 34
lines of regex rules; its write-up described the base of 2026-12-07. It was
dropped and the case went to the roadmap (later item 88)
[7f1c72b5 2026-12-10T05:26:55Z, 2026-12-10T06:06:24Z].

## 0.10.3 gates (pre-release review, lighter pass)

On PR #345's tip, before the name-rule fix: the full suite with every
benchmark and accuracy layer 22,837 passed, none failed (26 minutes, run
alone); Python 3.14 22,787 passed; golden 8 of 8; CLI matrix 1,325
executions, nothing flagged [7f1c72b5 2026-12-17T15:29:55Z,
2026-12-17T15:31:56Z, 2026-12-17T16:12:23Z]. After the fix: full suite
22,803 passed; CLI matrix again 1,325 executions, nothing flagged; full CI
with `test-all-os` passed on #345 and #346 [7f1c72b5 2026-12-17T16:37:44Z,
2026-12-18T11:12:03Z]. The final gates after PR #347 were not run on
2026-12-20. No speed gate run is recorded.

## Decided: no answer for a text beside a choice notice

A whole input with the MIT text and a GNU notice "version 2, or the MIT
License" gives no answer (`REASON=several texts`, `TEXTS=MIT`); a loose
sentence offering the choice elsewhere still answers `MIT` 1.0. Kept on
2026-12-20: answering the text found would drop the other half. Next
release: answer the whole choice (`MIT OR GPL-2.0-only`) once a reader of a
choice exists, after counting real files (roadmap item 92, line 470)
[7f1c72b5 2026-12-20T02:53:17Z, 2026-12-20T02:56:39Z]. The number of real
files with this shape is not recorded.

## Threats to validity

- **Base is `main`, not the tag.** Each PR compares with `main` of its day;
  the release gates compare tests and golden, not answers, with the last
  tag. No table above compares 0.10.3 with v0.10.2 on one set as a whole.
- **One container's corpus.** The header blocks, GNU notices and MPL files
  are files of the session's container (kernel, Debian, glibc, LibreOffice
  heavy); its size moved (1,117 to 1,113 MPL files) as the container was
  rebuilt (TDR-10:377, 471) [7f1c72b5 2026-12-16T12:10:20Z].
- **Two block sets give two figures.** Item 89's gain reads 122 / 3 to
  150 / 3 on 304 tagged blocks (PR #338 body) and 236 / 38 to 261 / 38 on
  474 (TDR-103:86); the later docs review replaced the first figure in
  `licence-headers-evidence.md` as coming from reverted work
  [7f1c72b5 2026-12-20T03:05:05Z]. Which set is meant must be named.
- **Truth by hand.** "Right" in the moved answers was judged by the lead
  reading each one; there is no second rater.
- **Made-up inputs.** Most findings of the reviews are inputs the reviewers
  wrote; they show what a rule reads, not how often real files hold it.
- **Private data.** The sbomminbench and exception counts include private
  packages; only totals are cited.
- **No speed measured** for either release beyond the benchmark bounds and
  the 1 ms cost of the MPL reader.
- **CLI matrix on macOS.** The 532 flags of the maintainer's run for 0.10.2
  were not explained in the sources read.
