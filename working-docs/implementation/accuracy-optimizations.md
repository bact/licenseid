---
Created: 2026-05-07
Last-Modified: 2027-01-01
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
title: "Accuracy optimisations — May 2026"
---

## Accuracy optimisations — May 2026

Status (2026-12-24): a record in thirteen dated sections, May to November
2026. Sections 1 to 9 are of May (driven by the benchmark run
`20260505T095558Z`); 10 to 13 carry their dates. Other notes cite the
sections by number, so the numbers stay. `detector.py` in the older
headings is the pipeline of that day; the modules of today are named below.

| Section | Today |
| --- | --- |
| 1. Deprecated IDs | The redirect of a `+` ID (`superseded_by`) and `identifiers.disambiguate_deprecated_id` stand. A bare `GPL-2.0` declared as written is kept since 0.9.0: [item-52-variant-and-exact.md](item-52-variant-and-exact.md). The prefix lookup went in 0.6.0 |
| 2, 8, 9, 13. FTS5 queries (word cap, head and tail, 20 terms, the notice-free head) | Gone in 0.10.0: Tier 1 reads the stored word 3-grams of the whole input, [gram-candidates.md](gram-candidates.md). The record of what was measured moved to [matching-before-0-10.md](matching-before-0-10.md), section 2 |
| 3. Exact ID whatever its case | Stands (`shorttext`, `EXACT_MATCH_SCORE` 1.02) |
| 4. Prose fast path in Tier 0 | Replaced: `resolve()` reads a whole input first (0.7.2, `resolvefirst`) |
| 5. Marker boost from 0.85 | Stands (`similarity`, `marker_conf < 0.85`) |
| 6. Comment prefixes | Stands as `normalize.strip_comment_prefixes`, called once on the whole input by `retrieval`; the call per section went with the mixed-content search in 0.10.0 |
| 7. Tier 0 under 30 words | Stands (`shorttext.SHORT_TEXT_WORDS`); the section holds the benchmark behind the number |
| 10. `-only` / `-or-later` tie-breaker | Stands (`ranking`). `PHRASES` is now in `tests/ordering_helpers.py` |
| 11. Loose IDs | The key stands (`versionkey`, `looseid`). Several answers of the section changed with `resolve()` first (0.7.2) and item 52 (0.9.0): see its first paragraph |
| 12. Core text | Stands (`coretext`, `similarity.core_similarity`, `records.uneven_cores`). A copy of a core that two licences share (OLDAP-1.1 and 1.2) now gives no answer, `several licenses fit` (PR #380, roadmap item 61) |

## Changes

### 1. Deprecated ID normalisation (`identifiers.py`, `database.py`)

#### Semantic correction: bare deprecated IDs

The SPDX `+` operator (e.g. `GPL-2.0+`) unambiguously means "or any later
version". Bare deprecated IDs (e.g. `GPL-2.0`) are technically ambiguous: the
license texts of `GPL-2.0-only` and `GPL-2.0-or-later` are identical, so only
the granting declaration in a source file can distinguish them.

The DB schema reflects this: `superseded_by` is `NULL` for bare deprecated IDs
and populated only for `+`-form IDs. The resolution strategy is:

1. **DB lookup** — `+`-form IDs (e.g. `GPL-2.0+`) resolve via `superseded_by`.
2. **Prose context** — `disambiguate_deprecated_id()` scans a ±150-character
   window around a bare deprecated ID for or-later phrases
   (`"or later"`, `"or any later"`, `"or (at your option) any later"`,
   `"or newer"`) or a narrow post-ID window for `"only"`.
3. **Conservative fallback** — `DEPRECATED_BARE_LICENSE_IDS` maps bare IDs
   to `-only` when no context is available. Applied last.

Examples:

| Input | Output |
| --- | --- |
| `"GPL-2.0+"` | `"GPL-2.0-or-later"` |
| `"GPL-2.0 or later version"` | `"GPL-2.0-or-later"` |
| `"GPL-2.0 only"` | `"GPL-2.0-only"` |
| `"GPL-2.0"` (no context) | `"GPL-2.0-only"` (conservative) |

Superseded for `detect()` by roadmap item 52 (PR #212, 2026-11-16): a bare
`GPL-2.0` declared as written stays `GPL-2.0`, and the fallback applies only
under `--variant only` and outside `detect()`; see
[item-52-variant-and-exact.md](item-52-variant-and-exact.md).

#### `+`-suffix retention for non-mapped IDs

When a `+`-suffixed ID (e.g. `"CDDL-1.0+"`, `"Apache-2+"`) is not covered by
`DEPRECATED_SPDX_LICENSE_IDS`, the base is resolved — first by exact DB lookup,
then by `get_license_by_id_prefix()` (shortest unambiguous prefix match) — and
`+` is re-attached to the canonical form. Replaced in 0.6.0 (PR #99, roadmap
item 39): a bare prefix made `MI+` MIT+ and `GPL-2+` GPL-2.0-only+; the base
is now read by its version key, and the helper below is gone.

Examples:

| Input | Output |
| --- | --- |
| `"CDDL-1.0+"` | `"CDDL-1.0+"` |
| `"Apache-2+"` | `"Apache-2.0+"` |

#### New DB helper: `get_license_by_id_prefix()` (removed in 0.6.0)

Returns the shortest active (non-deprecated) license whose ID starts with the
given prefix, only when that match is unambiguous (unique shortest length).

### 2. FTS5 word cap reverted to 100 (`detector.py`)

Gone in 0.10.0. The record moved:
[matching-before-0-10.md](matching-before-0-10.md#2-fts5-word-cap-reverted-to-100-detectorpy).

### 3. Case-fold exact ID match in Tier 0 (`detector.py`)

`_match_short_text()` now checks for an exact case-insensitive ID match in a
single pass before entering the fuzzy loop. On a hit it returns immediately
with `score=1.02`, which the Tier 0 caller uses as a definitive-result signal.
This eliminates false fuzzy-near-miss rankings for inputs like `"mit"`.

### 4. Prose disambiguation fast path in Tier 0 (`detector.py`)

Before the short-text fuzzy loop, `detect()` calls `disambiguate_deprecated_id()`
on the raw (un-normalised) input text. On a hit it performs a single DB lookup
and returns directly. The raw text is used because `normalize_text()` strips
punctuation and case that the disambiguation regexes rely on.

### 5. Marker boost guard raised to ≥ 0.85 (`detector.py`)

The marker confidence boost in `_calculate_final_score()` previously fired for
any `marker_conf > 0`. Low-confidence markers on partial or noisy inputs caused
score distortion on Type 4 benchmark fixtures (5 %/20 % text fragments). The
guard is now `marker_conf >= 0.85`, so only reliable markers influence the
final score.

### 6. Comment-prefix stripper (`detector.py`)

A new `_strip_comment_prefixes()` static method removes leading comment
characters (`//`, `#`, `;`, `*`, `/*`) and trailing `*/` closers from every
line. It is called:

- At the top of `_get_candidates()`, before the FTS5 query.
- Per section in `_match_mixed_content()`, before both the short-text and FTS5
  paths.

This improves recall for Type 5 inputs — license notices wrapped in source-file
comment blocks — without affecting pure-text inputs.

### 7. Short-text threshold set to 30 words (`detector.py`)

The Tier 0 short-text fast path triggers when the input is fewer than 30
normalised words (~200 characters). Inputs at or above 30 words flow through
FTS5 as full text queries.

The threshold was briefly raised to 60 words during development but reverted
after the `20260507T120849Z` full-coverage benchmark showed a −5.5 pp top-1
regression at the 300-character input size. At 50 words (~300 chars), the
name/ID matcher returns the generic parent licence rather than a specific
variant (e.g. MIT instead of MIT-STK). Keeping the threshold at 30 words
preserves the fast path for bare IDs and short names while letting
licence-text fragments of ≥ 30 words reach the FTS5 pipeline where they
resolve correctly.

The record of the change (`threshold-optimizations.md` until 2026-12-24;
its list of next steps, all built or gone with FTS5, is in
`git show v0.10.4:working-docs/implementation/threshold-optimizations.md`).
`detector.py` and `_match_short_text` are the names of that day, "FTS5" the
Tier 1 of then. Today:

| Then | Today |
| --- | --- |
| Tier 0 only under 30 words | Stands: `shorttext.SHORT_TEXT_WORDS`. Since 0.7.2 `resolve()` reads a whole input first, and an input under 10 words that nothing reads gets no text match (`resolvefirst`) |
| No marker scan under 30 words | Stands, narrowed: a short input is still read for a tag, a manifest's licence field and a GNU notice that stands alone (`MarkerDetector.detect_short`) |

Driven by the `20260507T120849Z` full-coverage benchmark run
(695 SPDX 3.28.0 licences, both `license-marker` and `main` branches).

#### Key findings from the benchmark

The benchmark exposed two tier-interaction problems in `license-marker`:

##### Problem 1 — head_300 top-1 regression (−5.5 pp vs `main`)

At 300 characters (~50 normalised words), `license-marker` scored 85.9 %
top-1 vs 91.4 % for `main` — a regression of 38 fixtures out of 695.

Tier breakdown for `head_300` (695 fixtures):

| Tier | `license-marker` | `main` |
| :--- | ---: | ---: |
| tier05 (markers) | 93 | 0 |
| tier1 (FTS5) | 599 | 682 |
| missed entirely | 2 | 12 |
| **top-1** | **597** | **635** |

The marker tier resolved 93 fixtures, yet the overall top-1 count was lower.
The cause: the Tier 0 threshold was 60 words. A 300-char head (~50 words) fell
inside the short-text fast path and hit `_match_short_text`, which returned
the generic parent licence (e.g. `MIT`) for a variant input (e.g. `MIT-STK`).
The FTS5 pipeline was never reached for those 38 fixtures.

Mapping of observable failures: `MIT-STK → MIT`, `MIT-enna → NONE`,
`CC-BY-NC-SA-2.0-DE → CC-BY-NC-SA-2.0`.

##### Problem 2 — marker scanning overhead on short inputs

`MarkerDetector.detect()` fired on every query, including the ~11,000
type-3 head/tail snippets in the benchmark. For tail-only slices at small
sizes, tier05 fired in only 2 of 695 queries (`tail_300`). The detector
scans regex patterns over the entire text regardless, adding latency without
yield for short inputs.

#### Changes applied

##### Tier 0 threshold lowered to 30 words (`detector.py`)

The short-text fast path (Tier 0) now only applies when
`len(words) < 30` (~200 characters).

- Inputs of 30–50 words (head_300 territory) now route directly to
  marker detection + FTS5, recovering the regression.
- Bare IDs and short names (< 30 words) still hit the fast path as intended.

Benchmark impact on type-3 head slices after applying this change:

| Size | Before (threshold=60) | After (threshold=30) |
| :--- | ---: | ---: |
| head_300 top-1 | 85.9 % | ~91 % (projected) |
| head_500 top-1 | 93.5 % | unchanged |
| head_700+ top-1 | 94.2–94.5 % | unchanged |

##### Marker detection suppressed for inputs < 30 words (`detector.py`)

`detector.detect()` is now guarded by `if len(words) >= 30`. Inputs below
the threshold skip marker scanning entirely, as they are handled by Tier 0
and have no structural licence patterns to detect.

This change also moves `norm_input`/`words` computation to before the
marker detection block so the guard can use `len(words)` directly.

Expected performance improvement: measurable reduction in wall time for
type-1 (IDs), type-2 (names), and any short-text API calls, where
`MarkerDetector.detect()` previously ran unconditionally.

#### Effective Tier 0 input boundary

From analysis of the type-3 recall plateau:

| Chars | ~Words | Top-1 (head) | Notes |
| ---: | ---: | ---: | :--- |
| 300 | ~50 | 85.9 % → ~91 % | recovers with threshold fix |
| 500 | ~83 | 93.5 % | big gain vs 300 |
| 700 | ~117 | 94.2 % | plateau begins |
| 800 | ~133 | 94.5 % | peak |
| 1000+ | ~167+ | 94.4 % | flat — no benefit beyond 800 |

The practical optimum is 500–800 chars (~80–133 words) for head slices.
Beyond 800 characters the FTS5 pipeline gains nothing from additional
head text.

### 8. Dual FTS5 query: head + tail (`detector.py`)

Gone in 0.10.0. The record moved:
[matching-before-0-10.md](matching-before-0-10.md#8-dual-fts5-query-head--tail-detectorpy).

### 9. FTS5 OR-term limit raised to 20 (`database.py`)

Gone in 0.10.0. The record moved:
[matching-before-0-10.md](matching-before-0-10.md#9-fts5-or-term-limit-raised-to-20-databasepy).

### 10. `-only` / `-or-later` tie-breaker and its phrase detector (2026-09-21)

`GPL-2.0-only` and `GPL-2.0-or-later` have identical license bodies, so their
scores tie and the alphabetical ID tie-break would always pick `-only`. The
granting language around the text is the only evidence, and
`ranking.apply_version_suffix_tiebreaker` (called from
`LicenseDetector.detect`) uses it.

- **Why it moves scores.** The result is a list sorted by score and
  `results[0]` is the answer, so the only lever is the score. Two scores that
  differ by less than `TIE_WINDOW` (0.01) are a tie; the preferred one gains
  `TIE_NUDGE` (0.005) and the other loses it, which together span the window.
  A swap that left the scores alone was rejected: the list would no longer be
  in score order. The costs are accepted and pinned in
  `tests/test_match_ordering.py`: reported scores move by up to 0.005, and a
  pair member can pass an unrelated license scoring within that of it.
- **The window is compared after rounding to 9 places.** `abs(a - b) > 0.01`
  let the last bit of a float decide a gap of exactly 0.01.
- **One order.** `ranking.ranking_key` is the single sort key (score with the
  deprecated penalty, then non-deprecated, then ID; popularity, if enabled,
  is in the score). The re-sort used to omit the penalty.
- **One reader of "or later".** `classify.OR_LATER_PHRASE` is used by the
  tie-breaker, by `identifiers.disambiguate_deprecated_id` and by
  `markers` (which adds its own `either version` rule). Before, each had a
  regex of its own and read `or any later version`, `or a later version` and
  `or newer` differently. A bare `or later` needs a number before it (`sooner
  or later` is not a grant) and `not`/`no` directly before the phrase turns it
  off. Add a phrasing there and in `PHRASES` in
  `tests/ordering_helpers.py`, not in a fourth regex.
- **Trade-off found by the before/after run.** The GNU Free Documentation
  License's own text says "or any later version", so a slice or distorted copy
  of it (not recognised as a pure license text) now resolves to
  `-or-later` where it used to resolve to `-only`. Their bodies are identical,
  so nothing can tell the variants apart: over 3,249 license-text results
  the correct top answers went from 1,949 to 1,948 (30 `-only` rows lost it, 29
  `-or-later` rows gained it). The GPL family already behaved this way.

### 11. Loose license IDs in Tier 0 (`looseid.py`, 2026-10-25)

Read with care: the key and its steps are as below, the answers of
2026-10-25 are not all those of today. `resolve()` now reads a whole input
before Tier 0 (0.7.2) and a declared bare ID is kept (item 52), so `GPL3`
answers `GPL-3.0` with no warning (it was `GPL-3.0-only` with one),
`Apache2 or any later version` answers `Apache-2.0+` (it had no answer),
`Apache2 OR MIT` answers `Apache-2.0 OR MIT`, `BSD3` answers `BSD-3-Clause`
through an alias, and `GPL-2.0 +` has no answer. The warning's subject is
`input` (`input: variant not stated`), no longer `match`. Names moved:
`shorttext.match_short_text` is `shorttext.match_version_key` and
`match_name_tier`, `identifiers.replace_plus_operator` is in
`plusoperator`, `looseid.shown` is `errors.shown`, `matcher` is `detector`,
and mixed content has no sections since 0.10.0. Today's rules:
[declared-value-resolver-0-7.md](declared-value-resolver-0-7.md) and
`AGENTS.md` ("Expression readers").

`Apache2`, `GPL3`, `MPL2` and `EPL2` found no license, and `GPLv3` and
`GPL-2` were answered by a text match with another license (LiLiQ-R-1.1,
SimPL-2.0). `versionkey.version_key` gives a short input and every ID one key,
and `looseid.loose_id` answers the one ID whose key is the input's.
`shorttext.match_short_text` asks it first, from the raw text its caller
passes, before the exact and fuzzy matches; so `matcher`'s Tier 0 (after the
lone expression and the prose fast path), a manifest's `license` field and
the sections of mixed content all get it. A section always holds its
"licens" word, so it is never a loose ID itself.

- **Steps, in order.** The "+" operator becomes "or later", read as
  expressions read it (`identifiers.replace_plus_operator`); "_" becomes a
  space; a "v" before a digit is dropped (`GPLv3`); a letter and a digit
  side by side are split (`Apache2`, `0BSD`); a version whose parts after
  the major are all 0 loses them (`2.0`, `2.0.0`, not `1.2.0`, `2.0.1` or
  `2.0.0.0`); then `normalize_text`. The fold reads the raw text:
  `normalize_text` drops the full stops, and `2 0` is not `2.0`. A full stop
  with no digit before it separates (`Apache.2.0`); an underscore does not
  stand for one (`Apache_2_0` is no ID).
- **A family alone.** `GPL3`, `GPLv2`, `LGPL 2.1` and `GPL 2 0` state
  neither `-only` nor `-or-later`. The row they name is the deprecated bare
  ID, which the License List redirects to `-only`: the narrower grant, the
  safer guess. Because it is a guess, the result is not `exact`, and the CLI
  says so on standard error:
  `WARNING: match: variant not stated: GPL3; using GPL-3.0-only`. WARNING,
  not a new INFO level: the grammar's WARNING is "a fallback lets it
  continue", and a guess that departs from what the input states must not be
  silent, nor hidden from a filter on `^WARNING`. One check
  (`looseid.narrowed`) serves the key, the exact-ID match after it
  (`GPL 2 0`, which the key misses) and a loose license WITH an exception.
  The deprecated ID written as is (`GPL-2.0`) is `-only` by the License
  List's definition and gets no warning. The DETAIL is the input on one
  line, with every unprintable character and ";" as "?" (`looseid.shown`),
  so it neither splits the grammar nor reaches the terminal raw. A manifest
  value read this way is still `method=field`.
- **A grant after it.** `GPLv2 or any later version` was answered by a text
  match with CERN-OHL-S-2.0. A loose ID followed by a grant that ends the
  text (and at most "version", "of the License" and punctuation) is read by
  the one reader of the phrase, `classify.OR_LATER_PHRASE` through
  `identifiers.qualify_trailing_grant`. Where the phrase starts at the
  version ("2.1 or later"), the ID keeps its whole version: cut at the
  phrase, `LGPL v2.1 or later` read as LGPL-2.0-or-later. A license with
  no -or-later form (`Apache2 or any later version`) gets no answer: the
  grant is not dropped in silence.
- **WITH.** `GPL2 WITH Classpath-exception-2.0` is the expression of the
  loose license's ID, resolved as a declared expression (so the exception
  must be known). `Apache2 OR MIT` stays without an answer, as
  `Apache-2.0 OR MIT` does: text declares one license or none.
- **Collisions.** Over the 740 IDs of SPDX 3.29, keys collide only for the
  deprecated `GPL-2.0+` forms and their `-or-later` rows; the row in use wins.
  Two rows in use with one key give no answer. A deprecated ID is redirected
  as on the `license_id=` path (`GPL3` is `GPL-3.0-only`). In the exact-ID
  match, GPL-2.0 and GPL-2.0+ share a normalised ID; the "+" row answers
  only for a text with the "+" operator, whatever the table order.
- **The "+".** Without the "or later" step, `GPL-2.0+` and `GPL-2.0` share a
  key. With it, `GPL 2.0+` answers `GPL-2.0-or-later`, not `GPL-2.0-only`
  (tech-debt roadmap item 30, resolved). The first version had a reader of
  its own (any "+"); it now uses the expressions' one, so a "+" apart from
  its ID (`GPL-2.0 +`) is no grant: that is a family alone, with the
  warning. A "+" after a license with no or-later form (`Apache 2+`, `C++`)
  finds no key and goes on to the fuzzy name match, as before. The four
  readers of "+" are held to one table by `tests/test_plus_readers.py`.
- **Cost.** An input over `MAX_KEY_INPUT` (100) characters is no loose ID
  (the longest ID has 36) and gets no key, so a one-word blob of megabytes is
  not normalised twice. The index of rows by key is built once per table
  read (`dbcache.TableCache.names_by_key`) and dropped with the other reads
  when `update` rewrites the table. The fold regex starts only at the
  beginning of a number: without its lookbehind, a run of `1.0` repeated
  50,000 times took minutes (`test_the_key_regexes_do_not_backtrack`).
- **Drift guard.** `test_a_license_list_keeps_the_key_unambiguous` runs over
  a snapshot of the 3.29.0 IDs (`tests/fixtures/license-list/`, on every
  run, CI included) and the developer's cache (read only, when present): no
  two IDs in use, no deprecated ID and a row in use other than its successor
  as the database resolves it, and no name and another license's ID share a
  key; every ID fits `MAX_KEY_INPUT`.
- **Not done.** Names get no key: `Apache License 2` is still a fuzzy name
  match. `BSD3` is not `BSD-3-Clause`. A prefix (`License: Apache2`) adds a
  word to the key, so it finds no ID.

### 12. Core text of a licence for long inputs (`coretext.py`, 2026-11-23)

The SPDX matching guidelines let a copy of a licence leave out its optional
text, which a template marks `<<beginOptional>>` (annex B.3,
<https://spdx.github.io/spdx-spec/v3.0/annexes/license-matching-guidelines-and-templates/>).
A licence text of the List holds such parts: the "How to apply" appendix of
Apache-2.0, and the whole GPL-3.0 text inside LGPL-3.0. A copy without them is
the same licence, but a whole-text comparison scores it low. Against the whole
text, Apache-2.0 without its appendix scored 0.9437 and Pixar (0.9897)
answered; LGPL-3.0 without the GPL-3.0 text scored 0.299 and gave no answer.
Against the core the two scored 0.9911 and 0.996.

- **The core.** `coretext.core_text` drops every optional part (nested ones
  with it) and keeps each variable part at its `original` wording. A
  malformed template has no core. The core is stored (`core_text`,
  `core_word_count`) when it has fewer words than the whole text.
- **A mark is a word boundary.** A template may have no white space beside a
  mark: HPND has `modify<<beginOptional>>,<<endOptional>>and`. Joined as
  written, the core held `modifyand`, a word no copy has (HPND,
  HPND-sell-variant, NTP-0). A var and the place of a dropped part now stand
  apart from the text beside them (white space is insignificant, B.2). Of the
  440 licence cores of List 3.29.0, 36 held a word their List text lacks; of
  442 now, 25 do, from `original` wordings the List's text does not hold (a
  bullet, a URL, a holder's name). RSCPL has
  `attorney<<beginOptional>>'<<endOptional>>s`: its core now reads
  "attorney s", as a copy with the apostrophe normalises.
- **Placeholders kept.** A var `original` that is a placeholder (MIT's
  `<year> <copyright holders>`) stays in the core: the List's whole text holds
  it too, so the core and the text read alike there. Dropping placeholders
  (`<...>` without `@` or `:`) was measured and rejected: 14 more templates
  then have a core shorter than their text, by nothing but the placeholder
  words of a copyright line.
- **Twins share a core or none.** Licences of one text (`same_text`) are told
  apart by the tie-breaker of equal scores (`ranking`). Uneven cores scored
  them apart on what their templates add to the text: the copyright line of
  OFL-1.1 and OFL-1.1-RFN names a Reserved Font Name, so their cores are not
  shorter than the text, while OFL-1.1-no-RFN's is; an OFL-1.1 copy without
  its title, whose copyright line names a Reserved Font Name, answered
  OFL-1.1-no-RFN (0.986; `main`: OFL-1.1). `records.uneven_cores` drops the
  cores of a group whose members' cores are not all one text (where some
  have a core and some none, none keeps one), so each twin scores on the text
  they share. In List 3.29.0 this drops only the OFL-1.1 group's core;
  GPL-1.0-only and GPL-1.0-or-later, one word apart before, have one core
  since the word boundary rule.
- **Measured** on the 708 texts of List 3.29.0, each whole, as its raw core,
  without its first line, and with two copyright lines for its title: the
  right answers (705, 693, 653, 679) do not move; the three OFL-1.1 IDs now
  answer OFL-1.1, as `main` does, where they answered OFL-1.1-no-RFN. No
  golden answer moves, and `detect()` takes the same time as before.
- **Tier 2.** `similarity.core_similarity` compares a long input with the core
  as well, when each has at least 0.8 of the other's words
  (`CORE_MIN_SHARE`), by sorted words. The higher similarity counts, and
  coverage is counted over the text that won. `EXACT` stays a whole-text
  match, so a copy without the optional parts is never exact.
- **Some parts, not all.** A copy may keep one optional part and leave out
  another: it fits neither the whole text nor the core. Of 593 such copies of
  List texts (each part of 8 words or more left out alone, or kept alone), 13
  had a wrong first answer: CC-BY-NC-ND-4.0 without its closing notice read as
  CC-BY-ND-4.0, AFL-2.1 (simplejson) as AFL-2.0. `fittedtext` compares with the
  text less the parts of 20 words or more the input lacks: 3 are left, none a
  wrong licence at 0.8. `TEXTS` names 35 more. Of 19,390 real files one answer
  moves (dbus-python: AFL-2.0, wrong, to none: several texts).
- **A short part is never left out.** Most parts under 20 words are titles: with
  the title left out as well, OLDAP-1.1 was found in NBPL-1.0, which has its
  terms under another title. Known limit: a made-up copy of OLDAP-1.2 without
  its note, under the title of OLDAP-2.5, answers OLDAP-1.1.
- **A cut text and the search of whole texts.** It doubts only another cut text
  (ECL-2.0 cut to the input doubted a shortened Apache-2.0). Where it is
  doubted itself it claims no place, so the whole text or the core may still be
  named (ZPL-2.0).
- **The fingerprint bonus.** All fingerprints of AFL-2.1 are in the essay a
  copy leaves out, so AFL-2.0 alone got the bonus for words both hold. The
  closest licence, when compared without optional parts, gets the bonus of its
  rivals' n-grams if it holds all that the input has and the text compared has
  no fingerprint of its own.
  Rejected: the bonus for every candidate (a one-line piece of MIT answered
  JSON), and for every one compared without parts (a cut OSL-3.0 answered
  TGPPL-1.0, which holds its words; HPND-sell-variant with another holder
  answered its `-critical-systems` variant), and for one that lacks some of the
  n-grams of the input (OSL-2.1 without its head answered AFL-2.1).
- **The cut rejected.** A cut that kept a core only when it had nine tenths of
  the words or fewer was measured and rejected: it kept 77 cores where 440 have
  fewer words (78 of 442 with the word boundary rule) than the whole text. A
  licence whose core was cut then competed on its whole text with a neighbour
  scored on its core, and lost: CC-BY-SA-4.0 (core 0.92 of its words) lost its
  answer to CC-BY-NC-SA-4.0, and CC-BY-SA-2.5 (0.9004) to CC-BY-SA-2.0. All 440
  shorter cores are stored instead, for +3.4 MB in the database; neither answer
  moves. With the word boundary and twin rules above, 442 are stored.
- **Cores alike, licences not.** OLDAP-1.1 and OLDAP-1.2, and OLDAP-2.2.2
  and OLDAP-2.3, differ only in an optional version line, so their cores are
  one text. A copy of the core scores 1 for both, and the tie-breaker answers
  OLDAP-1.1 (`main`: OLDAP-1.1 at 0.98) or OLDAP-2.3 (`main` the same).
  Dropping every core another licence shares was measured and rejected: a
  core copy of OLDAP-1.1 or OLDAP-1.2 then answered NBPL-1.0 at 0.994, a
  confident wrong answer. No core equals another licence's whole text.
- **Word order.** `token_sort_ratio` ignores word order, so HPND's grant
  sentence reversed scores 0.936 against HPND's core (`main`: no answer).
  `main` already answers a reversed whole text (reversed MIT: MIT at 1);
  the core carries that to inputs of a core's length. Left as found:
  contrived input.
- **Cost.** A core is scored only for an input of about its length, so the
  cost does not grow with the number of cores. Pinned by
  `tests/test_coretext.py` and `tests/test_core_similarity.py`. Build 5 of the
  database stores the cores: `licenseid update` rebuilds an older one.

### 13. A head query without copyright notices (`retrieval.py`, 2026-11-24)

Gone in 0.10.0. The record moved:
[matching-before-0-10.md](matching-before-0-10.md#13-a-head-query-without-copyright-notices-retrievalpy-2026-11-24).
