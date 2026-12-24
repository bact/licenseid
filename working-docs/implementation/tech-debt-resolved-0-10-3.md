---
Created: 2026-12-16
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolved tech debt, from item 89 (2026-12-16)

Items of [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md)
resolved from item 89 on, split from
[`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md) at the size limit.

## Item 89: a GNU notice's "-only" needs a grant sentence (2026-12-16)

PR #319 scored a GNU notice without "or later" 0.90 (answer 0.855), but
`gplheaders.header_grants` paired any GNU name with any version within 1,000
characters, so prose answered; 0.10.2 put the score back to 0.88 (no
answer). Now an "-only" grant scores 0.90 only where its sentence grants the
licence (`HeaderGrant.granted`, `gplheaders._grant_sentence`):

- the sentence starts with a grant: a subject that is the text itself
  ("This program is", "This file is", optionally "free software" and
  "made") and a verb ("licensed", "released", "distributed", "available",
  "provided"), or the verb alone as its first word ("Licensed under the GNU
  ..."), then "under", "the terms (and conditions) of", "the"; or the
  sentence holds the notice's "you can (may) redistribute it and/or modify
  it under"; its start is within 300 characters of the name;
- between the name and its version stand only a comma, the short name
  ("(the "GPL")") or "as published by the Free Software Foundation" (then
  ",", ";", "only" or "in"): the only gaps of the measured notices; any other
  words may be another thing's version ("..., and requires Python version
  3");
- the rest of the sentence after the version holds only "of the License",
  "only", the short name, "as published by the Free Software Foundation",
  "dated June, 2007", and marks; any other words may grant more ("or the
  Mozilla Public License", "with this exception", "and newer", "onwards"),
  and the sentence asks no question;
- the input is no Debian `copyright` file of several `License:` stanzas,
  each of which covers some files only;
- nothing doubts it (`HeaderGrant.doubted`, item 73): a grant no reader
  reads ("or greater"), "dual licensed", and anywhere in the input another
  term in licence wording (`otherterms.names_other_terms`): an exception or
  an added permission ("As a special exception", "the Classpath exception",
  "Additional permission under GNU GPL version 3 section 7"; the whole font
  exception paragraph aside, read into the answer), or another licence ("a
  commercial license", "the MIT License", "a dual BSD/GPLv2 license", an
  ID ("Apache-2.0", "3-clause BSD"), a name after "under the" or "licensed"
  where the phrase ends or a version follows ("under the CDDL.", "under the
  MPL 2.0", "licensed MIT"), "placed in the public domain", "the same terms
  as Perl itself", "Alternatively," at the start of a sentence). The font
  exception paragraph takes no other exception in.

A licence noun is the notice's own after "the", "this", "a", "General
Public" or a GPL name, and names nothing as a file name in upper case
("LICENSE"), in a path or name ("gnu.org/licenses/",
"common-licenses/GPL-2", "License-File"), as a field ("License: GPL-2",
"License :: OSI Approved") or as a heading alone on its line. Words of
source code ("catch (Exception e)", "#ifdef BSD", "with the exception of")
doubt nothing, so a GPL header on code keeps its answer.

A word before the subject ("None of the code is", "If this library is") or
between verb and name ("is NOT licensed under", "code under") is no grant,
nor is "The library is", in a README often a dependency. A sentence ends at
a full stop, "!" or "?" before white space, or a blank line (`\r\n` too);
";" and "," do not end it ("Foundation; version 2"). `licence_grants` gives
each licence once by its surest grant, so a mention before the notice does
not hide it. A whole input that is one notice (`sole_grant`, item 47) is a
declaration, granted as a sentence is, unless it holds a "?". Under
`--variant as-written` a notice that states no "only" of its licence
(`ranking.only_signal`) answers the bare deprecated ID (`GPL-2.0`, and
`GPL-2.0 WITH Font-exception-2.0`), with its `-only` twin's text (the bare
row has none; `variants.notice_id`, `MarkerDetector._notice_candidate`).

Known risks: the notice's "it" is not read. A notice quoted for a dependency
("It uses the readline library. The readline library is free software; you
can redistribute it ...") is read as the input's. An "or later" past the
1,000 characters read after the name is not seen.

Measured on `main` and the branch (List 3.29.0; answer at 0.85):

| Set | Base | Branch |
| --- | --- | --- |
| Real header blocks with an SPDX tag (474): licence part right / wrong | 236 / 38 | 261 / 38 |
| GNU notice blocks (791): answered | 665 | 669 |
| Files naming a GNU licence in full (101): answered | 86 | 94 |
| PyPI licence values (462): answered | | 3 more |
| The List's 86 exceptions alone: answered | 3 | 3 |

Every moved answer was read by hand: each is a grant sentence of the licence
answered (lazr, launchpadlib, wadllib, zscheduler's "LGPL V3", two
READMEs whose "License" section is the notice; Debian
`copyright` files of netbase, hostname, linux-libc-dev; the Linux kernel's
Ubuntu copyright; 25 Linux `uapi` headers tagged `GPL-2.0 WITH
Linux-syscall-note`, whose text holds the notice only; PyPI's "GNU Lesser
General Public License (LGPL), Version 3"). The 15 exceptions that answered
under PR #319 (`Qt-LGPL-exception-1.1` gave `LGPL-2.1-only`) give none.

A second, independent review found wrong `-only` answers in the first
draft, now refused, each with a test row: a grant worded as no reader reads
("and newer", "onwards"), an exception or a second licence in another
paragraph, "a dual BSD/GPLv2 license". It also found the gap between name
and version quadratic on a run of spaces (two classes side by side).
Beside a GPL-2.0, GPL-3.0 or LGPL-2.1 notice, each exception text answers the
notice's own version. The prose of the 0.10.2 review (an FAQ, "NOT licensed
under", a migration note, "install CMake version 3") gives none. A third
review found the "name again" piece of the tail backtracking exponentially,
and the word list of other terms doubting code ("Exception", "BSD") and
missing a licence in lower case; both were replaced by `otherterms`, and a
bracket after the version ("(GPLv3)") is no longer read. A fourth review
found names without the noun ("Apache-2.0", "licensed MIT") and "any
license approved by the OSI" read as no other term, a second exception cut
with the font paragraph, and a name pattern quadratic on "A.A.A.": each is
fixed with a test row. A fifth review found the names with a version
doubting code ("#ifdef BSD4_4", "Apache 2 servers", "under the BSD sockets
API"), now refused, and an exception before the font exception taken into
its paragraph. The 176 probes of
the reviews answer as before. In the golden, two mixed-content READMEs and
four short values go from 0.836 to 0.855 (`tests/harness_changes_notice.py`,
`harness_changes_shortnotice.py`).

## Item 88: no half of a choice of licences answers (2026-12-16)

A GNU notice or a licence name that is one half of a choice ("LGPL version
2.1 or the Mozilla Public License version 1.1") answered that half. Now none
answers, wherever the half came from:

- The notice reader (`gplheaders`): a grant sentence whose rest, right after
  its version, "or later" phrase and the words a sure grant may hold
  (`_RE_CLEAN_TAIL`), goes on with "or", "and/or" or "alternatively" (a dash
  or "(" before it; "at your option", "choice" or "discretion", "if you
  prefer" or "wish", "alternatively", "else", "optionally", "under the
  terms of the", "a" after it) and then a licence (words that end in
  "License", in any case; an ID with a dash, "CeCILL-2.1"; a name of a known
  list, its version glued or not, "MIT", "zlib", "GPLv3", "Apache 2.0", "the
  Lesser GPL", not any acronym: "or US law"; "commercial", "proprietary",
  "version", a number) is `HeaderGrant.shared` (`_RE_CHOICE`), "or later" or
  not. An "or" further on joins something
  else ("see COPYING or LICENSE", "or greater", "but WITHOUT ANY
  WARRANTY"), as does one before a word that names no licence ("or GitHub",
  "or LICENSE file"); "with" (an exception) is a doubt, not a choice. A
  header with no full stop ends its sentence at a new line that starts
  with a capital, not "Or". A "dual licensed" input (also "dual-license")
  doubts an "or later" grant too.
- The text tier: it matched the notice's own words in the List's header
  texts (`GPL-2.0-only` 0.9421 for "GPL version 2 ..., or the Mozilla
  Public License version 1.1"). Where a grant sentence is shared
  (`offers_a_choice`), no Tier 1 or 2 result answers (`detector`), as an
  MPL notice beside another licence gives none (`markerfloor`).
- The name tier (`namegnu.joins_a_gnu_licence`, a rule of
  [`name-rules.md`](name-rules.md)): a name joined to a GNU licence in its
  sentence, the joining word touching both names ("and/or" one word; ";"
  ends no sentence, as in the notice reader). "GPL compatible" names no
  licence of the input. Keywords match in ASCII case. A GNU short name ("GPL
  version 2") names no ID of the List, so the "another ID" rule did not see
  it.

A grant sentence also accepts "modify it either under" (cairo's header) and
"under the terms of either the", and
the "or later" phrase that the GPL's appendix holds is no grant of the input
(`sample`). Measured base (item 89's branch) against branch:

| Set | Moved |
| --- | --- |
| PyPI licence values (462) | none |
| Files naming a GNU licence in full (101) | CKEditor's "dual-license model" (`GPL-2.0-or-later`) gives none |
| GNU notice blocks (791) | none |
| Real header blocks with an SPDX tag (474) | none (item 89 already gives none for the Xen `... OR MIT` headers: MIT is named) |
| List texts (708 licences, 86 exceptions) | none |
| Golden | none |

An independent adversarial review found two false drops in the first
draft, both fixed with a test row each: a join anywhere in the sentence
("MIT License and is GPL compatible", "Apache License 2.0 / not GPL") and a
header with no full stop whose next line held "but" or "with" (base and
branch now both answer `GPL-2.0-only`). A second review found more false
drops, fixed the same way: an "or" anywhere in the rest of the sentence
("see COPYING or LICENSE", "or greater"; now it must touch the grant), and
"Apache License 2.0 and GPLv3 compatible"; and choices still answered:
"under the terms of either the", "; or, at your option, the", a dash,
"and/or", "alternatively under". A third review found more of both, fixed
the same way: a choice after an "or later" phrase, "or a commercial
license", "or, if you prefer,", "or 3"; and "or GitHub", "and terms of the
GPL" (after "and" only an article or "under (the terms of)" stands before
a name). A fourth review found "version only" runs backtracking
exponentially in the clean tail, "MIT License and under the GPL" answered
`MIT`, wordings still answered (lower case, "Apache 2.0", quoted, "or
Expat", "at your discretion", "(or the MIT License)"), and an acronym that
names no licence read as one ("or US law"): each is fixed with a test row.
A fifth review found no wrong answer; a glued version ("or GPLv3") is now
read, and a capital word and a number ("or Python 3 compatible") no longer
is.

Leftovers (a choice read as `X OR Y`, the tie nudge over the bar, a short
input that names two GNU licences answering `MPL-2.0`, a choice split over
sentences) are item 91 of the roadmap.

## Items 89 and 91: leftovers of the notice reviews (2026-12-16)

Four findings that items 88 and 89 left open:

- An MPL notice beside the whole GPL-2.0 text printed `REASON=no match`
  with `TEXTS=GPL-2.0-only`: every candidate was held back
  (`markerfloor.notice_beside_texts`), and only one text was found.
  `clidetect._no_answer_reason` now gives `several texts` wherever no
  candidate stands and the input holds a text: a text found and no
  candidate means another licence beside it (a second text, a notice, a
  choice), which `docs/output.md` names. A sweep of every List text of 200
  words or fewer, bare and wrapped, found no other path to one text and no
  candidate.
- `in_family("MPL-2.0-no-copyleft-exception", "... Mozilla Public License
  2.0 (MPL 2.0)")` was `False`, a conflict. The List gives that variant the
  licence's text and page, as `OFL-1.1-RFN` and `OFL-1.1-no-RFN` OFL-1.1's:
  `familyrows.TEXT_VARIANTS` pairs each with its licence (a test checks the
  shared page and the List name), and `in_family()` gives `None` for such a
  pair. `MIT-0` against `MIT License` stays `False`: the List gives it its
  own text.
- A short input (under 30 words) whose name the name tier holds whole
  answered one half of a choice: "GNU General Public License v2.0 only, or
  a commercial license" gave `GPL-2.0-only`. Tier 0 returned before
  `offers_a_choice` was asked, and that check needs a grant sentence. Tier 0
  now asks `gplheaders.declares_a_choice`: a GNU name and its version in
  one sentence, then a choice, with no grant lead (a value read whole is a
  declaration).
- `namegnu` read no join in the wording of a choice alone ("MIT License,
  at your option GPL version 2" gave `MIT`): "at your option", "choice" or
  "discretion" (also "at the user's own option", "at their option") and
  "if you prefer" now join as "or" does. "Optionally", "if you wish" and
  "if you like" do not: "MIT License, optionally GPL plugins" lists a
  part.

Measured base (`main`) against branch: the PyPI values (462), the files
naming a GNU licence in full (101), the GNU notice blocks (791), the List
texts (708 licences, 86 exceptions), the real header blocks with an SPDX
tag (474) and the golden do not move; of item 88's probes only "MIT
License, at your option GPL version 2" moves, to no answer. An independent
review found the bare value above still answered and "optionally" dropping
a listed part; both are fixed with test rows. A choice over a full stop
("... version 2. Or the MIT License if you prefer.") stays in item 91.

## Leftovers of the reviews of PRs #338, #340 and #342 (2026-12-17)

- Other terms (`otherterms`): "under either the MIT or Apache" and "under
  the MIT/Apache" (two names of the list, joined) now name another licence,
  so they doubt a `-only` grant beside them ("under the Apache/Nginx
  server" does not); "in the public domain folder" (or directory, tree,
  repository) no longer does: it names a place, not a dedication.
- A choice after the licence's own short name in brackets ("v3.0 or later
  (GPLv3+), or a commercial license", "(GPL-3.0-only) or ...") and a choice
  of a `LicenseRef-` ("or LicenseRef-Commercial") are read
  (`gplheaders._RE_CHOICE`): no half answers.

"Dual licensed under the GPL", read as a doubt by the capitalised word
before "licensed", was judged right: "dual" says a second licence, as
`_RE_DUAL` reads it. Measured `main` against branch: the PyPI values, the
files naming a GNU licence, the GNU notice blocks, the List texts, the
real header blocks and the golden do not move.

## Item 78: popularity is no step of the order (2026-12-17)

With `enable_popularity`, a Tier 2 score adds `log10(max(1, n)) * 0.0001`
for a popularity of `n`. The term came before a marker's confidence floor,
which swallowed it: two licences under one floor (two `License:` fields)
tied whatever their popularity, and only the popularity step of
`ranking.ranking_key` told them apart. The term now comes after the floor
(`similarity.calculate_final_score`), so the score orders them. Whether a
floor binds, and its lift, are now the same with popularity as without. The
step is gone, with the flag that `firsttext.with_floor`,
`ranking.apply_version_suffix_tiebreaker` and `variants.settle_free_text`
carried for it. A popularity of 0 and of 1 give
the same term: that tie goes by ID. Measured `main` against branch with
popularity on, on the 1,475 fixture files: no answer and no order moves,
44 floored scores rise by at most 0.0007; the golden does not move.

## Item 78: the CLI reads a file with its name (2026-12-17)

`licenseid detect <file>` and `is-*` read a file and handed `detect()` its
text alone, so `classify.is_pure_license_text` and the manifest reader lost
the file's name: python-dateutil 3.0.0's `LICENSE` (an Apache-2.0 notice
above the BSD-3-Clause text) answered `Apache-2.0` at 0.9187 through the
CLI and nothing through `detect(file_path=...)`. The CLI now reads the file
once and gives the detector its text and name
(`LicenseDetector._detect_file`, `_resolve_record(file_name=...)`): no
second read, no warning given twice. Measured: on the 1,475 fixture files,
`detect(text=...)` and `detect(file_path=...)` answer alike; on 232
distinct licence files of installed packages, only dateutil's answer moves
(to none), seven others keep theirs a little lower (a licence text gets no
marker boost). The golden does not move.

The pre-release review found the name rule too strong: any file named
`LICENSE*` or `COPYING*` was a licence text, which turns off the grant and
"only" readers, so a GNU notice in such a file answered the wrong licence
(a GPL-3.0 notice `AGPL-3.0-only`) or lost its answer and its
`VARIANT_STATED` (`detect(file_path=...)` since before 0.10.2). The name now
counts only where the text states no grant of its own
(`matchcontext._is_pure`: `grantsubject.grants`, `onlys`,
`gplheaders.header_grants`), and the content is asked first, so a full
licence text, whose appendix holds a sample notice, is still one. On the
fixtures read as `COPYING`, 3 of 1,406 inputs differ from the text alone
(15 with the bare name rule): dateutil, a Java file with an Apache header
(no answer; no such file is named `LICENSE`) and one score.

A full GNU text the content check misses (Markdown, a lost section number,
a distorted copy) holds its own "or later" wording: the terms on later
versions and the sample notice of its "How to Apply" appendix. Read for a
grant, an `LGPL-2.1-only` text in `LICENSE.md` answered `-or-later` with
`VARIANT_STATED=true`. So a licence file's text is read for a grant only above
the first heading of a GNU text (`matchcontext._above_terms`: its dated
version line, "Preamble", the terms, the section on later versions, the
appendix), where a notice stands. On the List texts, plain and distorted,
named `LICENSE`, the answers that move from `main` are notices that now
keep their stated grant, runner-ups of texts with a GPL clause (Vim,
ESA-PL), and three 10% distorted GFDL fragments with no heading left.

## Item 91: the tie nudge stays (2026-12-17)

The tie nudge bullet of item 91 was found to be the marker floor, not the
nudge: lowering only the twin the tie-breaker does not prefer would let a
lone `-or-later` (its `-only` excluded) tie an `-only` and win by ID, so
the nudge stays.

## Pre-release review: two reader fixes (2026-12-17)

- "v3 or later" read no choice after it (`gplheaders._after_version`):
  the "or later" phrase starts at the version's last digit, and replacing
  it with a space left a bare "v" that the version reader did not strip.
  The digit is kept, as `namegnu` and `sole_grant` keep it, so "GNU General
  Public License v3 or later (GPLv3+), or a commercial license" gives no
  half.
- "GPL v3 compatible" and "GNU GPL compatible" counted as a GNU mention
  (`namegnu._compatible` looked only at the next word), so "MIT License and
  GNU GPL compatible" lost its answer (0.10.2 answered `MIT`). A version may
  now stand between, and a "GNU" heading such a short name is no mention.

Measured `main` against branch: the PyPI values, the prose set, the files
naming a GNU licence, the List texts, the real header blocks and the golden
do not move.

## Item 83: a field that is a List name with an end mark (2026-12-23)

A `license` field that is a List name with an end mark was exact or not by
the reader that answered it: `MIT License.` and `wxWindows Library License.`
were exact, `Nunit License.` and `GNU General Public License v2.0 only.` were
not. The name lookup (`dropguard.without_name_tail`) leaves the mark off, but
only the second pair reached `ruleread.tag_inexact`'s cut check, and that
check read the value without the names of deprecated IDs
(`ruleread.detect_read`), so it missed `wxWindows Library License.`. Now a
field whose name lookup left characters off is not exact (`markers`,
`ruleread.decided_if`), and the cut check reads the whole List. One rule:
none of the four is exact, as `resolve()` is not for them (`separator`). A
tag is judged by its leading expression and is unchanged.

Measured base against branch on every List name with `.`, `;`, `,`, `:` and
`..` after it, and the values of the PyPI sample and the parity corpus as a
`pyproject.toml` field: 3,567 marked names went from exact to not exact, no
answer moved, and no unmarked value changed. The golden run did not move.
`bzip2-1.0.5 License` (exact through a `prose_form` step) joined item 85's
rewrite-rule bullet. Tests: `tests/test_field_name_cut.py`.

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
