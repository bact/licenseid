---
Created: 2026-12-03
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence headers in real files: evidence for item 71

Status (2026-12-24): a dated measurement, kept as measured; "Since" at the
end says what was built from it (items 86 and 89). Item 71 itself is open
and waits on step 2 of item 93.

Item 71 of [`tech-debt-roadmap.md`](tech-debt-roadmap.md) asks whether to
store the List's standard licence headers as texts, and says to measure real
source-file headers first: the 79 clean headers are not what files hold. This
note is that measurement, on `main` at 0.10.1 (`28c4171`), List 3.29.0,
2026-12-03. Nothing was built.

## Method

- **The List's headers.** `standardLicenseHeader` of each licence in use, read
  from `json/details/<ID>.json` of the `license-list-data` tag `v3.29.0`: 79
  headers of 708 licences, as item 71 counts.
- **Real headers.** The first comment block of each source file (Python,
  shell, Perl, Ruby with `#`; C, C++, Java, JavaScript, Go, Rust and others
  with `//` and `/* */`) under the Python installations, `/usr/include`,
  the npm cache and `/opt` of the development container, kept where it says
  "licence" or "license" and has 20 words or more: 22,548 files, 3,019
  distinct blocks (the same words are one block). An SPDX tag line is taken
  out of the block, and its value kept as the truth.
- **Holds a List header.** A block holds a List header when it holds 80
  percent or more of the header's word 3-grams, the header cut as the
  benchmark's headers set cuts it (`benchmarks/speedgate/sets_headers.py`).
- **Today's answer.** `detect(text=block)`, the top row at a score of 0.85 or
  more (the CLI's answer bar); else no answer. Right means the licence of the
  truth, its `-only` or `-or-later` form aside.
- **A header lookup.** A stand-in for item 71's idea: the List header the
  block holds most, the near ones (within 0.05) narrowed to those whose
  version numbers the block writes, no answer where they name two licences.

The scripts ran in a scratch directory and are not in the repository; the
steps above are what they did.

## What real files hold

Of the 3,019 distinct blocks, 1,477 (13,023 files) hold a List header, nearly
all of two kinds:

| List header | Files |
| --- | --- |
| `Apache-2.0` | 11,432 |
| the GNU family (`GPL`, `LGPL`) | about 1,590 |
| `MPL-2.0` | 2 |
| any other of the 79 | 0 |

The other 76 headers are not in these files. The corpus is one Debian
container, so it leans to Python, the C library and the Linux kernel's
user-space headers.

## Today's answers

- **Apache-2.0 header** (269 distinct, 11,425 files): all right.
- **GNU notices** whose words state one family and one version (514
  distinct, 741 files): 488 right, 7 wrong, 19 no answer (630, 9 and 102
  files). The words of the 542 others name two versions or two families;
  they are left out, as nothing here settles their truth.
- **MPL-2.0 header** (2 files: `unohelper.py` and one of `lark`): no answer,
  as certifi's `LICENSE` of item 69 gets none.
- **Blocks with an SPDX tag**, the tag as truth (304 distinct): 77 right, 16
  wrong, 211 no answer. Of the 36 of them that hold a List header: 26 right,
  10 wrong.

All 16 wrong answers are GNU notices of the Linux kernel's user-space
headers. Fifteen state their version, and a text with another version wins:

| Tag (truth) | Answer | Score | Headers |
| --- | --- | --- | --- |
| GPL 2.0, or 2.0 or later | `GPL-1.0-only` | 0.88 to 0.95 | 7 |
| GPL 2.0 or later | `LGPL-2.0-or-later`, `LGPL-2.1-or-later` | 0.87 to 0.90 | 6 |
| GPL 2.0 | `AGPL-3.0-only` | 0.89 | 1 |
| LGPL 2.1 or later | `GPL-2.0-only` | 0.89 | 1 |
| GPL 1.0 or later (no version in the words) | `GPL-2.0-only` | 0.90 | 1 |

`/usr/include/linux/ptp_clock.h` shows how. Its notice alone answers
`GPL-2.0-or-later`. Adding the paragraph "You should have received a copy
... write to the Free Software Foundation, Inc., 675 Mass Ave" turns the
answer to `GPL-1.0-only` at 0.949: that paragraph is word for word the one
in GPL-1.0's own text, whose notice differs from this one only in its
number. The near tie item 71 saw on the 79 clean headers (GFDL versions,
`LGPL-2.0` and `LGPL-2.1`) is the same.

## A header lookup would gain little

On the 36 tagged blocks that hold a List header, the lookup answers 20 right
and 6 wrong. Without the version check it answers 5 right and 6 wrong. GNU
headers of different versions share most of their words, so the words
alone pick a version at random: by 3-grams, kernel notices of GPL version 2
hold the GPL-3.0 and GPL-1.0 headers. Of today's 16 wrong answers, the
lookup puts 2 right.

The two kinds that real files hold are already answered (Apache-2.0) or
answered but for the version (GNU). A stored header text does not decide a
version either: the words that differ are the numbers.

## What this suggests

1. **A text answer must not contradict the licence a notice grants.** Where
   the input grants a version of a licence (`grantsubject.grants`: "the GNU
   General Public License ... either version 2 of the License"), a text of
   another version or another family (GPL-1.0, an LGPL, the AGPL) is no
   answer, or ranks below the one granted. This is item 86 of the roadmap. It
   would settle the 15 wrong answers above that state a version, and maybe
   the GFDL and LGPL near ties of the 79 clean headers.
2. **Item 71 waits for item 86.** Measure the 79 headers again after it. On
   these files a stored header adds the MPL-2.0 header (item 69) and little
   else.
3. **Item 69** (the MPL-2.0 header) is one header: two source files here,
   and certifi's `LICENSE`. A reader of the MPL notice, as the GNU notices
   have, may cost less than a store of all 79 headers.

## Since

Item 86 (2026-12-03) built suggestion 1, and read notices across comment
marks: 122 of the 304 tagged blocks right, 3 wrong
([`tech-debt-resolved-0-10.md`](../implementation/tech-debt-resolved-0-10.md)).
Item 89 (2026-12-16) answers a notice's "-only" grant where a grant sentence
states it: of the 304 tagged blocks, 150 right, 3 wrong; of the 474 of the
larger set, 261 right (236 before), 38 not right
([`tech-debt-resolved-0-10-3.md`](../implementation/tech-debt-resolved-0-10-3.md)).
On 2026-12-21 the same blocks were read with ScanCode's rules and the List's
header templates: exact rule matches 331 of the 474 right, 11 not right
(licenseid 261 and 38); read exactly, the templates hold 41 of the 1,203
blocks whose most-held header is a GNU one
([`results-scancode-rules.md`](../paper-notes/results-scancode-rules.md)).

## Limits

- One container: no Java, Go or Rust project trees beyond what `/opt` holds,
  and the GNU notices are mostly the kernel's and Debian's Python packages.
- Truth for untagged blocks is the version their words state, read by a
  simple pattern; blocks that state two versions were left out.
- The lookup is a stand-in: it does not reproduce how a stored header would
  rank against the texts in Tier 1 and Tier 2.
