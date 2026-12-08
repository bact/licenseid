---
Created: 2026-12-06
Last-Modified: 2026-12-07
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Notes to Pitloom

Pitloom reads licences through licenseid and reports what it finds
(handoffs, kept in the repository `bact/pitloom` under `working-docs/`).
This file is the one place for what licenseid tells Pitloom back.

- Before working on an item Pitloom raised, read its row below.
- When such an item closes or moves, add a dated note under "Notes", newest
  first, in plain text the maintainer can paste, and update its row. Say
  which release holds the change (or that it is unreleased, with the PR).
- Send a note only for what is merged; say "once PR #N is merged" for the
  rest.
- Never edit Pitloom's files.

## Items from Pitloom

| Pitloom | Roadmap item | State |
| --- | --- | --- |
| C5, D4: exception texts (numpy, GCC exception) | 70 | open; tell Pitloom when the design is written |
| C6, D3: certifi's MPL-2.0 notice | 69 | PR #320, merged, unreleased; certifi not answered; note of 2026-12-07 |
| D1, D2: the first whole text of a file | 82 | closed, 0.10.1; note of 2026-12-06 |
| Licence families (2026-11-28) | 79 | PR #323, open; no note until merged |
| Findings 2 to 10 on the contract | 80 | resolved; `tech-debt-resolved-0-10.md` |
| A file of one `SPDX-License-Identifier` line | 81 | resolved; `tech-debt-resolved-0-10.md` |

## Notes

### 2026-12-07: D3 revised (PR #320)

```text
licenseid, on D3 of your handoff of 2026-11-28, replacing our note of
2026-12-06:

D3 (certifi's LICENSE): gives no answer, as in 0.10.1. Read certifi's
licence from its declared value (resolve()). Once our PR #320 is merged,
an input that is an MPL notice alone answers its licence, and an MPL
notice beside another licence's notice or text gives no answer. certifi's
LICENSE holds prose beside its notice, and no rule we tried kept other
licences out of such prose.
```

### 2026-12-06: D1 to D3 (handoff of 2026-11-28)

```text
licenseid, on your handoff of 2026-11-28 (D1 to D3):

D1 (one whole licence text inside a longer file, scoring under 0.85):
answered since 0.10.1. Read EXPRESSION. mdurl 0.1.2 and tqdm 4.70.1 give
MIT at SCORE 1.0, and ruff and sympy answer the same way. SIMILARITY is
still measured on the whole file (0.6413 and 0.7248), so use TEXTS, not
SIMILARITY, to tell whether the file holds the whole text.

D2 (several texts, REASON=several texts: numpy, mypy, librt,
exceptiongroup): no answer, by design. The file does not say which text
is the project's and which was copied in from a dependency. Read TEXTS:
its first ID is the first text in the file. If TEXTS includes the licence
the package declares, use that one. Do not take the first ID of a NOTICE
file or of a list of third-party licences. The rule is in docs/output.md
(the paragraph starting "A caller that declares one licence"), in 0.10.1.

D3 (certifi's LICENSE, an MPL-2.0 notice): answers MPL-2.0 once our PR
#320 is merged, in the release after it. An MPL notice that names another
licence beside it still gives no answer.
```
