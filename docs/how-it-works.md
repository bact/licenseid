---
Created: 2026-11-09
Last-Modified: 2026-12-24
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# How it works

What LicenseID does inside: how it reads IDs, declared values and SPDX
expressions, and how it finds the licence of a text.

## Deprecated IDs and variants

- `GPL-2.0+` → `GPL-2.0-or-later` (SPDX `+` operator, unambiguous).
- `Apache-2+` → `Apache-2.0+` (abbreviated base canonicalised, `+` retained).
- Bare deprecated IDs (e.g. `GPL-2.0`): `detect()` keeps a declared one as
  written, as `resolve()` does ([Resolve a declared
  value](cli.md#resolve-a-declared-value)), with `VARIANT_STATED=false`; a
  text or a List name without its grant (`GNU General Public License
  v2.0`) answers `-only` first, then `-or-later`, with `WARNING: input:
  variant not stated: GPL-2.0; using GPL-2.0-only`, unless the input
  grants later versions of that licence (then `-or-later` first, stated). A
  grant is the licence's it names: `GPL-2.0 or later` is, `Requires Python
  3.8 or later` grants nothing. `-only` is the
  licensee's careful reading: it understates a licensor's "or later" grant.
  `VARIANT_STATED` says whether the input stated the variant, and
  `--variant` changes the choice
  ([Detect](cli.md#detect-a-licence-or-resolve-a-declared-value)); a name
  with a "+" (`v2.0+`), or without its version too, is no answer.

## Declared values

`resolve()`, and `licenseid resolve` on the command line, turns one
declared licence value (a `license` field, a model card, a trove
classifier) into an SPDX expression and the steps taken, without fuzzy
matching, with or without a database. It reads loose IDs (`Apache2`,
`GPLv3`), the List's names, a licence's own title (`CC0 1.0 Universal`,
`Mulan PSL v2`), the BSD aliases (`New BSD`, `BSD-3`), prose forms (`BSD
3-Clause License`), licence URLs
(`https://www.apache.org/licenses/LICENSE-2.0`, `spdx:MIT`; a URL of
several licences is refused), quote marks, trove classifiers and compounds
of one-word operands, and refuses, with a reason, what it would read only
by dropping a mark or a word. What it reads, rule by rule, is in
[resolve-values.md](resolve-values.md#what-resolve-reads), and the lists
it reads, row by row, in [lists.md](lists.md); the order the readers run in
is traced in [resolve-flow.md](resolve-flow.md), and the canonical form of
an expression in
[expression-canonicalisation.md](expression-canonicalisation.md).

## SPDX expressions

Expressions are parsed with [`py-spdx-license`][py-spdx-license].

- Structural normalisation of `AND`/`OR` expressions, in a tag or a
  manifest field, and in a whole input `resolve()` reads (`--id` takes one
  licence): duplicate operands collapse (`MIT AND MIT` → `MIT`)
  and operands are put in a consistent order, making equivalent expressions
  compare equal. A whole input takes `resolve()`'s canonical order
  (`MirOS OR MIT`); a tag, a field and a variant `--variant` chose keep
  the detector's own (`MIT OR MirOS`; `--variant only` reads
  `MirOS OR GPL-2.0` as `GPL-2.0-only OR MirOS`).
- The flags of an expression are judged operand by operand: `AND` is
  OSI-approved (or FSF-libre) when every operand is, `OR` when any is,
  `X WITH Y` when `X` is. An operand that cannot be judged (a
  `LicenseRef-*`) leaves the flag empty (`null`), never a false "no",
  unless a judged operand decides it: `MIT OR LicenseRef-x` is
  OSI-approved, `CC-BY-4.0 AND LicenseRef-x` is not. `is_spdx` is true
  only when every licence and exception ID is on the List: a
  `LicenseRef-*` makes it false.
- `WITH <exception>` expressions are validated and matched against the
  SPDX exception list, not just the licence list — e.g.
  `licenseid detect --id "MIT WITH Font-exception-2.0"` resolves correctly
  even though it isn't a single licence row.
- A `SPDX-License-Identifier` tag, and the `license` field of a JSON, TOML
  or INI file, are read as whole expressions, parentheses, `LicenseRef-*`
  and all: `MIT OR (Apache-2.0 AND BSD-3-Clause)` in a file resolves to
  one answer. `--id` is narrower on purpose (see `--id` under
  [cli.md](cli.md#detect-a-licence-or-resolve-a-declared-value)). A tag or field
  names only IDs on the List, or `LicenseRef-*`: an operand that is none
  (`MIT OR Apache 2.0`) gives no answer, as `resolve()` refuses it. A
  bare "or later" after an ID is the grant (`MIT or later`, `MIT, or
  any later version` are `MIT+`); a "+" apart from its ID (`MIT +`) names no
  licence. A tag gives no answer, as `resolve()` does, for a licence listed
  after a grant (`GPL-2.0 or later, ISC`) or an "only" after an operand of a
  list (`MIT OR GPL-2.0 only`); a tag that goes on with an operator after a
  grant (`MIT (or later) AND Apache-2.0`) reads as `resolve()` does.
- Package manifests are read for their `license` field, however small:
  `package.json` (with npm's old `license` object and `licenses` array),
  `pyproject.toml` (`license = "..."` or `license = {text = "..."}`, and
  Poetry's; a TOML basic string is read with its escapes undone,
  `"\"MIT\""`, a literal one as written), `Cargo.toml` and `setup.cfg`.
  A field holds one declared value, so it is one line, as for `resolve()`:
  a line break inside it (`"MIT\nOR ISC"`, a `setup.cfg` value continued on
  the next line) names no licence, whatever its length, and a manifest with
  such a field gives no field answer at all; breaks at its ends are left off
  and a licence text's title over several lines is read. A licence text in
  the field is still matched as text.
- In other text, a `License:` line is read too: each distinct value once,
  the first 256 of them, and the first 48 licences that resolve.

## Finding the licence of an input

`detect()` reads an input in this order. The first three steps read what
the input declares and answer at once; the others match it as text.

1. **A whole value.** An input that is one declared value is read by
   `resolve()`, with no matching ([a whole value first](#a-whole-value-first)).
2. **A tag or a field.** An `SPDX-License-Identifier` tag, or the `license`
   field of a manifest, is the answer. Other markers (a name field, a
   heading) are not final: in an input of 30 words or more their
   licences join the candidates of step 4, with a confidence that the
   scores of step 6 count ([tags and markers](#tags-and-markers)).
3. **A name or an ID.** An input under 30 words, its tags taken out, is
   looked up among the List's IDs and names
   ([names and IDs](#names-and-ids)).
4. **Candidates by shared words.** Every run of three words of the input
   is looked up in an index of the List's licence texts that `licenseid
   update` stores. The texts that share most with the input are the
   candidates ([candidates](#candidates-by-shared-word-grams)).
5. **Whole texts.** The input is searched for candidates that it holds
   whole (`TEXTS`). A text found whole comes first, and a look-alike of
   it that nothing names is no result. Where the top candidate is the
   first text found, it scores at least as the part of the input that
   holds it fits it ([whole texts](#whole-texts-texts); [first
   text](#first-text) has the conditions).
6. **Scores.** RapidFuzz compares the input with each candidate left, a
   fragment where its words place it in the text, and the results are
   ranked ([scores](#scores)).
7. **First text.** In a file of several licence texts, the answer stands
   only if its text is the first one found. A fragment that another
   licence's text fits as well answers none
   ([first text](#first-text)).
8. **A stated choice.** An input that states a choice of two licences it
   holds or grants answers both, joined by `OR`; half a choice answers
   none ([a stated choice](#a-stated-choice)).

Steps 4 to 6 are the matching engine. It reads no licence text until that
text is a candidate, and it has no full-text index: the index of word runs,
one code per word of each text, the texts themselves and a fingerprint of
each are plain tables of the database. A lookup never writes to them; an
index that does not fit its texts is built again in memory. An index built
so lacks the parts of a text that a licence lets vary (the holder's name),
so a text that fills them in may score a little lower, or get no answer;
`licenseid update` stores the index anew.

### A whole value first

An input that is, as a whole, one declared
value (`MIT OR Apache-2.0`, `Apache License, Version 2.0`, `GPLv3+`) is
read by `resolve()`, so `detect` answers its expression, a bare split
ID as written (see the deprecated IDs above). What a value
`resolve()` refuses gets (under 10 words, often no text match and
`WARNING: input: too few words for text: <reason>`) is in
[how `detect()` uses `resolve()`](resolve.md#how-detect-uses-resolve).

### Tags and markers

Detects `SPDX-License-Identifier` tags and
structured markers (name fields, headings). An exact SPDX tag returns
immediately with full confidence.

Two readers find the standard notice of a licence, also when it is wrapped
in comment marks:

- A GNU GPL, LGPL or AGPL notice answers the version it grants. An "or
  later" grant answers `-or-later`. A grant of one version answers `-only`,
  the `--variant auto` guess (warning `variant not stated`,
  `VARIANT_STATED=false`; `--variant or-later` gives `-or-later`), and only
  where one sentence grants the licence to the text ("This program is
  licensed under", "you can redistribute it and/or modify it under the
  terms of the GNU ...", with the version in that sentence): a GNU name
  near a version number in other prose is no answer. Words that may grant
  more ("and newer", "dual licensed"; "not dual licensed" grants no more),
  an exception or another licence named anywhere in the input leave this
  reader without an answer. The text tiers may still match the notice's
  words, and settle the answer as for any text: `-only` first, with the
  warning `variant not stated`. A choice in the grant sentence ("version
  2, or the MIT License"), or words right after its version that grant
  more in a way no reader reads ("version 3 or greater", "or higher", "and
  later"), leave the input no answer where that licence would answer, the
  text of the licence held whole included.
- A Mozilla Public License 2.0 notice alone answers `MPL-2.0`, its Exhibit
  B form `MPL-2.0-no-copyleft-exception`; beside another licence's notice
  or text it gives no answer.

### Names and IDs

A fast path for inputs under 30 words (names, IDs, brief expressions):

- Case-insensitive exact ID match.
- Prose-context disambiguation for bare deprecated IDs (e.g.
  `"licensed under GPL-2.0 or later"` → `GPL-2.0-or-later`, not exact:
  the answer drops the words round the ID).
- For a licence name with no grant, `-only` first, said with a warning
  (see the deprecated IDs above).
- A name the input holds whole is dropped when the words beside it name
  something else: a tie of two licences, a cut version, an exception, a
  fragment of a longer name, another ID or another licence's name written
  whole (its grant aside), a dash glued to a word end, the LGPL's or
  AGPL's name for the GPL's, a GNU licence joined to it by "or" or "and"
  in its sentence ("LGPL version 2.1 or the Mozilla Public License"). Of
  tied names the one written
  whole (its words in order) beats one put together from scattered words,
  and the most specific of nested names wins. A dropped name that scored
  above 1 gives no text answer from 10 words on; under 10 words the input
  still gets the `too few words for text` warning.

### Candidates by shared word grams

Comment
prefixes (`//`, `/*`, `#`, `*`, `;`) are stripped and the input normalised;
each run of three words (each Han or kana character is a word) is looked
up, once, in the postings `licenseid update` stores. Every List text that
shares a gram scores `shared / min(grams of the input, grams of the
text)`. `exclude`, `only_spdx` and `only_common` take their licences out
first, and with them every text that one they took out beats on both
counts, more grams shared and a higher score: it fits the input less
than a text the caller ruled out.

A best score under 0.1 gives no candidate. Else the input is
first searched for whole texts (`TEXTS`, below) among the texts of the
first 20 scores and every text it holds half of the runs of three words
of (or of its core's, where that is smaller), whatever the filters.

Where that search finds one text alone, the scoring takes the
licences of that text that the filters leave and three others, the next
by score that reach 0.1. Those three are look-alikes of a text the input
holds whole, so none of them is a result, whatever it scores: a verbatim
Apache 2.0 file answers `Apache-2.0` and does not list `Pixar`. One of
the three that a marker or a hint names (either twin of an `-only` and
`-or-later` pair) stays where it scores under the text found, and so
does a licence that only a marker or a hint brings in. The scoring does
not narrow
when another text shares more than 1.1 times the runs of words the text
found shares (a short text held whole inside part of a longer one), nor
when the filters took the text found out. Otherwise RapidFuzz
scores the first 3 texts by score and every text within 0.05 of the
best, at most 20 (equal scores in table order). The candidates of
markers and hints join after them. Only the first 50,000 distinct grams
of an input are looked up; past that, `TEXTS` is empty.

### Whole texts (`TEXTS`)

Before the scoring, the input is searched
for the whole texts among the candidates above (one set an
input: a text the input holds whole shares every run of its words with
it), without a database query per text. Words
become one code each; a text is first sampled by its word 5-grams, and
one that the input holds has most of them. The word 5-grams of such a
text vote for an offset, and neighbouring offsets with enough votes make a
window (each copy of a repeated text gets one). The words are aligned in
the window and the ends trimmed while that raises the fit; the character
similarity of the text and its trimmed span must be 0.95 or more.

The parts
of a text that its template lets vary (SPDX matching guidelines B.3.3: the
copyright line, the holder named in a disclaimer, a project's name in clause
3 of BSD-3-Clause) are left out of that similarity, on both sides, wherever
the words the input holds there match the part's pattern, are at most 150
characters longer than the List's words and sit between words that match
the text; a part whose words do not is compared as written. So a clause
of fewer than 150 characters written into such a part (a restriction in
the disclaimer's holder of BSD-3-Clause) is left out with it, and the
text is named: a known limit. The key that
ranks hits is found less missing, the words of a part found up to the length
of the List's: an exact copy keys the text's length whatever its parts hold.
Two texts that differ only in such parts, both fitting as closely with keys
within 2 percent, name neither, unless the input holds one's own words there
and not the other's. A longer text around such a hit doubts it with its
own parts left out whatever their length: a long clause in a part of X11
names neither X11 nor the MIT text inside it.

A copy that drops a
critical word such as "not", or misses 150 characters or more of the
text in one run (a clause), is not counted. Hits are kept
best first, and one that overlaps a kept hit by more than a tenth of the
shorter span is dropped; copies of one text are then named once. Every
cost is bounded by a count (characters, tokens, votes, windows, cells):
past one the field is empty, never a partial list. A text that a close
look-alike (character fit 0.93 or more) fits about as well is named only
at a fit of 0.98 or more; else its part names nothing. A text refused
only for a critical word still counts as that look-alike's rival.
The texts are named in the order the input first gives each.

### Scores

Ranking with RapidFuzz. An input of at
least 80% of a text's words (or a very long one) is compared with the
whole text by sorted words; a shorter one is aligned with the best part
of the text, a fragment. Its words find that part first, on the word
codes `licenseid update` stores; its characters are then aligned there,
with 4 words more on each side, not along the whole text (where the
words agree too little, or a text has no codes, along the whole text).

An input of about a licence's core length is compared with its core as
well: the text without its optional parts (an appendix, or the GPL-3.0
text quoted in the LGPL-3.0), which the SPDX matching guidelines allow
for optional text. The higher similarity counts, and coverage is
counted over the words of the text that won;
`EXACT` is still a whole-text match.

The score then adds small terms for
coverage, for marker confidence (applied only from 0.85) and for a
fingerprint; with `--pop` (`enable_popularity`), a term for popularity
comes after the marker's floor, so it still tells floored licences apart.
A marker's confidence floor stays only where the input is
no longer than the marker's licence text (coverage up to 1.05) or the
search of whole texts finds no text but that licence's;
where it does not stay, a candidate whose text is not among those found
is dropped. The ranking reads the coverage as counted, above 1 for an
input longer than the text; only the result caps it at 1. What `SCORE`,
`SIMILARITY` and `COVERAGE` measure, and their
ranges, is in [output.md](output.md#score).

### First text

When the top result is a text match, not exact, of an
input of 40 words or more, the search of whole texts is read for every
output (the `is-*`
commands and the terse `detect` too). Where it finds the texts of two
licences or more (licences of one text count as one), the results stand
only when the first text found is the answer's; otherwise there is no
answer (`REASON=several texts`), unless the input states a choice of them
([a stated choice](#a-stated-choice)). In a file of several texts the longest
tends to rank first, though a licence file gives, by habit, the
project's own text first and the bundled ones after it. Where it finds
one text only, of another licence than the answer's, there is no answer
either, unless that text explains less of the input than another
candidate does (a part of the answer's own text that holds it): an
Apache-2.0 notice before the whole BSD-3-Clause text grants both, and
`Apache-2.0` alone would be half of it. This rule only takes an answer
away, never gives one, and only on texts found; with two or more found,
the first decides. It has no coverage
gate: a short text before a long one (MIT, then the GPL-3.0) gives the
long one a coverage of about 1.03 before the cap.

A fragment that the texts of two licences or more hold word for word (a
BSD disclaimer, the MIT warranty paragraph) fits each of them as well: when
the top result is a text match, not exact, of score and similarity 0.99 or
more and a text match of another licence has the same similarity, there is
no answer (`REASON=several licenses fit`). The `-only` and `-or-later` forms, a
deprecated ID and licences of one text count as one licence. The scores may
differ, by bonuses that do not say which text the fragment comes from; the
similarity is the fit. A text that another List text holds whole (GPL-3.0
in LGPL-3.0, MPL-1.1 in NPL-1.1) keeps its answer: the fragment is of the
text held. A fragment that names its licence, and none of the others, keeps
its answer too: the Apache-2.0 file header, which the FSL-1.1-ALv2 text
holds, or one after a `License: OLDAP-2.5` line. A whole text, even with a word
changed, fits its own licence better and keeps its answer.

The same search gives the first text a floor. Similarity is measured on
the whole input, so a file that holds more than its first text (the MIT
text, then a second grant; a project's text, then the bundled ones)
scores that text low, though the file holds it whole. Where the top
result is the first text found, its score is at least the fit of the
part of the input that holds the text: 0.95 to 1, the measure the search
itself uses, the text's variable parts left out. Each licence with the
same text rises by as much, and none above the fit, so their order
stays: where the input declares one of them (`License:
GPL-3.0-or-later`, then the GPL text and more), that one is still the
answer. `SIMILARITY` and `COVERAGE` stay as measured on
the whole input. A single text with a few words changed can rise by the
same rule (the ISC text with another holder line: 0.95 to 0.998).

There is no floor in three cases. Another licence text shares more than
1.1 times the runs of three words that the text found shares with the
input: the text found is then inside a fragment of a longer text, or
after texts the search could not confirm. The input names another
licence in a notice, a `License:` line or a heading (one the text names
itself, as the GNU GPL 3.0 names the GNU Affero GPL, does not count): a
text beside a statement of another licence does not answer for the file.
A part that fits two look-alike texts, so that it names neither, comes
before the text found.

A licence field counts as such a statement wherever it stands in the
input: the word `License`, `Licence` or `License-Expression` (any case,
a closing quote allowed), then `:` or one `=`, then a value on the same
line. The value is read as [`resolve`](resolve.md) reads a declared
value, so a name (`License: Apache 2.0`), a URL and an expression count.
It must name the licence that would answer and no other: there is no
floor for `License: MIT OR Apache-2.0` above the MIT text, for that
licence `WITH` an exception, or for another licence of the same text
(`Licence: GPL-3.0-or-later` where `GPL-3.0-only` ranks first). Where
two licences of the text score within 0.01 of each other, which of them
answers is settled after the floor, so a field that names either gets
no floor. Nor does a value that cannot be read (`License: Commercial`,
`License: see the file COPYING`): nothing says it is the licence of the
text. Not read: a field with no value on its line, a value of 30 words
or more (text after a colon), a field after the first 256 distinct
values, and a line that a text found holds itself (the `Licence: this
Licence.` of the EUPL).

What no field and no marker states is not seen, and the text then
answers: prose (`Dual-licensed under MIT and GPL-3.0-or-later.`), a
`@license` tag, a value on the line after its key, a key in another
spelling (`Licenses:`, `license_expression:`, a key in Markdown bold).

The floor comes before the `-only` or `-or-later` form is settled, so a
guess is warned of as for any text answer. A text that is not the first
found gets none: a vendored text first still gives no answer. The text
found need not start the input: a document that quotes one List text
whole, wherever it stands, answers that text. A first text with so many
words changed that the search does not find it is not seen: the next
text found is then the first.

### A stated choice

An input that states a choice of licences in prose ("This software is available
to you under a choice of one of two licenses", "dual-licensed under the ISC and
MIT licenses", "Alternatively, this software may be distributed under the terms
of ...") answers both of them joined by `OR`, as `resolve()` writes it (`ISC OR
MIT`), when it names two: the licences whose whole text it holds and the GNU
licence its statement grants, the GNU form read as for a notice, from the
statement alone ("GPL-2.0-or-later" and "; either version 2 ..., or (at your
option) any later version" grant later versions).

The statement must speak of the whole work: the words before its phrase are the
work ("This software", or the name of a product with a capital or a digit after
its first letter, such as "JSZip") and a plain verb in the present ("is", "may
be used under"). A part of the work ("Examples are dual licensed", "The example
code"), a word of English ("The Documentation", "Nothing"), a pronoun, a
negation, a past or a plan ("is no longer dual licensed", "used to be", "is to
be"), a name or "the" work after anything but copyright lines, headings of the
licence ("## License") and the name alone at the start of the input ("This
product includes Sizzle. Sizzle is ...", "Bundled libraries"), a name or "the"
work after a third-party, "Acknowledgements" or "Credits" word anywhere before
it, a choice after a sentence that grants anything a licence ("MyApp is released
under the MIT license. ... Licensed under either of ...", "The bundled getopt.c
is licensed under ..."), and a statement that is part of a licence text found
(the "Alternatively" of the MPL 1.1's Exhibit A) state no choice.

A name of one plain word ("Dulwich may be used under ...", "Nothing is ...") may
be the work or a part: where the statement names a text held, the answer is none
(that text alone is half a choice), else the text tiers'. "This software" is the
work whatever heading comes before it, but after a third-party word, and an
"Alternatively" or a "may also be" goes with the grant before it.

A sentence after a bare phrase ("This software is dual licensed. You may use it
under ...") goes on with it only in the present; every sentence before the
statement in its paragraph, a line ending in ":" that leads into it ("In
src/vendor/libfoo:") or a line of no sentence past the start of the input
("libbar 1.2.3", also over its copyright line or a paragraph of copyright lines;
not a heading of the licence such as "## License" or "Legal", a copyright or
author line, a web address with no path or an e-mail address under another line,
or the first line of the input, its title), a sentence that points at a notice
after it anywhere in its paragraph ("Its notice follows.", "The notice below
covers src/foo."), and every sentence after it in its paragraph up to one that
states a choice itself are part of it ("Commercial users should use ISC.",
"Documentation: CC-BY-4.0.", "You may also use any later version of the GPL."),
and gives no answer, except a pointer in one shape to files or web addresses
("See COPYING for details.", "See LICENSE-MIT and LICENSE-APACHE.") or a
copyright line of one line (a mark, years and a holder of at most six words,
each capitalised with no digit and no word of a licence, an initial, a domain or
a joining word such as "and"); a paragraph longer than 400 characters after the
statement gives none; "comply with both" or "both licenses" anywhere in the
input gives none.

An "Alternatively", or a "may also be", offers its licence beside the one the
sentence before grants the work ("This software may be distributed under the
terms of the GNU General Public License version 2", "The contents of this file
are subject to the Mozilla Public License Version 1.1"). Where that sentence
grants the work none but grants something ("Parts are under the MIT License",
"The library is released under ..." after another sentence), the answer is none;
where it grants nothing (the last condition of a BSD text), a licence text held
is the other half, and with none held it is half a choice.

The offer is read by fixed shapes only: a phrase and the names after it, joined
by "or", "and", "/" or a comma ("dual-licensed under the ISC and MIT licenses",
"Dual licensed under WTFPL and MIT:"); a bare phrase, then a sentence in the
present that names them ("You may choose to be licensed under the terms of ...,
or ..."); "either of the following licenses" before two texts; "a dual BSD/GPLv2
license"; an "Alternatively" with the licence of the sentence before; Xen's ";
or, when distributed separately from the Linux kernel ..., subject to the
following license:"; Rust's "Licensed under either of" list with no blank line
in it, each item ending at the file that holds its text, or that file or a web
address ("(LICENSE-MIT or ...)"). A few fixed asides are no part of a name ("as
published by the Free Software Foundation", "available from the file COPYING in
the main directory of this source tree", a web address in brackets), and a
clause that says which versions is part of its name ("; either version 2 of the
License, or (at your option) any later version"); the GNU form is read from the
names alone. Any other sentence of the statement, or any other clause after the
names ("..., except the parser", "; you must comply with both", ", unless ..."),
a word in another script than Latin, or a "+", ">=" or "≥" by a version in words
("the GPL v2+", "GPL (>= 2)"), is one not read: no answer.

Each licence text the input holds must be one the offer names, by a whole word
of its ID ("MIT", "BSD", "CC0") or its List name ("Mozilla Public License"), of
the same version where it states one ("GPLv2" names no GPL 3.0 text), or one it
ends by pointing at ("subject to the following license:", two for "the following
licenses:"), starting within the 40 words after the statement; the text an
"Alternatively" with no licence named before it goes with ends within the 40
words before it, and only that text, its title and lines that sign it
(copyright, author and contact lines) come before it, or between it and the
"Alternatively": the text runs from the first to the last sentence or line of
four words or more with half its words the text's, and no other such sentence,
nor words of other terms, sits round it (no "This product includes code from
libfoo:", "MyApp is licensed under ..." or "Commercial licenses:"). An
"Alternatively" paragraph inside a text, between its conditions and its
disclaimer (a kernel BSD text), goes with the text the input holds whole without
that paragraph, and is judged as one after it. A title of up to 12 words with no
article ("QorIQ FMan v3 1g port 0 device tree stub") above a copyright line is
no part's name. A statement that offers a licence it does not read, with no text
held, gives none. A text held that it leaves out, elsewhere in the input, or one
it names by no List word ("the X11 license" for the MIT text), gives no answer.

Each name names one licence and may hold only the words of its slot ("the",
"license", "licence" and their plurals, "version", "v", "only", "of", "or",
"clause", "following", "below"), "any" of "any later version", a qualifier of a
BSD name of its clauses ("the new BSD license" names BSD-3-Clause, "the
simplified BSD license" BSD-2-Clause; "the OpenIB.org BSD license"), the version
of the licence whose name is nearest ("GPL version 2 or 3" leaves the "3"; "2.0"
names no 2.1, "2.0.1" no 2.0), or "later" after a GNU name ("the Apache License
2.0 or later" leaves it); a word glued to a name
("Apache-2.0-with-LLVM-exception") counts as a word of its own.

A choice of which the input gives one licence only, or whose list holds a word
it does not know ("the EPL", "a commercial license", "version 2 or 3"), answers
none (`REASON=several texts` or `no match`): half of a choice is no answer, also
where `exclude`, `only_common` or `only_spdx` takes the other licence out. Three
licences or more among the texts held and the GNU licence granted, two GNU
licences, or an exception text held whole (the choice may be of "Apache-2.0 WITH
LLVM-exception"), give none too.

[py-spdx-license]: https://github.com/JPEWdev/py-spdx-license
