---
Created: 2026-12-24
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Index of resolved roadmap items

Which log holds the record of a closed item of
[`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md). An item
closed in parts has several places; a quoted name is the heading of the
entry. A new entry goes at the end of the last log, and its row here.

| Short name | Log | Resolved | Order |
| --- | --- | --- | --- |
| base | [`tech-debt-resolved.md`](tech-debt-resolved.md) | to 2026-10-02 | newest first; no headings |
| 0-5 | [`tech-debt-resolved-0-5.md`](tech-debt-resolved-0-5.md) | 2026-10-22 to 2026-11-17 | by date; headings only from "Item 46, part" |
| 0-9 | [`tech-debt-resolved-0-9.md`](tech-debt-resolved-0-9.md) | 2026-11-17 | by date |
| 0-9-1 | [`tech-debt-resolved-0-9-1.md`](tech-debt-resolved-0-9-1.md) | 2026-11-18 to 2026-11-26 | by date |
| 0-10 | [`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md) | 2026-11-26 to 2026-12-16 | nearly by date |
| 0-10-3 | [`tech-debt-resolved-0-10-3.md`](tech-debt-resolved-0-10-3.md) | 2026-12-16 to 2026-12-23 | by date |
| 0-10-5 | [`tech-debt-resolved-0-10-5.md`](tech-debt-resolved-0-10-5.md) | from 2026-12-24 | by date |

In a log without headings, search for `tem N`, which finds "item N" and
"Item N".

| Item | What | Where |
| --- | --- | --- |
| 1 | `detect()` ignored unknown options | base |
| 3 | `py-spdx-license` upper bound | base |
| 4 | API `file_path` read as strict UTF-8 | base |
| 5 | Conflicting options and inputs | 0-5 |
| 6 | Unknown SPDX tag a certain match | base |
| 7, 72 | A fragment several licences hold | 0-10-5 |
| 8 | One ranking order, the tie-breaker | base |
| 9 | Lint of `scripts/`, `benchmarks/`, `tools/` | 0-5, "Item 9" |
| 10 | Environment failures (streams; paths; the rest) | base; 0-5; 0-10-5, "Item 10" |
| 11 | Probe-anchored windowing (not built) | 0-10-5 |
| 12 | Usage and click errors | base |
| 13 | Apache-2.0 and `Pixar` | 0-10 |
| 14 | Comment prefixes stripped twice | base |
| 15, 17 | Tag grammar, `--id` | base |
| 16 | A blob made matching slow | base |
| 18 | Manifest licence field | base |
| 19 | Expression depth and Python version | 0-5 |
| 20 | Grant inside an expression (not built) | 0-9, "Grant reader refusals" |
| 21 | `--text GPL-2.0+` | base |
| 22 | `--json` internal keys | base |
| 23 | Loose `License:` reader | 0-5 |
| 24 | Short input and its tag | base |
| 25 | `GPL-2.0-with-classpath-exception` | base |
| 27 | Long words in Tier 0 | base |
| 29 | One connection per call | base |
| 30 | `GPL 2.0+` in prose | 0-5 |
| 31 | One revision of the matching rules | 0-10-5 |
| 32 | A missing file matched as text | 0-5 |
| 33 | Non-ASCII letter in a tag | 0-5 |
| 34 | Flags of expressions | 0-5 |
| 35 | `file_path` missing; `exclude`; repeated text | 0-5; 0-9-1, "Small leftovers", after "Item 67" |
| 36 | `codemeta.json` and `pyproject.toml` | base |
| 37 | Lookups that scan a table | base |
| 38 | Named-pipe tests | 0-5 |
| 39 | Abbreviated ID with "+" | 0-5 |
| 40 | SIGBUS on a truncated database | 0-5 |
| 41 | Lone surrogate | 0-5 |
| 42 | Long word in the full-text search | 0-5, "Item 42" |
| 43 | Cargo's `MIT/Apache-2.0` | 0-5 |
| 44 | A "+" that is no operator | 0-5 |
| 45 | Licence URL matched as text | 0-5 |
| 46 (parts; item open) | 0.7.0 review leftovers | 0-5, the bullet "Environment failures", two "Item 46, part"; 0-9, "Grant reader refusals"; 0-9-1, "Small leftovers", "`hint` obeys the filters"; 0-10, "Item 46: closed leftovers" |
| 47 (parts; item open) | Name tier on a few words | 0-9, "Item 47"; 0-10, "Item 47, short GNU notices"; 0-10-5, "Item 47, the nested pair" |
| 48 | Tier 0 through `resolve()` | 0-5 |
| 50 (parts; item open) | Marks on a value, wrapped names | 0-9, "Items 50, 51, 54", "Grant reader refusals"; 0-9-1, "Small leftovers", "A List name wrapped in marks" |
| 51 | A lone stray mark | 0-9, "Items 50, 51, 54" |
| 52 (parts; item open) | `detect --variant`, `EXACT` | 0-5, "Item 52"; 0-9, "Grant reader refusals" |
| 53 | Cut `-shm` (known limit) | 0-9-1, "Small leftovers" |
| 54 (parts; item open) | A truncated ID | 0-5, "Item 54"; 0-9, "Items 50, 51, 54", "Grant reader refusals" |
| 55 | Lists `resolve()` reads | 0-9-1, "Small leftovers"; 0-10-5, "Item 55" |
| 56 | CLI matrix FIFO hang | 0-5, "Item 56" |
| 57 | User docs true to the code | 0-10, "Items 57, 75, 78, 85"; 0-10-5, "Item 57" |
| 58 | Honest `EXACT` and warnings | 0-9-1, "0.9.1"; 0-10-5, "Item 58" |
| 59 | A file of several texts | 0-9-1 |
| 60 | Apache-2.0 copies as BSD-4-Clause | 0-9-1 |
| 61 | Cores alike, HPND | 0-10-5 |
| 62 | 100,000 `License:` lines | 0-10 |
| 64 | Template variables in whole texts | 0-10 |
| 65 | Concurrent first calls | 0-10 |
| 66 | Misshaped optional table | 0-10 |
| 67 | Marker floor on several texts | 0-9-1 |
| 68 | `TEXTS` as ranking evidence | 0-10 |
| 69 | MPL notice | 0-10 |
| 70 | Exception texts | 0-10 |
| 73 | GNU notice without "or later" | 0-10 |
| 74 (parts; item open) | `exclude`, `only_common` and a name hit | 0-10-5, "Parts of open items", "Item 74" |
| 75 (parts; item open) | Database leftovers | 0-10, "Items 57, 75, 78, 85"; 0-10-5, "Item 75" |
| 76 | Answers of repeated inputs | 0-10-5 |
| 77 | A text that holds another, closed without a fix | 0-10-5 |
| 78 (parts; item open) | Engine leftovers | 0-10, "Items 57, 75, 78, 85"; 0-10-3, two "Item 78" |
| 79 (part; item open), 87 | Licence families | 0-10 |
| 80 | Pitloom's contract findings | 0-10, two "Item 80" |
| 81 | One-line `SPDX-License-Identifier` file | 0-10 |
| 82 | First whole text of a file | 0-10 |
| 83 | Field name with an end mark | 0-10-3 |
| 85 (parts; item open) | Declared values after PR #305 | 0-10, "Items 57, 75, 78, 85" |
| 86 | GNU notice, another version's text | 0-10 |
| 88 | No half of a choice | 0-10-3 |
| 89 | GNU "-only" needs a grant sentence | 0-10-3, "Item 89", "Items 89 and 91" |
| 90 | Unclosed SQLite connections | 0-10 |
| 91 (parts; item open) | Notice review leftovers, tie nudge | 0-10-3, "Items 89 and 91", "Item 91" |
| 92 (part; item open) | 0.10.3 review leftovers | 0-10-5, "Parts of open items" |
| 95 | Every doc and comment read | 0-10-5 |
| 96 | `bench_single.py` runs again | 0-10-5 |

Open, in the roadmap: 2, 26, 28, 46, 47, 49, 50, 52, 54, 63, 71, 74, 75, 78,
79, 84, 85, 91, 92, 93, 94, 97, 98, 99, 100.
