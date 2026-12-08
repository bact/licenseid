---
Created: 2026-12-04
Last-Modified: 2026-12-08
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence families: name and steward

The plan of roadmap item 87 (`tech-debt-roadmap-reading.md`). What is built
is in [`licence-families.md`](../implementation/licence-families.md); the
brief is Pitloom's `licence-families-handoff.md`.

## What a family is

A family is a line of licences by **name lineage and steward**. It says
nothing about obligations: "BSD family" does not mean "attribution
required" (`0BSD` asks for none). A grouping by obligations (`Unlicense`,
`CC0-1.0`, `0BSD`, `MIT-0`, `WTFPL`) is another axis, not a family. The
docs of both functions say so.

- **Name.** A licence is a member when its List name, with white space
  folded, starts with one of the family's stems. A stem is a prefix of List
  names, written in the row (`Apache License` for the classifier `Apache
  Software License`). The BSD row also takes the form "`<steward>` BSD
  variant", which the List uses for four IDs whose names put the steward
  first (`BSD-3-Clause-HP`, "Hewlett-Packard BSD variant license";
  `BSD-3-Clause-LBNL`; `BSD-Systemics`; `BSD-Systemics-W3Works`).
- **Steward.** A row with one steward may add a licence that this steward
  publishes, if the licence's List name carries no stem of another family.
  The row cites where the steward is read (the licence text or the
  steward's site). The name decides first: the Free Software Foundation
  publishes the GPL and the LGPL, and the BSD licences have no one steward.

## Decisions

1. **Name.** A family is named by its trove classifier (`BSD License`).
   Where no classifier names it, the name is the prefix that the List names
   of its members share (`Creative Commons`). A name is never made up.
2. **Source.** Every row has a source field, `classifier` or
   `list-prefix`, shown on the lists page.
3. **Data.** The table is ours, beside `TROVE_NAMES` and on the generated
   lists page, pinned to `TROVE_CLASSIFIERS_VERSION` and the List release.
   Each row holds its stems and a measured count of real packages. The
   name decides membership; the count is evidence only. Members are typed
   by hand, each checked against its List name: a stem test run by a tool
   is not accurate enough to write them.
4. **Many or none.** `family_of()` gives a tuple, empty for none. A GPL or
   LGPL version sits under the generic classifier and the versioned one.
5. **No classifier.** Creative Commons gets a row of ours. Other families
   that no classifier names (EUPL, CeCILL) wait until a consumer shows
   packages that need them.
6. **Own classifier and lineage.** `CC0-1.0` is under its own classifier
   and `Creative Commons`; `0BSD` under its own and `BSD License`. `MIT-0`
   is under its own only: no row names a generic MIT family.
7. **Scope.** `in_family()` and `family_of()`. `relation()` is item 79.
8. **Short names.** Free-text names (`BSD`, `Expat license`, `PSFL`) are
   not read: classifiers only.
9. **Input.** One licence: an ID, or its `-only`, `-or-later` or `+` form,
   read as that licence's family. A licence `WITH` an exception is read as
   the licence part: `GPL-2.0-only WITH Classpath-exception-2.0` is in the
   GPL families, whatever the exception (on the List or an
   `AdditionRef-`). So are the deprecated IDs with an exception
   (`GPL-2.0-with-classpath-exception`). An `AND` or `OR` expression gives
   `None`.
10. **Order.** `family_of()` lists the generic family first: a family
    whose name holds no version (`GNU General Public License (GPL)`,
    `BSD License`, `Creative Commons`), then a line of versions (`GNU
    General Public License v2 or later (GPLv2+)`), then the classifier of
    one licence (`... v3 (GPLv3)`, `Zero-Clause BSD (0BSD)`); by name
    within each. `LGPL-2.1-or-later` then starts with `GNU Library or
    Lesser General Public License (LGPL)`, which sorts last today.

## Changes to the build

`family_of()` and `in_family()` (PR #323, unreleased) already follow
decisions 4, 7 and 8, and 9 but for `WITH`, and name families by
classifier. To change:

- Rows add their stems, steward and source; members stay typed.
- `WITH` read as its licence part (decision 9); the build gives `None`.
- A `Creative Commons` row with source `list-prefix`; `in_family()` takes
  it as a family name.
- The order (decision 10); the build sorts by name.
- The obligations sentence in the docs.

Members added on List 3.29.0 (`tests/fixtures/license-list/`); every
member of today's rows stays.

| Family | Joins | By |
| --- | --- | --- |
| `BSD License` | `0BSD`, `BSD-Protection`, `BSD-Source-alt-GPL` | name `BSD` |
| `Qt Public License (QPL)` | `QPL-1.0`, `QPL-1.0-INRIA-2004` | name `Q Public License` |
| `Python License (CNRI Python License)` | `CNRI-Python` | name `CNRI Python License` |
| `Python Software Foundation License` | `Python-2.0`, `Python-2.0.1` | steward (their texts are agreements with the PSF) |
| `Creative Commons` | 56 IDs, `CC0-1.0` and `CC-PDM-1.0` among them | name `Creative Commons` |

Out by the name test: `AMPAS`, `FreeBSD-DOC`, `ClArtistic`, the AGPL,
`LGPLLR`, `Libpng` and `libpng-2.0` (no `zlib` stem).

## Work items

1. Rename `variants.family_of` (the licence a variant warning names), so
   it is not mixed with the public `licenseid.family_of`.
2. Rows by stem, steward and source; the members of the table above,
   typed; the `Creative Commons` row; `WITH`; the order.
   Tests: Pitloom's 15 packages, one made-up row per kind (name, second
   stem form, steward, list prefix, false friend), each row of the table
   above, and `WITH` with an exception on and off the List.
3. Lists page: source, stems, steward with its citation; PyPI counts as
   evidence (`tools/lists_page/evidence.py`).
4. `docs/python-api.md`, "Licence families": obligations, `Creative
   Commons`, steward, order.
5. `licence-families.md`; a CHANGELOG line merged with [#323]; a note to
   Pitloom correcting that `0BSD` waits.

## Evidence

Top 15,000 PyPI projects (2026-12-01 list; 14,996 read, 8,212 with a
licence classifier): no project pairs a joining licence with its family's
classifier. Of the eight declaring `0BSD`, the one with a classifier uses
`Zero-Clause BSD (0BSD)`.

Top 5,000 (2026-12-04; `tools.pypi_licence_sample`; 2,780 with a `License
::` classifier). Many projects that state a `License-Expression` dropped
their classifiers (PEP 639), so the counts beside a classifier are small.

| Classifier | Projects | Answers stated beside it |
| --- | ---: | --- |
| `Apache Software License` | 841 | `Apache-2.0` 633, `Apache-2.0 OR MIT` 12, `MIT` 9, others 5 |
| `BSD License` | 407 | `BSD-3-Clause` 102, `BSD-2-Clause` 21, `MIT` 2, `ISC` 1, `Apache-2.0` 1 |
| `Python Software Foundation License` | 30 | `PSF-2.0` 8, `python-ldap` 1 |
| `GNU Library or Lesser General Public License (LGPL)` | 21 | `LGPL-2.1-or-later`, `LGPL-2.1`, `LGPL-3.0`: 1 each |
| `Public Domain` | 16 | `Unlicense` 5, `WTFPL` 1, `MIT-0` 1 |
| `Zope Public License` | 3 | `ZPL-2.1` 3 |
| `Academic Free License (AFL)` | 2 | `MIT` 2 |

`Public Domain` shows the obligations axis in use. Creative Commons is rare
on PyPI (`CC0-1.0` 14 projects); the family is for other consumers, such as
model and data cards.
