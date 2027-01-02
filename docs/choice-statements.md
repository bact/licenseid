---
Created: 2026-12-24
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# A stated choice

When `detect()` answers two licences joined by `OR`: the last step of
[finding the licence of an input](how-it-works.md#finding-the-licence-of-an-input),
and the first for a short input.

## What a choice answers

An input that states a choice of licences in prose ("This software is available
to you under a choice of one of two licenses", "dual-licensed under the ISC and
MIT licenses", "available under the MIT license or the ISC license",
"Alternatively, this software may be distributed under the terms of ...")
answers both of them joined by `OR`, as `resolve()` writes it (`ISC OR
MIT`), when it names two: the licences whose whole text it holds, the GNU
licence its statement grants, the GNU form read [as for a
notice](how-it-works.md#tags-and-markers), from the statement alone
("GPL-2.0-or-later" and "; either version 2 ..., or (at your option) any later
version" grant later versions), and a licence it only names, where the whole
name is one licence, as `resolve()` reads it ("the Apache License, Version 2.0",
"MIT", "the Unlicense"; a GNU licence whose text is not held by its long name or
its acronym with a version after it, "GPLv3" or "LGPL-2.1+", never "GPL" alone,
nor "LGPLv2", which is 2.0 or 2.1). A name of several licences ("the BSD
License", "the EPL") is none of them, and an input that lists two names answers
both or none. A short input ("Dual licensed under MIT and Apache 2") is read the
same way. The exception is a list of works: where a licence is only named, the
subject is not "This software" (or program, project, package, work), "You" or
[the work of the page](#a-readme-that-names-its-work), and any sentence comes
after the statement ("Foobar is dual-licensed ... MyApp: GPLv3"), or one with a
word of a licence, an SPDX ID (but "DOC" and "JSON") or the short name of a
family ("EPL", "CC0") before it, but a licence heading, a copyright line, a
pointer to a file or the closing words of the Apache and GNU notices, the choice
may be of one entry: the answer is none where the input holds the text of a
licence the statement names, else the text tiers'.

Under a plain "licensed under A or B", two names of one licence are no choice:
"the Modified BSD License (also known as New or Revised BSD)" above a text reads
as the text does. They must be of one family with one version at most. Any word
up to the last name, or after an "or" behind it, that is not of those names nor
a plain word ("also known as") leaves a choice.

## The statement speaks of the whole work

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

A name of one plain word before "is", "may" or "can" ("Dulwich is dual-licensed
under ...") is the work where it opens the input: only the title of a source
file ("repo.py -- For dealing with git repositories."), copyright lines and
headings come before it. Anywhere else it may be a part, and the text tiers
answer, at times with one licence of the choice, but in a README that names its
work. Where the input opens with a word that is no name ("Nothing is ...",
"Portions is ..."), the answer is none if the statement names a text held (that
text alone is half a choice), else the text tiers'. "This software" is the work
whatever heading comes before it, but after a third-party word, and an
"Alternatively" or a "may also be" goes with the grant before it.

### A README that names its work

A README describes the work before it states its licence. Past the opening, the
title of the page shows that a subject before "is", "may" or "can" is the work,
capitals and quote marks aside: the title before any ":", dash or bracket ("Foo
is dual-licensed under ..." or "The `foo` crate is ..." in the page "# Foo: a
tool"). One word of a title is not enough ("React" in "# React Datepicker").
Right below the heading of the licence ("## License"), copyright lines between
or not, "the" or "this" library, crate, project, repository or the like is the
work too.

The title is the first line of words, with only badges, images and tags before
it. One that is no heading counts right below the heading of the licence only. A
heading of the licence inside a section ("## jQuery", "### License") speaks of
that section (but "This library" is still read as the work), and a heading of an
unknown level hides every one after it. A third-party word or a grant before the
statement, a past and a condition hold here too: no choice is read.

After the choice, a word of a licence, an SPDX ID or the short name of a family
may be of another entry, and gives no choice. The list a choice leads in ("under
either of:"), the target of a Markdown link, and Rust's sentence on
contributions ("Unless you explicitly state otherwise, ...") are no such words.

## A header above the code

Where the input opens with a comment, as a source file does, the choice is read
there alone, as if the code after it were not there: `/* ... */`,
`<!-- ... -->`, a docstring, or lines that start with `//`, `#` (two lines or
more), `--`, `;` or `%`. Blocks with no blank line between them are one comment,
and so are all such lines up to the code. Before it may stand what no reader
needs (a `#!` or `# coding:` line, `<?php`, a doctype, `"use strict"`, the guard
of a C header file, a comment for ESLint, JSHint, JSLint, Flow, TypeScript, Vim
or Emacs), but no other comment: it may say whose the next one is. A comment of
more than 10,000 characters is not read this way.

This holds only where the rest of the input says nothing of a licence or of
terms, as a bundle of several files does: no word of a licence, no SPDX ID as
the list writes it (`Zlib`, not the `zlib` of code; `snprintf`, `curl`, "DOC"
and "JSON" count as code), no family of licences ("CC BY", "OFL"), no words such
as "All rights reserved", "Permission to use", "public domain", "same terms" or
"may not be copied", and no sentence that ends the choice. The lists of words
are not complete: with terms in another language than English ("Tous droits
réservés") after the code, the choice is still answered.

A header whose choice is in doubt (a licence that no list knows, "the BSD
License") gives no answer, whatever comes after it: one licence of it would be
half a choice. A single "#" line is a heading in Markdown: a choice in it is
never answered from it alone, but one in doubt gives no answer.

## The sentences round the statement

A sentence after a bare phrase ("This software is dual licensed. You may use it
under ...") goes on with it only in the present; every sentence before the
statement in its paragraph, a line ending in ":" that leads into it ("In
src/vendor/libfoo:") or a line of no sentence past the start of the input
("libbar 1.2.3", also over its copyright line or a paragraph of copyright lines;
not a heading of the licence such as "## License" or "Legal", a copyright or
author line, a web address with no path or an e-mail address under another line,
or the first line of the input, its title, with an empty line after it), a
sentence that points at a notice after it anywhere in its paragraph ("Its notice
follows.", "The notice below covers src/foo."), and every sentence after it in
its paragraph up to one that states a choice itself are part of it ("Commercial
users should use ISC.", "Documentation: CC-BY-4.0.", "You may also use any later
version of the GPL."), and gives no answer, except one that only repeats the
choice ("You may use this code under the terms of either license."), a pointer
in one shape to files or web addresses ("See COPYING for details.", "See
LICENSE-MIT and LICENSE-APACHE.", "See the LICENSE file in the root of this
repository for complete details."; a file whose path holds "exception", "third",
"commercial", "vendor", "enterprise" or "additional" is of other terms, and
gives no answer) or copyright lines, each whole on its line (a mark, years and a
holder of at most six words, each capitalised with no digit and no word of a
licence, an initial, a domain or a joining word such as "and"; an initial of the
holder's name, "J. Smith", ends no sentence); a paragraph longer than 400
characters after the statement gives none; "comply with both", "both licenses"
or the Commons Clause anywhere in the input gives none.

An input with two or more `License:` lines (a Debian copyright file), or with
more than eight statements, states no choice.

## A choice that the input ends

A sentence outside the statement may end the choice. Then `detect` gives no
answer. Such a sentence does one of these:

- It denies the choice, or a licence of it: "This software is no longer
  dual-licensed", "It is no longer licensed under the MIT License.", or "This no
  longer applies" right after the statement.
- It grants the work a licence that the choice does not offer, from a version or
  a date on, or now: "As of version 2.0, foo is licensed under the
  GPL-3.0-only.", "Foo was relicensed under the ISC License." So does a licence
  that is not open: "the Business Source License", "a commercial license".
- It comes after the statement and grants "this project" such a licence: "This
  project is licensed under the ISC license."
- In the paragraph or list right after the statement, it gives each licence to a
  part of the work: "MIT for the library", "the server is under Apache-2.0". A
  reason for a licence ("MIT for simplicity") is none.

These end nothing: a grant of a part ("The bundled font is now licensed under
the ISC License."), a grant of the versions before ("Versions before 2.0 are
licensed under ..."), and the end of another licence ("Foo is no longer licensed
under the GPL.").

## An "Alternatively" and the grant before it

An "Alternatively", or a "may also be", offers its licence beside the one the
sentence before grants the work ("This software may be distributed under the
terms of the GNU General Public License version 2", "The contents of this file
are subject to the Mozilla Public License Version 1.1"). Where that sentence
grants the work none but grants something ("Parts are under the MIT License",
"The library is released under ..." after another sentence), the answer is none;
where it grants nothing (the last condition of a BSD text), a licence text held
is the other half, and with none held it is half a choice.

## The shapes of an offer

The offer is read by fixed shapes only: a phrase and the names after it, joined
by "or", "and", "/" with no space round it, or a comma ("dual-licensed under the
ISC and MIT licenses", "Dual licensed under WTFPL and MIT:"); "licensed under A
or B" or "under either A or B", where both sides of the "or" name a common
licence or its family ("MIT", "GPLv2"; "or any later version" names none), with
no third name (both of two may then be required) and no other web address after
them; a bare phrase, also with why it is so ("to be compatible with the Rust
project"), then a sentence in the present that names them ("You may choose to be
licensed under the terms of ..., or ..."); "either of the following licenses"
before the two texts and nothing else; "a dual BSD/GPLv2 license"; an
"Alternatively" with the licence of the sentence before; Xen's "; or, when
distributed separately from the Linux kernel ..., subject to the following
license:"; Rust's "Licensed under either of" list, each item ending at the file
that holds its text, or that file or a web address ("(LICENSE-MIT or ...)"). A
few fixed asides are no part of a name ("as published by the Free Software
Foundation", also misspelt "as public by", "as shown at" a web address,
"available from the file COPYING in the main directory of this source tree", a
web address in brackets, the address of the Apache or the MIT licence's own page
after its name), and a clause that says which versions is part of its name (";
either version 2 of the License, or (at your option) any later version"); the
GNU form is read from the names alone. Any other sentence of the statement, or
any other clause after the names ("..., except the parser", "; you must comply
with both", ", unless ..."), a word in another script than Latin, or a "+", ">="
or "≥" by a version in words ("the GPL v2+", "GPL (>= 2)"), is one not read: no
answer. So is a list that goes on past a blank line (it ends in a comma, or has
no end mark and the next paragraph starts in lower case, with a bracket or with
a joining word such as "Except", "For" or "With").

## A README's links and lists

A name written as a link is read as its text: a Markdown link, inline or by
reference (`[MIT](LICENSE-MIT)`, `[MIT][mit]`), or an HTML one (`<a
href="LICENSE-MIT">MIT license</a>`). So is Rust's list in its README form:
"Licensed under either of" on a line of its own, one bullet a licence, blank
lines between or not, then "at your option." or nothing. Three licences in it, a
condition in an item ("for code") or after the list ("except src/foo") give no
answer, as in prose.

Rust's usual sentence on contributions ("Unless you explicitly state otherwise
... shall be dual licensed as above, without any additional terms or
conditions."), a line of badges alone and an entry of the page's contents for
its licence (`- [License](#license)`) say nothing of the choice; a badge that
names another common licence than MIT or Apache ("License: GPL v3") is kept as
text, which leaves Rust's list without an answer, and so are the words of any
other link (`[except the parser][parser]`). This reading only adds an answer:
where it gives none, the text as written decides.

## The texts the input holds

Each licence text the input holds must be one the offer names, by a whole word
of its ID ("MIT", "BSD", "CC0") or its List name ("Mozilla Public License"), of
the same version where it states one ("GPLv2" names no GPL 3.0 text), or one it
ends by pointing at ("subject to the following license:", two for "the following
licenses:"), each starting within the 40 words after the statement, or the two
after it with nothing else but lines in the words of the two, copyright lines,
rules, numbers and lines that name one of the two ("2. ISC License:"); the text
an "Alternatively" with no licence named before it goes with ends within the 40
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

## The words of a name

Each name names one licence and may hold only the words of its slot ("the",
"license", "licence" and their plurals, "version", "v", "only", "of", "or",
"clause", "following", "below"), "any" of "any later version", a qualifier of a
BSD name of its clauses ("the new BSD license" names BSD-3-Clause, "the
simplified BSD license" BSD-2-Clause; "the OpenIB.org BSD license"), the version
of the licence whose name is nearest ("GPL version 2 or 3" leaves the "3"; "2.0"
names no 2.1, "2.0.1" no 2.0), or "later" after a GNU name ("the Apache License
2.0 or later" leaves it); a word glued to a name
("Apache-2.0-with-LLVM-exception") counts as a word of its own.

## Half a choice

A choice of which the input gives one licence only, or whose list holds a word
it does not know ("the EPL", "a commercial license", "version 2 or 3"),
answers none ([`REASON`](detect-record.md#reason) is `several texts` or `no
match`): half of a choice is no answer, also where [`exclude`, `only_common`
or `only_spdx`](detect-options.md) takes the other licence out. Three licences
or more among the texts held and the GNU licence granted, two GNU licences, or
an exception text held whole (the choice may be of "Apache-2.0 WITH
LLVM-exception"), give none too.
