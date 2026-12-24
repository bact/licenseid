---
Created: 2026-07-20
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Speed work before 0.10.0: what was kept, what was reverted, the lessons

Status (2026-12-24): a record of July 2026 with later notes, on the engine
that 0.10.0 replaced ([matching-before-0-10.md](matching-before-0-10.md)).
Read it before a change to speed: the rejected paths and the lessons hold.
Joined on 2026-12-24 from `speed-optimizations-round-2.md` and the plan
`design/probe-anchored-windowing-plan.md`; the parts left out (a
verification table of July, the plan's code sketch and its unmeasured
estimate) are in
`git show v0.10.4:working-docs/implementation/speed-optimizations-round-2.md`
and
`git show v0.10.4:working-docs/design/probe-anchored-windowing-plan.md`.

Do not retry, in short:

- `score_cutoff` on the alignment of Tier 2: it loses the order of the
  candidates under the cut-off ([Rejected](#rejected-tried-and-reverted));
- `PRAGMA mmap_size`: SIGBUS on a file cut by another program
  ([item 5](#5-pragma-mmap_size-on-every-connection-reverted-item-40));
- a cache of a table as if it were static
  ([item 4](#4-get_all_names_and_ids-instance-level-caching));
- trusting the accuracy subset for a change to a score
  ([Lessons](#lessons-for-future-optimisation-work)).

## 1. Round 2 (2026-07-20): a sweep by profile

Items 1 to 5, the rejected `score_cutoff` and the lessons are of
2026-07-20; item 6 is of 0.10.0. The rejected path and the lessons hold; of
the accepted items:

| Item | Today |
| --- | --- |
| 1. Index on `licenses.name` | Stands (`dbschema.INDEXES`); `_init_db` is now `dbschema.create_schema`, and no older database is migrated: `update` rebuilds it |
| 2. Duplicate lookups in `markers` | Stands |
| 3. Lazy imports of `requests` and `bs4` | Stand, and more: `tests/test_startup.py` lists what must stay unloaded |
| 4. Names cached on the instance | Replaced by `dbcache.TableCache` (PR #72): the table was not static |
| 5. `PRAGMA mmap_size` | **Reverted** on 2026-11-15 (SIGBUS): never set it |
| 6. Imports of a text-file call | Stands |
| Probe-anchored windowing ("Investigated") | Closed, not built (roadmap item 11): [section 2](#2-probe-anchored-windowing-planned-never-built) |

`fragment_similarity()` and its alignment are those of
[word-region.md](word-region.md) now; the warning against `score_cutoff`
is still in its docstring. `_connect()` and one connection per query are
gone: a `detect()` call reads on one connection
(`LicenseDatabase.reading()`).

Follow-up to the plan of 2026-05-07
([matching-before-0-10.md](matching-before-0-10.md), section 3) and the
work merged in PR #19 (RapidFuzz probe-gate) and PR #21
(normalize-guidelines refactor + Tier-0 precomputed columns). This round is
a profile-driven sweep of the rest of the codebase for additional wins,
run as a find → plan → self-review → implement → test → review loop.

Unlike the plan, this one reports **results** — every
item below was implemented and verified, including one that was reverted.
The rejected item is the most important part of this note: it was
*proposed in round 1* (the plan's 2c) and flagged there as risky
("validate on type-3 before deploying").
That warning turned out to be exactly right, and the failure mode is worth
recording so it isn't retried the same way.

### Method

Each change went through:

1. **Find** — profile a realistic mixed workload (`cProfile` over short
   IDs, verbatim/distorted full texts, fragments, mixed-content) to find
   the actual hot path, not a guessed one.
2. **Plan** — for DB-facing changes, check `EXPLAIN QUERY PLAN` before
   assuming an index or cache helps.
3. **Self-review** — reason about whether the change can affect *any*
   observable result, not just the happy path.
4. **Implement**.
5. **Test** — `ruff` + `mypy --strict` + full `pytest` (which includes
   `test_accuracy.py`'s concrete Top-1/Top-5 percentage assertions on the
   18-license MUST_HAVE subset at 0%/1% char distortion).
6. **Review** — re-profile to confirm the measured win, then move on.

Step 5 alone was **not sufficient** for one change (see
[Rejected](#rejected-tried-and-reverted)) — pytest's accuracy subset
passed identically before and after a regression that a full-corpus
`bench_compare.py` run caught. See
[Lessons](#lessons-for-future-optimisation-work).

### Accepted (kept)

#### 1. Index on `licenses.name`

**File:** `database.py`

`get_license_by_name()` — used by every case-insensitive name lookup,
including the ~10 name variants `markers.py`'s `_try_license_lookup()`
tries per marker candidate — had no index to use:

```sql
EXPLAIN QUERY PLAN SELECT * FROM licenses WHERE name = ? COLLATE NOCASE;
-- before: SCAN licenses
-- after:  SEARCH licenses USING INDEX idx_licenses_name (name=?)
```

```sql
CREATE INDEX IF NOT EXISTS idx_licenses_name
ON licenses(name COLLATE NOCASE);
```

Added to `_init_db()`, which already handles migrating existing on-disk
databases (same pattern as the `norm_license_id`/`norm_name` migration
from round 1).

**Measured:** `get_license_by_name` cumulative time in profiling dropped
~3x (0.676s → 0.220s over 1317 calls in a 195-query mixed workload).
**Risk:** none — an index cannot change query results, only the plan used
to compute them.

#### 2. Redundant duplicate DB lookups removed

**File:** `markers.py`

`_detect_first_line()` and `_extract_license_from_lines()`'s inner `_try`
helper each did:

```python
details = self.db.get_license_details(text) or self.db.get_license_by_name(text)
if details:
    return details
details = self._try_license_lookup(text)  # <-- redundant re-query
```

`_try_license_lookup()`'s variant list (`_name_variants()`) always starts
with the unmodified input string, so its first loop iteration already
performs `get_license_details(text) or get_license_by_name(text)` —
identical to the "direct lookup" step above it. Removed the redundant
step at both call sites; `_try_license_lookup(text)` alone is a strict
superset of what was there before.

**Risk:** none — provably identical control flow, just without repeating
the first iteration's queries.

#### 3. Lazy imports for `requests` and `bs4`

**Files:** `database.py`, `normalize.py`

`python -X importtime` showed `licenseid.cli`'s import chain costing
~125ms, dominated by `requests` (~60ms, via `spdx_source.py`) and `bs4`
(~32ms, via `normalize.py`'s unconditional `from bs4 import
BeautifulSoup`). Both are needed only for uncommon paths:

- `requests` — only `licenseid update` and `--clear-cache` (network
  fetch), never `licenseid detect`.
- `bs4` — only when `normalize_text()`'s own HTML-detection heuristic
  (`_HTML_TAG.search(text)`) actually fires.

Moved both imports inside the functions that need them
(`clear_cache()`/`update_from_remote()` for `spdx_source`, inside the
existing `if _HTML_TAG.search(text):` guard for `BeautifulSoup`).

**Measured:** CLI import/cold-start time **~125ms → ~31ms (≈4x)**.
**Risk:** none for correctness (same imports, same call sites, just
deferred) — verified `licenseid update`, `--clear-cache`, and HTML input
normalisation all still work end-to-end.

#### 4. `get_all_names_and_ids()` instance-level caching

**File:** `database.py`

Every Tier-0 short-text `detect()` call re-fetched the full ~700-row
`licenses` table (`_match_short_text` → `get_all_names_and_ids()`), even
though the table is static for the lifetime of a `LicenseDatabase`
instance (it only changes out-of-process, via a separate `licenseid
update` invocation). Added the same instance-cache pattern already used
by `get_deprecated_mappings()`:

```python
def get_all_names_and_ids(self) -> list[LicenseNameId]:
    if self._names_and_ids_cache is not None:
        return self._names_and_ids_cache
    ...
    self._names_and_ids_cache = result
    return result
```

Confirmed the only caller (`detector.py`'s `_match_short_text`) only reads
the returned list, never mutates it, so returning the cached object by
reference is safe.

Superseded in PR #72 (roadmap item 37): the table was not static, as a
rebuild in the same process or by another one kept the old list. The
cache is now `dbcache.TableCache`, which drops its reads when
`last_update_datetime` changes.

**Risk:** none within a single process/instance lifetime; caching does
not survive process restarts, so a separate `licenseid update` run is
unaffected.

#### 5. `PRAGMA mmap_size` on every connection (reverted, item 40)

Reverted 2026-11-15: a file cut by another program killed the process with
SIGBUS, and without the pragma no match was measurably slower (see
[`tech-debt-resolved-0-5.md`](tech-debt-resolved-0-5.md), item 40). What
follows is the case made for it in July, kept to show why "Risk: none" was
wrong.

**File:** `database.py`

Every query method opens its own short-lived connection via `_connect()`
(measured: 16 call sites, ~16 connections per `detect()` call on average).
Memory-mapped I/O lets SQLite read the file directly instead of via
`read()` syscalls:

```python
def _connect(self) -> sqlite3.Connection:
    conn = sqlite3.connect(str(self.db_path), uri=self.use_uri)
    conn.execute("PRAGMA mmap_size=268435456")  # 256MB, file is ~46MB
    return conn
```

Measured ~35% faster per connection+query (0.51ms → 0.33ms), reproduced
after controlling for OS page-cache warm-up (alternated mmap/plain runs to
rule out the first run just warming the cache for the second). 256MB is
a virtual mapping, not a physical reservation — cheap even though larger
than the ~46MB on-disk file. Confirmed a documented no-op (not an error)
on `:memory:`/shared-cache URIs used by tests and benchmarks.

**Risk:** none — a read strategy, not a data change. Verified the write
path (`_write_db_records`, which also calls `_connect()`) still works via
a full `licenseid update --force`.

#### 6. Imports of a text-file call (0.10.0 task T8B)

Measured on layer 16, Apple M-series, Python 3.10, minimum of 11 runs,
alternating with the base the same minutes, **with the byte-code cache
warm** (`PYTHONDONTWRITEBYTECODE` unset: an installed wheel ships its
byte-code; the speed plan's earlier numbers were taken without it, and the
compile of our source then adds about 55 ms to a call). One call of the MIT
file: 101 ms; an ID value, the floor: 86 ms.

| Cost at import | Used by the MIT file | Change |
| - | - | - |
| `py_spdx_license` (3.6 ms) | no: no expression to parse | imported in `identifiers`, `exprflags` and `exprcanon` at the function that uses it; the top import is under `TYPE_CHECKING` |
| `fractions`, `decimal` (1.2 ms) | no: `GUARD_MARGIN` held two integers | the constant is the pair `(11, 10)` |
| `gzip` (0.85 ms) | no: a bundle only | imported in the two bundle functions of `spdxdata` |

Result, same minutes: MIT 101 to 96 ms, BSD-3-Clause 117 to 111 ms, ID value
86 to 81 ms, `resolve MIT` 61 to 59 ms, `--version` 31 to 30 ms.
`tests/test_startup.py` runs a text-file call in a child that must not load
the four modules, a control that `resolve "MIT OR Apache-2.0"` loads the
parser, and imports every module. Lazy compilation of 17 patterns that the
MIT file never matches was measured (about 3 ms without byte-code) and not
taken: it needs a wrapper type that mimics `re.Pattern`.

### Rejected (tried and reverted)

#### `score_cutoff` on `partial_ratio_alignment`

**File:** `similarity.py`, `fragment_similarity()`

`fragment_similarity()` is 85%+ of total `detect()` time on realistic
workloads (RapidFuzz's `partial_ratio_alignment` on the fragment-matching
path). The function already discards any candidate scoring below 0.6:

```python
alignment = fuzz.partial_ratio_alignment(norm_input, search_text)
fast_score = (alignment.score / 100.0) if alignment else 0.0
if fast_score >= 0.6 and alignment:
    ...  # only path that can win
return fast_score, search_text
```

RapidFuzz's `score_cutoff` parameter lets it prune the scan early instead
of computing an exact score for candidates that will be discarded anyway
— measured ~6x faster (66ms → 11ms) for the query lengths where this
path is expensive (120–500 normalised words). Passing `score_cutoff=60`
was verified to produce **byte-identical results for every candidate that
clears the cutoff** (0/80 mismatches in a direct A/B check against real
corpus data, including exact alignment window boundaries).

**Why it still regressed:** for candidates that *don't* clear the cutoff,
RapidFuzz returns `None` instead of the true sub-60 score, and the
function was flattening that to a bare `0.0`. This looked safe — a
sub-0.6 candidate can never win the top rank either way — but it isn't:
for **heavily distorted input, the true match itself is often the
sub-60-scoring candidate**, and flattening every sub-60 candidate's score
to the same `0.0` destroys their relative order, which now falls through
to unrelated tie-break criteria (`is_deprecated`, `pop_score`,
alphabetical license ID) instead of the actual similarity ranking. That
only matters for `Recall@N` with `N > 1` (the true match is no longer
rank 1, but still needs to surface within the top N) — which is exactly
why `test_accuracy.py`'s Top-1/Top-5 assertions on well-known licenses at
low distortion didn't catch it.

A full `bench_compare.py` run did catch it, with a signature that matched
the mechanism exactly — regressions concentrated in the categories where
the true match is most likely to score below 60%:

| Category | Before | After `score_cutoff` | Δ |
| --- | ---: | ---: | ---: |
| 05% distortion, Recall@1 | 71.71% | 71.71% | +0.00% |
| 10% distortion, Recall@30 | 91.17% | 89.73% | −1.44pp |
| **20% distortion, Recall@30** | 75.86% | 67.93% | **−7.93pp** |
| mixed content, Recall@10 | 80.87% | 75.41% | −5.46pp |

The gradient (flat at low distortion, increasingly worse as distortion
increases) is the tell: it tracks how often the true match's own score
legitimately falls below the cutoff, not a uniform noise effect.

**Reverted.** The root cause and this exact failure mode are documented
directly in `fragment_similarity()`'s docstring to stop it from being
retried the same way. Confirmed the revert restores baseline via a
targeted 675-fixture check (555 heavy-distortion + 120 mixed-content
fixtures, run directly rather than through the full ~50-minute
`bench_compare.py`) — results within 0.18 percentage points of `main`
(≈1 fixture, consistent with SQLite tie-break ordering noise, not a
systematic gap).

### Investigated, no action taken

- **`get_license_by_id_prefix`'s `LIKE` query** — confirmed via `EXPLAIN
  QUERY PLAN` that it's a full table scan (the `ESCAPE` clause disables
  SQLite's prefix-LIKE index optimisation), but it's only called on the
  explicit `license_id=` resolution path in `identifiers.py`, not in any
  per-candidate loop. Negligible at this call frequency on a 695-row
  table.
- **`configparser`/TOML-regex cost** in `markers.py`'s
  `_detect_structured_format()` — measured directly: 0.024ms and 0.11ms
  respectively even on a 5600-word license text (both fail fast on the
  first non-conforming line). Not a real cost.
- **Regex precompilation** in `markers.py`'s smaller helpers
  (`_name_variants`, `_extract_mentioned_license`) — Python's `re` module
  already caches compiled patterns; these aren't in a per-candidate hot
  loop, so precompiling would be a cosmetic change with no measurable
  benefit.
- **`get_metadata()` caching** — not called per-query (once per CLI
  invocation for staleness checks), and caching it risks returning stale
  data immediately after `update_from_remote()` runs. Not worth the risk
  for zero measured benefit.
- **Probe-anchored windowing** (reuse the *existing* 60-word probe's
  match location instead of re-running the full-query alignment scan) —
  the one remaining large lever on `fragment_similarity`'s dominant cost.
  Not attempted: it would change `best_window`, which is user-facing via
  the CLI's `--diff` flag, not just an internal ranking score. Needs a
  deliberate decision and its own validation cycle (both a
  `bench_compare.py` run for ranking accuracy and a manual check of
  `--diff` output quality, which the recall benchmarks don't cover at
  all). Flagged for a future round rather than attempted under this
  loop's risk budget: [section 2](#2-probe-anchored-windowing-planned-never-built).

### Lessons for future optimisation work

1. **`test_accuracy.py`'s MUST_HAVE subset (18 well-known licenses, 0%/1%
   distortion, Top-1/Top-5 only) is a fast smoke test, not a substitute
   for a full benchmark.** It is intentionally narrow — common licenses,
   light distortion, shallow ranks — so it will not exercise paths that
   only matter under heavy distortion or deep in the ranking. Any change
   to *how a score is computed* (not just retrieval, caching, or I/O)
   needs either a full `bench_compare.py` run or, at minimum, a targeted
   check against the heaviest-distortion tier and mixed-content fixtures
   before being trusted — the same categories that caught the
   `score_cutoff` regression here.
2. **"Provably identical for the winning candidate" is not "provably
   identical overall."** A change can be exact for whichever candidate
   ends up ranked #1 and still corrupt `Recall@N` for `N > 1`, if it
   changes the *relative order of the losers* — which matters whenever
   the true match isn't a clean winner (heavy distortion, partial/mixed
   content) and multiple candidates end up tied on an approximated value.
3. A full corpus run remains the deciding check for anything touching
   `similarity.py`'s scoring path, matching the precedent set throughout
   this project's history (see PR #19, PR #21). SQLite-level changes
   (indexes, pragmas, caching of static data) are a different risk class
   — they can only change *how fast* a result is computed, never *what*
   the result is — and a full `pytest` pass plus reasoning about the
   change is sufficient for those. **Corrected (2026-11-15):** not so as
   written. `PRAGMA mmap_size` (item 5) changed what happens to the process
   on a damaged file, and the names cache (item 4) served rows of a table
   that was rebuilt: a change at the level of SQLite needs the failure
   cases probed too (a cut file, a rebuild in the same process).

## 2. Probe-anchored windowing: planned, never built

Superseded and never built; roadmap item 11 is closed
([`tech-debt-resolved-0-10-5.md`](tech-debt-resolved-0-10-5.md)).
The cost it aimed at is gone: since 0.10.0 Tier 2 aligns a fragment on the
region of the text that its words locate
([`word-region.md`](word-region.md); `wordregion`,
`regionalign`), which took the two inputs of the item from 17.79 s to
0.05 s. The probe (`similarity.build_probe`, `PROBE_GATE`) remains for a
candidate with no stored codes or a weak word alignment. What still holds
is the first risk below: a change to the window shows in `--diff`.

**Changed after the plan (2026-09-30, roadmap item 16).** The probe is no
longer always 60 whole words of a 120-499-word query. `build_probe()` also
cuts a probe by characters from the middle of a query of fewer than 120
words and 1,500 characters or more, and trims every probe to the middle
`PROBE_MAX_CHARS` (500) characters. A probe is therefore a character slice
of the query, not always on a word boundary: have `build_probe()` return its
character offset, not the word offset `mid - half` the plan proposed. The full
scan also stops at `ALIGN_MAX_CHARS` (6,000) characters.

### The cost it aimed at (July 2026)

`fragment_similarity()` (`similarity.py`) is 85%+ of total `detect()` time
on realistic workloads. Measured directly: its cost scales with **query
length**, not candidate length —

```text
q=80  words, cand=7244 words -> ~2ms   (any candidate length)
q=300 words, cand=464..7244  -> ~47-67ms  (roughly flat across candidate length)
```

For queries in the 120–499 normalised-word range (where `build_probe()`
currently activates), once a candidate passes the cheap 60-word probe
gate (`fuzz.partial_ratio(probe, search_text)`, ~1ms), the function still
pays the full cost of `fuzz.partial_ratio_alignment(norm_input,
search_text)` on the *entire* query — the expensive step the probe was
supposed to let us avoid, but only avoids for candidates that fail the
gate. Roughly half of gated candidates pass (~48.6% in fixture sampling),
so this remaining cost is not small.

### The idea

`fragment_similarity()` already computes `fuzz.partial_ratio(probe,
search_text)` for the gate check. Switching that to
`fuzz.partial_ratio_alignment(probe, search_text)` costs the same
(verified: alignment mode has no measurable overhead over score-only —
65.75ms vs 65.62ms for the same inputs) and additionally returns *where*
in `search_text` the probe's best match is.

Since the probe is a known slice of the full query
(`query_words[mid-half : mid+half]`, i.e. it starts `mid-half` words into
the query), its match location in the candidate can be used to estimate
where the *full* query would align, without paying for a second, larger
scan.

### Why it was not just built

#### 1. `best_window` reaches `--diff`, not just an internal score

Unlike `score_cutoff` (which only affected an internal ranking value for
already-rejected candidates), this changes **which substring of the candidate is
aligned** for *any* candidate scored this way — including the eventual winner.
The window stays internal, but `--diff` recomputes it
(`LicenseDetector._diff_pair`) and the CLI's `show_diff()` renders a
word-by-word diff against it. An estimated window that's shifted from the true
optimal alignment would produce a visibly worse or misleading diff even in cases
where the *score* comes out fine. The recall benchmarks (`bench_compare.py`) do
not check `best_window` at all — a regression here could pass every existing
recall check and still ship a broken `--diff` output.

#### 2. The offset estimate can be wrong in ways recall benchmarks won't catch

The estimate assumes a **roughly uniform character-to-word ratio** and
that edits/distortion **before** the probe's position in the query don't
shift the corresponding position in the candidate by more than the padding
allows. Both assumptions degrade under exactly the conditions where this
path is hottest — long, moderately-distorted fragments. The `score_cutoff`
postmortem's lesson applies directly here: a change can look exact on the
happy path and still corrupt results specifically in the heavy-distortion
and mixed-content categories, which is where a naive validation pass is
least likely to probe deeply.

### A lower-risk variant, not tried either

Instead of *estimating* the window location from the probe, use a
**larger probe** (e.g. 150–200 words instead of 60, still drawn from a
fixed position such as the query middle) and run `partial_ratio_alignment`
on that directly — a real search, just over a smaller representative
slice of the query rather than the full 300+ words. This still changes
`best_window`/scoring (a smaller effective query than the true one) but
avoids risk (2) above entirely: the returned window is always the result
of an actual alignment search, never a positional estimate. Cost savings
are smaller (proportional to the size reduction, not to skipping the scan
entirely) but the correctness risk is much easier to reason about and
validate. Worth benchmarking as a cheaper, safer first step before
attempting the full probe-anchored version above.
