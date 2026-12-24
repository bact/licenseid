---
Created: 2026-04-28
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Performance Optimization Walkthrough

Status (2026-12-24): a record of 2026-04-28, the first tuning of the
matcher, kept for its figures. It does not describe the code of today, and
`detector.py` here means the whole pipeline, now split over `retrieval`,
`similarity`, `ranking` and `records`.

| Here | Today |
| --- | --- |
| FTS5 query cut to 100 words, 50 candidates, the retrieval test | Gone in 0.10.0. Tier 1 reads the stored word 3-grams of the whole input and gives Tier 2 at most 20 candidates: [gram-candidates.md](gram-candidates.md) |
| Rule 1 (full) and Rule 2 (a fragment under 500 words) | The two rules stand (`similarity.alignment_affordable`, `ALIGN_MAX_WORDS` 500). A fragment is aligned on the region its words locate, not on the whole text: [word-region.md](word-region.md) |
| Composite scoring | Stands: the coverage bonus and penalty of `similarity.calculate_final_score` |
| Bulk inserts, `is_high_usage` | Stand: `records.insert_records`, called by `database._write_db_records` |
| Verification results | Figures of that day, on the fixtures of that day |

## Improvements

### 1. Matching Pipeline (detector.py)

- **FTS5 Truncation**: Truncated the search query to the first 100 words for the
  Tier 1 FTS5 recall stage. This prevents performance degradation on large files
  while maintaining sufficient recall.
- **Recall Increase**: Increased Tier 1 retrieval limit from 20 to 50 candidates
  to ensure canonical licenses are not lost among similar variants (e.g., BSD
  variants).
- **Adaptive Rule Logic**:
  - **Rule 1 (Full)**: Triggered for large queries. Uses high-speed global
    `token_sort_ratio`.
  - **Rule 2 (Surgical)**: Restricted to small snippets (< 500 words). Uses
    `partial_ratio_alignment` only where it provides value without killing
    performance.
- **Composite Scoring**: Added a coverage-aware score to break ties between a
  license and its superset (e.g., BSD-3-Clause vs Sleepycat).

### 2. Database Update (database.py)

- **Bulk Operations**: Refactored `_update_db_records` and
  `_prepare_license_record` (now in `records.py`) to use `executemany`. This
  replaces hundreds of individual `INSERT` calls with a single bulk transaction.
- **Pre-calculated Metadata**: Added `is_high_usage` calculation to the update
  process, ensuring it is correctly populated based on OSI/FSF status and
  popularity data.
- **Improved Progress Reporting**: Streamlined the CLI output during updates to
  report data preparation and insertion phases separately.

### 3. Test Suite (test_accuracy.py)

- **Bulk Population**: Refactored the test database setup to use `executemany`
  and pre-calculated metadata, reducing setup time significantly.
- **Retrieval Validation**: Added a subset test to verify the FTS5 truncation
  doesn't negatively impact recall.

## Verification Results

### Performance

- **Subset Accuracy Test (38 matches)**: 20 seconds (down from minutes).
- **Full Accuracy Test (3330 matches)**: ~5 minutes (down from 2+ hours).

### Accuracy

- **Top 5 Accuracy**: 100% for 0% and 1% distortion on core licenses.
- **Top 1 Accuracy**: ~94% (Lower due to identical license texts in fixtures
  like GPL-2.0-only vs GPL-2.0-or-later).
