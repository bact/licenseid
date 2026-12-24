---
Created: 2026-12-07
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence families by name and steward

Status (2026-12-24): current. Released in 0.10.2 (PRs #323 and #334); 0.10.3
made `in_family()` give `None`, not `False`, for a variant against its base
licence's classifier (PR #342).

Record of roadmap items 79 and 87 (asked by Pitloom on 2026-11-28; its
brief is `licence-families-handoff.md`, a file of Pitloom's repository, in
its `working-docs/`). `relation()` is not built: it stays item 79 of
[`../design/tech-debt-roadmap-reading.md`](../design/tech-debt-roadmap-reading.md).
Built: `licenseid.family_of()` and `licenseid.in_family()` in
`trovefamilies`, which reads the rows of `familyrows`; both pure modules
beside `trovenames`. The user documentation is `docs/python-api.md`
(section "Licence families") and the generated table in `docs/lists.md`.

## What a family is

A family is a line of licences by **name lineage and steward**. It says
nothing about obligations: "BSD family" does not mean "attribution
required" (`0BSD` asks for none). A grouping by obligations (`Unlicense`,
`CC0-1.0`, `0BSD`, `MIT-0`, `WTFPL`) is another axis, not a family.

- **Name.** A licence is a member when its List name, with white space
  folded, starts with one of the row's stems (`Apache License` for the
  classifier `Apache Software License`). The BSD row also takes "`<steward>`
  BSD variant", the List's form for `BSD-3-Clause-HP`, `BSD-3-Clause-LBNL`,
  `BSD-Systemics` and `BSD-Systemics-W3Works`.
- **Steward.** A row with one steward may add a licence that steward
  publishes, if its List name carries no stem of another family; the
  evidence cites where the steward is read. The name decides first: the Free
  Software Foundation publishes the GPL and the LGPL, and the BSD licences
  have no one steward. `Python-2.0` and `Python-2.0.1` join `Python Software
  Foundation License` this way.
- **Typed.** Each member is typed by hand, not written by a tool. A test
  checks both ways against the pinned List (`tests/test_familyrows.py`): each
  member's name starts with a stem, and each List name that starts with one
  is typed, so a List release that adds one shows in review. A package
  count is evidence, never the gate.

The name test keeps out the false friends: `AMPAS` ("Academy of Motion
Picture Arts and Sciences BSD"), `FreeBSD-DOC`, `ClArtistic` ("Clarified
Artistic License"), the AGPL, `LGPLLR`, `Libpng` and `libpng-2.0`. It takes
in `BSD-Protection` and `BSD-Source-alt-GPL`, whatever their terms.

## Decisions

1. **Name.** A family is named by its trove classifier (`BSD License`) or,
   where no classifier names it, by the prefix its members' List names share
   (`Creative Commons`); never by a name of ours. `in_family()` also takes
   the whole `License ::` path (`trovenames.strip_trove_path`).
2. **Source.** Every row has a source, `classifier` or `list-prefix`, shown
   on the lists page with its stems and evidence.
3. **Data.** `familyrows.FAMILIES` holds a row for each classifier read as
   `none` with members, for the three GNU classifiers whose version widens
   to a line (`v2 or later`, Lesser `v2`, Lesser `v2 or later`), and for
   `Creative Commons`. A classifier read as one licence (`stated`,
   `assumed`) is that licence's family, with no row. Pinned to
   `TROVE_CLASSIFIERS_VERSION` and the List release.
4. **Many or none.** `family_of()` gives a tuple, empty for none.
   `GPL-3.0-or-later` is in `GNU General Public License (GPL)`, `v2 or
   later` and both GPL v3 classifiers; `CC0-1.0` in `Creative Commons` and
   its own; `0BSD` in `BSD License` and its own. `MIT-0` is in its own only:
   no row names a generic MIT family.
5. **No classifier.** Creative Commons has a row of ours. Other families no
   classifier names (EUPL, CeCILL) wait until a consumer shows packages
   that need them.
6. **Scope.** `in_family()` and `family_of()`. `relation()` is item 79.
7. **Short names.** Free-text names (`BSD`, `Expat license`, `PSFL`) are not
   read: classifiers and family names only.
8. **Input.** One licence, read as its stem (`plusoperator.grant_stem`): the
   `-only`, `-or-later` and `+` forms are the licence. Only GNU licences
   take `-only` and `-or-later` on the List, so `MIT-only` and
   `GPL-2.0-only+` are in no family. A GNU licence that states no "or
   later" (its `-only` form, or the bare deprecated ID, which stands for
   both its twins, as `resolve()` reads it) is in no "or later" classifier,
   and `in_family()` gives `None` for that pair (`GPL-2.0-only` or
   `GPL-2.0` and `v2 or later`): narrowing or conflict is `relation()`'s
   question. A
   licence `WITH` one exception is read as its licence part, whatever the
   exception (an `AdditionRef-` or an ID, not checked against the List;
   `WITH` in upper case; white space read as a space), as are the seven
   deprecated GPL IDs with an exception (`familyrows.WITH_EXCEPTION`); one
   of those `WITH` another exception is `None`. An `AND` or `OR`
   expression, a bracket, a `/` or a `DocumentRef-` licence is `None`.
9. **Order.** The generic family first: a name with no version, then a line
   of versions, then the classifier of one licence; by name within each.
   `LGPL-2.1-or-later` starts with `GNU Library or Lesser General Public
   License (LGPL)`.

## Evidence

Top 15,000 PyPI projects (Hugo van Kemenade's list of 2026-12-01; 14,996
read, 8,212 with a licence classifier): no project pairs `0BSD`,
`BSD-Protection`, `BSD-Source-alt-GPL`, `QPL-1.0`, `CNRI-Python` or
`Python-2.0` with its family's classifier. Of the eight declaring `0BSD`,
the one with a classifier uses `Zero-Clause BSD (0BSD)`.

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
