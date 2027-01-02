---
Created: 2026-10-29
Last-Modified: 2027-01-02
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The values `resolve()` reads

What `licenseid.resolve()` accepts as a declared licence value (IDs, names,
titles, URLs, licences joined by `;` or `/`), how quote marks are read, and
which list it reads. [The result of `resolve()`](resolve.md) holds the fields,
categories, trust and refusal reasons; [the lists page](lists.md) holds the
lists it reads.

## What `resolve()` reads

`resolve()` turns one declared licence value into an SPDX expression and the
steps taken, without fuzzy matching. The lists it reads besides the SPDX
License List (BSD names, titles, classifier names, licence URLs) and its named
rules (T1 to T3, P1 to P3) are published, row by row, in [the lists
page](lists.md). Every result names its category and trust level, each step,
the list it rests on with its version and where it was read (`database` or
`packaged`), and the resolver's version (see
[The whole result](resolve.md#the-whole-result)).

What it reads, and the section that holds each rule:

- one licence: [an ID](#ids), with [a "+" or "or
  later"](#or-later-and-the-plus-sign); [a name of the
  List](resolve-names.md#names-of-the-list); [a classifier name, the title
  of a licence text or a BSD
  name](resolve-names.md#classifier-names-titles-and-bsd-names); [a licence
  URL](resolve-names.md#licence-urls); [a prose
  form](resolve-names.md#prose-forms);
- several licences: [a compound expression](#compound-expressions) and [IDs
  joined by a slash](#ids-joined-by-a-slash), read as `OR`; [licences joined
  by a semicolon](#licences-joined-by-a-semicolon) are listed and not read
  as an expression;
- around the value: [quote marks](#quote-marks), [marks and end
  marks](#marks-and-end-marks), [white space](#white-space-and-line-breaks)
  and [hidden characters](#hidden-characters);
- [which list](#which-list-and-its-warnings) it reads, and what [a tag or a
  field in `detect()`](#declared-values-in-detect) shares with it.

### IDs

- Exact and case-folded IDs are read, and loosely written IDs (`Apache2`,
  `GPLv3`, `GPLv2 or any later version`).
- A bare major the List has another minor of names none of them and is
  refused, `version ambiguous` (`Apache-1`, `LGPLv2`). `Apache 2` and
  `Apache-1.1` are read, and so are `Apache-1+`, `LGPLv2+` and `LGPLv2 or
  later`, as a grant covers every later minor; the trove classifier `GNU
  Lesser General Public License v2 (LGPLv2)` stays `LGPL-2.0`, from its
  table.
- A bare deprecated ID (`GPL-3.0`) comes back as written, category
  `assumed_only`, with both candidates, never narrowed; a renamed one
  (`StandardML-NJ`) becomes its successor (`SMLNJ`).
- A `LicenseRef-`, `DocumentRef-` or `AdditionRef-` prefix is written in
  SPDX's case (`licenseref-foo` is `LicenseRef-foo`, an `id_case` step; the
  rest of the ID is kept as written).
- Keywords ignore case in ASCII only (`MIT WİTH X` is not found).

### "Or later" and the plus sign

- "or later" on an ID with no `-or-later` form is the `+` operator (`MIT or
  later` is `MIT+`, `Apache 2.0 or later` is `Apache-2.0+`). "or" in a grant
  is a word of its own (`MIT ora later` is not found).
- Between an ID and its grant only white space (any, a no-break space too),
  one `.` or `,`, a `(` or `[` before the "or", a dash between words, and
  one dash or `_` glued to the ID may stand (`GPL-2.0 - or - later`,
  `GPL-2.0- or later` are `GPL-2.0-or-later`, category `separator`); any
  other mark is refused (`MIT; or later`, `GPL-2.0-- or later`: `character
  dropped`).
- A "+" after a space is no operator (`GPL-2.0 +`: `plus after a space`).

### Compound expressions

- A compound expression is read operand by operand: one-word operands
  (with `WITH`, `+` or an "or later" grant), each as the same text would be
  read alone, and per operand only a balanced pair of quotes. An operand
  of several words is refused ([reasons](resolve.md#reasons-for-a-refusal)).
- The result is written in LicenseID's canonical order: operators in upper
  case, a chain of one operator flattened, operands sorted (IDs, then
  `LicenseRef-*`, then `WITH`, then bracketed groups), duplicates dropped,
  and brackets only where precedence needs them (`mit or "Apache2"` is
  `Apache-2.0 OR MIT`); `[ ]` and `{ }` count as brackets. [SPDX expression
  canonicalisation](expression-canonicalisation.md) gives each rule.
- A compound is all or nothing: its category is the weakest operand's,
  and one operand that names nothing leaves the whole unresolved, with a
  `reason` naming it, for `OR` as for `AND`: dropping an alternative would
  hand over an expression the author did not write (`GPL-3.0-only OR
  Apache 2.0` would read as `GPL-3.0-only`, and a policy would deny a package
  it should accept). Where the operand refused is one word that names
  nothing (`MIT OR Foo`), the operands it did read stay in `operands` (see
  [operands](resolve.md#operands-and-components)).
- A mark used as an operator (`MIT | ISC`) is refused, with a `reason`. A
  `/` between exact IDs is read as `OR` ([IDs joined by a
  slash](#ids-joined-by-a-slash)); a `;` between licences states no
  operator ([licences joined by a
  semicolon](#licences-joined-by-a-semicolon)).

### IDs joined by a slash

`MIT/Apache-2.0` and `Apache-2.0/MIT` are `Apache-2.0 OR MIT`: Cargo documents
the form, and the crates that declare it are many (`winapi`,
`filetime_creation`, `sourcefile`). The rule is narrow, as a `/` is also in
names and paths.

The whole value must be two or more pieces cut at `/`, with white space
around each piece dropped (`MIT / Apache-2.0`), and every piece one of:

- a List licence ID spelt exactly as listed, with a `+` if the "+" rule takes
  one (not after `-only` or `-or-later`): `zlib/libpng` is not read, as case
  would make it `Libpng OR Zlib` and the author means the one licence
  `zlib-acknowledgement`;
- `LicenseRef-` and letters, digits, `.` and `-`, with no `+`.

At least one piece is a List ID, there are at most 150, and no piece is empty
(`MIT//ISC`, `/MIT`, `MIT/`). The value is then read as `A OR B` is: canonical
order, a repeat dropped (`MIT/MIT` is `MIT`), a deprecated ID kept as
`assumed_only`. One `separator` step comes first (`from` the value, `to` the
`OR` form, detail `slash as OR`), then the compound's own; the category is the
weaker of `separator` and the compound's. Each operand is one piece, at its span
in the value.

Anything else keeps its answer. Not read: an operand that is no exact ID
(`MIT/Apache`, `Apache2/MIT`, `BSD/MIT`, `MIT/NONE`), an exception
(`MIT/Classpath-exception-2.0`), only `LicenseRef-*` operands, a `/` that is not
ASCII (U+2215, U+FF0F), a URL or a path (`LICENSE/MIT`,
`opensource.org/licenses/MIT`), and a `/` mixed with another operator or `;`
(`MIT/ISC OR Zlib`, `MIT/ISC; Apache-2.0`). A text that holds the value (a
licence text, a sentence) is not a whole value. A tag never reads a `/` (its
value can run on into prose); a `license` field of `package.json`,
`pyproject.toml`, `Cargo.toml` and `setup.cfg` answers as `resolve()` does, and
lower case in a `Cargo.toml` (`mit/apache-2.0`) is refused. `--id` still
declares one licence.

A value with both IDs of a pair that is one licence under a name with a `/` is
refused, in any order and place (`MIT/X11/ISC`, `X11/MIT`), by a table
(`resolveslash.REFUSED_PAIRS`, with its reasons in [the lists
page](lists.md#ids-joined-by-a-slash)); another pair needs a measured count. A
value of two IDs that is also one List ID with a `/` for its `-` is refused too,
as either may be meant: `HPND/DOC` (`HPND-doc`) and `HPND/Intel` (`HPND-Intel`)
are `character dropped: U+002F`, while `DOC/HPND` is `DOC OR HPND`. The value is
also refused when its `OR` form is over 2,000 characters.

### Licences joined by a semicolon

A `;` between licences says there are several and not how they combine:
`MIT ; Apache 2` may be `Apache-2.0 AND MIT` or `Apache-2.0 OR MIT`.
`resolve()` does not choose. The value is `unresolved`, `expression` is
`None`, `reason` is `operator not stated: ;`, and `operands` holds one entry
for each part, in order, each read as the same text would be alone (so a part
that is a compound, `MIT OR ISC`, is read as that compound, and a part that
cannot be read keeps its own category and `reason`). A caller that asks only
whether every licence is OSI approved has an answer whatever the operator.
For `resolve("MIT ; Apache 2")`, shortened:

```json
{
  "input": "MIT ; Apache 2",
  "expression": null,
  "category": "unresolved",
  "trust": "none",
  "operands": [
    {"text": "MIT", "span": [0, 3], "expression": "MIT",
     "category": "exact", "...": "..."},
    {"text": "Apache 2", "span": [6, 14], "expression": "Apache-2.0",
     "category": "version_spelling", "...": "..."}
  ],
  "reason": "operator not stated: ;",
  "...": "..."
}
```

The rule is narrow. The `;` must stand outside brackets, with a non-empty part
on each side: `MIT;;Apache-2.0` and `; MIT` are refused, and one `;` at the
very end is an ending (`MIT; ISC;` is two parts). At least two parts must name
a licence, or would but for a mark they drop (`Apache 2.0?`), and one must
resolve: `MIT; Copyright (c) 2016` and `-MIT ; -MIT` stay `unresolved`, with
the reason they had. A `;` beside an operator word (in any case) means one was
stated: `MIT; OR ISC` is `ISC OR MIT`, and `MIT; OR ISC; Apache-2.0` is no
list. A value that reads whole as a name (`MIT; (MIT)`) is read as that name. A
comma and `/` are not separators here (`not an SPDX operator: ,`; a `/` between
IDs is read first, as [IDs joined by a slash](#ids-joined-by-a-slash) says). A
part is not split again, so a `;` in brackets inside a part is not read as a
list. `steps` holds only what was done to the whole before the split (`trim`,
`separator` for an end mark after quotes, `unquote`, `brackets`).

### Quote marks

Quote marks that delimit the whole value are no marks to drop: the `unquote`
step takes them off first, and the inside is read as it would be alone.

- **A pair.** Two marks of one kind, double (`"`, `“ ”`, `„ “`, `« »`; the
  corner brackets `「」` and `『』` quote too, but only as a pair, opener
  first) or single (`'`, `‘ ’`, `‹ ›`, the grave accent and the other quotes
  `normalize_text` folds), delimit it, whichever opens; nested pairs
  (`'"MIT"'`) all come off, with `detail` `balanced, 2 layers`.
- **One end only.** A quotation mark on one end only is taken off too, with
  `detail` `unbalanced, start` or `unbalanced, end`; the answer is
  `separator` at best (`resolver_rule`) and not exact, because the value may
  be cut: `"MIT'"` is read, `"MIT'` (two kinds) is not. A prime or a
  modifier letter (`GPL-2.0′`) is never taken off alone.
- **Around an operand.** The marks around each operand of a compound come
  off too (`"MIT" or "Apache-2.0"`), a balanced pair only.
- **Refused.** The marks of two kinds (`"MIT'`), or inside a word (`Apache
  "2.0"`), stay, and the value is refused ([marks and end
  marks](#marks-and-end-marks)); so are quote marks around a bracketed
  operand (`"(MIT)" OR Zlib`: `character dropped: U+0022`). An apostrophe
  inside a word (`AMD's`) is not a mark.
- **An end mark after them.** One `.`, `,`, `;` or `:` after the closing
  marks (`"MIT".`, `'MIT';`) is an ending: a `separator` step comes first,
  then `unquote`. The marks may be on one end only (`MIT".`,
  `Apache-2.0'.`). Two marks (`"MIT"..`), or a mark inside the quote marks
  as well, even behind a bracket (`"MIT.".`, `"(MIT;)".`), are refused.
- **A hidden character inside them.** A format character inside the marks,
  at an end of the value they quote, is left off after `unquote`, as it is
  outside them (`"MIT\u200b"`: a `trim` step, see [hidden
  characters](#hidden-characters)): white space if it is zero-width
  (`lexical` at best), else a cut (`separator` at best, not exact). With a
  mark inside as well as one after the quotes (`"MIT.\u200b".`) the value is
  still refused.

### Marks and end marks

A loose reading never drops a character that says something: `Apache 2.0?`,
`MIT*` and `"MIT?"` are `unresolved`, with the `reason` `character dropped`
and a `drop` step that was not applied. [Quote marks](#quote-marks) round
the whole value are no such marks.

- Dropped as separators: white space, `_`, `.`, a dash (the hyphen-minus,
  the Unicode hyphens and dashes and the minus sign) and one trailing `.` or
  `,` (the loose reading's own `separator` step, no detail: `MIT.`).
- Not dropped: a mark that is no separator, such as `?`, `!`, `*` or a quote
  mark inside the value; a dash or `_` joined to the end of the ID (`MIT-`,
  `GPL-2.0-`, `GPL-2.0 or later-`: a cut value, as at the start; a tag too:
  `SPDX-License-Identifier: MIT-` has no answer), of a `+`, an exception or
  a prose form (`MIT+-`, `MIT License--`, `MIT License_`). Several marks are
  named in the order they stand (`MIT+-?`: `U+002D U+003F`).
- No word is dropped either: a list or comment marker (`REM MIT`, `1. MIT`,
  `iv. MIT`) is refused with `word dropped: rem`.
- At the end of a value one `.`, `,`, `;` or `:`, with white space around
  it, is an ending and is left off (`MIT;`, `(MIT).`, `The Unlicense.`,
  `MIT License :`, `Apache License 2.0.`; a `separator` step, detail `end
  mark`, before the reading). The same holds after a `+`, an exception, a
  `LicenseRef-*`, brackets, a trove name or path and an "or later" grant
  (`MIT+;` is `MIT+`; `MIT or later;` is `MIT+`, `separator`, not exact).
- A dot or dash that ends a `LicenseRef-*`, `AdditionRef-*` or
  `DocumentRef-*` is part of the ID, so `LicenseRef-a.;`, `LicenseRef-a-;`
  and `MIT WITH AdditionRef-x.;` read without the end mark.
- Two or more marks at the end, an ellipsis and a lone dash (`MIT;;`,
  `MIT...`, `MIT…`, `MIT -`, `LicenseRef-a;;`) are refused, also after a
  `+`, an exception, a `LicenseRef-*` or a prose form (`GPL-2.0+?`, `MIT
  License -`), and after a bracket, a trove name or path or a prose form in
  brackets (`(MIT)-` and `MIT License (MIT)-`: `character dropped: U+002D`).
- A run of end marks after a grant (`MIT or later..`, `MIT or later.;`) is
  refused as `MIT;;` is (`character dropped: U+002E` for the first), in
  the argument and a JSON field too (a licence name in a field, `GNU
  General Public License v2.0 or later..`, is still read: a known gap); a
  tag still reads it (it runs on into prose).
  A closing bracket after a grant passes and ends a run (`MIT or later.)` is
  `MIT+`, with no step and exact: a known gap; `MIT or later.).` is read).
- At the start nothing is left off: `-- MIT`, `; MIT`, `... MIT`, and an ID
  cut from a longer one (`.GPL-3.0-only`, `-MIT`) are refused.
- A lone bracket or slash at an end (`(MIT`, `MIT)`, `/MIT`, `MIT/`) is
  refused: it is a piece of a cut compound or list. A lone quote mark is
  read (`"MIT`).

### White space and line breaks

- White space is what Unicode calls so (the 25 characters of the property
  `White_Space`: the space, a tab, a no-break space, U+2003, U+3000).
  U+001C to U+001F are control characters, not white space.
- A declared value is one line: a line break inside the value (U+000A,
  U+000B, U+000C, U+000D, U+0085, U+2028, U+2029) is refused, `line break:
  U+000A` (`MIT\nOR ISC`, `GPL-2.0\nor later`), with no steps and no
  operands. Unfold a folded value before the call (replace the break with a
  space). Line breaks at the ends are left off as any white space is, and
  the title of a licence text written over several lines (`GNU GENERAL
  PUBLIC LICENSE`, then `Version 3, 29 June 2007`) is read, as lines of a
  text: no step.
- Every other white space character inside the value is read as a space by
  every reader (`Apache License,\u00a0Version 2.0` is `Apache-2.0`, as
  `Apache License, Version 2.0` is; `MIT\tLicense` is `MIT`), between an ID
  and its grant too. An answer carries one `whitespace` step for it ([the
  whole result](resolve.md#the-whole-result) says where it stands and what
  it holds).
- A URL holds no white space, so one with a no-break space is refused as
  one with a space is.

### Hidden characters

- A zero-width character at either end of the value is white space: U+200B
  zero width space, U+200C zero width non-joiner, U+200D zero width joiner,
  U+2060 word joiner, U+FEFF zero width no-break space (a byte order mark)
  and U+00AD soft hyphen (`MIT\u200b`, `\ufeffMIT`, `"MIT"\u200b`,
  `MIT OR ISC\u200b`). They carry no text and reorder nothing, so they are
  left off as a trimmed space is: one `trim` step with the detail
  `zero-width characters`, category `lexical` at best, `EXACT` yes.
- Any other control or format character at either end of the value is left
  off as a cut (`MIT\u202e`, `MIT\x07`, `MIT\x1f`, a run of Unicode tag
  characters, or one of them beside a zero-width one): one `trim` step with
  the detail `invisible characters`, and the answer is `separator` at best
  (`resolver_rule`) and never exact, since a character was dropped that may
  say something: a bidi control can reorder what is shown after the value, a
  separator control may stand for a field that was lost, and tag characters
  are text no one sees. An SPDX tag and a manifest field agree with the
  argument. Nothing that shows is lost at an end: no text stands beyond it for
  a bidirectional control to reorder.
- Still refused (`control or format character`): a bidi control at the
  *start* (`\u202eMIT`, which shows as `TIM`), a hidden character anywhere
  inside (`M\u200bIT`, `MIT\u200bOR ISC`), a NUL (a sign of binary data)
  and a value of nothing else.
- Inside the quote marks around the whole value, a format character that is
  no bidi control is left off the same way (`"MIT\u200b"`: `unquote`, then
  `trim`); a bidi control, a control character or a NUL there stays refused.
- Inside the value, a format character that is no bidi control and touches
  white space is that white space (`MIT OR\u200b ISC`, `MIT\u200b OR ISC`):
  a second `trim` step makes it a space, one code point for one, so the
  spans still index the raw value; the step is a cut, as above, unless every
  character it made a space is zero-width.
- `operands[].span` indexes the raw value, so it counts the characters left
  off at the start. The 2,000 character limit counts the value after that.

### Declared values in `detect()`

The rules of this page and of [the names page](resolve-names.md) hold for a
declared value in `detect()` too, in an SPDX tag and a manifest's `license`
field; the channel decides only where the value starts and ends. [How
`detect()` uses `resolve()`](resolve.md#how-detect-uses-resolve) says what
`detect()` answers for a whole input. What differs:

- A tag or a `license` field names only IDs on the List or `LicenseRef-*`,
  so `MIT OR Apache 2.0` gives no answer there, as here. A bare "or later"
  after an ID is the grant (`MIT or later` is `MIT+`), and a tag whose
  grant an operator follows reads as here (`MIT (or later) AND Apache-2.0`
  is `Apache-2.0 AND MIT+`).
- A tag with a licence right after a mark gives no answer (`MIT/Apache-2.0`,
  `MIT, ISC`); a `license` field reads the `/` of IDs, as `resolve()` does,
  and a tag never does. In a tag, prose such as `MIT, see LICENSE` keeps
  `MIT`, and so does a mark at the end (`MIT...`, `MIT -`), which a
  `license` field refuses. A question mark right after the
  licence (`MIT?`, `MIT (?)`) says that the author is not sure: a tag, a field
  and a sentence give no answer, as here. In an input under 30 words, another
  sentence that states the licence does (`Released under the MIT License. Why
  MIT?`). A GNU or MPL notice with the mark still answers, and so may a long name
  with brackets or quote marks inside it.
- A tag and a field still read U+001C to U+001F between two words as white
  space, and a tag's value ends at a CR or LF only.
- `license_id` declares one licence, judged as `--id` is, and follows these
  rules too: a line break or U+001C to U+001F before its `WITH` gives no
  answer, and U+001C to U+001F at its end make it inexact; a zero-width
  character at its end is still refused, as it is no ID's shape. It takes
  brackets (`(MIT)`), but no quote mark and no end mark (`"MIT"`, `MIT.`).
- `detect()` reads an input, a file's text, whose lines are its layout:
  there a line break still reads as a space, but not in a manifest's
  `license` field, which is one declared value, refused as here.

### Which list, and its warnings

With no database given (`source="auto"`, the default), `resolve()` reads the
database at the default path or the SPDX License List shipped in the wheel,
whichever holds the newer List; a tie goes to the database unless a newer
LicenseID built it. With no database file it reads the shipped list, in
memory; with a database that is there but unusable, the shipped list after
one warning,
`database: <condition>: <detail>; using packaged data v<version>`. A database an
older LicenseID built is unusable, whatever List it holds (`database: build v7
outdated: current v14; using packaged data v3.29.0`), as an empty one is, until
`licenseid update` builds it again. So is one a newer LicenseID built in a shape
this version cannot read (`database: build v15 newer: current v14; using
packaged data v3.29.0`). `source="database"` reads only the database (and raises
for one that cannot answer, as `auto` would call it unusable) and
`source="packaged"` only the shipped list. The answer is the same from either,
and `lists[*].source` says which was read. `licenseid.DatabaseNotReadyError` is
raised only when the chosen list cannot be read: with `auto`, when there is
neither (an editable install ships no list).

The choice is kept while the database file is unchanged (one `stat` per
call, no connection to choose), so a loop over many values is fast. A new,
deleted or updated file is seen at the next call, unless the file system
keeps coarse times (FAT, HFS+) and the update keeps the file's size within
one tick.

A warning is a `licenseid.LicenseIdWarning` given through Python's
`warnings`, never a line written to standard error: the fallback above, a
database built by a newer LicenseID (`database: build v15 newer: current
v14`) and an unusable shipped list (`spdx-bundle.json.gz: invalid: ...`).
Each is given once per process, not once per value, unless the caller's
warnings filter asks for every one ([the Python
API](python-api.md#warnings)); `licenseid resolve` prints each as a
`WARNING:` line. Opening a database writes nothing.
