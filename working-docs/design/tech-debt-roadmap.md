---
Created: 2026-08-19
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Tech debt roadmap

See also:
[`complexity-and-file-size-roadmap.md`](complexity-and-file-size-roadmap.md)
for code-health/complexity debt specifically. This doc and the two
files it names below track the rest.

Priority = (Impact + Risk) × (6 − Effort), each scored 1-5; same scale as
the complexity roadmap, so the two lists can be read together.

Item numbers are the roadmap's own and never reused: a gap is an item in the
reading file or the data file below, or a resolved item, kept in the five
files under "Already resolved" at the end. Each open item says where it
came from. Item 51 (decided
and pinned, 2026-11-17), 53 (a known limit, 2026-11-18), 56 (a hang in the
CLI matrix, found 2026-11-16), 35 and 67 (the marker floor, 2026-11-25) are
resolved. Items 55 (PR #214, 2026-11-16), 54 (PR #217, 2026-11-16), 47
(PR #219, 2026-11-17) and 57 (2026-11-26) are built; their leftovers stay open.
Item 2 (data file) waits on an upstream release. Release 0.10.0 (2026-11-28)
is the new detection engine (PR #249). Items 13 and 68 are resolved for 0.10.1
(PR #256, 2026-11-28: no look-alike that nothing names beside a text found
whole). Item 82 is resolved (PRs #282, #290, #298). Items 80 and 81 are
resolved (PRs #257, #284, #286, #287; they left items 83 to 85). Item 69 is
resolved (PR #320). Item 70 is resolved (PRs #325 to #327, 2026-12-08);
item 87 is resolved (PR #334). Release 0.10.2 (2026-12-10) holds items 69,
70, 79's families and 87. Items 88 to 90 are resolved (2026-12-16) but for
their leftovers, item 91; release 0.10.3 (2026-12-20, PRs #338 to #348)
holds them and item 78's file name in the CLI, and its review left item
92. A choice stated in prose beside its texts is read as one expression
(item 91, PR #353; its short and GNU-only choices stay open). Release
0.10.4 (2026-12-23, PRs #353 to #356) holds item 91's reader, the kernel
BSD "Alternatively" text and item 92's "version 3 or greater" fix. Next:
dulwich's choice (item 91, 0.10.5); then items 79 (`relation()`), 84 and
85. Item 83 is resolved (2026-12-23), item 61
(2026-12-24). Item 93 (2026-12-21) plans to split
evidence from decision: item 91's reader is the shape of its first step,
and item 71 waits on its second. Items 71 to
75 were found while that engine was built; 72 waits on 71. Items 76 to 78
(2026-11-28) are for after 0.10.0. The open items that need a rule or a
decision before a fix are grouped in
[`matching-rules-redesign.md`](matching-rules-redesign.md) (2026-10-02);
item 31 is that revision.

The open items on reading a declared value or a name (`resolve()`, the
name tier, `--variant`, `EXACT`, the lists page: items 26, 46, 47, 49, 50,
52, 54, 55, 58, 63, 79, 84, 85) are in
[`tech-debt-roadmap-reading.md`](tech-debt-roadmap-reading.md), split
2026-11-24 at the size limit.

The open items on the database, the environment, the cost of a call and
the user docs (items 2, 10, 57, 75, 76) are in
[`tech-debt-roadmap-data.md`](tech-debt-roadmap-data.md), split
2026-11-28 at the size limit. This file keeps text matching.

## 28. A two- or three-word phrase from a licence text scores 1.0 — Priority 16

Any short phrase found verbatim in a licence text answers that licence with
certainty. `license identifier`, or an `SPDX-License-Identifier:` tag with
no value, answers `CAL-1.0` at 1.0, and `is-osi` then says yes. `main`
behaves the same; found in review of PR #66 (2026-10-01).

A tag that is no expression used to fall through to Tier 0 the same way:
under 30 words, `SPDX-License-Identifier: MIT OR` answered MIT at 1.01.
Fixed in PR #67, where refusing `LicenseRef-MIT+` made its tag answer MIT
too: Tier 0 now matches the input without its tags, which Tier 0.5 has
read (`MarkerDetector.without_spdx_tags`).

A single word that is part of a licence's name answered it at 1.0 the same
way, through the token-set name match (review of item 22, 2026-10-02):
`BSD` answered `0BSD`, `the` answered `MirOS`. Fixed in PR #168: words a
longer name only holds are no name. Under ten words, PR #161 already gives
no text match to an input `resolve()` refuses, so what is left here is a
phrase of ten words or more that several licences share
(`Redistribution and use in source and binary forms, with or without
modification, are permitted` answers BSD-2-Clause at 1.0). The leftovers of
PR #168 are item 47.

- **Measured 2026-11-25** (plan of item 67): this is not the marker floor. The
  phrase scores 1.0 in Tier 2 (fragment similarity 1.0, `text_evidence` 1
  from 40 characters, coverage 0.07), and several licences tie at 1.0 (the
  BSD phrase: BSD-2-Clause and BSD-2-Clause-Darwin; the MIT grant phrase and
  the warranty line: Clips). The rule "a fragment that several unrelated
  texts hold at 1.0 gives no answer", on the short fixtures: 569 answers tie
  at public score 1.0 with another text group; it would remove 327 wrong
  answers and lose 242 right ones, and move hundreds of `detect_short.tsv`
  rows. Its own PR under item 31 (certainty of a fragment), with a rule that
  keeps a fragment's unique words as evidence: Effort 4, Risk 3.
- **Direction**: a verbatim hit on a few words is evidence, not an answer.
  Cap the score of a Tier 0 text hit below 1.0 when the phrase is shorter
  than some minimum, or require it to cover a share of the licence's
  distinctive words, so `is-*` answers no for it.
- Impact 2, Risk 2, Effort 2.

## 31. Revise the matching rules: grammar, certainty, ranking — Priority 12

Come back to this and think it through systematically, for one consistent
answer: so far each fix has patched the one case that was found. Whether a
value is an SPDX expression is decided in several places, each with its own
partial grammar:

- `identifiers.leading_expression` (where an expression ends in a value);
- `identifiers.is_simple_expression` and `_SIMPLE_SHAPES` (one license);
- `plusoperator.PLUS_OPERATOR` and `strip_plus_operator` (which "+" is
  the operator, since `py_spdx_license` cannot parse it);
- `exprparse.parse_expression` (`py_spdx_license` with unknown IDs
  allowed, behind the cost budget of item 26);
- `exprflags.expression_flags` and `markers._synthetic_candidate` (a
  recognised ID);
- `identifiers.qualify_trailing_grant` and the deprecated-ID tables.

Cases found one at a time: a "+" after an exception (PR #61), a dangling
operator or an unbalanced bracket (PR #61), a "+" after a `LicenseRef-*`
(review of PR #67: it answered as a valid SPDX license from a tag, `--id`
and text), and "or later" after an ID with no or-later form (review of
PR #68: `SPDX-License-Identifier: MIT or later` answers `MIT OR later`,
as if `or` were the operator and `later` an ID). Each time the rule went
into one place, and the others were checked by hand. Found on 2026-10-01;
the user asked to return to it.

**Decided (2026-10-01)**: no more one-off fixes of these edge cases. The
last were in PR #67 (a "+" after a `LicenseRef-*`, and a short input's
refused tag matched as a name). The next step is a revision of the
license matching rules as a whole, of which this grammar is one part:
which tier may answer what, and with how much certainty (item 28 is the
same question for short text; item 30, resolved, was another).

**Ranking (2026-10-02)**: rethink the internal ranking in the same
revision. Each tier ranks on a key of its own scale (a tag 1.0, an exact
name or ID 1.0 or 1.02, a look-alike name 1.01, a text match up to about
1.08 with its bonuses), and the tiers never meet in one list, so the scales
were never made comparable. Item 22 caps the public score to 0-1 and adds
`exact`, which keeps the order but shows several answers at 1. Separate
certainty (how the answer was found, and whether exactly) from closeness
(how alike), and rank on both, so that a capped score is no longer needed.
Decide there too what an exact text is: item 22 asks for the whole input
equal to the License List's text after normalisation, so a filled-in
copyright line or a title makes a real licence file not exact, where the
SPDX matching guidelines let both differ (replaceable and omittable text).
A text with a leading byte order mark (BOM) given as `--text` keeps it and
is not exact, though the same file is.

- **Areas and decisions**: grammar, certainty and ranking are areas 1-3 of
  [`matching-rules-redesign.md`](matching-rules-redesign.md).
- **Direction**: one reader for the SPDX grammar (Annex D:
  `license-id ["+"]`, `license-ref`, `WITH`, `AND`, `OR`, brackets, and the
  case rules for operators and prefixes) that returns a typed tree, with
  the other judges derived from it; and a table-driven conformance test
  written from the grammar, not from the bugs. Decide `NONE` and
  `NOASSERTION` there too. Weigh delegating to `py_spdx_license` once it
  parses "+" (upstream issue #1) in linear time (item 26).
- Impact 2, Risk 2, Effort 3.

## 11. Probe-anchored windowing — Priority 15

The one large remaining lever on `fragment_similarity`'s dominant cost:
reuse the existing 60-word probe's match location instead of re-running
a full realignment scan. Deliberately deferred because it changes
the window that the CLI's `--diff` flag shows (recomputed through
`diff_pair`), not just an internal ranking score — needs its own
validation cycle (a `bench_compare.py` run plus a manual `--diff` output
quality check).

- Re-scored 2026-09-30 (Impact 2 → 3): ordinary license text pays for it,
  not only crafted input. On the real database a 3,000-character slice of
  Apache-2.0 (a probed query) takes 9 s, because many similar licenses pass
  the probe and each gets a full scan of the whole query. The scan's cost
  follows the query's characters (item 16), and item 16's guard does not
  apply: this query is prose, and its fixture twins (`head_3000`) must keep
  their answers. Blob around a licence-like middle pays it too: 200 words of
  Apache-2.0 among 120 random 25-character tokens (4,426 characters) takes
  134 s, as 141 candidates pass the probe and each scan takes about 1 s.
- `--diff` shows the window as RapidFuzz aligned it, which can start or end
  inside a word, so its first and last lines can be word fragments (review
  of item 22, 2026-10-02). Snap the window to word boundaries here too.
- Impact 3, Risk 2, Effort 3.
- Full plan:
After the engine of 0.10.0 (2026-11-28): the two inputs of the CPU table
(`roadmap:11`) take 17.79 s to 0.05 s in the final gate run
(`L27-vs-0.9.4-final.txt`, against 0.9.4). Tier 2 aligns a region the word codes
locate (`../implementation/word-region.md`), and `--diff` widens its
window to whole tokens. Open: the by-hand read of `--diff` output on
fragments, which the final run did not measure.

## 7. GPL/LGPL/AGPL family disambiguation (tail recall floor) — Priority 12

`tail_300`-`tail_500` benchmark subcategories lose 28-35 fixtures out of
top-50: GPL/LGPL/AGPL family members share boilerplate warranty text, so
a short tail-only fragment can't distinguish them by text similarity
alone.

- **Fix**: family-aware disambiguation using version number and/or the
  supersession chain (`superseded_by`) already in the DB schema, as a
  tie-breaker when top candidates are all in the same license family.
- Impact 3, Risk 3, Effort 4.
- See [`optimization-recommendation.md`](optimization-recommendation.md)
  ("Remaining open issues", item 5) for the original benchmark analysis
  this is based on — note that document predates the deprecated-ID fixes
  described in its own status note and has not been re-benchmarked since.
- Measured 2026-12-24 on the tails (300 to 800 characters) of the 17 GNU
  family texts: 39 of 68 answered another licence at 1.0, because the texts
  hold them word for word (LGPL-3.0 holds the GPL-3.0 text). No version or
  family rule can tell them apart. Fixed (PR #380) by item
  72's rule, built narrowly in `textties`: a non-exact text top (score and
  similarity 0.99 or more) whose similarity another licence's text match
  ties gives no answer, unless the other text holds the top's whole (GPL-3.0
  in LGPL-3.0, MPL-1.1 in NPL-1.1: the 13 pairs of item 77). The tails: 17
  that answered another licence give none, the 8 of LGPL-3.0 answer
  GPL-3.0, whose text they are; the rest answer the `-only` twin of an
  `-or-later` text. List windows (head, middle, tail of every text; 3,849):
  1,070 to none, 729 of them wrong answers, 341 right by the sort. Golden:
  67 `short` fragments to none (44 answered another licence). Real headers
  (3,019), licence files (1,013), Linux blocks (403) and 1,665 lightly
  edited whole texts: none moved. `REASON` is
  `several licenses fit` (`textties.noted`), which answers item 72's question
  of what a tie prints; the record does not name the licences. An
  independent review found the bare Apache-2.0 file header refused, as
  FSL-1.1-ALv2 holds it (2 of 7,596 licence files on a disk), and 27 of
  1,257 windows after a `License: <ID>` line: a top the input names by a
  marker or its List name, and none of the tied, now keeps its answer. On
  2,096 windows with their licence stated, no tie is refused; of 1,913 ties
  of cuts and paragraphs that state none, 3 stand (1 right, 2 that quote
  another licence's name).

## 94. A changed Apache-2.0 header answers FSL-1.1-ALv2 — Priority 10

From the review of PR #380 (2026-12-24); older than it. The FSL-1.1-ALv2 text
holds the Apache-2.0 file header word for word. The header as given answers
`Apache-2.0`, but one with a few words changed answers `FSL-1.1-ALv2` at 0.95
to 0.98, with Apache-2.0 second by 0.002 to 0.004: `v2.0` or `Version 2` for
`Version 2.0`, no URL line, or the URL `http://aws.amazon.com/apache2.0/`. The
tie rule (`textties`) asks a similarity of 0.99.

Idea: where the input names a near rival of a text top and not the top
(`textties` already asks both), the named one answers, or none does. Same
class: half of the OLDAP-2.6 text after a link that names 2.6 answers 2.5.
Also there: a heading that is a bare ID (`# OLDAP-2.6`) does not name the
licence for the tie rule (55 of 186 fragments refused, 1 with the ID on a
plain first line).

Measured 2026-12-24 on 2,162 real header blocks, 671 GNU blocks and 2,556
licence files (a sample of those on a disk): a text top that the input does
not name, with a named rival within 0.05 of its similarity, comes up 43
times, 2 of them at 0.85 or more, and none is a changed Apache-2.0 header.
The two are licences made from MPL-1.1 and not on the List (Mule 1.1.4,
OpenI 1.0), which answer `SugarCRM-1.1.3`; the named rival, MPL-1.1, would
be as wrong. So a rule, if a real case comes, gives no answer. Not built.

Impact 2, Risk 3, Effort 4.

## 71. Store the List's standard licence headers — Priority 14

Next: decide with step 2 of item 93 whether the headers go in as texts (the
idea below) or as rows of an exact notice store. Measured 2026-12-03
([`licence-headers-evidence.md`](licence-headers-evidence.md): real files
hold the Apache-2.0 header, answered, and GNU notices) and 2026-12-21: read
exactly through their templates, the headers hold 41 of 1,203 real GNU
notices
([`results-scancode-rules.md`](../paper-notes/results-scancode-rules.md));
as texts in the fuzzy tiers they were not measured.

The List gives a `standardLicenseHeader` for 79 licences in use (3.29.0): the
notice a source file carries. The database holds none (only each licence's text
and its core), and hand-written rules in `markers` read the GNU ones alone (12
of the 79). Measured while 0.10.0 was built (the 79 headers as given; right,
wrong, no answer at 0.85, same-text twins counted as one): 0.9.4 56, 11, 12; the
0.10.0 engine 54, 10, 15. With the placeholder lines taken out: 52, 13, 14 and
49, 15, 15. Wrong on both: the GFDL-1.2 and 1.3 `-only` headers answer the
GFDL-1.1 forms, `LGPL-2.0` and `LGPL-2.1` swap, `Pixar` answers `Apache-2.0`
(the pair of item 13, resolved for whole texts). No answer on both: the AFL
headers, `UCL-1.0`, `SSPL-1.0`, `W3C`. The 0.10.0 engine also answers GFDL-1.1
for the GFDL-1.2 `-or-later` headers (and the cut 1.3 ones), which 0.9.4 had
right by 0.014: their wording is the GFDL-1.1 text's own notice, only the number
differs, and such near ties move with the window Tier 2 aligns (it gains
`GPL-2.0-only` cut the same way). A header known as a text ends that.

Idea: a header is a second text of its licence, in the gram postings and the
whole-text search of 0.10.0; an input that holds it whole names that ID, and
the `-only` or `-or-later` form comes stated, not guessed. It could replace
the hand-written GNU patterns. Open before a design:

- Measure on real source-file headers first (wrapped, in comment marks,
  edited): the 79 clean headers are not what files hold.
- A header inside a licence's own text (the GPL's appendix) is not a second
  text; a header beside another licence's text (an Apache-2.0 header above a
  BSD-3-Clause text, `f3b34c66` of item 68, now in item 78) is.
- Whether a header is in `TEXTS`, and under which `method`.
- The header's own template marks (`<alt>`, `<optional>`) go through the
  template reader.
- The data changes in all three sources (`compact`, `upstream`, `packaged`)
  and in the bundle format.

The benchmark harness of 0.10.0 keeps the 79 headers as a set, in both
forms. Release 0.10.0 ships two to three right answers short of 0.9.4 on it
(accepted 2026-11-27); this item is done when both forms beat 0.9.4's 56
and 52 right with no more wrong.

Impact 4, Risk 3, Effort 4.

## 72. A fragment that several List texts hold names one of them — Priority 18

Next: after item 71 (decided 2026-11-27: not in 0.10.0).

A fragment that two licences' texts hold word for word scores the same
against both; the sort decides which ID is printed. Measured on 12,136
slices of List texts (8 to 120 words; truth: the texts that hold the slice
whole), 2,557 of them held by several licences: 0.9.4 names one holder in
1,953 and another licence in 30; the 0.10.0 engine 1,989 and 3. The MIT grant
sentence answers `Clips`; a BSD disclaimer paragraph `BSD-2-Clause`.

Rule measured, not built: no answer when another licence's text scores the
same, or both hold the input whole (same-text twins and the `-only` and
`-or-later` forms are one licence; an exact text is exempt). It takes 1,963
of the 1,989 away and no real file of 300 moves, but it also refuses the
standard `GPL-3.0-or-later` header (`LGPL-3.0-or-later` holds the GPL's
text), the `BitTorrent-1.0` header and the Apache-2.0 header without its
copyright line (`FSL-1.1-ALv2` holds it). No reader of today settles those:
the name tier reads a bag of words, and `grantsubject.grants` loses the family
at "either version". Hence item 71 first. Also measured:

- "Holds the input" must ask the stored word codes (the input's codes as one
  run of the text's), not a similarity of 1: `token_sort_ratio` ignores word
  order and a window can end inside a word, which cost 4 right answers.
- The fingerprint bonus goes to the one text that lists a phrase several
  hold; giving it to all, or to none, loses real files (labels agree 187 to
  182 to 185): leave it.
- The cap of 20 candidates can cut inside a group of equal gram scores (81
  texts hold one BSD disclaimer); the rule above refuses every such input.
- What a tie prints is open: a new `REASON`, or the rows without an answer.
- Seen again in the docs audit of 2026-12-03, on 0.10.1: the ten words
  `Permission is hereby granted, free of charge, to any person` answer
  `Adobe-Glyph`, `SCORE=1.0000`, `COVERAGE=0.0392`, exit 0, with `BSL-1.0`
  and `Bitstream-Vera` at the same score. First of the audit's findings to
  take up after 0.10.1.

Impact 3, Risk 3, Effort 3.

## 74. Filters of `detect()`: names under `only_common`, markers — Priority 12

Left by the filter rule of 0.10.0 (2026-11-27; `gramselect.beyond_bar`,
`idoptions.free_text_hits`; `../implementation/gram-candidates.md`, section
8). `only_common` does not act on name hits: of 1,416 sentences naming a
List licence, 828 that name a rare one still answer it. A marker candidate
is not cut with its text: the `GPL-3.0-only` text with both GPL-3.0 IDs
excluded answers `AGPL-3.0-only` (0.99), because the text names it; cutting
every marker whose text was cut removes 7 wrong answers and 5 right ones on
the whole-text sets, so it needs a better rule. `exclude` with a `hint` of
the near text answers it: the caller's own choice, left.

From the docs audit of 2026-12-03 (reported by the audit, not rerun):
`detect(text="licensed under the GNU General Public License v2.0 only",
exclude=["GPL-2.0-only"])` answers `3D-Slicer-1.0` by text at 0.8624, with
`BSD-Protection` (0.8182) beside it: with the name hit excluded, nine words
of prose reach the text tiers and a weak match clears 0.85. Fixed in
PR #378: then only a text that holds the words as written answers
(`idoptions.word_for_word`). Measured with the name's ID excluded: every
List name in three sentences (2,220 inputs), 40 answers move, all wrong, to
none (`CAL-1.0`, `3D-Slicer-1.0`, `Brian-Gladman-3-Clause`); 3,490 fragments
of 12 to 28 words of the List texts, 1 moves, `NPL-1.0` for a heading of
MPL-1.0. Ending the search there instead lost 71 right answers (the heading
of CC-BY-SA-4.0, whose name hit is `CC-BY-4.0`). The price is on fragments
that are not verbatim (one word replaced in half of 2,705): 79 right and 47
wrong answers go to none. Kept: a List text that quotes the excluded
licence's notice (FSL-1.1-ALv2 for Apache-2.0's), a tie, as in Tier 1.

Impact 2, Risk 2, Effort 3.

## 77. A text that holds another List text, its own part edited — Priority 15

Found 2026-11-28 by the review of 0.10.0; left to after it (decided the same
day). Thirteen pairs of List texts hold one another whole: `MPL-1.1` in
`NPL-1.1`, `Caldera-no-preamble` in `Caldera`, `SSLeay-standalone` in
`OpenSSL`, `ANTLR-PD` in `ANTLR-PD-fallback`, `SSH-short` in `SSH-OpenSSH`,
`Linux-man-pages-copyleft-2-para` in four texts, the `GPL-3.0` text in the
`LGPL-3.0` one. The gram score is the share of the smaller side, so the
inner text scores 1.0 and the outer one, which shares more grams, can fall
out of the selection. With every fifth word of the outer text's own part
replaced, `NPL-1.1` answers `MPL-1.1` (0.96), `Caldera` answers
`Caldera-no-preamble` (0.86) and `ANTLR-PD-fallback` answers `ANTLR-PD`
(0.92); 0.9.4 answers them right. Edits a file would have (a fork renamed,
the amendments edited: 10 inputs) move nothing.

A fix was built and taken out again. Its rules: Tier 2 also scores the one
text that shares strictly the most grams, and a runner-up whose text holds
the text found whole is not left out (decision Q1). They brought back 8
answers. An independent review then found 17 right answers turned wrong and
7 wrong answers where there was none, at 0.85:

- The inner text with the first words that follow it in an outer text, or
  without its first five to seven words, answers an outer text at 1.0
  (`Linux-man-pages-copyleft-2-para` as `Latex2e-translated-notice`,
  `SSH-short` as `SSH-OpenSSH`): Tier 2 aligns a short input with the best
  window of a long text, and the inner text, compared whole, gets 0.99.
- A whole short licence with a fragment of a long one answers the long one
  (`ISC` with a tenth of `CC-BY-SA-4.0`: 0.91), while `TEXTS` names the
  short one.
- The added text costs up to 24 times the call on such inputs (5 ms to
  0.12 s).

A narrower form was measured on the review's sets only (not the speed gates,
not the golden): add the text that shares the most grams only where its text
holds a selected text, and keep a runner-up that holds the text found only
where it shares strictly more grams than every member of the group and every
other such runner-up. It gives back all 24 and keeps `NPL-1.1`, `Caldera`
and `OpenSSL`; `ANTLR-PD-fallback` and a `Sleepycat` fragment stay lost. It
is two rules for thirteen pairs: weigh that against closing the item.

The inputs, both reviews' scripts, the answers of each tree and the rules as
built are kept outside the repository (`.claude/speed-0-10/reviews/`). The
`HPND-sell-variant-MIT-disclaimer-rev` fragment that 0.10.0 answers as
`HPND-sell-variant` (0.97) is a neighbour, not this: no text there holds
the other.

Done when: the nested inputs answer the outer text with no answer lost on
the review's sets, the speed gates and the golden, or the item is closed as
inputs no file has.

Impact 2, Risk 3, Effort 3.

## 78. Engine leftovers of the 0.10.0 review — Priority 12

Found 2026-11-28 in the review of the 0.10.0 engine; left to after it. The
figures are CPU time of one call, measured on 0.10.0 and 0.9.4.

- A short text that quotes a long licence costs whole alignments:
  `freertos-exception-2.0` with 3 % of its words changed takes 0.18 s, 2.6
  times 0.9.4 (0.07 s). The gram score selects three GNU texts of 19,000 to
  25,000 characters, the words do not place the input in them (word
  alignment under 60), and each gets a character alignment of about 70 ms;
  0.9.4 only probed them. A cure moves scores.
- The real file `real:f3b34c66` (from item 68) spends its time in one alignment
  of the whole Apache-2.0 text, the same call 0.9.4 makes: no bound by counts
  keeps the score (under 0.6 the alignment score is the similarity). It takes
  211 ms against the plan's limit of 200 (2,059 ms in 0.9.4): accepted for
  0.10.0 by the maintainer on 2026-11-28.
- Memory on a very long input stays above 0.9.4: 300,000 Han characters peak
  at 90 MB against 69 MB; 1 MB of two-letter words at 121 to 138 MB against
  118 MB.
- Old, same in 0.9.4: a 3.6 MB minified blob with no white space answers
  `MIT` (0.9025) through the name tier (1.8 s now, 49.7 s in 0.9.4); a Han or
  kana text wrapped again every 17 characters scores 0.49 to 0.85; fragments
  of `EUPL-1.2` answer `EUPL-1.1` (0.89).
- Under the answer bar, on 12 many-text files distorted by 5 %, no text is
  found whole and the rows are what the selection gives; lower thresholds
  (0.8, 0.75) answer 17 and 18 files right and 8 and 9 wrong, about as 0.9.4
  (20 and 22 right, 8 and 10 wrong).

- From item 68 (closed 2026-11-28): two real files answer a licence a
  marker names, beside another text found whole, and the guard of 0.10.0
  keeps them as they were: `83a1fcfd` (`LGPL-2.1-or-later` 0.9187,
  `TEXTS=NCL`, labelled `LGPL-2.1-or-later`) and `f3b34c66` (`Apache-2.0`
  0.9187, `TEXTS=BSD-3-Clause`, no label). Decided (branch
  `text-beside-another-text`, item 92): neither answers; a licence the input
  only resembles gives no answer beside another licence's text found whole,
  unless that text explains less of the input (`gramselect.guarded`).

Done when: each is fixed or decided not to be, with its number measured again.

Impact 2, Risk 2, Effort 3.

## 91. Leftovers of item 88: a choice of licences in prose — Priority 12

Item 88 is resolved (2026-12-16): no half of a choice answers from a GNU
notice or a name joined to a GNU licence. A choice stated in prose beside
the texts it offers is read as one expression (2026-12-21, branch
`choice-reader`): `choicenotice` finds the statement ("a choice of one of
two licenses", "dual-licensed", "Alternatively, this software may be
distributed under"), `choiceanswer` takes as parties the List texts the
input holds whole and the GNU licence the statement grants, and two
parties answer `X OR Y`, one none. On 3,019 real header blocks 33 answers
moved, each a half becoming the whole choice or none (474 tagged blocks:
right 261 to 282, not right 38 to 8); on 1,013 licence files 6 moved, each
the same kind. The offer is read by fixed shapes only
(`choiceoffer.offer_of`): a phrase and the names after it, joined by "or",
"and", "/" or a comma; a bare phrase, then a sentence in the present that
names them; "either of the following licenses"; "a dual A/B license"; an
"Alternatively" with the licence of the sentence before; Xen's "or, when
distributed separately". A sentence in none of them, or a word in a name
that is no slot word (`choicenames.SLOT_WORDS`: "the", "license",
"version"), no qualifier of a BSD name and no version of a licence
offered, gives none: a condition after the list (", unless", "; you must
comply with both") is never cut off. Every text held must be one the offer
names (a whole word of its ID, its List name, of its version where one is
stated: "2.0" names no 2.1, "2.0.1" no 2.0) or points at: a text left
out gives none. An "Alternatively" whose first licence was never read
gives none, as do more than two parties, two GNU licences and an
exception text held. Once a statement of the work is read, every doubt is
none, never the tiers' answer of one licence; only a statement with no
text held and no GNU grant leaves the tiers to answer.
Open:

- The closed list gives none where a GNU licence is named by an acronym or
  ID ("GPLv2", "dual BSD/GPLv2"), version first ("version 2 of the GNU
  GPL") or with no version (fuse), and where it names a licence the List
  has no word for ("Boost", "a commercial license"). Each is half a choice
  where a half answered before; a GNU acronym reader would win these back.
- The choice reader takes no part from a licence whose text the input
  does not hold whole (Linux's tipc and CAN headers), a third licence or
  two GNU licences.
- A short choice in prose (`MIT License or GNU General Public License
  version 2`) is still none: the name tier, the notice reader and the text
  tier each give none, where `resolve()` reads `MIT OR GPL-2.0-only`.
- dulwich's header (34 real headers; "Dulwich is dual-licensed under the
  Apache License, Version 2.0 and the GNU General Public License ...
  version 2.0 or (at your option) any later version") gives none: its
  plain-name subject opens no input (a file title line comes first), a
  sentence after it restates the choice, and Apache-2.0 is no party, as
  its text is not held. A start is on branch `dulwich-dual-licence`;
  taking a List name with its version as a party is a design change
  (it also reaches the short choice above), planned for 0.10.5.
- A name as subject is a product name (a capital or a digit after its
  first letter: "JSZip"), taken as the work only where nothing but
  copyright lines, licence headings and the name alone come before it in
  the first 400 characters of the input, and no sentence before grants
  anything a licence: a README whose first paragraph describes the
  product before its licence gives none. A name of one plain word
  ("Dulwich") is no subject: where its statement names a text held the
  answer is none, else the tiers'. A name of two plain words ("Tokio Util")
  is neither.
- Terms in a later paragraph are read only as "comply with both" or "both
  licenses" (a licence text held after the statement speaks of terms in
  every paragraph): "Commercial users must use the ISC license." after a
  blank line leaves the choice standing.
- Shapes not read: Rust's list with a blank line after "Licensed under
  either of" (its README form), or its file as a Markdown link with a
  path ("(./LICENSE-APACHE)") or an autolink, "the CC BY 4.0" (an ID
  with no word of three letters), "either license" whose names are in the
  sentence before, "MIT and/or ISC".
- An "Alternatively" put inside a BSD text (the kernel's dual BSD/GPL
  header, before the disclaimer) is read as one after the text the input
  holds without it (0.10.4): 325 of 403 such Linux 6.12 headers answer,
  none before. Left: a title ending in a stop ("... with 24 portals."), a
  GPL grant or a history before the BSD text, random.c's "this product"
  form (8), whose BSD text is no List text held whole.
- An input of more than eight statements (`MAX_STATEMENTS`) reads none,
  so the tiers may answer one licence of a choice (the same statement nine
  times with the MIT and ISC texts gives `MIT`, as on `main`): such an input
  could give none instead.
- A pointing ("subject to the following license:") and an "Alternatively"
  whose sentence before names no licence take a text held left unnamed
  only where most word 3-grams of the 40 words after the pointing (or
  before the "Alternatively") are in that licence's text. This judges the
  licence, not where the text held sits: a custom licence that opens (or
  ends) like a List text there, with that List text held for a part further
  on, answers the choice. Placing the span the tiers located
  (`textnames.held_texts`) would close it.
- A copyright line counts as one line only when its holder is name words
  (capitalised, an initial, a domain, a joining word): "Copyright 2020 J.
  Smith" (a sentence ends at "J."), "Copyright 2019 by Foo", "(C) Copyright
  IBM Corp. 2005" and a holder of seven words or more after a statement are
  read as terms: none. A holder word that names a licence is caught by a
  fixed list of words ("BSD", "Zlib", "OFL", "CC-"), not by the List's IDs:
  a licence named by another word passes as a name.
- An "Alternatively" answers with the text before it only where every
  sentence (or line with no stop) before that text shares a word 3-gram
  with it: a driver description before a kernel BSD text ("This driver
  supports the Bar chipsets.", "This file is part of the Foo driver.")
  gives none. A lead-in is judged above a paragraph of copyright lines, so
  a one-line description there ("A small library for parsing things",
  "Version 1.2.3") reads as a part's name: none.
- A lead-in of fewer than four words before a kernel BSD text ("From
  libfoo:") is not judged: the "Alternatively" answers. A slice of a List
  text whose own terms offer the GPL (Brian Gladman's "ALTERNATIVELY,
  ...") gives none: the statement is checked against held texts only.
- A full licence text beside a GNU notice that offers it as the choice
  ("version 2, or the MIT License"; item 92): no real input of 1,013
  licence files and 3,019 headers holds one (2026-12-22), so it stays
  unanswered until one turns up.
- Half answers as on `main`, left by item 91: Qt's header (Commercial,
  LGPL-3, then GPL "Alternatively" blocks under "... Usage" headings with
  no stop, which join the "Alternatively" sentence as its subject) answers
  `GPL-3.0-or-later`; the Apache-2.0 text before a GPL "Alternatively"
  answers `Apache-2.0` (its own "third-party" word makes a part); the
  MPL-1.1 text with an MPL/GPL header answers `MPL-1.1`.
- Shapes read on `main` as half a choice, not read here either: Perl's
  "under the terms of either: a) the GNU General Public License ... or b)
  the "Artistic License"" (gives the GPL), and "under the MIT license or,
  at your option, under the GPL version 3" with the MIT text (gives MIT).
- The GNU form is read from the offer only: an "or later" grant in a
  sentence after it ("It is distributed under the GPL version 2 or any
  later version") leaves the `-only` guess, said with a warning.
- "or later" after a licence that is no GNU one gives none (Dulwich's "the
  Apache License (version 2.0 or later)"): `Apache-2.0+` is not read.
- A name brought in by words the verb list does not hold ("is used for",
  "comes from", "Thanks to") is taken as the work. A statement is cut 400
  characters after its phrase, at a blank line or at "!": an "except"
  past that cut is not read.
- A GNU licence the offer names by an acronym with a version and no GNU
  text held ("the MIT license or the GPL version 2", "GPLv2+") gives no
  GNU party (`licence_grants` reads none), so half a choice: none.
- A statement after a heading line with no full stop ("Copyright 2020
  Foo" on the line before) is not read: its subject starts with the
  heading. A commercial alternative ("may also be used under a commercial
  license") gives none where the open licence answered.
- A notice marker's confidence floor (0.92 times 0.95, 0.874) lifts a
  text match under the bar over it: the GPL-3.0 notice of the List with ",
  or the MIT License" after its grant matched the List's header at 0.8145
  and answered `GPL-3.0-or-later` at 0.874 before item 88's veto. Open:
  whether the floor should hold for a text match under the bar.
- "GNU General Public License v2.0 or GNU Lesser General Public License
  v2.1" (14 words) answers `MPL-2.0` at 0.8552 by text: the MPL 2.0 text
  names both in its "Secondary License" definition. A short input that holds
  a few words of a long text answers it.
- Choices item 88 does not read still answer one half: a choice past a
  blank line (Perl's "either: a) the GNU General Public
  License ..., or\n\nb) the Artistic License"), a bullet list, "+", and
  GNU names the rule does not see ("GNU-GPL", "GNU's", "the General Public
  License").
- Short values whose choice the readers miss (review of PR #342): "and a
  commercial license", "/ commercial", "at your sole option", "at the
  option of the user"; and
  "or version 3 of the License" or "or same license" read as a choice,
  where they restate the licence. A short name with a space ("(GPL v3)")
  or an expression in brackets ("(GPL-3.0-or-later OR
  LicenseRef-Commercial)") before a choice; a choice that
  `declares_a_choice` reads but no Tier 0 hit stands for ("GNU GPL v2
  (GPLv2), or, if you prefer, version 3": Tiers 1 and 2 answer).
- "with a commercial license available on request" after an AGPL notice:
  the `-only` or `-or-later` half answers.

Impact 2, Risk 2, Effort 3.

## 92. Leftovers of the 0.10.3 pre-release review — Priority 16

Found by the reviews of 2026-12-17 and 2026-12-18, left for a later release:

- Docs fixed (2026-12-23): the order of the composite score, `-only` as
  the `auto` guess of a one-version GNU grant, `several texts` with one
  text in `TEXTS`, the wording of `in_family()` and `family_of()`, and the
  Apache look-alikes in `--top`. The name `several texts` stays.
- An input of 10 to 29 words that holds a GNU grant sentence and other text
  gets no answer: the notice reader doubts it and the text tiers have too
  few words. Counted (2026-12-23): no real input has this shape (0 of 3,019
  headers, 0 of 1,013 licence files, 0 of the 462 PyPI values); the one
  short GNU header with no answer names its licence without a grant
  sentence ("License terms: GNU General Public License (GPL) version 2",
  Linux's `caif_socket.h`). Left until an input shows it.
- Fixed (PR #355): "not dual-licensed" no longer doubts a GNU notice;
  "version 3 or greater" ("or higher", "or above", "and later") gives no
  answer instead of `-only`. Reading these words as "or later" in
  `classify.OR_LATER_PHRASE` (every reader, `resolve()` included) waits for
  a PyPI count: "or higher" is the usual wording of a tool requirement.
- A whole input that holds a full licence text and a GNU notice offering a
  choice (the MIT text, then "version 2, or the MIT License") gets no answer
  (`REASON=several texts`, `TEXTS=MIT`). Decided (2026-12-20): kept, as
  answering the text found would drop the other half. Counted
  (2026-12-22): no real input holds one (0 of 1,013 licence files, 0 of
  3,019 headers); left until one turns up (item 91).
- A licence file read by its name (`matchcontext._is_pure`): a GNU text cut
  to a part with none of its headings left (three 10 % distorted GFDL
  fragments) is read for a grant in its own terms; a file of another kind
  named `LICENSE` (a JSON list of licences) answers its notices; the
  runner-up of a text with a GPL clause (Vim, ESA-PL) rises to 0.874, so
  `--top 2` prints it.
- Fixed (PR #369): "version 3 of the License or
  greater" and "either version 3 of the License, or any version greater"
  (Pitloom, 2026-12-23; 0 of 3,019 headers, 0 of 1,013 licence files) give
  no answer, as "version 3 or greater". So does "version 3 of the License,
  or later" (it answered `-only`, 0.836): "or later" after "of the
  License" is in no phrase every reader reads.
- A notice of one licence beside the whole text of another, read as a
  text with no name (`detect(text=...)`, standard input): python-dateutil
  3.0.0's `LICENSE` (an Apache-2.0 notice, then the BSD-3-Clause text)
  answered `Apache-2.0` (0.9187, `TEXTS=BSD-3-Clause`), half of what the
  file grants. Fixed (PR #376, decided with the
  advice of a second model): one text found of another licence refuses a
  text answer, unless it explains less of the input than another
  candidate (`gramselect.guarded`: a part of the answer's own text that
  holds it). Counted, text read with no name: 25 of 1,013 licence files
  move to none, all Debian `copyright` files of several licences (a DEP-5
  first stanza is a default, not the package's licence); 1 of 3,019
  headers (`sys/quota.h`, LGPL-2.1 notice and a BSD text); golden and
  403 Linux blocks unchanged. libstdc++ headers (GPL-3.0 notice and the
  HP text) keep `GPL-3.0-or-later`: the notice shares more grams.
- "GPL v3 compatible MIT License" lists `CNRI-Python-GPL-Compatible`
  (0.8627, by name) in `--top 3`.

Done when: each is fixed or decided not to be, with its count measured again.

Impact 2, Risk 2, Effort 2.

## 93. Evidence first, then a decision — Priority 16

From the architecture review of 2026-12-21:
[`evidence-and-decision.md`](evidence-and-decision.md). `detect()` finds
evidence and decides in the same code: 5,516 lines and 85 regular expressions in
15 rule modules (173 in the package). Split it into exact evidence (tags,
fields, whole texts, exceptions, notices as data, references, with spans and the
data version) and one policy module that decides, with reasons; a consumer may
apply its own policy to the evidence.

Measured (2026-12-21,
[`results-scancode-rules.md`](../paper-notes/results-scancode-rules.md)):
exact matches of ScanCode's rules answer 331 of 474 tagged real notices
right and 11 not right, licenseid 0.10.3 261 and 38.

Steps: evidence records with no answer moved; notices as data, retiring the
notice readers one by one; decisions into the policy module; measures apart
from confidence; a budget for hand-written readers. Notice data (decided
2026-12-21): our own rule files in ScanCode's format, with ScanCode's rules
as a reference, not a source.

Done when: step 1 is built and each later step has its plan.

Impact 5, Risk 3, Effort 4.

## Already resolved

Kept out of this file to stay under the size limit: resolved before 0.5.0 in
[`../implementation/tech-debt-resolved.md`](../implementation/tech-debt-resolved.md);
from 0.5.0 on in
[`../implementation/tech-debt-resolved-0-5.md`](../implementation/tech-debt-resolved-0-5.md);
from 2026-11-17 in
[`tech-debt-resolved-0-9.md`](../implementation/tech-debt-resolved-0-9.md);
from item 64 (2026-11-26) on in
[`tech-debt-resolved-0-10.md`](../implementation/tech-debt-resolved-0-10.md);
from item 89 (2026-12-16) on (item 90 in the file before) in
[`tech-debt-resolved-0-10-3.md`](../implementation/tech-debt-resolved-0-10-3.md).
