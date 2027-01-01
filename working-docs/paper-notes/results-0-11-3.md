---
Created: 2027-01-01
Last-Modified: 2027-01-01
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results: release 0.11.3

Release 0.11.3 (prepared 2027-01-01, PRs #427, #428, #429 and #431) against
0.11.2, on SPDX License List 3.29.0.

## Real texts

On 19,390 texts of under 60,000 characters (READMEs of crates.io, PyPI and npm
packages, licence files of a Linux system), 23 answers of `detect()` at 0.85 or
more changed: 16 from none and 7 from half of a choice, each to the choice of
two licences that the README states. 22 are crates, one is an npm package. No
answer was lost.

Pitloom's run on 9,447 other texts found what this sample did not: five files
whose first line gives the other names of one licence ("New or Revised or
3-Clause BSD", as IPython's) lost their answer, as the "or" read as a choice.
Names of one family with one version at most are no choice since. The first
rule for that read "MPL 2.0 or the GNU General Public License" as one licence;
a review found it. The rule built knows the words of each name and takes any
other word for a choice: of 1,000 made-up choices 942 answer as before, and 58,
of 14 odd wordings, as 0.11.2 did.

## A template that does not fit its own text

- A List template has an `original` for each part that may vary. In PSF-2.0 the
  copyright notice of clause 2 lists the years to 2006, and the List text those
  to 2019. So the place of that part in the text is not found by its words.
- 212 such places stand in the List. To take the words between the matched words
  on both sides would settle 191 of them, but lets terms pass as names. The rule
  built takes only copyright notices and holders: 20 places in 11 licences
  (PR #431).
- The effect is on a user who compares a renamed copy: matplotlib's own name in
  PSF-2.0 read as changed terms.

## A tag deep in a file speaks for a part

Of 101 files of 7,500 words or more with an `SPDX-License-Identifier` tag, 92
have it within the first 186 words. Deeper, it is the tag of a bundled part:
matplotlib's `LICENSE` answered `OFL-1.1`. With such a tag only ignored, other
readers took its place and answered another part, so the file gives no answer
(PR #429).

## Limits and threats

- The samples are of packages at hand, not a random draw. The Commons Clause
  stands in none of 20,516 real files, so that rule (PR #427) is tested on
  made-up inputs only.
- Green tests, and no answer moved of 19,390 real files, did not show three
  regressions of the release candidate. Pitloom, a user of the library, found
  them by running its own texts and changed texts on it (PR #432).
- The fix of one of them passed two reviews, yet lost the licence of Scintilla,
  an HPND text without a sentence that may be left out. Pitloom found that too,
  and the fix was taken back. The reviews had changed whole texts only.
- Two reviews of PR #431 each found a fault that the author's tests passed: a
  restriction in a paragraph of its own was taken for a name in BSD-4-Clause, and
  after the fix in MIT-CMU. A sweep over every List text found the second.
