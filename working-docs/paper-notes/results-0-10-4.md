---
Created: 2026-12-23
Last-Modified: 2026-12-23
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results for 0.10.4: a choice of licences in prose

Release 0.10.4 was prepared on 2026-12-23 (PR #357, not yet tagged). It
holds PRs #353 to #356. Sources, unless another is named: `CHANGELOG.md`
(section `[0.10.4]`); `working-docs/design/tech-debt-roadmap.md` (roadmap)
items 91 and 92; the PR bodies (`gh api repos/bact/licenseid/pulls/N`);
the session transcript `7f1c72b5` (2026-12-21 to 2026-12-23, UTC). All
comparisons are List 3.29.0, answer bar 0.85, "base" is `main` at the time
of the PR.

## Sets used

| Set | Size | Source of the size |
| --- | ---: | --- |
| All real header blocks of the container | 3,019 | PR #354 body |
| Real header blocks with an SPDX tag | 474 | PR #353 body |
| Real licence files of the container | 1,013 | PR #354 body |
| Linux 6.12 comment blocks with an inner "Alternatively" | 403 | PR #354 body |
| PyPI licence values (`tests/fixtures/pypi_values_2026-10.tsv`) | 462 | the fixture's header |

The 403 Linux blocks were read from `linux-6.12.tar.xz` (cdn.kernel.org)
in the session, each with its SPDX tag as the truth; they are not kept.

## A choice stated beside its texts (PR #353)

A choice is read as one expression only by fixed shapes (a closed list of
templates): a phrase ("dual licensed", "a choice of one of two licenses",
"Alternatively"), the names after it, and as parties the texts the input
holds whole and the GNU licence the statement grants. Two parties answer
`X OR Y`; any doubt answers none, never one half.

| 474 tagged headers | base | PR #353 |
| --- | ---: | ---: |
| right | 176 | 197 |
| right but its variant | 87 | 87 |
| one half of a choice | 32 | 2 |
| wrong | 4 | 4 |
| none | 175 | 184 |

Weighted by how often each block occurs, right goes from 354 to 376. On
the 3,019 headers 33 answers moved, each a half becoming the whole choice
or none; on the 1,013 licence files 6 moved, of the same kind (roadmap
item 91).

## The kernel's dual BSD/GPL text (PR #354)

Linux's dual headers put the GPL offer inside the BSD text, between its
conditions and its disclaimer ("Alternatively, this software may be
distributed under the terms of the GNU General Public License ...").
Cutting that one paragraph lets the BSD text be found whole; the choice is
then judged on the input as written.

| 403 Linux 6.12 blocks | base | PR #354 |
| --- | ---: | ---: |
| `BSD-3-Clause OR GPL-2.0-or-later` | 0 | 255 |
| `BSD-3-Clause OR GPL-2.0-only` | 0 | 52 |
| `BSD-3-Clause-acpica OR GPL-2.0-only` | 0 | 18 |
| none | 392 | 67 |

The 11 blocks that answered before (7 of them `BSD-Source-alt-GPL`) keep
their answer. Of the answers that carry an SPDX tag, 4 match it; two
(`net/tipc/crypto.c`, `crypto.h`) are tagged `GPL-2.0` while their comment
offers BSD-3-Clause or GPL v2, and the answer follows the comment. On the
3,019 headers 4 moved, on the 1,013 licence files none. The 67 left give
none for a title ending in a stop, a GPL grant before the BSD text, or
`random.c`'s "this product" form (roadmap item 91).

## Words no reader reads (PR #355)

"version 3 or greater" ("or higher", "or above", "and later") answered
`GPL-3.0-only` by text, though the words grant more. Reading them as "or
later" in the one phrase reader was weighed and left: "or higher" is the
usual wording of a tool requirement ("Python 3.8 or higher"), and the
phrase reader serves `resolve()` too. The licence so granted gets no
answer instead. Counts: 0 of 3,019 headers, 5 of 1,013 licence files hold
such words (3 "or higher", 2 "or above"; 26 "or later"); no answer moved
in either set nor in the 403 Linux blocks. A review found that dropping
only that licence let a nearer text answer (the GPL-3.0 text answered
`AGPL-3.0-only`, 0.985): where it ranks first, the input now gets none.

## Negative results

- A GNU grant sentence in an input of 10 to 29 words with other words:
  no real input has the shape (0 of 3,019 headers, 0 of 1,013 files, 0 of
  462 PyPI values); not fixed (roadmap item 92).
- A full text beside a GNU choice notice: 0 of 1,013 files, 0 of 3,019
  headers; not fixed (item 92).
- dulwich's "Dulwich is dual-licensed under the Apache License, Version
  2.0 and the GNU General Public License ... version 2.0 or (at your
  option) any later version" (34 headers) still gives none: Apache-2.0 is
  named but its text is not held, and a name is no party; left for 0.10.5
  (item 91).
- "dual BSD/GPLv2" (7 Linux sound headers): "BSD" names no one BSD
  licence, so none is right.

## Gates

Each PR: full suite (23,404 to 23,441 passed), golden unchanged, mutation
check of each new rule, one or two independent review rounds; full CI on
Linux and Windows (`test-all-os`) before merge (PR bodies).
