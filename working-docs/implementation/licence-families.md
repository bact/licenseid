---
Created: 2026-12-07
Last-Modified: 2026-12-08
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence families by trove classifier

Record of roadmap item 79 (asked by Pitloom on 2026-11-28; its brief is
`licence-families-handoff.md` in Pitloom's `working-docs/`). Built:
`licenseid.family_of()` and `licenseid.in_family()` in `trovefamilies`, a
pure module beside `trovenames`. The user documentation is
`docs/python-api.md` (section "Licence families") and the generated table
in `docs/lists.md`.

## The brief's seven questions

1. **How a family is named.** By its trove classifier name (`BSD
   License`), never by a name of ours (maintainer, 2026-11-28).
   `in_family()` also takes the whole `License ::` path
   (`trovenames.strip_trove_path`).
2. **More than one family.** `family_of()` gives a sorted tuple: one name
   for each classifier that holds the licence. `GPL-3.0-or-later` is in
   `GNU General Public License (GPL)`, `v2 or later` and both GPL v3
   classifiers, `GPL-3.0-only` in the first and `v3` alone; `EFL-2.0`
   in the two Eiffel classifiers. `MIT-0` has its own classifier and is not
   in `MIT License`.
3. **Where the data comes from.** Two sources, both pinned to
   `TROVE_CLASSIFIERS_VERSION` because their keys are keys of
   `TROVE_NAMES`. A classifier that reads as one licence (`stated`,
   `assumed`) is that licence's family: no second copy, except the three
   GNU classifiers whose version widens to a line (`v2 or later`, Lesser
   `v2`, Lesser `v2 or later`), which have a row. A classifier read as
   `none` is a family only with a row in `FAMILY_MEMBERS`, each row
   with its source (`tools/lists_page/evidence.py`, `FAMILY_SOURCES`) and
   the PyPI count of its classifier on the lists page. The List's ID
   prefixes proposed the rows; each member was checked by its List name.
4. **No family.** An empty tuple: an unknown ID, a `LicenseRef-`, a
   licence no classifier holds (Creative Commons but CC0, CeCILL but the
   three with a classifier of their own: `CECILL-2.1`, `-B`, `-C`).
   `in_family()` gives `None` for a family with no members (`OSI
   Approved`, `Public Domain`, a name that is no classifier).
5. **`-only`, `-or-later`, `AND`, `OR`.** A licence is read as its stem
   (`plusoperator.grant_stem`): the `-only`, `-or-later` and `+` forms are
   the licence (maintainer, input rule). Only GNU licences take `-only` and
   `-or-later` on the List, so `MIT-only` and `GPL-2.0-only+` are in no
   family; a value with a bracket, `:` or `/` is `None` (review of
   2026-12-07). A GNU classifier holds its line of versions (`v2 or later`
   holds `GPL-2.0` and `GPL-3.0`; Lesser `v2` holds `LGPL-2.0` and
   `LGPL-2.1`). An `-only` form is in no "or later" classifier, and
   `in_family()` gives `None` for that pair (`GPL-2.0-only` and `v2 or
   later`): narrowing or conflict is `relation()`'s question, which waits
   (second review of 2026-12-07). An input with white space once trimmed
   (`AND`, `OR`, `WITH`) is `None`.
6. **Free-text short names.** Not read: classifiers only (maintainer).
7. **How a narrowing is reported.** Not yet: `relation()` waits.

## Left out, decided

Each needed a count of packages that pair the classifier with the licence
before it joins a family. The PyPI sample of October 2026 holds one value
for each project, so it cannot show a pairing. Counted on 2026-12-08 on the
15,000 most downloaded PyPI projects (Hugo van Kemenade's list of
2026-12-01; the latest release's `license_expression`, short `license`
field and `License ::` classifiers; 14,996 read, 8,212 with a licence
classifier): no project pairs any row below. The maintainer decided
(2026-12-08) that all stay out; a row is reopened when a package pairs it.

Replaced the same day: the decisions of 2026-12-04 and 2026-12-05 stand
(the name and the steward decide, the count is evidence only). Under them
`0BSD`, `BSD-Protection`, `BSD-Source-alt-GPL`, `QPL-1.0` and
`CNRI-Python` join by name and `Python-2.0` joins the Python Software
Foundation by steward; `ClArtistic`, `Libpng`, `libpng-2.0` and
`Python-2.0` under the CNRI classifier stay out. Roadmap item 87 builds it
([`licence-families-plan.md`](../design/licence-families-plan.md)); the
tables below stay as evidence.

| Row | Projects with the classifier | Projects declaring the ID | Both |
| --- | ---: | ---: | ---: |
| `0BSD` under `BSD License` | 1,160 | 8 | 0 |
| `Python-2.0`, `CNRI-Python` under `Python License (CNRI Python License)` | 1 | 2, 1 | 0 |
| `Python-2.0` under `Python Software Foundation License` | 58 | 2 | 0 |
| `QPL-1.0` under `Qt Public License (QPL)` | 0 | 0 | 0 |
| `ClArtistic` under `Artistic License` | 4 | 0 | 0 |
| `BSD-Source-alt-GPL` under `BSD License` | 1,160 | 0 | 0 |
| `BSD-Protection` under `BSD License` | 1,160 | 0 | 0 |
| `Libpng`, `libpng-2.0` under `zlib/libpng License` | 7 | 0, 1 | 0 |

Of the eight projects declaring `0BSD`, the one with a licence classifier
uses `Zero-Clause BSD (0BSD)`, its own. Why each was out to begin with:

| Row | Why it waits |
| --- | --- |
| `0BSD` under `BSD License` | it has its own classifier; no BSD clauses |
| `Python-2.0`, `CNRI-Python` | `Python License (CNRI Python License)` names two licences |
| `Python-2.0` under `Python Software Foundation License` | its text holds the PSF agreement among others; 1 project in the sample declares `Python-2.0` |
| `QPL-1.0` under `Qt Public License (QPL)` | the List calls it "Q Public License" |
| `ClArtistic` under `Artistic License` | another licence, "Clarified" |
| `BSD-Source-alt-GPL` under `BSD License` | an alternative to the GPL |
| `BSD-Protection` under `BSD License` | a licence of its own, no BSD clauses |
| `Libpng`, `libpng-2.0` under `zlib/libpng License` | the libpng licences, not the zlib licence the classifier names |

The deprecated `GPL-2.0-with-GCC-exception` IDs and `LGPLLR` are no
members: the first are a licence `WITH` an exception, the second another
licence.
