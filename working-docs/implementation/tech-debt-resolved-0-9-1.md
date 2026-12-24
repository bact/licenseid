---
Created: 2026-11-18
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolved tech debt, 2026-11-18 to 2026-11-26

Items of [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md)
resolved from 2026-11-18 to 2026-11-26, in the order they were resolved;
split on 2026-12-24 from
[`tech-debt-resolved-0-9.md`](tech-debt-resolved-0-9.md), which keeps the
entries of 2026-11-17. The later ones are in
[`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md). Item numbers are
the roadmap's. Which log holds which item:
[`tech-debt-resolved-index.md`](tech-debt-resolved-index.md).

## Small leftovers of items 35, 46, 50, 53 and 55 (PR #223, 2026-11-18)

Planned and measured on `main` da544cb with a copy of the real database
(SPDX List 3.29.0). No answer of the library moves: tools, tests and notes.
PR #223.

- **Item 35, `exclude` read only by Tier 1** (PR #211): verbatim MIT,
  Apache-2.0, BSD-2-Clause and 0BSD texts with `exclude=[ID]` no longer list
  the ID. **A deprecated row with no text answering a GPL README** (PR #212):
  the README "GNU General Public License version 2" gives `GPL-2.0-only`
  0.915 under `auto` and `as-written`, warning `variant not stated`. The
  repeated-text bullet stays open.
- **Item 46, condition words for empty input**: right already. `--text ""`,
  `--text "   "`, an empty file and `resolve ""` print `ERROR: input: empty:
  <where>`, exit 2. **The METADATA of a dev build**: a dev version is written
  in PEP 440 normal form (`0.9.0.dev0`) at the version bump, a line in
  `release-process.md`. Open still, among others (roadmap item 46): `hint`
  against the filters, the API names, `is-*` on several tags, a garbage
  `--db`, `update --source packaged` samples, and the `wal_copy_without_wal`
  and `damaged_fts_shadow_table` failures (8 on `licenseid310` with SQLite
  3.51.0, on `main` too).
- **Item 50, no-section `license = "MIT OR ISC"`** (PR #219): no answer, with
  `too few words for text: operand not resolved` (the line is a `key = value`
  line, and no measured value has that shape). **`disambiguate_whole`**
  (decided 2026-11-17, PR #221): it stays. **The harness database**: the
  `value`, `id` and `name` golden kinds run on the full List
  (`tests/harness_db.py`, `DECLARED_KINDS`); `long`, `short` and `mixed` stay
  on the long-text fixtures, because the full List moves 10 of their rows,
  two of them losses (`libpng-1.6.35` in mixed content, a name hit lost to a
  text match under 0.5: a finding for the name tier). On the full List 3 of
  the 6 `id_deprecated` rows equal the golden and 3 answer the bare ID
  (`GPL-2.0`, `LGPL-3.0`, `AGPL-1.0`: `yes`, as a bare deprecated ID stays as
  written, #212), listed in `tests/harness_changes_variant.py`. The golden
  headers still say "long-text fixtures" until the release regeneration.
- **Item 53, a cut `-shm` of a legacy WAL database**: closed as a known
  limit (`cross-platform.md`). It needs a database built before 0.4.2 and
  never `update`d since, a connection held open, and a `-shm` cut by another
  program; private alpha, one user. Rejected: refusing a WAL file with a
  `-shm` in the readiness check, and `locking_mode=exclusive`.
- **Item 55, the four URL pages without a count** (`mozilla.org/mpl/2.0`,
  `opensource.org/license/mpl-2-0`, `opensource.org/license/ofl-1-1`, the SIL
  `ofl_web` page): kept. The List gives each to the licence and its variants
  (`MPL-2.0` and `MPL-2.0-no-copyleft-exception`; `OFL-1.1`, `OFL-1.1-RFN`,
  `OFL-1.1-no-RFN`), which is the evidence, so the page computes it (column
  "The List gives the page to", `measure.list_owners`) and the test checks
  the four of `evidence.LIST_PAGES` against the List. A fifth row still needs
  a survey count. **A trove name with no count shows a dash**: correct, as the
  page says "A dash is no count recorded".

## `hint` obeys the filters; the API names (PRs #224, #227, 2026-11-18)

Item 46.

Built in PR #224 (branch `hint-obeys-filters`). Planned and measured
on `main` f28fa39 against a copy of the real database (List 3.29.0, 740
rows), then reviewed twice (Opus). The owner decided D1 a, D2 a (with the cap
below) and D4 a.

- **H1 to H5, built.** `retrieval.get_candidates` no longer adds a hint;
  `retrieval.hinted_candidates` builds the hint candidates and passes them
  through `_filter_candidates`, and `detector._run_tier1_and_tier2` adds them
  last (`add_unseen`), after the markers and the mixed-content search. So
  `exclude`, `only_common` and `only_spdx` drop a hint (H1, H2); a marker's
  candidate with text is kept (H3); a hint no longer counts towards the
  fewer-than-5 gate of the mixed-content search (H4); a hint ranks on its
  text (H5).
- **Measured, before and after** (real database): MIT text with `exclude`
  and `hint` of MIT: MIT at rank 49 of 50 (0.0805) to no MIT. JSON text,
  `only_common` and `hint=["JSON"]`: JSON at rank 17 of 18 (0.0805) to JSON
  first, 1.0, exact (its heading's candidate; the hint adds nothing).
  `GPL-3.0-only` hinted on the MIT text: rank 50 (0.0) to rank 46 (0.5256).
  A bare `GPL-2.0` hint under `auto`: its twins from rank 50 and 51 (0.005
  and 0.0) to 41 and 46 (0.548 and 0.538). The top 4 of the GPL-2.0, MIT,
  BSD-3-Clause and Apache-2.0 texts, under `auto`, `as-written`, `only` and
  `or-later`, with and without a bare `GPL-2.0` hint, keep their order. No
  golden answer uses `hint`: 0 moves.
- **Cost, and the cap.** A hint's text costs a Tier 2 pass. `detect()` of
  the MIT text on the real database: 0.8 s with no hint (the same with a
  hint of no text), 1.6 to 2.0 s with 50 hints with text, 3.4 to 3.8 s with
  200, about 10 s with all 740. So `retrieval.MAX_HINTS_WITH_TEXT` is 50: the
  first 50 IDs of `hint` (after the deprecated-ID upgrade, in the order
  given) carry their text, the rest are added with none and score 0, as
  before. A deprecated row has no text (`GPL-2.0` kept as written under
  `as-written`, the `-with-` IDs): it scores 0 too. Documented in
  `docs/python-api.md`.
- **Which candidates each filter drops** (documented): a hint passes the
  filter function of full-text search, but marker candidates and the names of
  mixed-content sections pass `exclude` only. So `only_common` drops a hint
  and keeps a heading's answer.
- **A1, built.** `ToolInfo` (one `TypedDict`: `name`, `version`, `url`,
  `purl`) replaces `Resolver` and `Component` (the same four keys; no user
  outside the package, grepped over `~/projects`), for `Resolution["resolver"]`
  and `["components"]`. `licenseid` exports `ToolInfo`, `DetectOptions` and
  `Variant` (the type of `DetectOptions.variant`). JSON keys and values do not
  change.

## Grant subject in the name tier (B1c, PR #225, 2026-11-18)

Tier 0's `namerules.cut_version` took the number before any "or later" or
"+" as the licence's grant: `Apache License 1. Requires Java 1 or later`
answered `Apache-1.1`. It reads grants through `grantsubject` now, and the
name tier doubts a GPL hit for a Lesser, Library or Affero name.

- **Cut rule** (`namerules.cut_version`): only a grant of the hit's own
  licence (`grants_licence`) exempts a cut number, and only where the hit's ID
  carries a grant (`-or-later`, `+`): `GNU Lesser General Public License v2 or
  later` stays LGPL-2.1-or-later, `Apache License 1 or later` names no row
  of the List and gets no answer (`resolve()` refuses it too). A grant
  exempts one written number, compared with `classify.same_version` (`GNU Free
  Documentation License v1 or later. Requires Java 1 or later` is none: the
  tool's `1` was the minor that tied GFDL-1.1-or-later above its twins).
  `namerules` reads no `OR_LATER_PHRASE` and no `PLUS_OPERATOR` any more.
- **Whole version** (decided D-6): the version written in full exempts the
  cut only where the name has it: a run that follows, within three words,
  the word the name's run follows (`license` of `Apache License 1.1`;
  `through` of `PNG Reference Library License v1 (for libpng 0.5 through
  1.6.35)`; `AGREEMENT Version 1.1.0` of the eGenix title). `Requires Java
  1.1`, `built with Ant 1.1`, `Python 2.1` (AFL-2.1 for `Academic Free
  License v2. Requires Python 2.1`) no longer count. The first form, "right
  after the name's last word", lost `libpng-1.6.35` for eight sentence
  templates and one `eGenix` text window in the sweeps: the rule is per run
  of the name, with a reach of three words (`_NAME_REACH`).
- **Family rule** (D-2 c, `namerules.names_other_gnu_licence`): a `GPL-*` hit
  is doubted where every "General Public" of the input has Lesser, Library or
  Affero before it, a `GNU` between aside (`grantsubject.MODIFIERS`, now
  exported). It needs no grant: `GNU Lesser General Public License v2.0 only`
  was `GPL-2.0-only`. An input that writes the plain GPL's name too (`GNU
  General Public License v3.0 or later. Not the GNU Affero General Public
  License`) keeps its answer: the first form of the rule scanned the whole
  input and lost seven such right answers (found in review). The first design
  (`grant_of_another`, a grant of another family on the hit's number) needed a
  second number reader and missed the `only` form.
- **Not changed**: D-3 (`with` over three words) and D-4 (`Modified
  <name>`), recorded in roadmap item 47 with the wrong answers found on the
  way; `General Public License (Lesser) v2.0 or later` and `General Public
  License, Lesser, v2.0 or later` (the modifier not before "General Public")
  still answer `GPL-2.0-only`.
- **Measured** (the real 3.29.0 List, `main` against the branch, top at
  0.85): raw licence texts and headers, 19,723 windows: 0; phrase
  windows 1,548: 0; the name in 14 templates, 10,360: 0; PyPI sample 463: 0;
  the 12-template cut and full-name probe, 5,619: 407 to none, every one a
  cut version that #219 decided gets no answer; `tools.golden`, every part:
  as the golden.
- **Tests**: `tests/test_name_tier_grants.py` (the List's names), made-up
  rows in `tests/test_namehits.py` (`Cutg`, `Plusg`, `Rng`, `Egx`,
  `GPL-9.0-*`); two rows of `test_a_cut_version` flipped (`Cut Name 1 or
  later`); two rows left `BUGS` of the leftovers for `DECIDED`, with five
  new ones. Mutants of the cut rule, the reach and the family rule are all
  killed.

## A List name wrapped in marks (item 50, PR #226, 2026-11-18)

`*Apache License 2.0*`, `# Apache License 2.0` and `*Mozilla Public License
2.0*` answered exact by name in `detect` while `resolve()` said `not found`.
The same marks round `MIT License` were already refused
(`character dropped: U+002A`): a name a loose ID reads met the guard against
dropped marks, a name of the List-name table did not. Decided (D5 a): refuse,
precision over recall. PR #226.

- **Built**: `dropguard.edge_marks`, `resolvereason.wrapped_name` and
  `resolveleaf._refuse_wrapped_name`, called in `_base` after the List-name
  lookup fails and before the `+`/bracket early return. One guard in the
  resolver; no change to the name tier: `detect` refuses through
  `resolvereason.refuses_text_match` (no answer, warning `too few words for
  text` under 10 words; from 10 words on, see the review finding below).
- **The rule** (the first plan, "strip everything that is no letter,
  separator, bracket or quote", was wrong: it refused `Apache License 2.0,`,
  `MIT License:` and `MIT License++`, and missed `- Apache License 2.0`):
  from the start every character that is no letter, digit, bracket or quote
  mark (white space, dashes and dots too: it subsumes `lead_marks`); from the
  end the same, but a `+`, a dash, `_` or `.` stays. Quote marks (`'` and
  the grave accent too) and corner brackets stay at both ends: a name with
  quote marks inside (`BSD 3-Clause "New" or "Revised" License`) is not
  unwrapped by the quotes step and stays read. The reason names the cut
  marks only (`*Sun PPP License (2000)*` is `U+002A`). The core must be a List
  name of exactly one ID, and what was cut more than one end mark of `.,;:`
  at the end, or anything at the start.
- **Measured** on `main` f28fa39 and the branch (SPDX List 3.29.0): 0 of 520
  golden and PyPI values move; the full golden moves 0 answers; the
  linear-time check on `"*" + "x " * N + "*"` and `"*" * N + "Apache License
  2.0"` is the same as `main`.
- **Moves**, besides `resolve()` and the `detect` text channel: a `license`
  field `*Apache License 2.0*` or `# Apache License 2.0` goes from
  `Apache-2.0` exact to no answer; `MIT OR *Apache License 2.0*` has the
  reason `character dropped: U+002A` (was `operand not resolved`);
  `*Apache License 2.0*; MIT` has `operator not stated: ;` (was `not found`).
- **Left** (known gaps; roadmap item 50): `*Apache License 2.0*.` (marks
  after an end mark) and `1. Apache License 2.0` (a list number) still answer
  `Apache-2.0`, exact, by name.
- **Review finding, fixed** (long names): from 10 words on, a refused
  wrapped name went on to the text tiers, as `Name*` did on `main`, and the
  text could answer another licence (`*European Space Agency Public License
  (ESA-PL) - V2.4 - Strong Copyleft (Type 1)*`: `ESA-PL-strong-copyleft-2.4`
  exact on `main`, `ESA-PL-weak-copyleft-2.4` at 0.8722 on the first branch).
  Measured on the 708 List names of one ID, each in 8 wraps (`*N*`, `# N`,
  `- N`, `~N~`, `|N|`, `<N>`, `*N`, `N*`; 5664 values; 128 of them names of
  10 words or more), `detect()` top answer, `main` against the first branch:
  at the 0.85 bar 3486 went to none, 56 kept the ID but turned inexact
  (35 of them 10 words or more), 7 went to another licence (all the ESA-PL
  name), 2115 stayed; with no bar (the top of the API list) 84 went to
  another licence. `main` answered another licence for 1 (`N*`). Now
  `detector._short_text_refused` asks `resolvereason.no_text_answer`: a
  refused value that is a listed name in marks (`resolvereason.wrapped_name`,
  the guard's own test) has no answer from 10 words on, and under 10 the
  `too few words for text` warning as before. All 5664 values have no answer,
  with or without the bar; 0 another licence; the 35 inexact right answers
  are lost (precision over recall, as under 10 words). Any other refused
  value of 10 words or more is matched as before.
- **Left**: `_Sun PPP License (2000)_` is `not found` (was `character
  dropped: U+005F`; refused either way), and a `license` field with a mark
  only at the end (`Apache License 2.0*`) still answers.

## 0.9.1 (PRs #230 to #235, 2026-11-19 to 2026-11-20)

Small fixes, each with its tests, mutation check, golden and a `probe_real`
run against the last tag (0 moves of a right answer). Plan: roadmap item 58.

- **#230**: Tier 2 candidate scoring moved to `similarity.py`; `detector.py`
  735 to 675 lines. No change in answers.
- **#231**: `urls_as_ids` reads an encoded "+" (`GPL-2.0%2B`) as the literal
  one: `exact` and `VARIANT_STATED` true.
- **#232, #234**: a bare `MIT++`, `MIT +`, `GPL-2.0-only+`, `(MIT)+` warns
  `too few words for text`. The predicate of a stray "+" lives in
  `detector._match_text`. Review finding fixed in #234: a stray-plus value of
  10 words or more reached Tiers 1 and 2 and could answer; now none.
- **#233**: `MIT or later.` is `separator` with an `end mark` step, not
  exact (`resolveleaf._single`, `resolvefirst.was_cut`). Known gaps are in
  `docs/resolve.md`.
- **#235**: bug 4. `GNU General Public License version 2.0, requires Python
  3.8 or later` answered `Python-2.0`: `token_set_ratio` ignores order and
  gaps, and "written whole" was checked only for tied names. A class: 133 of
  672 probes of `... version 2.0, requires <word> 3.8 or later` answered a
  wrong name, 0 now. Fix: `namehits._names_another` reads the other name
  without its grant (`_without_grant`, shared with `_stands_apart`); no new
  rule. Rejected: a gap or order measure on one hit (22 right scattered hits
  are out of order), a coverage share (right and wrong answers overlap), a
  scorer change (changes Tier 0 for every input). Moves on the 34 grant-row
  names: 30 of 121 inputs, all answer to none, each naming two licences
  (`MIT License, GNU General Public License v2.0` gave `MIT`). Review: no
  right answer moved over about 10,000 inputs; stripping the hit's own name
  too changed nothing and was dropped. Time: 3.4 ms per call, as `main`.
  Left: no "GNU" in the text; `GNU General Public License v2. Requires
  Python 2.0 or later to build`; `PSF License version 2.0 requires Python
  3.8`.

## Item 60: copies of the Apache-2.0 text answered BSD-4-Clause (2026-11-25)

Found 2026-11-23. Cause: `bsdclauses.bsd_clause_id` took the highest number
of the lines `N. Redistribution|Neither|...`, and the Apache-2.0 section "4.
Redistribution. You may reproduce..." alone read as BSD-4-Clause. The marker
(0.95, floor 0.9025) beat the text score of two or more copies (SIMILARITY
0.155 at two, 0.017 at twenty). Fix, two rules:

- The keyword is `Redistributions?` followed by `of` or `in` (`_RE_CONDITION`):
  the BSD conditions read "Redistributions of source code", "Redistributions
  in binary form"; the Apache heading "Redistribution." matches neither.
- The numbers found must be exactly 1 to N with no gap (a repeated text keeps
  its answer); otherwise no reading. Review found the case the gap rule alone
  misses: an Apache-2.0 text and a BSD-3 text in one file (grpcio, torch,
  numpy) give 1, 2, 3 and the Apache "4.", so 1 to 4 and BSD-4-Clause at
  0.9402. The keyword rule leaves 1 to 3, BSD-3-Clause.

- **Measured** (build 6 database; base is `main`; 16,803 texts: the 826 List
  texts of the 3.29.0 tarball as written, not `search_text`, which is
  normalised and has no "N." lines; `license-text-long` and `-short` with
  their distortions; mixed-content fixtures; 499 real LICENSE files):
  `bsd_clause_id` moved on 371 texts against base, 289 for the gap rule
  alone. `detect()` moved the top answer of 16 against base (7 long, 2
  short, 7 real) and 4 against the gap rule alone (real files: grpcio, torch
  and numpy BSD-4-Clause to BSD-3-Clause; pandas `CATOSL-1.1` to
  BSD-2-Clause, 0.9377, still not BSD-3-Clause).
  Of the 16, 3 are now right (`BSD-2-Clause-Views`, `BSD-3-Clause-Tso`,
  `xinetd`), 13 another wrong or below-threshold answer; 0 right answers
  lost. 38 List texts lost their marker (Apache-2.0, Apache-1.1, OLDAP-2.2.2
  to 2.6, Sendmail, ...; OLDAP-2.7 and 2.8 BSD-3 to BSD-2) with the top
  answer unchanged. Two are BSD-named: BSD-Inferno-Nettverk (numbers 2, 3)
  and BSD-Mark-Modifications (1, 2, 4); their top answer is unchanged. No
  plain BSD-N-Clause text moved; no mixed-content fixture moved.
- **Left**: a marker floors a text's score at 0.95 times its confidence
  whatever its similarity; on a multi-licence file another marker now
  answers (Pillow `GPL-2.0-or-later` 0.874, scikit-learn `Apache-2.0`
  0.884): item 67.

## Item 67: a marker floor answered a file of several licence texts (2026-11-25)

Found in the fix of item 60. Cause: a marker of confidence `c` (0.85 or
more) sets a candidate's score to at least `0.95c`
(`similarity.calculate_final_score`), whatever its similarity, on every input
but a pure long text with `c` under 0.94. In a file of several licence texts
the marker reads one of them and answers for the file: Pillow 11.2.1's
`LICENSE` (11 texts, none GPL) `GPL-2.0-or-later` 0.874; pandas 3.0.6
`BSD-2-Clause` 0.9377; grpcio 1.65.5 `BSD-3-Clause` 0.9402.

- **Rule** (owner's choice of five measured, 2026-11-25): the floor stays
  unless the input is longer than the marker's licence text (`COVERAGE` above
  1.05, the top of the "whole text" band) and the whole-text search of
  `TEXTS` finds texts that are not all the marker's licence's (its same-text
  group, an `-only`/`-or-later` twin, a deprecated ID's replacement, an
  exception dropped). Then the candidate keeps the additive `0.05c` only. It
  acts on positive evidence alone: a search that finds nothing keeps the
  floor, so a text the search cannot confirm (PyTorch's BSD-3-Clause with a
  copyright block inside, item 64) answers as before.
- **Code**: `similarity.floor_lift` (what the floor added; the score keeps its
  five arguments) is stored as the internal `floor_lift`; `markerfloor`
  takes it back in `LicenseDetector._rank_candidates`, before the
  fingerprint bonus and the sort. The search runs once per input, only where
  a floor binds above coverage 1.05, and calls `wholetexts.found_rows`
  directly, not `textnames.held_texts`: terse `detect`, `is-*` and `is_*()`
  give the same answer as `-v`.
- **Rules rejected** (measured on the plan's probe): no floor at all loses 55
  right fixtures and 4 right real files (sphinx's `LICENSE.rst` would answer
  Sleepycat); a similarity bar (0.5 to 0.8) loses 40 to 55 right notices,
  whose similarity (0.22 to 0.6) is that of Pillow's misfire (0.53); coverage
  alone (1.05 to 2.0) loses pytorch.txt and sphinx; "the texts found must
  hold the marker's licence" loses pytorch.txt, whose text the search misses.
  Any bound from 1.05 to 1.3 gives the same answers.
- **Measured, the plan** (`main` 4c5d13e with the rule patched in; build 6,
  List 3.29.0): of 6,543 inputs (499 real licence files, 6,044 fixtures), 94
  have their top on the floor; every misfire of the item is above coverage
  1.05, and under 0.8 the floor lifts 60 right notices and pointers. 16 answers
  at 0.85 move, golden none: Pillow, pandas, grpcio and the Saxpath
  `tail_2000` fixture lose a wrong answer; numpy 1.26.4 to 2.2.6 and scipy
  1.13.1, 1.15.2 (`LGPL-2.1-or-later` 0.9472), numpy 2.4.6 and scipy 1.17.1
  (`BSD-3-Clause-Open-MPI` 0.9525) now answer `GPL-3.0-only` 0.92 to 0.93
  (bundled, wrong either way: item 59); four files lose a partial answer
  (numpy MT19937 and highway `BSD-3-Clause`, tensorboard `Apache-2.0`, the
  torch 2.6.0 `NOTICE` `BSD-3-Clause`: each names one licence of a file that
  holds several). Right answers lost: none. Cost: the search on 25 of 499
  real files, +23 ms each (+4.5 percent) on terse `detect`.
- **Measured, the build** (b98707d against 4c5d13e, a build-6 database of
  List 3.29.0): the 6,044 fixtures (1,665 long, 4,170 short, 183
  mixed-content, 26 curated) move one top answer, the Saxpath `tail_2000`
  (`BSD-3-Clause` 0.9025 to `OpenSSL` 0.8376, `TEXTS` `Saxpath`), as the plan
  says; `python -m tools.golden`: no row moves. The 499 real files were not
  run again: their scratch copy was lost; the plan's 15 real changes stand
  from the patched probe.
- **Review fix: look-alikes held back** (2026-11-26). With the floor gone a
  look-alike the file does not hold could win: a BSD-3-Clause and a
  BSD-2-Clause text answered `Sleepycat` 0.9103 (on 4c5d13e `BSD-3-Clause`
  0.9472), BSD-3 and BSD-4 `Sleepycat` 0.9264, BSD-4 and BSD-2 `Sleepycat`
  0.9149. Now, where `doubt_floors` takes a floor back, it drops from the
  ranking every candidate whose licence is none of the texts found
  (`markerfloor.found_in`: same-text group, replacement ID, exception
  dropped); one of them stays as scored (numpy `GPL-3.0-only`, item 59). The
  same search, no second one; text candidates only (Tier 0 and declared
  values never reach `_rank_candidates`). Measured against 4e11b37 (build 6,
  List 3.29.0): 596 real files, no answer at 0.85 moves; seven tops under
  0.85 change, six from a look-alike (`APL-1.0`, `CATOSL-1.1`, `NPL-1.1`,
  `RPSL-1.0`, `LGPL-3.0-or-later`, `GPL-3.0-only`) to one of the texts
  found, and a numpy 2.4.6 `LICENSE.md` from `BSD-3-Clause` 0.7375 (its text
  not found) to `MIT` 0.5688. 6,044 fixtures: one moves, the Saxpath `tail_2000`
  (`OpenSSL` 0.8376 to no result: its one text found, `Saxpath`, is no
  candidate, so `TEXTS` is empty too). The reviewer's 31 synthetic files:
  every look-alike top (`Sleepycat`, `FSL-1.1-MIT`, `XFree86-1.1`) is gone,
  none answers at 0.85. `python -m tools.golden`: no row moves. Time
  (100 real files, base, 4e11b37 and the fix interleaved, best of 3): median
  ratio to base 1.00 for both; the 1.15 of the earlier run came from running
  base and branch one after the other. The search runs on 27 of 596 files.
- **Left**: floor misfires under coverage 0.8 (docutils `COPYING`
  `GPL-3.0-or-later`, a GPL "Secondary Licenses" clause in a distorted EPL-2.0
  copy); scikit-learn `COPYING` `Apache-2.0` 0.884 is similarity, not the
  floor (item 59). A record of no answer has `TEXTS` empty (item 59).
- **Left, no-answer record**: the Saxpath `tail_2000` fixture now gives
  `REASON=no match` and empty `TEXTS`, though the search found `Saxpath` (not
  a candidate); tied to item 59.
- **Left, old database**: a database older than build 5 has no `same_text`
  groups, so `--top` drops the other `-only`/`-or-later` twin of a text found
  (the printed answer is unchanged; the database warns `build vN outdated`;
  since 0.10.0 such a file is not ready and `update` rebuilds it).

Item 35's last open bullet (`LICENSE`, Apache-2.0, three times over answered
`BSD-4-Clause` 0.9025 through the floor) was fixed by PR #242: on 4c5d13e and
on this branch it answers `RPSL-1.0` 0.7267, no answer at 0.85 (`TEXTS`
`Apache-2.0`); twice, `Apache-2.0` 0.7444. No marker floor binds. Item 35 is
closed.

## Item 59: a file of several licence texts (2026-11-26)

A text answer stands only when its text is the first whole text found
(`firsttext`); a record of no answer carries `TEXTS`, with `REASON=several
texts`; `TEXTS` is in file order; `texts()` in the API. On 596 real files the
14 answers of the plan move to none (13 wrong: numpy, scipy, scikit-learn,
mypy, roman_numerals; 1 right lost: pytype), terse and `-v` agree. Details,
the options rejected and the numbers:
[`whole-texts.md`](whole-texts.md), section 9.
