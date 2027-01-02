---
Created: 2026-08-19
Last-Modified: 2027-01-02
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
reading file or the data file below, or a resolved item, kept in the files
under "Already resolved" at the end. Each open item says where it came from.

**Next** (2026-12-29): `relation()` (item 79, which needs its rules decided
first), and the first step of item 93, on which item 71 waits. 0.12.0 is item
97. Items 2 and 97 (data file) wait on upstream releases, item 94 on a real
case.

The open items on reading a declared value or a name (`resolve()`, the
name tier, `--variant`, `EXACT`: items 26, 46, 47, 49, 50, 52, 54, 63, 79,
84, 85) are in
[`tech-debt-roadmap-reading.md`](tech-debt-roadmap-reading.md), split
2026-11-24 at the size limit.

The open items on the environment and the database (items 2, 75 and 97) are
in [`tech-debt-roadmap-data.md`](tech-debt-roadmap-data.md), where new items on
the cost of a call and the user docs go too. This file keeps text matching.

## 28. A short cut of a licence text answers another licence — Priority 10

What is left of "a two- or three-word phrase scores 1.0" (review of PR #66,
2026-10-01). Every phrase the item named gives no answer now: `license
identifier`, an empty tag, `MIT OR` in a tag, `BSD`, `the` (PRs #67, #161, #168),
and the BSD and MIT grant phrases that several texts hold (PR #380).

Left: a cut that one text holds, or nearly holds, may answer a licence that
is not among those that hold it. Measured 2026-12-24 on 14,943 random cuts
of the List texts (holder: a text that has the cut's normalised words in one
run, or the one it was cut from; answer at 0.85 or more):

| Words | Cuts | No answer | Another licence | Of them, at 0.99 or more |
| --- | --- | --- | --- | --- |
| 10 | 2,586 | 1,462 | 57 | 9 |
| 14 | 2,536 | 1,268 | 85 | 18 |
| 20 | 2,508 | 1,075 | 120 | 30 |
| 28 | 2,486 | 876 | 164 | 42 |
| 40 | 2,413 | 766 | 189 | 30 |
| 60 | 2,414 | 595 | 251 | 26 |

So 866 of 8,901 answers (10 %). Those looked at are near texts of one family
(`Zlib` and `Cube`, two Creative Commons ports). No real input of this kind is
known: a file holds a whole text, a notice or a name.

- **Direction**: a near rival under the top by a few points is a doubt, as a
  tie is (`textties`; item 94 is the same question). Count the right answers
  such a margin loses before building it.
- Impact 2, Risk 3, Effort 4.

## 98. YARA for fixed licence phrases: worth it? — Priority 9

YARA rules match fixed phrases fast, and `magika` 2 uses them beside its
model. Hayaku scans with YARA-X rules built from ScanCode's: exact rules were
right on more tagged notices than licenseid 0.10.3, at the same order of
time ([`evidence-and-decision.md`](evidence-and-decision.md)).

- **Question**: would `yara-x` find headers, notices and declared phrases
  faster or more exactly than the readers here, as evidence for item 93?
  It would not replace the fuzzy match of an edited text.
- **Known limits**: a compiled dependency; a rule set to load (41 MB and
  about 2.7 s in Hayaku, against 0.19 s for our CLI); word order is not
  held within a rule as Hayaku builds them.
- **Measured** (2026-12-29, `yara-x` 1.25.0, Python 3.10): 33 licence phrases,
  any white space or comment mark between words, in 3,000 real headers,
  notices and licence files. YARA-X finds exactly what `re` finds, in 0.02 ms a
  text against 0.52 ms; one `re.sub` that folds the gaps, then `in`, takes
  0.16 ms and finds the same. Compiling the rules takes 0.02 s.
- **What it could save**: regular expressions are 6 to 11 % of the profiled
  time of `detect()` (150 texts from each of the three sets), so 11 % at most.
  `yara-x` takes 38 MB installed.
- **So far**: no gain in exactness, and too little in time for a compiled
  dependency. Ask again if item 93 brings thousands of phrases as data: that is
  where one pass over all of them counts.
- Impact 2, Risk 1, Effort 3.

## 99. Name a clause added to a licence text — Priority 12

From Pitloom (2026-12-31). The whole MIT text with the Commons Clause ("the
License does not grant to you, the right to Sell the Software") above or below
it answered `MIT`, though the file is not under MIT alone.

Done: an input that names the clause gets no answer from its free text
(`REASON=added clause`, `addedclause`). Real files: 93 packages of npm and PyPI
name it, in 148 distinct files. 46 of these were answered from their text, each
as if the clause were not there, and none is now. 39 of the 46 hold the
clause's text; the rest only name it or add a restriction in their own words
(animate-ui: an altered MIT text), so a rule on the text would have missed them.

Also done: the field `CLAUSES` and the key `clause` of `compare()`
([`added-clauses.md`](added-clauses.md)), and `licenseid.clauses()`. The API
`detect()` has no result to hold `clauses` where there is no answer, and
`compare()` locates no licence in 15 of the 40 real files that hold the clause.

Left: a tag or a field that declares the licence beside the clause
("SPDX-License-Identifier: MIT (Commons Clause)") stands. Still the licence
alone at 1.0: "Apache License 2.0 with additional
restrictions", "MIT License (non-commercial use only)".

Not a list of restricting phrases ("may not", "not for"): of 598 licence files
in 457 wheels, 21 hold one round a whole text and none restricts the package's
own licence (Pitloom's count). Commons Clause stands in none of the 598.

Found with it, done: a manifest whose field gives no answer is matched as text,
so another line may answer. Of 1,147 real manifests, 3 answered by a text:
dinglehopper (Apache-2.0) wrongly, `LGPL-2.0-or-later` by its list of accepted
licences; snowflake-cli rightly by its header comment, and chardet by its
classifier. The lists of licence checkers are now left out of that text
(`acceptedlicenses`). Rejected: to ask for a whole licence text, which loses the
other two, and to leave out the whole section, which loses a tag beside the list.
Not worth a rule (measured on 20,516 real texts: no wrong answer from one), each
as before the change: an option with its value on the next line (a
formatted `noxfile.py`, a shell line ended by `\`), a YAML item
`- --allow-only=A;B` without quote marks, a comment at column 0 inside the list
of `liccheck.ini`, and a short list of names in a file of its own, which answers
by one name. Lost, rare: a tag in a line indented under such a setting. One real
text is still wrong: liccheck's README answers `GPL-2.0-or-later` from the
output it shows ("Unidecode (0.4.21) : GPL").

A wish of Pitloom's noted with it (2026-12-31), on which it does not depend:
`compare()` takes any words where a licence ends in a name for the name, "not
for resale" too, in 11 licences (`BSD-2-Clause-Views`, `hdparm`). The run could
say that its words are no name (a verb, "for", "not"). Pitloom reads them itself.

Low value, noted with it: a changed copy of a licence beside a whole copy of
it. `compare()` places the whole one, and the changed one is only `added` words.
A mark for a second, near-equal place would tell the two apart.

## 100. `compare()`: words near a part that may be left out — Priority 12

From Pitloom (2027-01-01), on the candidate of 0.11.3.

- Done: a sentence put into the disclaimer of HPND or HPND-sell-variant is
  `optional` (`textruns._Places.in_last_terms`). Left as `after`: right before the
  disclaimer, and in the place of a part of it left out, where the words can be
  the holder's name (the licence of Scintilla).
- A sentence before the words of clause 4 ("4. Military users are excluded.
  Neither the name of ...") is in the run of the name (BSD-4-Clause, PSF-2.0):
  accepted, and `open`. **Direction**: a sentence end before a capital ends a
  name, but not "St. Mary Labs" or "J. Smith".
- Impact 3, Risk 3, Effort 4.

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
and its core), and hand-written rules read the GNU ones (`gplheaders`; 12 of
the 79) and MPL-2.0's (`mplheaders`, item 69). Measured while 0.10.0 was
built (the 79 headers as given; right,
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
- The header's own template marks go through the template readers:
  `templatevars` for `<alt>`, `optionalparts` for `<optional>`.
- The data changes in all three sources (`compact`, `upstream`, `packaged`)
  and in the bundle format.

The benchmark harness of 0.10.0 keeps the 79 headers as a set, in both
forms. Release 0.10.0 ships two to three right answers short of 0.9.4 on it
(accepted 2026-11-27); this item is done when both forms beat 0.9.4's 56
and 52 right with no more wrong.

Impact 4, Risk 3, Effort 4.

## 74. Filters of `detect()`: markers, an ID with a grant — Priority 12

Left by the filter rule of 0.10.0 (2026-11-27; `gramselect.beyond_bar`,
`idoptions.free_text_hits`; `../implementation/gram-candidates.md`, section
8). The part on `exclude` and a name hit is built (PR #378; see
[`tech-debt-resolved-0-10-5.md`](../implementation/tech-debt-resolved-0-10-5.md)),
and so is the part on `only_common` and a name hit (same file). Left, measured
again on 2026-12-24:

- A marker candidate is not cut with its text: the `GPL-3.0-only` text with
  both GPL-3.0 IDs excluded answers `AGPL-3.0-only` (0.99), because the text
  names it. Cutting every marker whose text was cut removes 7 wrong answers
  and 5 right ones on the whole-text sets, so it needs a better rule.
- An ID with its grant in short prose escapes every filter ("licensed under
  AGPL-1.0 or later" with `only_common`, "GPL-2.0 or later" with that ID
  excluded), though `resolve()` refuses the sentence; "licensed under AGPL-1.0"
  has no answer, with or without a filter (review of PR #420).

`exclude` with a `hint` of the near text answers it: the caller's own choice,
left.

Impact 2, Risk 2, Effort 3.

## 78. Engine leftovers of the 0.10.0 review — Priority 8

Found 2026-11-28 in the review of the 0.10.0 engine, measured again on
2026-12-24. Closed or accepted: a short text that quotes a long
licence (`freertos-exception-2.0`, 3 % of its words changed) takes 0.04 s with
RapidFuzz 4.0.1, which Python 3.11 and later now get, and stays at 0.52 s on
Python 3.10, accepted;
`real:f3b34c66` was accepted (211 ms); memory is accepted (300,000 Han
characters 86 MB against 69 in 0.9.4, 1 MB of two-letter words 103 against 118);
`EUPL-1.2` cuts answer `EUPL-1.1` no more (0 of 465); the four Han and kana
texts wrapped again at 17 characters answer their own ID (0.86 to 0.98);
`83a1fcfd` and `f3b34c66` give no answer (PR #376). Left, each old:

- A 3.6 MB minified script that holds the word `MIT` answers `MIT` (0.9025)
  through the name tier.
- On 12 many-text files distorted by 5 %, no text is found whole: 17 to 18
  right and 8 to 9 wrong at a lower threshold, about as 0.9.4.
- Decided, not fixed: two whole texts go unseen where only the second one's
  copyright line, or nothing, stands between them (HPND-export-US then ISC or
  0BSD with no title, HPND-SMC or NTP then 0BSD; Pitloom, 2026-12-31). Both are
  found (0.98 to 1.0), then the optional parts of `HPND`, with no bound on their
  fills (`textdoubt._doubts`), stretch over the two and doubt both: no answer,
  not a wrong one. A rule was built and taken out: no doubt where two sure texts
  explain the span better. It gave the right two texts in each of the four pairs
  with a copyright line (not with nothing between them), but with their words
  changed it named a text not there in 85 of 6,299 inputs (`NTP` for a changed
  HPND-export-US; none before), and it moved none of 16,236 real texts (licence
  files and headers of a Linux system, package READMEs), nor Debian's copyright
  file of Kerberos (17 texts found).

Done when: each is fixed or decided not to be, with its number measured again.

Impact 2, Risk 2, Effort 4.

## 91. Leftovers of item 88: a choice of licences in prose — Priority 12

Item 88 is resolved (2026-12-16): no half of a choice answers from a GNU
notice or a name joined to a GNU licence. A choice stated in prose beside
the texts it offers is read as one expression (0.10.4, PR #353):
`choicenotice` finds the statement ("a choice of one of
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

- A GNU licence named by its acronym and a version ("the MIT or GPL Version 2
  licenses", JSZip's "or the GPLv3 license") is a party with no text held
  (`choicenames.gnu_stems`, 0.11.1): of 1,090 real texts with a choice and
  such a name 9 moved, 7 to the right pair and 2 from half a choice to
  none. The closed list still gives none for a version first with no text
  held ("version 2 of the GPL"), no version ("the MIT and GPL licenses", 70
  of the 124 "dual licensed" statements with an acronym) and a name the List
  has no word for ("Boost", "a commercial license").
- Two names of one licence under a plain "licensed under A or B"
  (`choicealias`, 0.11.3) are no choice. Left, each as 0.11.2 answers: "newer"
  does not count as "later", and a few odd choices give one half ("the BSD
  license of Ruby", "Artistic License or the Artistic License 2.0"). No answer
  where 0.11.2 had one: "the Unlicense (public domain or Unlicense)". A wish of
  Pitloom's: both licences for two GNU names with versions in full (none now).
  Not worth a rule yet: of 20,516 real texts one Linux file offers such a pair
  (`GPL-2.0-or-later` or the LGPL), and it gets no answer, not a wrong one.
  Read as one licence, as in 0.11.2: "GPLv2 or GPL version 2 or newer" ("newer"
  is no "later" for `choicealias`), "Boost Software License or BSL 1.1" (the
  Business Source License), "MIT license or the MIT license variant".
- The choice reader takes no part from a licence whose text the input
  does not hold whole (Linux's tipc and CAN headers), a third licence or
  two GNU licences.
- Found in the docs review of 0.11.0, run on it:
  - A README's plain name past its opening is read by its title
    (`choicework`). Left: a name that is not the whole title ("Vis.js" in
    `vis-data`, "MultiSelect" in "jQuery UI MultiSelect Widget"; one word
    of a title is as often a dependency, "React" in "React Datepicker"),
    "It is", a page with no title: the tiers still answer one licence of
    the choice there where its text follows.
  - "available under one of the following licenses:" before the MIT and ISC
    texts gives `MIT` at 1.0: no phrase of a choice reads "one of". Measured:
    one of 21,432 real texts writes it (PolyForm or commercial). Not worth a
    phrase.
  - "This software is available under the MIT license or the ISC license." is
    read (`CHOICE_PHRASES`, "under a or b"; asked by Pitloom), with "either A or
    B" and the notice of itertools and its kin ("Dual-licensed to be compatible
    with the Rust project.", then "Licensed under A (address) or B"). Of 2,200
    READMEs of crates, 21 answers became the declared pair, 7 of them half of it
    before, and none was lost; 2 more, one of them on npm, are as the README
    says and not as declared. No answer moved on 6,318 licence files and headers
    of a Linux system. Left: 4 READMEs still give half (`maplit`, `odds`): a
    word before the choice is an ID of the List ("Intel"), see the measured rule
    below; "See the license files in this directory for details." after it is
    not read as a pointer. An address in brackets is dropped whatever it is
    ("MIT (`https://commonsclause.com/`) or ISC"), and after "dual licensed" one
    of a bare host too. "Your choice of A or B" (3 of 10,692 READMEs of PyPI and
    npm) is not read.
- A header with its code after it answers as the header alone does
  (`choicecode`, PR #418; until then any code gave none, which the earlier
  samples, of headers only, did not show). On 2,575 real files and headers with
  a phrase of a choice, 32 moved from none to the right pair (dulwich 30,
  structlog 2), none to a wrong one or half of one. Two guards are lists of
  words, not complete: the terms of a file bundled after the header
  (`choicecode._RE_TERMS`), and the comments allowed before it. The same PR lets
  more pointers follow a choice ("See the LICENSE file.") and gives none where
  one points to other terms ("See LICENSE-COMMERCIAL."). A header in doubt gives
  none whatever follows it: of 263 files of `cryptography` and `packaging`, 62
  got unrelated guesses with the wider pointers alone.
- An "or later" before a bare GNU ID is taken for the ID's, whoever it belongs
  to (`identifiers.disambiguate_deprecated_id`): "Requires Python 3.8 or later.
  Licensed under GPL-2.0." and "LGPL 2.1 or later for the library. The tool is
  under GPL-2.0." answer `GPL-2.0-or-later`. A rule was built for 0.11.2 and
  taken out before the release (commit 49cc74a, PR #422): where it refused the
  tool's phrase, the name tier answered the tool ("Python 3.8 or later. License:
  GPL-2.0" gave `Python-2.0`, 82 of 732 made-up inputs), and it lost right
  answers ("free software, version" and "2 or later (GPL-2.0)" over two comment
  lines). To try next: refuse the whole value in `looseid.disambiguate_whole`
  (no answer, so no name tier), read the marks `grantsubject` skips, and test
  through `detect()` on a full list. None of 200 real files with both a phrase
  and a bare ID moved, so it is not urgent.
- jQuery's header ("Dual licensed under the MIT or GPL Version 2 licenses.")
  gives none; it gave `GPL-2.0-only`, half the choice, until 0.11.1. In the
  way: a bare address (`http://jquery.org/license`) after it counts as terms,
  and it goes on with "Includes Sizzle.js ... Released under the MIT, BSD, and
  GPL Licenses". A title or an address in the paragraph of the statement
  (MultiDatesPicker, JSZipUtils) gives none too. Not worth a rule: 26 of the
  same 2,575 are blocked so, 16 of them jQuery's with Sizzle, rightly none.
- A choice of two licences only named is read (0.10.6): a name that
  `resolve()` reads whole as one List licence, no GNU one, is a party
  (`choicematch._licence_named`), in a short input too (`short_choice`,
  before Tier 0). On 21,432 real texts (3,019 headers, READMEs, headers and
  licence files of 2,193 PyPI, npm and crates.io packages, Linux and GNU
  headers) 81 answers became the right pair (13 of them were half), the
  rest that moved became none, none became wrong. dulwich: 29 of 34 headers.
  Left: 5 with another line before the statement (a vim modeline,
  "Author:", "Coprygith", a holder's "and others" on a line of its own).
- A README's links and Rust's list are read as prose (`choicelinks`,
  0.10.6). On the same 21,432 texts 120 answers became the right pair (2
  of them were half, 1 was wrong) and no other moved. Of 379 READMEs of
  packages that declare an `OR` and speak of a licence, 140 answer it (21
  before). The others by the form near the statement: a link or a badge,
  111; plain text, 59; a list, 54; HTML, 15. Often the statement comes
  first and the README goes on ("Dual-licensed under MIT or the
  [UNLICENSE](...)", then "Documentation"); or it is in no phrase row
  ("Licensed under the Apache License, Version 2.0 ... or the MIT license,
  at your option", with "Dual-licensed to be compatible with the Rust
  project" one half still answers); or a GNU name has no version
  ("the MIT and GPL licenses").
- Beside a named subject ("JSZip is dual-licensed ...") or none ("Dual licensed
  under ..."), any sentence after the statement leaves the answer of `main`,
  half a choice included (`MIT` for a README that goes on after "Licensed under
  either of [MIT](LICENSE-MIT) or ..."). Measured 2026-12-31 on 12,884 READMEs
  of crates, PyPI and npm, 565 with a statement read: 350 answer as the package
  declares. Without the rule (`choicenotice.of_one_entry`) 125 more would; 5
  would answer what the README says and the package does not declare. To build:
  a statement with no subject ("Licensed under either of ...") right below the
  page's own licence heading speaks of the work, as "This library" does there
  (`choicework.is_the_works_page`). Tried: 69 more right, 3 as the README says
  and not as declared. Of ten made-up pages with more to them, seven give none,
  as they should, and two the choice of the work, as they should. To settle
  there first, as a paragraph of its own after "This software is available under
  A or B." is not weighed today: "The files in vendor/ are GPL-3.0.", "The
  server is proprietary.", "You must accept both."; and the tenth: "This applies
  to the examples only." after the choice is not seen (nor after "This library
  is licensed ..." today).
- Before a named subject or none, a word that is an ID of the List leaves
  the answer of `main` too, also where it is no licence there ("JSON",
  "Ruby", "curl"): 1 of the 21,432 texts.
- A source file's title line does not tell a file of the project named from
  one about another project ("install.sh -- installs Docker", then "Docker
  is dual-licensed ..."): the choice is taken as the file's where no other
  sentence grants anything. A short input that holds a whole List text of
  under 30 words does not check it against the names.
- A short choice with a GNU licence by its short name (`MIT License or GNU
  General Public License version 2`, `MIT and GPLv3`) is none: the notice
  reader takes no grant from it, where `resolve()` reads `MIT OR
  GPL-2.0-only`.
- A name as subject is a product name (a capital or a digit after its first
  letter: "JSZip"), taken as the work only where nothing but copyright
  lines, licence headings and the name alone come before it in the first 400
  characters of the input, and no sentence before grants anything a licence:
  a README whose first paragraph describes the product before its licence
  gives none. A name of one plain word ("Dulwich") is a subject at the start
  of the input only: elsewhere, where its statement names a text held the
  answer is none, else the tiers'. A name of two plain words ("Tokio Util")
  is neither.
- Terms in a later paragraph are read only as "comply with both" or "both
  licenses" (a licence text held after the statement speaks of terms in
  every paragraph): "Commercial users must use the ISC license." after a
  blank line leaves the choice standing.
- A sentence that ends the choice ("As of version 2.0, foo is licensed under
  the GPL-3.0-only.") gives none (`choiceended`; none in the 21,432 texts, so
  its worth is not measured). It is narrow on purpose: two wider versions
  lost choices that stand ("Switched to OpenSSL 3", AFL's "You may no longer
  exercise"). Ends still missed: "Foo is not dual-licensed any more", "We
  switched to the GPL-3.0-only in version 3", "Since v2.0.0, foo is no longer
  available under MIT", "As of v2.0 the licence is GPL-3.0-only", "no longer
  licensed under the MIT License but the ISC License". Choices lost: a name
  of one word that is another work's ("As of version 3, bar is released under
  the BSD-3-Clause license"), "a GPL 3 compatible license", "no longer uses
  the Apache Commons license", "under these terms and no longer under the
  GPL".
- Shapes not read: a file of Rust's list with a path ("(./LICENSE-APACHE)"),
  "the CC BY 4.0" (an ID with no word of three letters), "either license"
  whose names are in the sentence before, "MIT and/or ISC".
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
- A full licence text beside a GNU notice that offers it as the choice: the
  MIT text, then "published by the Free Software Foundation; version 2, or
  the MIT License", gives none (`several texts`), but with the short notice
  "under the terms of the GNU General Public License version 2, or the MIT
  License" it answers `MIT` at 1.0, half of the choice (the same in 0.10.2).
  No real input of 1,013 licence files and 3,019 headers holds one
  (2026-12-22).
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
- Read past the statement only by the sentences `choiceended` knows, so these
  leave the choice as it is (review of 2027-01-01): "Commercial users must buy a
  licence.", "Versions 2.0 and later are proprietary.", "Versions before 2.0
  only." above it, a footnote ("* except the fonts"), a later "You may also use
  any later version of the GPL", and an example ("## Example", a code block).

Impact 2, Risk 2, Effort 3.

## 92. Leftovers of the 0.10.3 and 0.10.5 pre-release reviews — Priority 9

Found by the reviews of 2026-12-17 and 2026-12-18; closed ones are in
[`tech-debt-resolved-0-10-3.md`](../implementation/tech-debt-resolved-0-10-3.md)
and
[`tech-debt-resolved-0-10-5.md`](../implementation/tech-debt-resolved-0-10-5.md).
Left:

- A licence file read by its name (`matchcontext._is_pure`): a GNU text cut
  to a part with none of its headings left (three 10 % distorted GFDL
  fragments) is read for a grant in its own terms; a file of another kind
  named `LICENSE` (a JSON list of licences) answers its notices; the
  runner-up of a text with a GPL clause (Vim, ESA-PL) rises to 0.874, so
  `--top 2` prints it.
- A tie of several licences gives no answer only for the bare fragment
  (`textties.TIE_SCORE`): a BSD disclaimer with one line of code beside it
  still answers BSD-2-Clause, with BSD-3-Clause at the same similarity, and
  the last tenth of CC-BY-SA-4.0 answers CC-BY-4.0 (review of 0.10.5; 0.10.4
  does the same).
- `variant="as-written"` still answers the bare `GPL-3.0` (0.84, under the
  command's bar) for "version 3 of the License or greater", which the other
  variants refuse: `gplheaders.unread_grants` holds no bare ID.
- A denied licence (`denied`, PR #401). Still answered: a denial after the name
  ("The MIT License no longer applies"), a plain new line before "Older
  versions were licensed under", "older versions of the Foo library were".
  Lost, though right: "Before using version 2, note that Foo was released
  under", "In the past year the project was relicensed under", and two
  statements joined by a line break alone ("Before 1.0 the API was unstable",
  then "The library was released under"), and a past that still holds
  ("originally licensed under the MIT License, and still is", "Previous
  versions are licensed under the MIT License, and so is this one"). None is in
  the 656 real texts with such words.

Done when: each is fixed or decided not to be, with its count measured again.

Impact 1, Risk 2, Effort 3.

## 93. Evidence first, then a decision — Priority 16

From the architecture review of 2026-12-21:
[`evidence-and-decision.md`](evidence-and-decision.md). `detect()` finds
evidence and decides in the same code: at 0.10.3, 5,516 lines and 85 regular
expressions in 15 rule modules (173 in the package; 297 in 0.11.0). Split it
into exact evidence (tags, fields, whole texts, exceptions, notices as data,
references, with spans and the data version) and one policy module that
decides, with reasons; a consumer may apply its own policy to the evidence.

Measured (2026-12-21,
[`results-scancode-rules.md`](../paper-notes/results-scancode-rules.md)):
exact matches of ScanCode's rules answer 331 of 474 tagged real notices
right and 11 not right, licenseid 0.10.3 261 and 38.

The spans of words are built (`wordoffsets`, PR #404); no step is. Steps:
evidence records with no answer moved; notices as data, retiring the notice
readers one by one; decisions into the policy module; measures apart from
confidence; a budget for hand-written readers. Notice data (decided
2026-12-21): our own rule files in ScanCode's format, with ScanCode's rules as
a reference, not a source.

It takes over what item 31 left open
([`evidence-and-decision.md`](evidence-and-decision.md), "Decisions still
to take on the rules"):

- one reader of the SPDX grammar that returns a typed tree, with a
  conformance table written from Annex D, where today several readers are
  held to one table by tests (whether to delegate to `py_spdx_license` is
  item 26);
- how sure each kind of evidence may be, apart from how alike two texts
  are, so that a capped score is not needed, and whether the public `score`
  stays one number;
- what an exact text is: today the whole input equal to the List's text
  after normalisation, though the SPDX guidelines let a copyright line or a
  title differ.

Done when: step 1 is built, each later step has its plan, and each point
taken from item 31 is built, planned as a step, or dropped with its reason.

Impact 5, Risk 3, Effort 4.

## Already resolved

Kept out of this file to stay under the size limit, in seven logs by the
date an entry was resolved. Which log holds which item:
[`tech-debt-resolved-index.md`](../implementation/tech-debt-resolved-index.md).
A newly resolved item goes at the end of
[`tech-debt-resolved-0-10-5.md`](../implementation/tech-debt-resolved-0-10-5.md),
and its row into the index.
