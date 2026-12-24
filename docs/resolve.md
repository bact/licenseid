---
Created: 2026-10-29
Last-Modified: 2026-12-24
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The result of `resolve()`

What `licenseid.resolve()` returns: every field, the categories and their
trust, and the reasons for a refusal. [The values `resolve()`
reads](resolve-values.md) says what a value may look like and how quote marks
are read. The [Python API](python-api.md#resolve-a-declared-value) shows how
to call it, and what a value or a `db` of the wrong type raises.

`detect()` reads a whole input with `resolve()` first:
[how `detect()` uses `resolve()`](#how-detect-uses-resolve) says what it
answers, and what it does with a value `resolve()` refuses.

## The whole result

For `resolve("Apache2")` with no database file, as JSON (the versions are
those of one run):

```json
{
  "schema": 2,
  "input": "Apache2",
  "expression": "Apache-2.0",
  "category": "version_spelling",
  "trust": "resolver_rule",
  "steps": [
    {"kind": "separator", "applied": true, "from": "Apache2",
     "to": "Apache-2.0", "list": "spdx-license-list", "detail": null},
    {"kind": "version_spelling", "applied": true, "from": "Apache2",
     "to": "Apache-2.0", "list": "spdx-license-list", "detail": null}
  ],
  "expansions": [],
  "candidates": [],
  "operands": [
    {"text": "Apache2", "span": [0, 7], "expression": "Apache-2.0",
     "category": "version_spelling", "trust": "resolver_rule",
     "steps": ["... the two steps above ..."], "expansions": [],
     "candidates": [], "reason": null}
  ],
  "resolver": {
    "name": "licenseid",
    "version": "0.10.4",
    "url": "https://github.com/bact/licenseid/releases/tag/v0.10.4",
    "purl": "pkg:pypi/licenseid@0.10.4"
  },
  "components": [],
  "lists": [
    {
      "id": "spdx-license-list",
      "name": "SPDX License List",
      "version": "3.29.0",
      "source": "packaged",
      "url": "https://github.com/spdx/license-list-data/releases/tag/v3.29.0",
      "license": "CC0-1.0",
      "provides": ["deprecation", "ids", "names", "texts"],
      "id_authority": true
    }
  ],
  "reason": null
}
```

| Field | What it holds | Example |
| --- | --- | --- |
| `schema` | the version of this shape | `2` |
| `input` | the value as given | `"Apache2"` |
| `expression` | the answer, or `null` | `"Apache-2.0"` |
| `category`, `trust` | how the answer was read ([steps and categories](#steps-and-categories)) | `"version_spelling"`, `"resolver_rule"` |
| `steps`, `expansions` | each change made, and each qualifier added or declined (below) | `{"kind": "separator", ...}` |
| `candidates` | the IDs a bare deprecated ID may mean, sorted | `["GPL-3.0-only", "GPL-3.0-or-later"]` for `GPL-3.0` |
| `operands` | each licence the value names ([operands](#operands-and-components)) | `{"text": "Apache2", ...}` |
| `resolver` | LicenseID: `name`, `version`, `url` of its release, `purl` | `"pkg:pypi/licenseid@0.10.4"` |
| `components` | the other tools that took part, with the keys of `resolver` | the parser `py-spdx-license` |
| `lists` | each list the value was read against, for an answer or a refusal: `id`, `name`, `version`, `source` (`database` or `packaged`), `url` of its release, `license` of its data, `provides` (what it gives: `ids`, `names`, `texts`, `deprecation`), `id_authority` (whether it defines IDs) | `"source": "database"` |
| `reason` | why there is no answer ([reasons](#reasons-for-a-refusal)), or `null` | `null` |

A step holds its `kind`, `applied` (false for a step declined or a reading
refused), `from` and `to`, the `id` of the list it rests on in `list`, and
a `detail`, `null` when it has nothing to add (each example gives the
detail in its place):

| Step kind | `detail` | Example value |
| --- | --- | --- |
| `separator` | `end mark`, `slash as OR`, `version brackets` | `MIT;`, `MIT/ISC`, `Apache License (2.0)` |
| `unquote` | `balanced`, `balanced, 2 layers`, `unbalanced, start`, `unbalanced, end` | `"MIT"`, `'"MIT"'`, `"MIT`, `MIT"` |
| `trim` | `zero-width characters`, `invisible characters` | `MIT\u200b`, `MIT\u202e` |
| `prose_form` | `licence word`, `version`, `leading article` | `BSD 3-Clause License`, `Apache License, Version 2.0`, `The MIT License` |
| `stated_qualifier` | `or later stated` | `MIT or later` |
| `license_url` | `list page`, `id in path`, `expression in path`, `see also`, `alias` | `spdx:MIT`, `https://licenses.nuget.org/MIT`, `https://licenses.nuget.org/(MIT)%20OR%20ISC`, `https://www.apache.org/licenses/LICENSE-2.0`, `https://opensource.org/license/mit-license` |
| `drop` | the code points of the marks dropped, or the word dropped | `Apache 2.0?`: `U+003F` |

A white space character that is no U+0020 and no line break inside the value
(a tab, a no-break space) is read as a space by every reader ([white space and
line breaks](resolve-values.md#white-space-and-line-breaks)). An answer carries
one `whitespace` step for it, `detail` `null`, and its operands none:

- it stands after the steps that trim the value and take off quote marks and
  brackets around it, and before the reading's (`"MIT\u00a0License"`:
  `unquote`, `whitespace`, `listed_name`);
- it goes from the value as written to the same with a space in each place (a
  run around an operator or `WITH` as one space, unless another step rewrote
  the value: `MIT\u00a0\u00a0OR  GPL-2.0+`);
- a run of U+0020 alone gives a `whitespace` step around an operator or `WITH`
  only, and an operand with `WITH` keeps its own
  (`MIT  WITH  Classpath-exception-2.0`); white space at an end, or in a
  refused value, gives none;
- it is no rewrite rule: it lowers neither `trust` nor `exact`. It counts as
  `lexical`, so a value of listed IDs written so is `lexical`, not `exact`
  (`0BSD\u00a0OR\u00a0CC0-1.0`).

`detect()` gives each of its results `lists` in this same shape, built the
same way: the SPDX License List of the database it read, `source`
`database`.

## The command line

`licenseid resolve VALUE` prints the expression alone, or an empty line
when `expression` is `None` (exit 1); why it is `None` (`reason`) is not
printed. `--json` prints the result whole, as above, as one RFC 8785 object
on one line (the bytes `licenseid.json_line(resolve(value))` gives), with or
without `-v`. With `-v` (`--verbose`), the result is a few `KEY=VALUE` lines,
one data point each, with one tab between the fields (shown here as
`<TAB>`):

<!-- docs-example: skip: a template of the lines -->

```text
EXPRESSION=<expression><TAB>CATEGORY=<category><TAB>TRUST=<trust>
STEP=<kind><TAB>FROM=<from><TAB>TO=<to>
REASON=<reason>
OPERAND=<text><TAB>EXPRESSION=<expression><TAB>CATEGORY=<category>
```

The first line is always there; `EXPRESSION=` is empty for `None`. A `STEP`
line is printed for each step of `steps` that was applied, in order, then for
each of `expansions` that was applied (`GPL-2.0+` has only its
`plus_to_or_later`); a step not applied is not printed, so a refusal shows
its `reason` alone. `REASON` is printed when `reason` is not `None`, and the
`OPERAND` lines (one per operand, in order) only for licences joined by a
`;`, whose reason is `operator not stated: ;`. A value is written as it
is (`FROM=Apache License, Version 2.0`), with the escapes of every text line
([the line and its escapes](output.md#the-line-and-its-escapes)), so `cut -f`
and `awk -F'\t'` split a line into its fields.

The first key of a line names its kind, and each maps to the JSON result:

| Text line | Its fields | In the JSON result |
| --- | --- | --- |
| the answer | `EXPRESSION`, `CATEGORY`, `TRUST` | `expression`, `category`, `trust` |
| a step | `STEP`, `FROM`, `TO` | `steps[].kind`, `.from`, `.to`, then `expansions[].kind`, `.from`, `.to` (applied ones only) |
| a refusal | `REASON` | `reason` |
| an operand | `OPERAND`, `EXPRESSION`, `CATEGORY` | `operands[].text`, `.expression`, `.category` |

An empty text value is `null` in JSON. A later release only appends fields
to a line, so read a field by its key; an `EXPRESSION` that is not the first
key of its line is an operand's.

The exit status (0 when `expression` is not `None`, else 1, with no `ERROR`
line), `--source`, `--db` and the values `resolve` leaves to `detect` (a
licence text, `-`, a line break, over 2,000 characters, the name of a file)
are in [the command line reference](cli.md#resolve-a-declared-value).

## Operands and components

`operands` holds each licence the value names, in the order written: its `text`,
its `span`, which indexes the raw `input` (`[start, end)` in code points; the
trim and the quotes and brackets around the whole fall outside it), and the
answer the same text would get alone (an operand is one word, so a loose ID with
a space is no operand; a part of a value
[joined by `;`](resolve-values.md#licences-joined-by-a-semicolon) is the
exception). A refused compound keeps them: `GPL-2.0-only OR Commercial` has no
`expression`, and `operands` holds `GPL-2.0-only` (`exact`) and `Commercial`
(`unresolved`), so a consumer can apply its own rule; LicenseID gives no partial
answer. A compound adds the steps of the whole after those of its operands, in
this order: `operator_case`, `whitespace`, `brackets`, `reorder` and `dedupe`,
each with the expression before and after. `components` names a tool besides
LicenseID only when it took part in the reading: the parser, `py-spdx-license`,
when it parsed the value or a part of it (a value with `AND` or `OR`, read or
refused: `MIT AND`); none for `MIT`, `Apache-2.0 WITH LLVM-exception`, `MIT;
Apache-2.0`, `Apache 2.0 OR MIT` (refused first) or a NuGet licence URL whose
path holds a `%20`-escaped expression, read or refused
(`https://licenses.nuget.org/MIT%20OR%20Apache-2.0`).
Every step is LicenseID's own. A compound's top-level `candidates` is empty:
the candidates of a bare deprecated ID inside it are its operand's, in
`operands[*].candidates` (`GPL-2.0 OR MIT`: `GPL-2.0-only` and
`GPL-2.0-or-later` on its first operand). For
`resolve("GPLv2+ or MIT")`, shortened (the parser's version is that of one run):

```json
{
  "schema": 2,
  "input": "GPLv2+ or MIT",
  "expression": "GPL-2.0-or-later OR MIT",
  "category": "version_spelling",
  "trust": "resolver_rule",
  "steps": [
    {"kind": "separator", "from": "GPLv2", "to": "GPL-2.0", "...": "..."},
    {"kind": "version_spelling", "from": "GPLv2", "to": "GPL-2.0",
     "...": "..."},
    {"kind": "operator_case", "from": "GPL-2.0-or-later or MIT",
     "to": "GPL-2.0-or-later OR MIT", "list": null, "...": "..."}
  ],
  "expansions": [
    {"kind": "plus_to_or_later", "from": "GPLv2+", "to": "GPL-2.0-or-later",
     "...": "..."}
  ],
  "operands": [
    {"text": "GPLv2+", "span": [0, 6], "expression": "GPL-2.0-or-later",
     "category": "version_spelling", "...": "..."},
    {"text": "MIT", "span": [10, 13], "expression": "MIT",
     "category": "exact", "...": "..."}
  ],
  "components": [
    {"name": "py-spdx-license", "version": "0.0.1",
     "url": "https://pypi.org/project/py-spdx-license/0.0.1/",
     "purl": "pkg:pypi/py-spdx-license@0.0.1"}
  ],
  "reason": null,
  "...": "..."
}
```

## Steps and categories

`steps` change the value; `expansions` hold a qualifier (`-only`,
`-or-later`) added or, with `applied` false, declined. `null` means nothing
in a step as anywhere: a `list` or `detail` with nothing to say is `null`,
never `""`. A step that rests on a list names it in `list`: the SPDX
License List, or, for `trove_name` and `trove_path`,
`pypi-trove-classifiers` (a second entry of `lists`, naming the classifier
vocabulary of LicenseID's table: `provides` `["names"]`, `id_authority`
false, `version` the classifier list read (`2026.9.21.13`), `source` always
`packaged`, even beside a `database` SPDX entry:
find the SPDX list by its `id`, not by position). The
`category` of a result is the weakest of its steps, and of a compound the
weakest of its operands, in this order (strongest first):

| Category | Trust | `EXACT` | The value | Given by |
| --- | --- | --- | --- | --- |
| `exact` | `identity` | yes | is a listed ID as written | no step at all |
| `lexical` | `identity` | yes | differs in case, spacing, brackets, quotes, order, a repeat, a classifier prefix, an agreeing parenthesis or a zero-width character at an end | `trim`, `unquote`, `brackets`, `id_case`, `operator_case`, `whitespace`, `reorder`, `dedupe`, `trailing_name`, `trove_path` |
| `listed_name` | `list_data` | yes | is the List's name of a licence | the value is a List name |
| `deprecated_equal_successor` | `list_data` | yes | is a renamed deprecated ID | the List says what replaced a deprecated ID |
| `plus_to_or_later` | `list_data` | yes | is `X+`, read as `X-or-later` | `X+` read as `X-or-later` |
| `stated_qualifier` | `author_words` | yes | states "or later" in words | the author wrote "or later" |
| `separator` | `resolver_rule` | no | is an ID with other separators, or with another hidden character at an end | a loose ID, an end mark, an unbalanced quote, a hidden character at an end that is not zero-width |
| `version_spelling` | `resolver_rule` | no | is an ID with its version re-spelt | `Apache2`, `GPLv3` (not a bare major with another minor, `Apache-1`: refused) |
| `prose_form` | `resolver_rule` | no | is an ID in a prose form (`BSD 3-Clause License`, `Apache License, Version 2.0`) | `BSD 3-Clause License` |
| `text_title` | `resolver_rule` | yes | is the title a licence's text gives itself (`CC0 1.0 Universal`) | `CC0 1.0 Universal` |
| `alias_name` | `resolver_rule` | yes | is another name of a BSD licence (`New BSD`, `BSD-3`) | `New BSD` |
| `license_url` | `resolver_rule` | yes | is the URL of a licence (`https://spdx.org/licenses/MIT`, `spdx:MIT`, a page the List gives it) | `https://spdx.org/licenses/MIT` |
| `trove_name` | `resolver_rule` | yes | is a PyPI trove classifier name that states one licence | a trove classifier name |
| `deprecated_ambiguous` | `list_data` | yes | is deprecated, with no successor | a deprecated ID with no known successor |
| `assumed_only` | `none` | yes | is a bare split ID (`GPL-3.0`), kept | a deprecated ID the List split (`GPL-3.0`) |
| `malformed` | `none` | — | states a qualifier twice, or breaks the grammar | the value breaks a rule (`MIT +`, `MIT AND`) |
| `unresolved` | `none` | — | names no licence | nothing read |

A consumer ignores a step kind it does not know. A result's `trust` is the
weakest (the levels below, strongest first) of its category's and of the
categories its steps count as; a compound's is never stronger than one of its
operands'. The category alone does not say it, as `deprecated_ambiguous` comes
after the rules: `eCos2` is `eCos-2.0`, `deprecated_ambiguous`, and is
`resolver_rule`, as its steps `separator` and `version_spelling` are, where
`eCos-2.0` and `ecos-2.0` (step `id_case`) are `list_data`; `Apache2 AND
GPL-2.0-with-classpath-exception` is `resolver_rule`, as its operand `Apache2`
is. What each level says:

| Trust | A caller may rely on | To record |
| --- | --- | --- |
| `identity` | the expression is the value's own IDs; only their form changed | the expression |
| `list_data` | the List's data read it: a name, a successor, `X+`, or a deprecated ID kept | the expression |
| `author_words` | the value states the `-only` or `-or-later` form in words | the expression |
| `resolver_rule` | a rule of LicenseID read the value; `steps` name the rule | the expression, with a note of the steps |
| `none` | no reading: no expression, or a bare ID the List split, kept (`GPL-3.0`, `assumed_only`) with its form unstated | with an expression (`assumed_only`), the ID as written, with a note that its form is unstated; without one, nothing |

The List name of a deprecated ID is read as that ID is: a `listed_name`
step to the ID, then the ID's own category, trust and candidates (`GNU Free
Documentation License v1.3` is `GFDL-1.3`, `assumed_only`, with the candidates
`GFDL-1.3-only` and `GFDL-1.3-or-later`; `wxWindows Library License` is
`wxWindows`, `deprecated_ambiguous`). A name that an ID in use has too is
that ID's (`GNU General Public License v2.0 only` is `GPL-2.0-only`).

The category `exact` is not the `exact` of `detect()`. Here it says the
value was the listed ID as written, with no step; `detect()`'s `exact` says
of one result that it was found exactly (declared, a name in full, or the
whole licence text). The `EXACT` column says which categories
`detect()` calls exact for a declared value: where a list defines the reading
it is exact, where a rewrite rule (`separator`, `prose_form`,
`version_spelling`) made it, it is not; a compound is exact when every operand
is. A bare `GPL-2.0` kept as written is exact (the answer is the declaration;
`variant_stated` says it is ambiguous). So `detect("GPL-2.0")` and
`resolve("GPL-2.0")` agree: `GPL-2.0`, `assumed_only`; only `detect(...,
variant="only")` narrows it to `GPL-2.0-only`, not exact, with a warning.

Four exceptions to the column:

- a value that was cut is not exact, whatever its category: an end mark left
  off (a `separator` step, detail `end mark`: `New BSD.`, `GPL-3.0;`,
  `spdx:MIT.`), a quote mark with no pair (`unquote`, detail `unbalanced`:
  `"GPL-2.0 OR MIT`) or a hidden character that is not zero-width (`trim`,
  detail `invisible characters`: `CC0 1.0 Universal\u202e`);
- an ID that a rule re-spelt is not exact although it is kept (`GPL2`,
  `assumed_only`);
- nor is a deprecated `-with-` ID a rule re-spelt (`GPL v2 with classpath
  exception`, `deprecated_ambiguous`);
- IDs joined by a slash (`MIT/Apache-2.0`, `separator`) are exact.

## How `detect()` uses `resolve()`

`detect()` asks `resolve()` first for the whole input (an argument, `--text`,
standard input, a file, `detect(text=...)`): when it names an expression,
that is `detect()`'s answer, in the same order (method `name` when a step
read a name or a URL, else `id`; exact as [the `EXACT`
column](#steps-and-categories)
says). A bare deprecated ID stays as written, as here; only `variant="only"`
or `"or-later"` narrows it, a choice that is not exact, in the detector's
order, as for a tag (`MirOS OR MIT OR GPL-2.0` is `GPL-2.0-only OR MIT OR
MirOS`). One reading of `resolve()` is not `detect()`'s: an input that is
the List name of a deprecated ID is no declared value to `detect()`, which
goes on with it as it does with a value `resolve()` refuses, so the two
differ on purpose. `detect("GNU Affero General Public License v3.0")` is
`AGPL-3.0-only`, found by name and not exact, with the warning `input:
variant not stated: AGPL-3.0; using AGPL-3.0-only`, where `resolve()` gives
`AGPL-3.0`; `detect("wxWindows Library License")` has no answer. In a tag or
a `license` field such a name alone declares the deprecated ID; with a
grant or a mark beside it (`GNU Free Documentation License v1.3+`) there is
no answer. A value `resolve()` refuses goes on as follows:

- a value that is an expression but for a "+" after `-only` or `-or-later`
  (`GPL-2.0-only+`) or "+" signs at its end that are no operator (`MIT +`,
  `MIT++`, `(MIT)+`) is not matched as text. Under 10 words it warns `input:
  too few words for text: <reason>` (`qualifier stated twice: MIT++`; `C++`,
  `g++` and `Notepad++` are such values too); a longer one has no warning;
- a URL is no text to match: no answer, with the warning `input: too few
  words for text: <reason>`;
- any other value under 10 words is not matched as text (Chinese and
  Japanese, written without spaces, are matched at any length). A licence
  name or ID in it can still answer, except where `normalize_text` would
  drop what it was refused for: a mark or a word (`Apache 2.0?`), an
  unpaired bracket (`(MIT`) or a "+" that is no operator (`"MIT++"`,
  `MIT License++`, `Apache 2.0 +`, `GPL-2.0 (+)`; not `C++`). With no
  answer it warns `input: too few words for text: <reason>` (`not found: GNU
  GPL v2`), unless the input has no word.

A tag and a manifest field have readers of their own, which put a compound
in the detector's order (`MIT OR MirOS`) and read no title and no BSD alias
(`SPDX-License-Identifier: CC0` has no answer); a field they do not take (a
quoted INI value, a title, a name) is read by `resolve()`. Both read a
licence URL with the reader of `resolve()`, in any word of the value
(`SPDX-License-Identifier: https://spdx.org/licenses/MIT` is `MIT`), and a
tag's grant followed by an operator as `resolve()` does
([declared values in `detect()`](resolve-values.md#declared-values-in-detect)).
Both follow
its rules for characters: a tag reads `MIT\u00a0License` as `MIT`, and a
`license` field with a line break inside gives no answer.
A field that is a licence name with an end mark (`MIT License.`,
`wxWindows Library License.`) answers the name, not exact, as the end mark
left off makes `resolve()`'s reading inexact; a tag is judged by its leading
expression, so `SPDX-License-Identifier: MIT License.` is `MIT`, exact.

## Reasons for a refusal

`reason` is `None` unless the value was refused; every refusal has one, the
whole value's and each refused operand's. It is one line, `CONDITION[:
DETAIL]`. A detail taken from the input is folded to one line and cut at 60
characters. It keeps the `;` of the value it names (`not found: Foo;Bar
baz`); only the diagnostic lines of the CLI turn it into `,`.

A refused value has no expression. Its category is `malformed` when it names
a licence but breaks the grammar: a qualifier the grammar refuses
(`GPL-2.0-only+`), brackets of two kinds (`(MIT]`) or a compound the parser
refuses (`MIT AND`). Any other refusal is `unresolved`.

The whole value, before any reader runs:

| Reason | Given when | Example |
| --- | --- | --- |
| `empty` | nothing is left once the value is trimmed and unquoted; a value that is only quote marks, with or without an ending or a `+`, is so too | `""`, `' '`, `"".`, `""+` |
| `too long: <N> characters` (over 2,000) | the value is longer, once trimmed and unquoted | |
| `lone surrogate` | the value holds a surrogate code point with no pair; `input` shows it as U+FFFD | |
| `control or format character: U+200B` | a control or format character that is not white space (U+001C to U+001F are not) stands inside the value, is a bidi control at its start, is a NUL or is all of the value; at an end it is left off instead ([hidden characters](resolve-values.md#hidden-characters)) | `M\u200bIT`, `\u202eMIT` |
| `line break: U+000A` | a line break stands inside the value (the first one is named): a declared value is one line; the title a licence's text writes over several lines is read | `MIT\nOR ISC` |

A qualifier the grammar refuses (`malformed`):

| Reason | Given when | Example |
| --- | --- | --- |
| `qualifier stated twice: GPL-2.0-only+` | a `+` follows `-only` or `-or-later`, or another `+` | `GPL-2.0-only+`, `MIT++` |
| `qualifier on a reference: LicenseRef-x+` | a `+` or an "or later" follows a `LicenseRef-*`; a mark after it does not change the reason (`LicenseRef-a+-`: a malformed core has its own reason) | `LicenseRef-x+`, `LicenseRef-x or later` |
| `plus after a space: GPL-2.0 +` | white space stands before the `+` | `GPL-2.0 +` |
| `plus after an exception: MIT WITH Classpath-exception-2.0+` | a `+`, or `++`, follows the exception | `MIT WITH Classpath-exception-2.0+` |
| `plus after a bracket: (MIT)+` | a `+` follows a closing bracket, in a compound too | `(MIT)+`, `(MIT)+ OR ISC` |

One licence:

| Reason | Given when | Example |
| --- | --- | --- |
| `character dropped: U+003F` | the value would be read as a licence only by dropping a mark that is no separator ([marks and end marks](resolve-values.md#marks-and-end-marks)); the detail is the code points, space separated, in the order the marks stand | `Apache 2.0?`, `MIT-`, `MIT+-?` (`U+002D U+003F`) |
| `word dropped: rem` | the reading would drop a comment or list marker; the detail is the word, in lower case | `REM MIT` |
| `version ambiguous: <IDs>` | the value is a cut ID that may mean several (sorted, cut at 60 characters); given only when the cut is the value's first fault: `LGPL-2 WITH Classpath-exception-2.0+` is `plus after an exception`, and `LGPLv2 or above`, prose, is `not found` | `Apache-1` (`Apache-1.0, Apache-1.1`) |
| `exception not found: <exception>` | the licence before `WITH` reads, and the words after it are no listed exception; a listed exception and more words is `not found: <value>` | `MIT WITH Foo` |
| `special value: NONE` | the value is `NONE` or `NOASSERTION`, as the SPDX specification writes them (`none` is not one) | `NONE`, `NOASSERTION` |
| `not found: <value>` | no reader has a reason of its own: the value names nothing. A value with a lower-case `or` or `and` whose words name nothing is prose, and so this, unless an operand has its own reason (a dropped mark) | `GPL-3.0 or higher` |

A compound, or licences in a list:

| Reason | Given when | Example |
| --- | --- | --- |
| `operand not resolved: <operand>` | an operand of a compound names nothing; where that operand has a reason of its own, the value's reason is that one. An `AND` or `OR` in capitals after a refused `WITH` makes a compound | `MIT OR Foo`, `MIT WITH Foo OR ISC` (`operand not resolved: MIT WITH Foo`) |
| `operand of several words: <leaf>` | a value with a part of several words is no compound, but, when its operators are in upper case, its reason names the first operand refused: this reason if that leaf reads alone (as `BSD 3-Clause` does), else `operand not resolved: <leaf>` | `Apache License 2.0 OR MIT` |
| `operand names an expression: <operand>` | an operand reads as an expression of several licences (a `licenses.nuget.org` URL of `MIT OR ISC`) | `ISC AND licenses.nuget.org/MIT%20OR%20ISC` |
| `not an SPDX operator: /` | a `/`, a vertical bar, `&` or `,` stands between IDs; a `/` between pieces that are not all exact IDs; a `;` when fewer than two parts name a licence | `MIT/Apache`, `MIT & ISC`, `MIT; Foo` |
| `operator not stated: ;` | licences are joined by a `;` ([licences joined by a semicolon](resolve-values.md#licences-joined-by-a-semicolon)) | `MIT ; Apache 2` |
| `parse failed: <the parser's message>` | the parser refuses the shape of the compound | `MIT AND` |
| `mismatched brackets` | a bracket is closed by one of another kind: a bracket pairs only with the same kind | `(MIT]` |
| `too many operators` (over 150) | the value has more `AND` and `OR` | |
| `too deeply nested` (over 150) | its brackets are nested deeper | |

A licence URL:

| Reason | Given when | Example |
| --- | --- | --- |
| `url names several licences: <IDs>` | the page is one the List gives to unrelated licences, or one that offers a choice (IDs sorted) | `www.unicode.org/license.txt` |
| `url names an exception: <IDs>` | the page is of exceptions only | `spdx.org/licenses/Classpath-exception-2.0` |
| `url names a licence with an exception: <licence IDs>, <exception IDs>` | the page is of both (each sorted) | `opensource.org/license/wxWindows` |

For a dropped mark or word, `steps` holds one `drop` step with `applied`
false: its `to` is the listed ID the loose reading named (`resolve("Apache
2.0?")` would have read `Apache-2.0`; a renamed ID is not followed) and its
`detail` the code points, or the word. Which marks are separators or
endings, and which are refused, is in [marks and end
marks](resolve-values.md#marks-and-end-marks) and [quote
marks](resolve-values.md#quote-marks).
