---
Created: 2026-12-29
Last-Modified: 2026-12-29
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results for 0.11.0: how a text differs from one licence

`LicenseDetector.compare()` (PR #404) lists every difference in words, with its
place and no verdict. Source of the numbers:
`working-docs/implementation/compare.md` ("The result", "Rules", "Limits" and
"Measurements"). List 3.29.0, one process.

## Findings

- **An optional part can hold terms.** The SPDX template of LGPL-3.0 marks the
  whole GPL-3.0 as optional. With every missing optional word read as "left
  out", 115 of 130 removals of a "not" in LGPL-3.0, and 6 of 7 in HPND, looked
  like a missing title. So a part left out is told from a word gone from a part
  that the file keeps.
- **A replaceable part can hide a restriction.** Where a template takes any
  words, "Example Ltd, not for commercial use" fits the holder's name. `open`
  says so; where the name ends cannot be told.
- **A text without its optional parts does not replace the template.** Derived
  from it, the optional words of 308 of 708 texts stay unknown (Zlib, 0BSD,
  OFL-1.1); read from the templates, of none.
- **Chance matches.** A short new sentence can match words of an appendix that
  the file lacks. Of 6, 8, 10, 14 and 20 words as the least match, ten hides the
  fewest of about 1,700 added fragments (2%, none a restriction).
- **A line break is no neutral change.** Of 676 texts wrapped again at 72
  columns, 71 get a difference of one list mark: normalisation drops a mark only
  where it starts a line.

## Sets and numbers

| Set | Result |
| --- | --- |
| 708 List texts against themselves | no difference |
| 1,043 edits in 11 licences | all seen but one that drops a decorative box |
| 3,407 real licence files (Pitloom) | 3,383 compared, 24 rightly not located |
| 642 edits inside the terms (Pitloom) | 1 missed; 30 with its own aligner |
| 771 comparisons on Debian files | the differences rebuild each file |

Median 1.4 ms a file, 99th percentile 13 ms (the 3,407 files). The database
grows by 24 KB, to 18.0 MB.

## Limits and threats

- With 20% of the words replaced at random, a quarter to a third of MIT,
  BSD-3-Clause and ISC copies are not located; with 5 or 10%, none.
- Whether a difference matters is not judged, so there is no precision or recall
  of "altered".
- Pitloom's run was on commit b648c3dc, before `omitted` and other late rules.
- The edits are made up; the files are popular packages and one Debian machine,
  and are not in the repository.
