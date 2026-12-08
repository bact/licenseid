---
Created: 2026-12-04
Last-Modified: 2026-12-08
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence families: name and steward

The plan of roadmap item 87 (`tech-debt-roadmap-reading.md`), revised on
2026-12-08. The first draft (2026-12-04 and 2026-12-05) was not committed.
Its decisions were not seen when PR #323 built `family_of()` and
`in_family()` from those of 2026-11-28, or when PR #331 left rows out by
count. On 2026-12-08 the maintainer confirmed that the decisions of
2026-12-04 and 2026-12-05 stand. This note records them, what the build
already holds, and what is still to do. What was built and why is in
[`licence-families.md`](../implementation/licence-families.md); the brief
is Pitloom's `licence-families-handoff.md`, written on 0.9.4.

## What a family is

Decided 2026-12-04: a family is a line of licences by **name lineage and
steward**. It holds the licences that a generic name covers and the ones
that the body publishing them adds. A family says nothing about
obligations. "BSD family" does not mean "attribution required" (`0BSD`
asks for none). A grouping by obligations (`Unlicense`, `CC0-1.0`, `0BSD`,
`MIT-0`, `WTFPL`) is another axis, not a family. If it is wanted, it
becomes a feature of its own, later. The docs of both functions say so.

Name lineage is read from the List. A licence is a member when its List
name, with white space folded, starts with one of the family's stems. A
stem is a prefix of List names, written in the row: `Apache License` for
the classifier `Apache Software License`, whose words the List does not
use.

The steward joins after the name (decided 2026-12-05). The name test
decides. A row with one steward may add a licence that this steward
publishes, if the licence's List name carries no stem of another family.
The row cites where the steward is read: the licence text, or the
steward's site.

- "Name or steward" was rejected. The Free Software Foundation (FSF)
  publishes the GPL, LGPL, AGPL and GFDL, so the GPL family would take in
  the LGPL.
- "Name and steward" was rejected. The BSD licences have no one steward
  (Berkeley, HP, LBNL, Systemics), so the row would be empty.

The rule adds `Python-2.0` and `Python-2.0.1` to `Python Software
Foundation License`. Both texts open "This License Agreement is between
the Python Software Foundation", and the List URLs of `Python-2.0.1` are on
python.org.

## Decisions

By the maintainer, 2026-11-28. Items marked 2026-12-04 were changed or
added then. All were confirmed on 2026-12-08.

1. **Name.** A family is named by its trove classifier (`BSD License`).
   Where no classifier names it (2026-12-04), the name is the prefix that
   the List names of its members share (`Creative Commons`). A name is
   never made up.
2. **Source.** Every family row has a source field (2026-12-04):
   `classifier` or `list-prefix`. The lists page shows it.
3. **Data.** The family table is ours, kept beside `TROVE_NAMES` and shown
   on the generated lists page. It is pinned to `TROVE_CLASSIFIERS_VERSION`
   and the List release. Each row holds its stems and a measured count of
   real packages. The count is evidence only: since 2026-12-04 it does not
   decide membership, the name does. The List has no family field.
4. **Many or none.** `family_of()` gives a tuple, empty for none. A GPL or
   LGPL version sits under the generic classifier and the versioned one.
5. **No classifier.** Creative Commons gets a row of ours (2026-12-04).
   Other families that no classifier names (EUPL, CeCILL) wait until a
   consumer shows packages that need them, with a count.
6. **Own classifier and lineage** (2026-12-04; replaces "own classifier
   only"). `CC0-1.0` is under its own classifier and `Creative Commons`.
   `0BSD` is under its own and `BSD License`. `MIT-0` is under its own
   only, because no row names a generic MIT family (`MIT License` states
   `MIT`).
7. **Scope.** `in_family()` and `family_of()` come first. `relation()`
   waits (item 79). With it wait how `-only`, `-or-later`, `AND` and `OR`
   map onto narrowing and widening, and how a narrowing is reported.
8. **Short names.** Free-text names (`BSD`, `Expat license`, `PSFL`) are
   not read: classifiers only.
9. **Input.** One licence: an ID, or its `-only`, `-or-later` or `+` form,
   read as that licence's family. An `AND` or `OR` expression gives
   `None`.

## What the build holds

PR #323 (merged, not released) built decisions 4, 7, 8 and 9, and
decision 1 for classifiers. These need no change:

- A family named by its classifier, in a tuple.
- No free-text names.
- `None` for an expression.
- The `-only`, `-or-later` and `+` forms read as the licence. An `-only`
  form is in no "or later" classifier; that pair waits for `relation()`.
- A classifier read as one licence (`stated` or `assumed`) is that
  licence's family.
- The three GNU classifiers whose version widens to a line have rows.

The build differs from this plan in five ways:

- **Membership.** The build types each member. Its source text on the
  lists page explains each exclusion by the licence's terms (`BSD-Protection`
  "no BSD clauses"). PR #331 then kept the open rows out because no package
  pairs them. Under decision 3 the name decides and the count is evidence
  only, so that ruling of 2026-12-08 is replaced.
- **Steward.** No row has a steward; `Python-2.0` is out.
- **Creative Commons.** No row of ours; no `source` field.
- **Order.** `family_of()` sorts by name. The first draft proposed the
  generic family first, then table order.
- **Docs.** No sentence says a family is not about obligations.

Nothing has been released, so the shape of the result may still change.

## Members on List 3.29.0

The name test, run on the List names of the test fixtures
(`tests/fixtures/license-list/spdx-license-ids.json`), keeps every member
of today's rows and adds the ones below.

| Family | Joins | By |
| --- | --- | --- |
| `BSD License` | `0BSD`, `BSD-Protection`, `BSD-Source-alt-GPL` | name: `BSD ...` |
| `Qt Public License (QPL)` | `QPL-1.0`, `QPL-1.0-INRIA-2004` | name: `Q Public License` |
| `Python License (CNRI Python License)` | `CNRI-Python` | name: `CNRI Python License` |
| `Python Software Foundation License` | `Python-2.0`, `Python-2.0.1` | steward |
| `Creative Commons` | 56 IDs, `CC0-1.0` and `CC-PDM-1.0` among them | name: `Creative Commons` |

`CC-PDM-1.0` is named `Creative    Commons Public Domain Mark ...` on the
List: white space is folded before the test.

The name test also keeps out the old false friends. `AMPAS` ("Academy of
Motion Picture Arts and Sciences BSD"), `FreeBSD-DOC`, `ClArtistic`
("Clarified Artistic License") and the AGPL ("GNU Affero ...") start with
no stem of the family they resemble. `Libpng` ("libpng License") and
`libpng-2.0` ("PNG Reference Library") start with no `zlib`. So of the
rows that PR #331 recorded, these stay out: `ClArtistic`, `Libpng`,
`libpng-2.0`, and `Python-2.0` under the CNRI classifier.

The name test alone would drop four members that the build holds; see the
first open question. It would also take in the seven deprecated GPL IDs
with an exception (`GPL-2.0-with-classpath-exception`); see the second.

## Open questions for the maintainer

1. **Four `BSD-` IDs whose List names put the steward first.** They are
   `BSD-3-Clause-HP` ("Hewlett-Packard BSD variant license"),
   `BSD-3-Clause-LBNL`, `BSD-Systemics` and `BSD-Systemics-W3Works`. The
   name test misses them; the build already holds them. Proposed: a second
   stem form, "`<steward>` BSD variant", which the List uses for these four
   only. The name still states the lineage.
2. **`WITH`.** Is `GPL-2.0-only WITH Classpath-exception-2.0` in the GPL
   family? Proposed: yes, because the exception adds a permission to that
   licence. The deprecated `GPL-2.0-with-classpath-exception` then follows
   it. The build gives `None`.
3. **Order.** Should the generic family come first (`GNU General Public
   License (GPL)` before `... v3 (GPLv3)`), or should `family_of()` stay
   sorted? This matters only to a caller that reads `[0]`. Proposed:
   generic first, because the first draft asked for it and the release has
   not shipped.
4. **Typed or derived members.** The first draft computes members from
   stems at `update` or at build. `trovefamilies` is pure and needs no
   database, which the build chose. Proposed: write stems and stewards in
   the rows. A tool generates the member tuples from the pinned List, as
   `tools.lists_page` writes `docs/lists.md`. A test fails when the List
   and the table differ, so a new List release shows its new members in
   review.

## Work items

In order. Each step is one pull request or part of one.

1. **Rename `variants.family_of`** (`src/licenseid/variants.py`), which
   names the licence a variant warning is about, to something like
   `warned_licence`. Then a reader cannot mix it with the public
   `licenseid.family_of`. No behaviour change.
2. **Rows by name and steward.** Give each row of `FAMILY_MEMBERS` its
   stems, steward and source. Generate the members (open question 4).
   Add `Creative Commons` with source `list-prefix`, and let `in_family()`
   take it as a family name. Apply the answers to open questions 1 to 3.
   Tests: Pitloom's 15 packages, one made-up row for each kind (name,
   second stem form, steward, list prefix, a false friend), and each row of
   the table above.
3. **Lists page.** A `Source` column (`classifier`, `list-prefix`), the
   stems and the steward with its citation. The PyPI counts are evidence
   in `tools/lists_page/evidence.py` and decide nothing. The text says a
   family is not about obligations.
4. **Docs.** In `docs/python-api.md`, "Licence families": the obligations
   sentence, `Creative Commons`, the steward, and the order.
5. **Records.** Mark "Left out, decided" in `licence-families.md` as
   replaced, and keep its count table as evidence. Write a CHANGELOG line
   under the open release (merged with [#323]). Send Pitloom a note that
   corrects the note of 2026-12-08, which says `0BSD` waits.

## Evidence

Sample of 2026-12-04: the top 5,000 PyPI projects by downloads
(`top-pypi-packages`), latest release, fetched with
`tools.pypi_licence_sample fetch`. That gave 4,999 records; one fetch
failed. `resolve()` on 0.10.1 read each `License-Expression` or short
`License` value. A count is of projects that carry the classifier and
state that answer. The 15,000-project count of 2026-12-08 is in
`licence-families.md`.

2,780 projects carry a `License ::` classifier. Many projects that state a
`License-Expression` dropped their classifiers (PEP 639), so the "beside"
counts are small next to the ID totals. For example, 298 projects state
`BSD-3-Clause`, and 102 of them carry `BSD License` beside it.

| Classifier | Projects | Answers stated beside it |
| --- | ---: | --- |
| `Apache Software License` | 841 | `Apache-2.0` 633, `Apache-2.0 OR MIT` 12, `MIT` 9, others 5 |
| `BSD License` | 407 | `BSD-3-Clause` 102, `BSD-2-Clause` 21, `MIT` 2, `ISC` 1, `Apache-2.0` 1 |
| `Other/Proprietary License` | 57 | `LicenseRef-NVIDIA-Proprietary` 10, others 9 |
| `Python Software Foundation License` | 30 | `PSF-2.0` 8, `python-ldap` 1 |
| `GNU Library or Lesser General Public License (LGPL)` | 21 | `LGPL-2.1-or-later`, `LGPL-2.1`, `LGPL-3.0`: 1 each |
| `Public Domain` | 16 | `Unlicense` 5, `WTFPL` 1, `MIT-0` 1 |
| `GNU General Public License (GPL)` | 6 | `GPL-3.0` 1 |
| `Zope Public License` | 3 | `ZPL-2.1` 3 |
| `Academic Free License (AFL)` | 2 | `MIT` 2 |

The `Public Domain` row shows the obligations axis in use: packages put
`Unlicense` and `MIT-0` there. Creative Commons licences are rare on PyPI:
`CC0-1.0` 14 projects (7 beside its own classifier), `CC-BY-4.0` and
`CC-BY-SA-4.0` 1 each. The family is wanted for other consumers, such as
model and data cards, whose counts are not in this repository.

## Seen for `relation()` later

Kept for item 79. Some disagreements are real:

- `MIT` beside `Apache Software License` (9 projects);
- `MIT`, `ISC` or `Apache-2.0` beside `BSD License` (4);
- `MIT` beside `Academic Free License (AFL)` (2).

An `OR` beside one family is common: `Apache-2.0 OR MIT` with `Apache
Software License` (12).
