---
Created: 2026-04-28
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Matching before 0.10.0: the retired engine and what it taught

Status (2026-12-24): a record, April to November 2026, of the engine that
0.10.0 replaced: FTS5 recall in Tier 1, a head and a tail query, alignment
of a fragment on a whole text. Today Tier 1 reads stored word 3-grams
([gram-candidates.md](gram-candidates.md)) and Tier 2 aligns on the region
a fragment's words locate ([word-region.md](word-region.md)). Each section
says what stands. Read it before a change to speed or recall: it holds the
paths that were tried and rejected, with their measurements.

Joined on 2026-12-24 from `performance-optimization.md`,
`speed-optimizations.md` and sections 2, 8, 9 and 13 of
[accuracy-optimizations.md](accuracy-optimizations.md). The parts of the
speed plan left out (the sketches of what was never built) are in
`git show v0.10.4:working-docs/implementation/speed-optimizations.md`.
`detector.py` in the older sections is the whole pipeline of that day, now
split over `retrieval`, `similarity`, `ranking` and `records`.

The speed work that followed the plan of section 3, with the paths tried
and reverted and the lessons, is in
[matching-before-0-10-speed.md](matching-before-0-10-speed.md).

## 1. The first tuning (2026-04-28)

The first tuning of the matcher, kept for its figures. What stands:

| Here | Today |
| --- | --- |
| FTS5 query cut to 100 words, 50 candidates, the retrieval test | Gone in 0.10.0. Tier 1 reads the stored word 3-grams of the whole input and gives Tier 2 at most 20 candidates: [gram-candidates.md](gram-candidates.md) |
| Rule 1 (full) and Rule 2 (a fragment under 500 words) | The two rules stand (`similarity.alignment_affordable`, `ALIGN_MAX_WORDS` 500). A fragment is aligned on the region its words locate, not on the whole text: [word-region.md](word-region.md) |
| Composite scoring | Stands: the coverage bonus and penalty of `similarity.calculate_final_score` |
| Bulk inserts, `is_high_usage` | Stand: `records.insert_records`, called by `database._write_db_records` |
| Verification results | Figures of that day, on the fixtures of that day |

### Improvements

#### 1. Matching Pipeline (detector.py)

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

#### 2. Database Update (database.py)

- **Bulk Operations**: Refactored `_update_db_records` and
  `_prepare_license_record` (now in `records.py`) to use `executemany`. This
  replaces hundreds of individual `INSERT` calls with a single bulk transaction.
- **Pre-calculated Metadata**: Added `is_high_usage` calculation to the update
  process, ensuring it is correctly populated based on OSI/FSF status and
  popularity data.
- **Improved Progress Reporting**: Streamlined the CLI output during updates to
  report data preparation and insertion phases separately.

#### 3. Test Suite (test_accuracy.py)

- **Bulk Population**: Refactored the test database setup to use `executemany`
  and pre-calculated metadata, reducing setup time significantly.
- **Retrieval Validation**: Added a subset test to verify the FTS5 truncation
  doesn't negatively impact recall.

### Verification Results

#### Performance

- **Subset Accuracy Test (38 matches)**: 20 seconds (down from minutes).
- **Full Accuracy Test (3330 matches)**: ~5 minutes (down from 2+ hours).

#### Accuracy

- **Top 5 Accuracy**: 100% for 0% and 1% distortion on core licenses.
- **Top 1 Accuracy**: ~94% (Lower due to identical license texts in fixtures
  like GPL-2.0-only vs GPL-2.0-or-later).

## 2. FTS5 queries: what was measured (May and November 2026)

Sections 2, 8, 9 and 13 of
[accuracy-optimizations.md](accuracy-optimizations.md) until 2026-12-24,
under their old numbers. All four queries went in 0.10.0: Tier 1 reads the
word 3-grams of the whole input. The measurements still inform the choice
of grams: recall is flat past 100 words of a head, a tail finds what a head
does not, and a title or copyright notice can fill the first words.

### 2. FTS5 word cap reverted to 100 (`detector.py`)

The query truncation cap was temporarily raised to 200 words. Benchmark results
show Recall@1 is flat beyond 100 words: the head of the license text provides
sufficient FTS5 signal. The cap is returned to 100 words.

### 8. Dual FTS5 query: head + tail (`detector.py`)

For inputs longer than 200 normalised words, `_get_candidates()` now issues two
FTS5 queries and unions the candidate sets:

- **Head query**: `words[:100]` — the preamble is the most distinctive part
  of a licence and provides good FTS5 signal in the first 100 words.
- **Tail query**: `words[-20:]` — the true last 20 words (warranty disclaimer,
  governing-law clause, closing statement) are passed directly to
  `search_candidates`, which uses the first 20 normalised words of whatever
  it receives. This surfaces licences whose preamble is generic but whose
  closing clauses are unique (e.g. `OSL-1.0`, `OSL-1.1`, `OPL-1.0`).

The 200-word threshold ensures head (`0–99`) and tail (last `20`) are
non-overlapping for any realistic input. Only one extra DB call is made, and
only when the input is long enough to benefit.

Benchmark on 695 canonical SPDX licences (FTS5 recall, in-memory DB,
`20260507T060233Z`):

| Metric | Before | After | Δ |
| :--- | ---: | ---: | ---: |
| Head top-50 recall | 98.7% | 99.9% | +1.2 pp |
| Tail top-1 recall | 39–46% | 52–57% | +10–13 pp |
| Union top-50 recall (h700+t700) | 99.4% | 100.0% | +0.6 pp |

### 9. FTS5 OR-term limit raised to 20 (`database.py`)

`search_candidates()` builds an OR query from the first N normalised words of
the input text. The limit was raised from 10 to 20 words.

This matters most for short licences in the HPND family, whose preambles all
share the first 10 words (`"permission to use copy modify and distribute this
software"`). With 10 OR terms, hundreds of indexed licences match and the
correct short licence is pushed out of the top-50. With 20 OR terms, the
additional distinctive words (unique author disclaimer text, specific scope
clauses) narrow the match set sufficiently for the correct candidate to rank.

### 13. A head query without copyright notices (`retrieval.py`, 2026-11-24)

Removed in 0.10.0 with the FTS5 queries (`ftsquery`,
`retrieval._notice_free_candidates`, `normalize.notice_free_head` and
`tests/test_notice_query.py` are gone): the word grams of a whole input
reach past a long copyright notice without a second query, and
`tests/test_notice_recall.py` keeps the cases
([gram-candidates.md](gram-candidates.md), section 2). The record stays for
its measurements.

Tier 1 queries the first 20 normalised words (`ftsquery.MAX_TERMS`). A title
and a long copyright line can fill them: MIT under "The MIT License (MIT)"
and a holder of a dozen words left the query no word of the licence, MIT was
no candidate, and MIT-advertising, FSL-1.1-MIT, Xnet or nothing answered
(attrs, pytest, pydantic and PyYAML wheels). Copyright notices stay in the
index and in Tier 2 (stripping them there cost 0.72% on the benchmark): only
this one query reads the text without them.

- **The query.** `retrieval._notice_free_candidates` runs a second head query
  when `normalize.notice_free_head` (the first 20 words without the notices,
  read from a prefix of the text: `"copyright " * 100000` took 1.4 s
  stripped whole) differs from the first head.
- **No cap of 25.** Under two copyright lines the right licence ranks 26 to
  50 in that query. A cap of 25 new candidates, as for the tail query, lost
  ISC, 0BSD, NTP, MIT-testregex and RHeCos-1.1 while their neighbours got
  in: RHeCos-1.1 answered MPL-1.0 at 0.935 where `main` gave none. Of 708
  List texts under two copyright lines, cap 25 gave 679 right answers, cap
  35 gave 687, all 50 gave 694, none lost. Ranking the notice-free results
  first and capping the first query's lost 13 right answers.
- **Top 10 gate.** A template's copyright line (HPND's `Copyright <year>
  <copyright holder>`) changes the first words but not what the query finds; all
  50 results then added only Tier 2 passes (HPND's whole text: 78
  candidates, 2.05x `main`). The results count only when the first 10
  (`NOTICE_NEW_TOP`) hold a licence the first query lacks. Of 1,519 List
  texts (whole, core, no title, under two copyright lines) whose second
  query runs, 289 skip it; every one whose licence only that query found had
  2 or more new licences in its first 10 (a top 5 lost HPND-SMC). No top
  answer of the 289 moves, only runners-up (33 texts). HPND's whole text
  now takes 1.07x `main`; MIT under two copyright lines 1.82x, the cost of
  the candidates that find MIT.
- **Cost left.** The extra candidates are long texts a short input is
  aligned with as a fragment (`similarity.fragment_similarity`), so a text
  whose notices change its top 10 scores about 100 candidates where `main`
  scores 50. Review of PR #239: MIT under two copyright lines, one with an
  e-mail address, 4.8x `main` (which answers curl); HPND under two lines
  3.4x (both answer Python-2.0.1); where `main` is right, MIT under a title
  and one long line 1.98x, under two short lines 1.56x; source files under a
  copyright header 1.24x to 1.9x. Roadmap item 61.
- Pinned by `tests/test_notice_query.py`.

## 3. The speed plan of 2026-05-07 and what became of it

A plan, not the code of today, and two of its proposals were later found
harmful: do not build from it. What became of each part:

| Part of the plan | Outcome |
| --- | --- |
| 1. Fingerprints | Built as an additive tie-breaker in Tier 2 only: `fingerprint` (`FINGERPRINT_TOP_N` 20), `fingerprintstore`, `database.find_fingerprint_hits`, `similarity.boost_by_fingerprint` (`FP_BOOST` 0.05). The short-circuit before RapidFuzz and an `exception_fingerprints` table were not built. Fingerprint hits as candidates were measured and rejected ([whole-texts.md](whole-texts.md), section 6) |
| 2b. Length filter | Not built. PR #19 built the probe gate instead (`similarity.build_probe`, `PROBE_GATE`), which since 0.10.0 guards only a candidate that gets no word region ([word-region.md](word-region.md)) |
| 2c. `score_cutoff` | **Rejected** for the alignment: it flattens the scores of the candidates under the cut-off and loses their order ([matching-before-0-10-speed.md](matching-before-0-10-speed.md#rejected-tried-and-reverted)). Used only where a score under the bar is never ranked: the Tier 0 scorers (`shorttext`), `similarity.core_similarity`, the whole-text search |
| 2d, 2e. `processor=None`, `process.extract` | Built for Tier 0 only (`shorttext`). Tier 2 keeps its loop: its branches differ per candidate |
| 3. A generated `char_count` column | Not built |
| 3. `PRAGMA mmap_size` | Built in round 2, **reverted** on 2026-11-15: a file cut by another program kills the process with SIGBUS. Never set it (`AGENTS.md`, "Database") |
| Tier 0 precomputed columns (PR #21) | Stand: `norm_license_id`, `norm_name` |
| Benchmark subset | Built: `--subset N` of `benchmarks/bench_single.py` and `bench_compare.py`, which no longer run (roadmap item 96) |

The Tier 1 this plan describes (FTS5 `search_candidates`, the virtual table
`license_index`) was replaced in 0.10.0 by stored word 3-grams
([gram-candidates.md](gram-candidates.md),
[plain-text-table.md](plain-text-table.md)), which made `detect()` 17 times
faster on licence texts (a real licence file: median 329 ms to 9 ms); the
plan's goal of under 100 ms a query was met there, not here.

Implemented in part as PR #19 (RapidFuzz probe-gate) and PR #21
(normalize-guidelines refactor + Tier-0 precomputed columns); the results
are in [matching-before-0-10-speed.md](matching-before-0-10-speed.md).

The plan's starting point: the pipeline as of `20260507T120849Z` had a
wall-time of approximately 13,333 s across 59,738 queries (~0.22 s per
query). The targeted goal was sub-100 ms per query for full-text (type-4)
inputs.

### The bottlenecks of May 2026

The pipeline processes each query through three layers:

1. **Tier 0 / 0.5** — short-text shortcut and marker detection. Fast
   (Python regex, no DB). Bottleneck: unconditional `normalize_text()`
   call and `detector.detect()` regex sweeps for every input.

2. **Tier 1 — FTS5 retrieval** (`search_candidates`). Calls
   `normalize_text(text)` at query time, then issues a SQLite FTS5 `MATCH`
   query. Two queries (head + tail) for long inputs. The DB round-trip is
   fast; the Python normalization of the *query* is repeated per call.

3. **Tier 2 — RapidFuzz ranking** (`_rank_candidates`). For each of the
   50–75 candidates, calls `fuzz.token_sort_ratio` or
   `fuzz.partial_ratio` with long Python strings in a Python `for` loop.
   This is the primary wall-time bottleneck for long inputs (≥ 500 words).

### Fingerprints: the reason, and what was not built

License variants (GPL-2.0-only vs GPL-2.0-or-later, MIT vs MIT-STK vs
MIT-enna, CC-BY-4.0 vs CC-BY-SA-4.0) differ in a small number of specific
phrases. After Tier 1 produces a candidate pool, Tier 2 currently applies
full-text fuzzy matching against all 50–75 candidates. For variant
families, several candidates have near-identical similarity scores, forcing
RapidFuzz to compare long strings before the correct one emerges.

A **discriminative n-gram fingerprint** stores the phrases uniquely
associated with each license. At reranking, the system checks whether the
query contains any of these phrases, promoting the correct candidate
immediately without a full-text fuzzy pass.

A 5-word sequence that occurs in exactly one (or very few) licenses in the
corpus is highly discriminative. The 5-grams of a license with the highest
inverse document frequency (the top 20) are stored as its fingerprint set.
A query "hits" a license's fingerprint if it contains at least one of
those 5-grams.

Not built, the short-circuit before RapidFuzz (planned as an optional
second phase): if a candidate has a fingerprint hit with
`idf_score > HIGH_THRESHOLD` (e.g., the n-gram appears in exactly one
license), skip RapidFuzz for that candidate and assign
`similarity = fp_similarity` (a pre-computed high score). This is a Phase 2
refinement; implement only after measuring the boost impact in Phase 1.

The plan's risks, which hold for the fingerprints as built:

- 5-grams generated from very short licenses (< 5 words) will produce no
  fingerprints. Handle gracefully with a minimum-length guard.
- Licenses updated across SPDX versions may invalidate stored fingerprints.
  Fingerprints must be recomputed whenever `_update_db_records()` runs.

### `score_cutoff` as proposed (2c), and the warning that held

`process.extract` accepts a `score_cutoff` parameter; `fuzz.ratio` (and
related scorers) abort early when the intermediate score cannot reach the
cutoff. This is implemented in C++ and has no Python overhead.

```python
# Current (no cutoff — scores everyone):
similarity = fuzz.token_sort_ratio(norm_input, search_text) / 100.0

# Proposed (early abort below 40%):
raw = fuzz.token_sort_ratio(norm_input, search_text, score_cutoff=40)
similarity = raw / 100.0 if raw else 0.0
```

The cutoff of 40 % is conservative. Based on the benchmark data, any
candidate scoring below 40 % on `token_sort_ratio` cannot reach the
ranking threshold and will be discarded in scoring. Adjust after
measuring the impact on recall.

The plan's own risk note:

- `score_cutoff` too high may silently drop correct candidates that score
  below the cutoff due to partial-text inputs. Validate on type-3 (short
  fragments) before deploying.
