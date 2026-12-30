---
Created: 2026-12-24
Last-Modified: 2026-12-30
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolved tech debt, from 2026-12-24 (the closures of 0.10.5)

Items of [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md)
resolved from 2026-12-24 on, in the order they were resolved; split on
2026-12-24 from
[`tech-debt-resolved-0-10-3.md`](tech-debt-resolved-0-10-3.md). A new entry
goes at the end of this file. Which log holds which item:
[`tech-debt-resolved-index.md`](tech-debt-resolved-index.md).

## Item 61: cores alike, and HPND not retrieved (2026-12-24)

From the review of PR #239. Both parts were gone when measured again on List
3.29.0; no code was written for them.

- OLDAP-1.1 and 1.2, and OLDAP-2.2.2 and 2.3, have one core (the text without
  its title). The core alone, or under "Copyright 1995 Acme Inc.", fits both:
  no answer, `REASON=several licenses fit` (PR #380). Each whole text answers
  its own ID, exact. The other 14 groups with one core are the forms of one
  licence.
- The cores of the five HPND licences that have one, and their texts with the
  copyright line replaced, answer their own ID at 1.0: the engine of 0.10.0
  retrieves them.

## Items 7 and 72: a fragment that several licences hold (PR #380, 2026-12-24)

Item 7: a tail of 300 to 800 characters of a GNU text. Of 68 such tails 39
answered another licence at 1.0, because the texts hold them word for word
(LGPL-3.0 holds the GPL-3.0 text): no rule on versions or families can tell
them apart. Item 72: any fragment that two licences' texts hold scores the
same against both, and the sort chose the ID (1,963 of 2,557 such slices;
the ten words `Permission is hereby granted, free of charge, to any person`
answered `Adobe-Glyph` at 1.0).

Item 72's rule, built narrowly (`textties`): a non-exact text top (score and
similarity 0.99 or more) whose similarity another licence's text match ties
gives no answer, unless the other text holds the top's whole (GPL-3.0 in
LGPL-3.0, MPL-1.1 in NPL-1.1: the 13 pairs of item 77), or the input names
the top by a marker or its List name and none of the tied. `REASON` is
`several licenses fit` (`textties.noted`); the record does not name the
licences.

- The tails: 17 that answered another licence give none, the 8 of LGPL-3.0
  answer GPL-3.0, whose text they are; the rest answer the `-only` twin.
- List windows (head, middle, tail of every text; 3,849): 1,070 to none, 729
  of them wrong answers, 341 right by the sort. Golden: 67 `short` fragments
  to none (44 answered another licence).
- Real headers (3,019), licence files (1,013), Linux blocks (403) and 1,665
  lightly edited whole texts: none moved. The naming rule came from review:
  without it the bare Apache-2.0 file header was refused, as FSL-1.1-ALv2
  holds it. With the licence stated, 0 of 2,096 windows are refused.
- Not taken: asking whether a text "holds the input" by a similarity of 1
  (`token_sort_ratio` ignores word order), and giving the fingerprint bonus to
  every text that holds a phrase, or to none (both lose real files). The cap of
  20 candidates can cut inside a group of equal gram scores; the rule refuses
  every such input.

A cut that is no tie may still answer another licence: item 28.

## Item 10: environment failures in the database and the API (2026-12-24)

Every case is fixed or decided. Streams and signals: 2026-10-02. Ctrl-C
during imports: PR #365 (`clistart.main`). Decided 2026-12-23 and pinned:

- **A valid read-only database in WAL mode** (built before 0.4.2) stays
  `unreadable`, with SQLite's own reason and no action
  (`tests/test_decided_limits.py`). No `immutable=1` to answer from a file: a
  reader that another user updates under it gets torn reads. It is used only
  to judge a file (PR #294).
- **A lock** stays `unreadable: ... database is locked`, exit 2, after a wait
  of 5 s. A new condition would widen the closed set for a state a script
  handles the same way (`test_locked_database_names_no_command`). If wanted
  later: one branch in `dbcheck.lookup_error` and the list in `AGENTS.md`.

## Item 11: probe-anchored windowing (2026-12-24)

Not built; its cost is gone. The word region of 0.10.0
([`word-region.md`](word-region.md)) took the two inputs of the item from
17.79 s to 0.05 s. Slices of 3,000 characters of 13 List texts take at most
0.58 s with RapidFuzz 3.14.5 and 0.05 s with 4.0.1. The last point, reading
`--diff` on a fragment by hand, is done: the window starts and ends at whole
words; a few words at its start can be marked though they stand just before it.
The plan is history; what is kept of it:
[`matching-before-0-10-speed.md`](matching-before-0-10-speed.md), section 2.

## Item 31: one revision of the matching rules (2026-12-24)

Closed as an item; what is left is part of item 93. Each case that started it
is settled: `MIT or later` in a tag is `MIT+`; a "+" after an exception or a
`LicenseRef-*`, a dangling operator and an unbalanced bracket give no answer;
`NONE` and `NOASSERTION` are special values, no answer; a text with a leading
byte order mark is exact. Certainty: a declared value is exact where a list
defines its reading (item 52), a fragment several texts hold is no answer
(PR #380). Ranking: tiers rank on the raw score, the public one is capped
and `exact` tells results at 1 apart. Left to item 93: one typed grammar
reader, certainty apart from closeness, and what an exact text is.

## Item 55: the lists `resolve()` reads (2026-12-24)

Built in PR #214 (2026-11-16): `docs/lists.md`, generated from the code by
`python -m tools.lists_page` and held to it by `tests/test_lists_page.py`.
Rules that stay: a row is added only with a measured package count, and a new
list gets its section, `CATEGORY` and `EXACT` value (`AGENTS.md`). Decided:
no `licenseid resolve --lists` and no JSON file of the rows until a script
needs one.

## Item 57: the user docs true to the code (2026-12-24)

The checks are built (2026-11-26): `docs.yml`, `test_docs_vocabulary`,
`test_docs_numbers`, `test_docs_status`, `test_docs_examples`,
`test_lists_page`; each page's date is held to its last commit
(`tests/docs_dates.py`). The `bash` instructions that need the network stay a
check by hand before a tag (`release-process.md`).

The claims no audit had run were run on 2026-12-24 with 0.4.2, 0.8.3, 0.9.4
and 0.10.2 installed from PyPI: the first three call this version's file
`invalid`, and their `update` and `update --force` refuse it; this version
calls theirs `build vN outdated` and its `update` rebuilds them; a file of a
newer build is read with a warning, and `update` leaves it `unchanged`; a
delete the system refuses exits 1; the kept choice of `resolve()` costs one
`stat`. Two statements were wrong and are fixed: 0.10.2 and this version have
one build number and read each other's file ("only a database its own version
built"), and a newer file without the tables LicenseID is known by is
`invalid`.

## Item 58: honest `EXACT` and warnings (2026-12-24)

Built for 0.9.1 (PRs #230 to #233) and after (#234, #235, `grant_end_marks`
in 0.9.2), run again on 2026-12-24: the encoded "+" of a NuGet URL is exact in
`detect()` too; `MIT++`, `MIT +`, `GPL-2.0-only+` and `(MIT)+` warn; `MIT or
later.` is inexact and `MIT or later..` refused. Known gaps: `MIT or
later.)` is `MIT+`, exact (`docs/resolve-values.md`); `(GPL-2.0 or later).)`
answers in `detect()`, not exact, where `resolve()` refuses it; the steps
after the end-mark step of `GPL-2.0 - or later.` still read the mark. Other
leftovers of that review are in the maintainer's `later.md` of the 0.9.0
release folder (the CLI argument and `ELOOP`, `LicenseDatabase` path types,
`SISSL`, three ScanCode keys that could be read). Kept open elsewhere: the
tag `MIT. AND ISC` (item 46) and a tool's version read as `Python-2.0` (item
47). Not fixed, by decision (2026-11-19): `GPL-2.0 or later MIT`, `MIT only
AND Apache-2.0`, `GPL-2.0 only, never any later version`.

## Item 75, the points that are closed (2026-12-24)

Fixed on 2026-12-23: `update` writes the rows, the fingerprints and the
version in one transaction (PR #370); a call that an `update` lands in is
matched once more in one read transaction (`onebuild`, PR #377; not one
transaction held through every call, which would hold back the commit); a
handle judges its file again when `last_update_datetime` changes (PR #372);
the verdict after a rollback (PR #379). Decided the same day, with a pin in
`tests/test_decided_limits.py` or `test_older_database.py`:

- With an outdated file and no packaged bundle `resolve` exits 2: no reader of
  an older shape.
- A text edited by hand without a new stamp, and swapped postings blobs, are
  not caught at opening: a check would hash every text in every process.
- The verdict of the recovered copy of a file with a hot journal is not used
  ([`database-readiness-gate.md`](database-readiness-gate.md)).

The points on a file replaced under a program that keeps a detector stay open.

## Item 76: answers of repeated inputs (PR #381, 2026-12-24)

Measured first: 95 % of declared values repeat, but a repeat costs 0.2 to
0.6 ms, so a cache of them does not pay; 31 % of licence files repeat byte for
byte, 42 % of `detect()`'s time on them
([`results-0-10.md`](../paper-notes/results-0-10.md)). Built, opt-in:
`LicenseDetector(keep_answers=N)` (`answercache`), keyed by the SHA-256 of the
text, what the file name says, every option and both stamps; least recently
used first out, no answer over 64 KB. 399 answers and their warnings equal to
those without it; 53 ms on average for a first call, 0.4 ms for a repeat. Not
for `licenseid.detect()`, whose detector the whole process shares, nor the
CLI, one call a process. The tool that counts the files is
`tools/pypi_licence_files`.

## Parts of open items closed on 2026-12-24

- **Item 74, `exclude` and a name hit** (PR #378): with the name a short text
  holds excluded, only a text that holds the words as written answers
  (`idoptions.word_for_word`). Of 2,220 sentences 40 answers move, all wrong,
  to none; of 3,490 verbatim fragments 1. Ending the search there instead lost
  71 right answers. The price: of 2,705 fragments with a word replaced, 79
  right and 47 wrong go to none. Kept: a List text that quotes the excluded
  licence's notice (FSL-1.1-ALv2 for Apache-2.0's).
- **Item 92**: "version 3 or greater" and its kin give no answer (PRs #355,
  #369); reading "or higher" as "or later" is decided against (none of the 462
  PyPI values has it, and it is the usual wording of a tool requirement).
  An Apache-2.0 notice before the BSD-3-Clause text (python-dateutil 3.0.0)
  gives `several texts` (PR #376): 25 of 1,013 licence files and 1 of 3,019
  headers move to none. An input of 10 to 29 words with a GNU grant sentence
  and other text gives none, decided: no real input has the shape.
  `CNRI-Python-GPL-Compatible` as a runner-up of "GPL v3 compatible MIT
  License" is left, decided: the answer is `MIT`.

## Item 95: every doc and comment read before 0.10.5 (2026-12-24)

Each file was read by one reader against the code and its changes by another:
the user docs (PR #386, split by topic in #388), the comments and docstrings
of `src/`, `tests/`, `tools/`, `scripts/` and `benchmarks/` (#387), the
working notes (#389), and `AGENTS.md`, whose rules in full are now in
[`agent-rules.md`](agent-rules.md). No bug of the package was found; the
benchmark that no longer runs is item 96.

What was learned: a comment ages faster than the code beside it where it names
a function, a file or a plan, or says "today"; a rule told on two pages
drifts apart; and a reviewer who did not write the text found a false
statement in every part but the split of the pages.

## Item 47, the nested pair (2026-12-29)

`Creative Commons Attribution 4.0 International or Creative Commons
Attribution Share Alike 4.0 International` gives no answer in 0.11.0 (it gave
CC-BY-SA-4.0). The other leftovers of the item stay open.

## Item 96: `bench_single.py` runs again (2026-12-29)

`benchmarks/bench_single.py` wrote its own rows into a database, so each new
stamp or table broke it, and `bench_compare.py` with it. Now the source tree
under test builds the database with its own `update`, from a copy of the List
file in the cache and with no download. It runs on the trees of 0.9.0 to
0.11.0.

Repaired, not retired for `benchmarks/speedgate`: nothing else counts recall
by input type and tier, and the paper notes plan a full run of
`bench_compare.py`. The tier trace took under 20 words as a short text; it is
30, as in the detector.

## Item 74, `only_common` and a name hit (2026-12-30)

`only_common` acted on texts and hints only, so a sentence that names a licence
nobody uses answered it. Now a name hit is held to the rule of a text
(`retrieval.name_filter`). Of 2,832 inputs (each current List name alone and in
three sentences) 1,553 answers of a licence that is not common go to none; all
748 of a common one stay, and no answer becomes another licence. A name alone
is a declaration (`resolve()` reads it) and is never filtered. `only_spdx`
holds for a name too; a database that `update` builds has only List rows, so it
drops nothing there. Markers stay
uncut: the item is open for them.

## Item 77: a text that holds another List text, closed without a fix

Closed 2026-12-30, by decision: no real file is known to need it. The fix that
was built lost more right answers than it gave, and the narrower one is two
rules for thirteen pairs. Reopen it for a real file.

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

Those scores are of 0.10.0. Measured again on 2026-12-30 (after 0.11.1; five
offsets, five replacement words, 25 inputs a pair): `NPL-1.1` answers
`MPL-1.1` in 20, `Caldera` answers `Caldera-no-preamble` in 2, and
`ANTLR-PD-fallback` answers itself in all 25.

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
is two rules for thirteen pairs, for inputs no known file has.

The inputs, both reviews' scripts, the answers of each tree and the rules as
built are kept outside the repository (`.claude/speed-0-10/reviews/`).
