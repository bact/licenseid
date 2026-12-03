---
Created: 2026-11-08
Last-Modified: 2026-12-03
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# How `resolve()` works: the flow of a declared value

This page traces what `licenseid.resolve()` does to one declared licence
value, reader by reader, in the order the readers run. It describes release
0.10.1. A link to a line, and a `file.py:N` label, point at commit
`a6f9921`, the merge of PR #299, which prepared that release. A link to a
whole file points at the current code.

Every worked example below is checked against the current code by
`tests/test_docs_examples.py` (`resolve(value)`, with the SPDX License List
3.29.0 in the database). The result fields
(`expression`, `category`, `trust`, `steps`, `reason`) are those of
[the result of `resolve()`](resolve.md); this page does not repeat their
full description. How the expression part is put in order is in
[SPDX expression canonicalisation](expression-canonicalisation.md).

## Contents

- [The flowchart](#the-flowchart)
- [The same flow as a numbered list](#the-same-flow-as-a-numbered-list)
- [What each reader accepts and refuses](#what-each-reader-accepts-and-refuses)
- [Step kinds, categories and trust](#step-kinds-categories-and-trust)
- [Worked examples](#worked-examples)
- [Where the flow surprises](#where-the-flow-surprises)

## The flowchart

Rectangles are readers or gates, diamonds are decisions. "Refuse" means the
value gets `expression` of `None`, with a `reason`. The Mermaid source
renders on GitHub; the numbered list below says the same in words.

```mermaid
flowchart TD
  IN([value: str]) --> TYPE{is a str?}
  TYPE -- no --> TERR[/raise TypeError/]
  TYPE -- yes --> LIST[choose_list: database or<br/>packaged bundle]
  LIST --> PREP[prepare: hidden chars, trim,<br/>quotes, brackets, quotes]
  PREP --> EMPTY{empty or over<br/>2000 characters?}
  EMPTY -- yes --> R0[unresolved: empty or too long]
  EMPTY -- no --> GATE{control, format,<br/>surrogate, line break?}
  GATE -- yes --> R1[unresolved: no step taken]
  GATE -- no --> FOLD[white space read as U+0020]
  FOLD --> LEAF[1 read_leaf: one licence,<br/>with WITH, plus, grant]
  LEAF -- reads --> OPS[one operand]
  LEAF -- no --> COMP[2 read_compound:<br/>AND, OR, brackets]
  COMP -- claimed and named --> CANON[canonical order<br/>exprcanon]
  COMP -- not claimed --> NAME[3 read_by_name]
  COMP -- claimed, refused --> SLASH
  NAME --> URL[licence URL<br/>resolveurl]
  URL -- no --> TROVE[trove path, name,<br/>head and short form]
  URL -- reads or refuses --> NAMED
  TROVE -- no --> TITLE[text title]
  TITLE -- no --> ALIAS[alias name]
  ALIAS -- no --> PROSE[prose form P1 to P3]
  TROVE -- reads --> NAMED[named reading]
  TITLE -- reads --> NAMED
  ALIAS -- reads --> NAMED
  PROSE -- reads --> NAMED
  PROSE -- no --> SLASH{4 read_joined: IDs<br/>joined by a slash?}
  NAMED --> OPS
  SLASH -- yes --> CANON
  SLASH -- no --> SEMI{licences joined<br/>by a semicolon?}
  SEMI -- yes --> R2[unresolved: operator not<br/>stated, one operand a part]
  SEMI -- no --> ENDQ{refused with no reason<br/>and an end mark?}
  ENDQ -- yes --> AGAIN[read once more without<br/>the mark: separator step]
  ENDQ -- no --> WS
  AGAIN --> WS
  OPS --> WS
  CANON --> WS[one whitespace step<br/>for the value]
  WS --> EXPL[explain: reason of a refusal]
  EXPL --> CAT[category = weakest step<br/>trust = weakest of all]
  R0 --> OUT
  R1 --> OUT
  R2 --> OUT
  CAT --> OUT([Resolution])
```

Boxes 1 to 4 are steps 7.1 to 7.4 of the list below; the list readers run
before a compound's refusal is returned (see
[the order inside `_read_text`](#the-order-inside-_read_text)). The diagram
folds two details to stay readable: the "read once more" box also covers a
mark inside brackets and quotes, and the leaf reader has inner rules of its
own, drawn in the next diagram.

### The leaf reader

`read_leaf` is the one reader of IDs, names, `+` and "or later". Every other
reader reduces its text and hands the reduction to it.

```mermaid
flowchart TD
  T([text]) --> CAP{a half longer than<br/>MAX_KEY_INPUT?}
  CAP -- yes --> NO([not read])
  CAP -- no --> W{X WITH exception?}
  W -- yes --> WX[exception must be listed<br/>or AdditionRef; X read as a leaf]
  W -- no --> PL{ends in plus?}
  PL -- yes --> P[plus: X-or-later if listed,<br/>else X plus; malformed cases]
  PL -- no --> G{or-later grant<br/>after an ID?}
  G -- yes --> GR[grant: X-or-later if listed,<br/>else X plus]
  G -- no --> B[base: LicenseRef, listed ID,<br/>listed name, loose ID]
  B --> D[deprecation: successor,<br/>assumed_only or ambiguous]
  B -.drop guard.-> DG[drop step, unresolved]
  WX --> OUT([Found])
  P --> OUT
  GR --> OUT
  D --> OUT
  DG --> OUT
  OUT --> END{refused for<br/>an end mark?}
  END -- yes --> RE[retry without the mark]
```

## The same flow as a numbered list

Each number is a place in the source. A reader stops the flow when it
reads the value, or when it refuses it with a reason.

1. **Type gate** ([`_require_text`][resolver-l220]). A
   value that is not a `str` raises `TypeError`. This is the one case that
   raises on the value.
2. **Choose the list** ([`choose_list`][listsource-l117]).
   A `db` the caller gives is read as it is. Otherwise `source="auto"` reads
   the database at the default path or the bundle in the wheel, whichever
   holds the newer List; with no database file, the bundle. The reading
   happens in one `lookup.reading()` block
   ([`resolve_with`][resolver-l132]).
3. **Prepare the text** ([`_prepared`][resolver-l434]),
   with one step for each change:
   1. control and format characters at either end come off with the white
      space beside them ([`strip_hidden`](../src/licenseid/hiddenchars.py);
      `trim`): zero-width ones (`ZERO_WIDTH`) as white space, detail
      `zero-width characters`; any other as a cut, detail `invisible
      characters`, which sets the `separator` floor;
      a bidi control at the start, a NUL or a value of nothing else is left
      for the refusal in step 5;
   2. inside the value, a format character that is no bidi control and
      touches white space becomes a space, one code point for one
      (`space_out_hidden`; a second `trim` step, a cut unless every such
      character is zero-width): `MIT OR\u200b ISC` is `ISC OR MIT`, steps
      `trim`, `whitespace`, `reorder`;
   3. trim white space (`trim`);
   4. one end mark after closing quotes (`"MIT".`) comes off (`separator`),
      then quote marks round the whole value
      ([`quotes.unquote`][quotes-l101], `unquote`; an
      unbalanced pair sets the `separator` floor);
   5. brackets round the whole value (`brackets`,
      [`exprcanon.unbracketed`][exprcanon-l73]);
   6. quotes again, if brackets came off (`("MIT")`);
   7. after an `unquote`, a format character that is no bidi control at an
      end of the quoted text comes off as in step 3.1 (`_trimmed_inside`):
      `"MIT\u2063"` is `MIT`, steps `unquote`, `trim` (detail `invisible
      characters`), category `separator`.
4. **Empty or too long.** Nothing left is `unresolved` with reason `empty`;
   more than 2,000 characters
   ([`MAX_EXPRESSION_CHARS`][resolver-l92]) is
   `unresolved` with a reason from `resolvereason.too_long`.
5. **Character gate** ([`_refusal`][resolver-l482]). A
   lone surrogate, or a control or format character that is not white space
   (NUL, a zero-width space, a bidi override), refuses the whole value
   before any reader runs, with no step. The check runs on the value with
   the hidden characters left off in steps 3.1, 3.2 and 3.7, before any
   other reader, so no reader can drop such a character as a separator.
   Then a line break inside the value (LF, CR, U+2028 and the other hard
   breaks) refuses it the same way, reason `line break: U+000A`
   ([`line_break`][resolver-l498]); the one value of several lines read is
   the title a licence text gives itself
   (`GNU GENERAL PUBLIC LICENSE` and `Version 3, 29 June 2007` on two lines
   is `GPL-3.0`). `detect()` reads its input through `resolve_with`
   without this check: the lines of a text are its layout.
6. **White space as a space** ([`_read`][resolver-l240]). Every other
   white space character (a tab, a no-break space) becomes U+0020, one for
   one ([`PLAIN_SPACES`][exprtokens-l66]), so every reader sees plain
   spaces. Step 9 records it.
7. **The readers**
   ([`_read_text`][resolver-l357]), first match wins:
   1. *One licence*
      ([`read_leaf`][resolveleaf-l160]): `X`, `X+`,
      `X WITH Y`, a listed name, a loosely written ID, an "or later" grant.
      A name of a deprecated licence is read where no licence in use has
      it (`GNU Free Documentation License v1.3` is `GFDL-1.3`).
      The result is one operand.
   2. *Compound*
      ([`read_compound`][resolvecompound-l170]): cut at
      `AND`, `OR` and brackets; each operand is read as it would be alone;
      all or nothing; written in canonical order. "Claimed" means the
      value is a compound, read or refused. Over 150 `AND` and `OR`, or
      brackets nested deeper than 150, is refused before any operand is
      read (`too many operators`, `too deeply nested`).
   3. *By name*
      ([`read_by_name`][resolveprose-l169]), only if the
      compound reader did not claim the value: first a licence URL
      ([`read_url`](../src/licenseid/resolveurl.py): an ID page, the
      expression in the path of a `licenses.nuget.org` URL
      ([`nugetpath`](../src/licenseid/nugetpath.py)), a page of
      the List's `seeAlso`, a table of aliases; a URL it refuses is claimed,
      so no later rule guesses at it); then trove path, trove name or
      `head (short form)`; then the title of a licence text; then another
      name of a BSD licence; then the prose form.
   4. *List* ([`_read_joined`][resolver-l412]), unless a
      name read: IDs joined by `/`, read as `OR`
      ([`resolveslash`](../src/licenseid/resolveslash.py)), else licences
      joined by `;`. Both only for a whole value, not for a part of a `;`.
   5. *Compound refusal*, if the compound reader claimed the value.
   6. *The name*, if a name read.
   7. *Nothing read*: `unresolved`, with the reason of the first refused
      operand of a compound-shaped value, else `not an SPDX operator: /`
      for IDs joined by `/ | & , ;` (a `/` is read at step 7.4 when every piece
      is an exact ID).
8. **One more try without an end mark**
   ([`_ended`][resolver-l393]). If no reader read the
   value and none gave a reason, one `. , ; :` at the end comes off (a
   `separator` step) and the readers run once more (`The Unlicense.`).
9. **White space as written** ([`_as_written`][resolver-l276]). Each
   operand gets back its text as written. An answer whose value held white
   space other than U+0020 gets one `whitespace` step, after the steps of
   step 3 and before the reading's, in place of the `whitespace` steps the
   readers gave (none is left on an operand): `"MIT OR ISC"` is
   `ISC OR MIT`, steps `unquote`, `whitespace`, `reorder`.
10. **Explain a refusal**
    ([`_explain`][resolver-l171]). A refused value or
    operand with no reason gets one: first a mark at the end inside closing
    brackets or quotes (`(MIT)-`, `character dropped`), else
    `resolvereason.no_reading` (`not found: ...`, `special value: NONE`,
    `exception not found: ...`). The steps of such a refusal are dropped.
11. **Build the result**
    ([`_resolution`][resolver-l523]). The category is the
    weakest of the steps
    ([`category_of`][resolveleaf-l90]). The trust is the weakest of the
    category's, of those of the categories its steps count as
    ([`trust_of`][resolvecompound-l112]) and, for a compound, of its
    operands' ([`weakest_trust`][resolvertypes-l146]): `eCos2` is category
    `deprecated_ambiguous` (`list_data`) but trust `resolver_rule`, from
    its `version_spelling` step. `lists` cites the SPDX List and, when a
    trove step is present in the value or an operand, the trove list.

### The order inside `_read_text`

The order matters and is not the order the module docstring suggests. The
code ([`resolver.py:357`][resolver-l357]) runs the
list reader *before* it returns a compound's refusal, but only when no name
read:

<!-- docs-example: skip: pseudo-code of resolver._read_text -->

```python
if read_leaf(...): one operand
compound = read_compound(...)
if compound.claimed and found.expression: return compound
by_name  = not compound.claimed and read_by_name(...)
resolved = by_name and named.expression is not None
listed   = _read_joined(...) if lists and not resolved else None
if listed is not None: return the "/" reading or the ";" refusal
if compound.claimed: return compound refusal
if by_name: return the name
# else: unresolved, reason from not_an_operator or the compound fallback
```

A name that reads wins over a list (`MIT; (MIT)` is the name and its short
form). A value of compound form with an operand of several words
(`Apache License 2.0 OR MIT`) is *not* claimed: the compound reader leaves
it to the name readers, and keeps only the reason of its first refused
operand for the case nothing else reads it.

## What each reader accepts and refuses

| Reader (source) | Accepts | Refuses or leaves alone |
| --- | --- | --- |
| Gate ([`resolver.py:482`][resolver-l482], [`resolver.py:498`][resolver-l498]) | any text; a licence text's title on several lines | lone surrogate; control or format character (`U+0000`, `U+200B`); a line break inside (`U+000A`, `U+2028`) |
| Quotes ([`quotes.py`](../src/licenseid/quotes.py)) | marks that delimit the whole value, one or more layers, one stray end | a mark inside (`Apache "2.0"`); marks of two kinds at the two ends |
| Brackets ([`exprcanon.py:73`][exprcanon-l73]) | `()`, `[]`, `{}` round the whole value | a pair of two kinds (`[MIT)`) |
| Leaf ([`resolveleaf.py`](../src/licenseid/resolveleaf.py)) | ID in any case, listed name (a deprecated licence's too, where no licence in use has it), loose ID, `X+`, "or later", `X WITH Y` | `X +`, `X++`, `X-only+`, a reference with `+`, a dropped mark or word (`Apache 2.0?`, `REM MIT`, `*Apache License 2.0*`), a cut ID (`Apache-1`, `MIT-`), a half over the key cap |
| Compound ([`resolvecompound.py`](../src/licenseid/resolvecompound.py)) | operands of one word (with `WITH`, `+`, grant), `AND`, `OR`, any bracket kind | an operand of several words (left to name readers); one unnamed operand; `NONE`; grammar errors; over 150 operators or levels of brackets |
| URL ([`resolveurl.py`](../src/licenseid/resolveurl.py), key by [`urlkey.py`](../src/licenseid/urlkey.py)) | an `http(s)` URL, a host and path without a scheme, or `spdx:ID`, keyed alike; an ID page, the expression in the path of a `licenses.nuget.org` URL, a page the List gives one licence (or a GNU family, or a rename), a table of aliases | a page of several licences; a page of exceptions; a List URL with a fragment; a non-ASCII host, other scheme, user information, IP address; a URL inside prose |
| Trove ([`resolvetrove.py`](../src/licenseid/resolvetrove.py)) | `License :: OSI Approved :: X`, a table name, `head (short form)` when both agree | names the table reads as `none` (`BSD License`); disagreeing short forms |
| Title ([`resolvetitle.py`](../src/licenseid/resolvetitle.py)) | a table of titles the licence text gives itself (`CC0 1.0 Universal`) | any title not in the table; no looser match |
| Alias ([`resolvealias.py`](../src/licenseid/resolvealias.py)) | a table of BSD names (`New BSD`, `BSD-3`) | `BSD`, `FreeBSD`, `BSD 2`, `BSD 4` |
| Prose ([`resolveprose.py`](../src/licenseid/resolveprose.py)) | P1 trailing `License`; P2 `<name> License, Version N`; P3 leading `The` | a doubled word (`MIT License License`); `The MIT`; any mark that would be dropped |
| Slash ([`resolveslash.py`](../src/licenseid/resolveslash.py)) | a whole value of List IDs spelt exactly as listed (a `+` read by the "+" reader) or `LicenseRef-*`, joined by `/`, one List ID at least | another case (`mit/isc`), a name or loose ID (`MIT/Apache2`), an empty piece (`MIT//ISC`), `MIT/X11`; a `/` inside a `;` part |
| Semicolon ([`resolvesemicolon.py`](../src/licenseid/resolvesemicolon.py)) | two or more parts joined by `;`, two or more naming a licence | gives no expression, ever; empty part; an operator word beside the `;` |

The drop guard ([`dropguard.py`](../src/licenseid/dropguard.py)) is not a
reader but a rule every loose reading follows: a character or a word that
says something may not be dropped to make a match (`Apache 2.0?`,
`MIT*`, `REM MIT`). The value is refused with a `drop` step that did not
apply, and a reason `character dropped: U+003F` or `word dropped: rem`. A dash
or `_` joined to the end of an ID (`MIT-`) is such a character: a cut value.
A bare major the List has another minor of (`Apache-1`: `Apache-1.0` and
`Apache-1.1`) names none, and gets the reason `version ambiguous: <IDs>`
(`versionkey.ambiguous_ids`), unless an "or later" grant follows (`Apache-1+`).

The "+" operator has one reader
([`plusoperator.py`](../src/licenseid/plusoperator.py)): a `+` that touches
its ID is the operator; a `+` after a space or a bracket is `malformed`.

## Step kinds, categories and trust

Source: [`resolvertypes.py`](../src/licenseid/resolvertypes.py). The category
of a value is the weakest of its steps, in the order below (earlier is
stronger). Ten step kinds change only form and count as `lexical`.

| Category (strong to weak) | Trust | Given by |
| --- | --- | --- |
| `exact` | identity | no step at all |
| `lexical` | identity | `trim`, `unquote`, `brackets`, `id_case`, `operator_case`, `whitespace`, `reorder`, `dedupe`, `trailing_name`, `trove_path` |
| `listed_name` | list_data | the value is a List name |
| `deprecated_equal_successor` | list_data | the List says what replaced a deprecated ID |
| `plus_to_or_later` | list_data | `X+` read as `X-or-later` |
| `stated_qualifier` | author_words | the author wrote "or later" |
| `separator` | resolver_rule | a loose ID, an end mark, an unbalanced quote, a hidden character at an end that is not zero-width |
| `version_spelling` | resolver_rule | `Apache2`, `GPLv3` (not a bare major with another minor, `Apache-1`: refused) |
| `prose_form` | resolver_rule | `BSD 3-Clause License` |
| `text_title` | resolver_rule | `CC0 1.0 Universal` |
| `alias_name` | resolver_rule | `New BSD` |
| `license_url` | resolver_rule | `https://spdx.org/licenses/MIT` |
| `trove_name` | resolver_rule | a trove classifier name |
| `deprecated_ambiguous` | list_data | a deprecated ID with no known successor |
| `assumed_only` | none | a deprecated ID the List split (`GPL-3.0`) |
| `malformed` | none | the value breaks a rule (`MIT +`, `MIT AND`) |
| `unresolved` | none | nothing read |

The trust column is that of the category (`TRUST`). The trust of a result
is the weakest of its category's, its steps' and its operands' (step 11),
so it can be weaker than this column says.

The `drop` kind is a step that did not apply (`applied` false). A step cites
a list only if its kind rests on one (`LIST_PROVIDES`); `trove_name` and
`trove_path` cite the trove list, never an authority on IDs.

`tests/test_resolver_shapes.py` checks the category table of
[the result of `resolve()`](resolve.md#steps-and-categories) against the
code; `tests/test_docs_vocabulary.py` checks this one, and
`tests/test_docs_examples.py` runs the worked examples below.

## Worked examples

Run on 2026-12-03 against release 0.10.1. `steps` lists the step kinds
in order, `expansions` after them.

| Value | Expression | Category | Steps | Reader |
| --- | --- | --- | --- | --- |
| `MIT` | `MIT` | exact | none | leaf |
| `mit` | `MIT` | lexical | `id_case` | leaf |
| `("MIT")` | `MIT` | lexical | `brackets`, `unquote` | prepare, leaf |
| `"MIT".` | `MIT` | separator | `separator`, `unquote` | prepare, leaf |
| `Apache2` | `Apache-2.0` | version_spelling | `separator`, `version_spelling` | leaf |
| `Apache 2.0?` | none | unresolved | `drop` (not applied); reason `character dropped: U+003F` | leaf, drop guard |
| `Apache-1` | none | unresolved | reason `version ambiguous: Apache-1.0, Apache-1.1` | leaf |
| `GPL-2.0+` | `GPL-2.0-or-later` | plus_to_or_later | `plus_to_or_later` | leaf |
| `MIT or later` | `MIT+` | stated_qualifier | `stated_qualifier` | leaf |
| `GPL-3.0` | `GPL-3.0` | assumed_only | `assumed_only` (not applied); candidates `GPL-3.0-only`, `GPL-3.0-or-later` | leaf |
| `GNU Free Documentation License v1.3` | `GFDL-1.3` | assumed_only | `listed_name`, `assumed_only` (not applied); candidates `GFDL-1.3-only`, `GFDL-1.3-or-later` | leaf (deprecated name) |
| `MIT +` | none | malformed | reason `plus after a space: MIT +` | leaf |
| `mit or isc` | `ISC OR MIT` | lexical | `id_case`, `id_case`, `operator_case`, `reorder` | compound |
| `MIT OR Foo` | none | unresolved | reason `operand not resolved: Foo` | compound |
| `MIT AND` | none | malformed | reason `parse failed: Unexpected 'AND'` | compound |
| `Apache License 2.0 OR MIT` | none | unresolved | reason `operand of several words: Apache License 2.0` | compound fallback |
| `License :: OSI Approved :: MIT License` | `MIT` | listed_name | `trove_path`, `listed_name` | trove |
| `MIT License (MIT)` | `MIT` | listed_name | `trailing_name`, `listed_name` | trove |
| `CC0 1.0 Universal` | `CC0-1.0` | text_title | `text_title` | title |
| `New BSD` | `BSD-3-Clause` | alias_name | `alias_name` | alias |
| `https://www.apache.org/licenses/LICENSE-2.0` | `Apache-2.0` | license_url | `license_url` (detail `see also`) | URL |
| `spdx:MIT` | `MIT` | license_url | `license_url` (detail `list page`) | URL |
| `https://licenses.nuget.org/(MIT)%20OR%20ISC` | `ISC OR MIT` | license_url | `license_url` (detail `expression in path`), `brackets`, `reorder` | URL |
| `Zlib AND https://licenses.nuget.org/MIT%20OR%20ISC` | none | unresolved | reason `operand names an expression: https://licenses.nuget.org/MIT%20OR%20ISC` (a tag reads it as `Zlib AND (ISC OR MIT)`) | compound |
| `https://www.gnu.org/licenses/gpl-3.0.html` | `GPL-3.0` | assumed_only | `license_url` (detail `see also`), `assumed_only` (not applied); candidates `GPL-3.0-only`, `GPL-3.0-or-later` | URL |
| `https://www.unicode.org/license.txt` | none | unresolved | reason `url names several licences: Unicode-3.0, Unicode-DFS-2016` | URL |
| `https://exämple.com/MIT` | none | unresolved | reason `not found: https://exämple.com/MIT` (a non-ASCII host is no URL) | URL fails, none read |
| `Apache License, Version 2.0` | `Apache-2.0` | prose_form | `prose_form`, `separator` | prose (P2) |
| `The MIT License` | `MIT` | prose_form | `prose_form`, `listed_name` | prose (P3) |
| `MIT; Apache 2` | none | unresolved | reason `operator not stated: ;`; two operands | semicolon |
| `MIT/Apache-2.0` | `Apache-2.0 OR MIT` | separator | `separator` (detail `slash as OR`), `reorder` | slash list (#194) |
| `MIT/Apache` | none | unresolved | reason `not an SPDX operator: /` | none read |
| `BSD License` | none | unresolved | reason `not found: BSD License` | trove claims, no reading |
| `NONE` | none | unresolved | reason `special value: NONE` | explain |

## Where the flow surprises

These are observations from running the code. None is a defect report; each
is a property a reviewer should know.

- **The precedence is in the code, not in the docstring.** The module
  docstring of `resolver.py` names the readers but not their precedence.
  The code puts the name readers (URL, trove, title, alias, prose) before the
  list reader, and the list reader before a compound's refusal
  (`MIT; (MIT)` is the name and its short form, `MIT`; `MIT; ISC License
  (ISCL)` is a list, `operator not stated: ;`).
- **A trove name read as `none` is claimed, then reported as "not found".**
  `License :: OSI Approved :: Apache Software License` and `BSD License`
  both give `not found: <value>`: the trove reader claims them so that no
  prose rule guesses, and the reason comes from the general explainer. The
  reason does not say the table knows the name.
- **A URL is claimed even when refused.** `https://www.unicode.org/license.txt`
  names two licences and `https://spdx.org/licenses/Classpath-exception-2.0`
  an exception: the URL reader gives its own reason and no later reader
  guesses at the value. A URL that names nothing is not claimed and falls
  to the others, then to `not found`. The URL reader runs for a whole value
  and for an operand of a compound; a tag and a manifest field call it
  through `url_license_id`, for each word of the value.
- **`NONE` and `NOASSERTION` are refused as licences.** Alone the reason is
  `special value: NONE`; as an operand (`MIT OR NONE`) it is `operand not
  resolved: NONE`. The compound reason does not say the word is special.
- **An operator in mixed case is accepted** (`MIT Or ISC` reads as
  `ISC OR MIT`, with an `operator_case` step). The SPDX Annex D allows all
  upper or all lower case only. See
  [the canonicalisation page](expression-canonicalisation.md#wider-input-strict-output).
- **`detect()` asks `resolve()` first** for the whole input
  ([`resolvefirst.py`](../src/licenseid/resolvefirst.py)), but a tag in a
  file goes through the marker readers, which put a compound in another
  order ([the two orders][two-orders]). What `detect()` does with a value
  `resolve()` refuses is in
  [the result of `resolve()`](resolve.md#how-detect-uses-resolve).

[two-orders]: expression-canonicalisation.md#two-canonical-orders-in-one-package

## Pins in the test suite

| Reader | Test file |
| --- | --- |
| Leaf, end marks, dropped marks | `tests/test_resolver_leaf_rules.py`, `tests/test_resolver_end_marks.py`, `tests/test_resolver_dropguard.py`, `tests/test_resolver_dropped_words.py` |
| Quotes | `tests/test_resolver_quotes.py` |
| Compound | `tests/test_resolver_compounds.py`, `tests/test_exprcanon.py` |
| URL | `tests/test_urlkey.py`, `tests/test_resolver_url_smoke.py`, `tests/test_license_urls_db.py` |
| Trove, title, alias | `tests/test_resolver_trove.py`, `tests/test_resolver_title.py`, `tests/test_resolver_alias.py` |
| Prose | `tests/test_resolver_prose.py` |
| Slash, semicolon | `tests/test_resolver_slash.py`, `tests/test_resolver_semicolon.py` |
| White space, line breaks | `tests/test_declared_channels.py`, `tests/test_line_breaks.py` |
| List choice | `tests/test_resolver_source.py`, `tests/test_resolver_choice_states.py` |
| Categories and trust | `tests/test_resolver_shapes.py`, `tests/test_resolver_trust.py` |

<!-- Line links at the commit this page describes -->

[exprcanon-l73]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L73
[exprtokens-l66]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprtokens.py#L66
[listsource-l117]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/listsource.py#L117
[quotes-l101]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/quotes.py#L101
[resolvecompound-l112]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvecompound.py#L112
[resolvecompound-l170]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvecompound.py#L170
[resolveleaf-l160]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolveleaf.py#L160
[resolveleaf-l90]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolveleaf.py#L90
[resolveprose-l169]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolveprose.py#L169
[resolver-l132]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L132
[resolver-l171]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L171
[resolver-l220]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L220
[resolver-l240]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L240
[resolver-l276]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L276
[resolver-l357]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L357
[resolver-l393]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L393
[resolver-l412]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L412
[resolver-l434]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L434
[resolver-l482]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L482
[resolver-l498]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L498
[resolver-l523]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L523
[resolver-l92]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L92
[resolvertypes-l146]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvertypes.py#L146
