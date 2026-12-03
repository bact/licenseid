---
Created: 2026-11-08
Last-Modified: 2026-12-03
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# SPDX expression canonicalisation

How LicenseID puts an SPDX licence expression in canonical form, rule by
rule, in the order the rules apply. It describes release 0.10.1. A link to
a line, and a `file.py:N` label, point at commit `a6f9921`, the merge of
PR #299, which prepared that release.

Every example was run against release 0.10.1 with `licenseid.resolve()` on
2026-12-03. The steps named in each example are the `kind` of the steps in
the result. The reference is the SPDX Specification 3.0.1, Annex D
([SPDX license expressions](https://spdx.github.io/spdx-spec/v3.0.1/annexes/spdx-license-expressions/)),
read on 2026-11-07; the version 3.0 address redirects to it. Where the code
reads more than the Annex allows, the rule says so; what it writes is
always valid under the Annex.
[Wider input, strict output](#wider-input-strict-output) collects the
differences.

## What "canonical" means here

The Annex defines no canonical form. It says that `AND` and `OR` are
commutative ("should be considered equivalent"), that precedence is `+`,
`WITH`, `AND`, `OR`, and that brackets override it. It says nothing about
operand order, duplicates, spacing or bracket redundancy. The canonical form
below is therefore LicenseID's own convention, chosen so that two spellings
with the same meaning give one string. Two properties are tested: the answer
does not depend on the order written, for every order of three sets of
operands
([`test_the_order_written_does_not_change_the_answer`][test-resolver-compounds-l148]),
and canonical form is a fixed point over a corpus of generated values, so
resolving an answer gives the same answer
([`test_every_answer_is_a_fixed_point`][test-resolver-compounds-l125]).

## Two canonical orders in one package

The package holds two canonicalisers, and they do not always agree.

| Used by | Code | Sorts |
| --- | --- | --- |
| `resolve()`, and `detect()` on a whole input | [`exprcanon.canonical`][exprcanon-l309] | leaves before groups; by rank, then case-folded text |
| A tag or field found inside a file or manifest | [`idnormalize._canonicalize_expression`][idnormalize-l251], which calls `py_spdx_license` `sort()` | by that library's own order |

On the same expression they can differ:

| Expression | `resolve()` | tag `SPDX-License-Identifier:` |
| --- | --- | --- |
| `Zlib OR MirOS OR MIT` | `MirOS OR MIT OR Zlib` | `MIT OR MirOS OR Zlib` |
| `(MIT AND ISC) OR 0BSD` | `0BSD OR ISC AND MIT` | `ISC AND MIT OR 0BSD` |

Both are valid and equivalent expressions. [The result of
`resolve()`](resolve.md) states the difference for a variant that `detect()`
chooses (`variant="only"`); this page is about `resolve()`, which is the
order the rest describes. The tag path is in
[`idnormalize.py:186`][idnormalize-l186]
(`_normalize_expression`) and is not followed further here.

## The rules, in the order they apply

Stage A prepares the whole value. A value that one licence reader then
reads whole (an ID, a name, one licence with its `WITH` or its grant) ends
there. Stage B cuts any other value into leaves and reads each leaf. Stage C
parses the shape. Stage D makes the canonical form in five passes; each pass
that changes the text records one step, in this order: `operator_case`,
`whitespace`, `brackets`, `reorder`, `dedupe`.

Between stages A and B, every white space character that is no U+0020 (a
tab, a no-break space) is read as a space
([`resolver._read`][resolver-l240]). The value records one `whitespace`
step for it, after the steps of stage A and before any other (`MIT\tor\tISC`:
`whitespace`, `operator_case`, `reorder`); pass D2 and the operands then
record none for it. A run of U+0020 alone is left to pass D2 (`MIT  or  ISC`:
`operator_case`, `whitespace`, `reorder`).

The trust of a value is the weakest of its category's and its steps'
([`resolvecompound.trust_of`][resolvecompound-l112]), and that of a compound
the weakest of its operands' too.

### Stage A: prepare the whole value

**A0. Leave off hidden characters at the ends.** A control or format character
(categories `Cc` and `Cf`, not white space, not NUL) at the start or end of
the value comes off, with the white space beside it (step `trim`). A
zero-width character (U+200B, U+200C, U+200D, U+2060, U+FEFF, U+00AD) is white
space: detail `zero-width characters`, category `lexical` at best.
Any other is a cut: detail `invisible characters`, the answer `separator`,
`resolver_rule`. *Reason:* nothing that shows is lost at an end, since no text
stands beyond it for a bidi control to reorder; but only a zero-width
character says nothing at all: a bidi control can reorder what is shown after
the value, and a run of Unicode tag characters is text no one sees. A bidi
control at the start (`U+202E`, which shows as `TIM`) is not left off but
refused by rule A4. *Source:*
[`hiddenchars.strip_hidden`](../src/licenseid/hiddenchars.py).
*Example:* `MIT\u200b` and `\ufeffMIT` give `MIT`, `lexical`; `MIT\x07` gives
`MIT`, `separator`. Inside quote marks round the whole value such a
character comes off too (`"MIT\u200b"`: steps `unquote`, `trim`).
Inside the value, a format character (`Cf`, not a bidi control) in a run that
touches white space is made a space, one code point for one
([`hiddenchars.space_out_hidden`](../src/licenseid/hiddenchars.py)): `MIT
OR\u200b ISC` gives `ISC OR MIT`, with a `trim` step (white space or a cut,
as at the ends).
*Reason:* the run joins no words, since a space stands beside it. A run
between two other characters (`M\u200bIT`), a control character and a bidi
control (`MIT OR\u202e ISC` shows the rest reversed) are refused by rule A4.
*Test:* [`test_hiddenchars.py`](../tests/test_hiddenchars.py),
[`test_zero_width.py`](../tests/test_zero_width.py).
*Spec:* not addressed.

**A1. Trim white space.** White space at both ends comes off (step `trim`),
a line break too. White space is Unicode's `White_Space` property: what
`str.isspace()` takes, less U+001C to U+001F
([`WHITE_SPACE`][exprtokens-l50]).
*Reason:* those four are control characters that `str.isspace()` accepts;
the gate in rule A4 refuses them instead of dropping them. *Source:*
[`resolver.py:439`][resolver-l439].
*Example:* `' MIT '` gives `MIT`, category `lexical`, steps `trim`.
*Test:* [`test_resolver_end_marks.py:72`][test-resolver-end-marks-l72].
*Spec:* Annex D says "white space" without defining it; no difference found.

**A2. Take off quote marks round the whole value.** `"MIT"` gives `MIT`
(step `unquote`); one end mark after the closing quotes (`"MIT".`) comes off
first (step `separator`). *Reason:* a quote delimits a text and qualifies
nothing, so removing the pair that encloses the whole value drops no word;
marks inside the value are kept for the drop guard to refuse. *Source:*
[`quotes.py`](../src/licenseid/quotes.py),
[`resolver.py:450`][resolver-l450].
*Test:* [`test_resolver_quotes.py:138`][test-resolver-quotes-l138].
*Spec:* quote marks are not part of the grammar; this is LicenseID's rule for
declared values, not for expressions.

**A3. Take off brackets round the whole value, of any kind.** `(MIT)`,
`[MIT]` and `{[MIT]}` give `MIT` (step `brackets`). One pass: the shallowest
depth between the leading and trailing runs says how many pairs go, so
`[A] OR [B]` loses none. A pair of two kinds (`[MIT)`) stays. *Source:*
[`exprcanon.unbracketed`][exprcanon-l73].
*Example:* `("MIT")` gives `MIT`, steps `brackets`, `unquote`.
*Test:* [`test_exprcanon.py:75`][test-exprcanon-l75].
*Spec:* **differs.** Annex D has parentheses only; the code also reads `[]`
and `{}`.

**A4. Refuse control and format characters, and a line break.** An empty
value (`empty`), one of more than 2,000 characters (`too long: 2001
characters`) and one with a lone surrogate are refused first. What rule A0
left in the value refuses it, with no step (`unresolved`, `control or format
character: U+200B`): a NUL, U+001C to U+001F, a bidi control at the start,
and a zero-width space or another such character anywhere inside, or a value
of nothing else. *Reason:* dropping such a character as a separator would
resolve text that shows other than it reads. Then a line break inside the
value refuses it (`line break: U+000A`; U+000B, U+000C, U+000D, U+0085,
U+2028 and U+2029 too), since a declared value is one line; the title that
a licence text writes over several lines is still read. *Source:*
[`resolver.py:482`][resolver-l482] (`_refusal`),
[`resolver.line_break`][resolver-l498].
*Test:* [`test_hiddenchars.py`](../tests/test_hiddenchars.py) (`REFUSED`).
*Spec:* not addressed.

### Stage B: cut into leaves and read each leaf

**B1. Find the operators.** `AND` and `OR` are operators when they have white
space or a bracket on both sides, in any ASCII case; `WITH` stays inside its
leaf. An `or` that starts an "or later" grant is no operator
(`GPL-2.0 or later OR MIT` has one: the second). Anything else is part of a
leaf, so `and_mask` and `MIT"OR"ISC` hold no operator. One pass. *Source:*
[`exprcanon.split`][exprcanon-l97],
[`_delimited`][exprcanon-l120],
[`_grant`][exprcanon-l128].
*Example:* `(MIT)OR(ISC)` reads as `ISC OR MIT`, steps `whitespace`,
`brackets`, `reorder`.
*Test:* [`test_exprcanon.py:51`][test-exprcanon-l51].
*Spec:* Annex D: "white space and/or parentheses" on either side of `AND` and
`OR`, and white space on either side of `WITH`. **Differs** in two ways: the
code accepts `[]` and `{}` as the bracket, and any Unicode white space
but a line break: `resolve()` refuses `MIT\n OR ISC` (`line break:
U+000A`), as a declared value is one line, while a text input of `detect()`
reads its lines as its layout and answers `ISC OR MIT`. The Annex forbids a
line break only in tag:value format, so this is a choice, not a clash.

**B2. Require operand-shaped leaves.** Every leaf must be one word, with its
`WITH` and exception, a `+`, or an "or later" grant. A leaf of several words
(`Apache License 2.0 OR MIT`) makes the value no compound: the name readers
try it whole ([flow](resolve-flow.md)), and where none reads it, it is
refused (`operand of several words: Apache License 2.0`; with the operator
in lower case, `not found`). *Source:*
[`resolvecompound.py:424`][resolvecompound-l424].
*Test:* [`test_resolver_compounds_generated.py:191`][test-resolver-compounds-generated-l191].
*Spec:* LicenseID's rule; the Annex has no notion of a prose operand.

**B3. Refuse oversize and mismatched brackets.** More than 150 operators or
150 levels of brackets, and a pair of two kinds (`(MIT OR [ISC)]`), are
refused before the parser runs (`too many operators`, `too deeply nested`,
`mismatched brackets`). The two limits are `unresolved`; a mismatched pair
is `malformed` where a leaf names a licence, else `unresolved`. *Reason:*
the parser recurses without a guard, so where it gave up depended on the
interpreter; one limit makes every supported Python answer alike. *Source:*
[`exprcanon.oversize`][exprcanon-l208],
[`exprparse.py:38`][exprparse-l38].
*Test:* [`test_exprcanon.py:81`][test-exprcanon-l81].
*Spec:* **differs.** The Annex sets no limit.

**B4. Read each leaf as it would be read alone.** The reading gives the
List's spelling of the ID (`id_case`), a renamed ID's successor, `X+` as
`X-or-later` where the List has that ID (category `plus_to_or_later`, no
step), `WITH` in upper
case with one space (`operator_case`, `whitespace`), and the exception's
List spelling. A `LicenseRef-`, `DocumentRef-` or `AdditionRef-` prefix is
written in SPDX's case; the idstring after it is kept as written. A balanced
pair of quotes round one operand comes off first. *Example:*
`mit WITH llvm-exception AND isc` gives `ISC AND MIT WITH LLVM-exception`
(steps `id_case` three times, `reorder`). *Source:*
[`resolveleaf.py:160`][resolveleaf-l160],
[`exprtokens.canonical_ref`][exprtokens-l180].
*Test:* [`test_readers_items.py:237`][test-readers-items-l237]
(reference prefixes); leaf rules in `tests/test_resolver_leaf_rules.py`.
*Spec:* Annex D, case sensitivity: identifiers "should be matched in a
case-insensitive manner"; operators are case-sensitive, "all upper case or
all lower case". Matching the identifier's case is consistent. **Two
differences:** (1) `licenseref-foo` is "not a valid license identifier" in
the Annex, and the code repairs it (`LicenseRef-foo`, step `id_case`, trust
`identity`) instead of refusing it; (2) the Annex says `LicenseRef-Name` and
`LicenseRef-name` "should be treated as the same identifier", and the code
keeps them apart (`LicenseRef-A OR LicenseRef-a` stays as written, and
neither is dropped as a duplicate).

**B5. Refuse the value if any operand names nothing.** All or nothing:
`MIT OR Foo` is `unresolved`, `operand not resolved: Foo`. `NONE` and
`NOASSERTION` are not operands (the Annex does not mention them): `MIT OR
NONE` is `operand not resolved: NONE`, and `NONE` alone `special value:
NONE`. The check comes after the parse of stage C, so a value the grammar
also refuses gives the parse's reason (`MIT AND Foo AND`). *Source:*
[`resolvecompound.py:332`][resolvecompound-l332].
*Test:* [`test_cli_resolve.py:108`][test-cli-resolve-l108].

### Stage C: parse the shape

**C1. Parse a skeleton, not the text.** Each leaf becomes a placeholder
`LicenseRef-licenseid-leaf-N`; the skeleton goes to `py-spdx-license`. The
parser then sees only `AND`, `OR`, brackets and references, so neither its
snapshot of the List, nor its want of `+` and `AdditionRef-`, nor its sort
can change the answer. A refusal is `parse failed: ...` (`MIT AND`: `parse
failed: Unexpected 'AND'`), `malformed` where a leaf names a licence, else
`unresolved` (`Foo AND Bar AND`). *Source:*
[`exprcanon.parse`][exprcanon-l248].
*Test:* [`test_exprcanon.py:126`][test-exprcanon-l126].

**C2. Precedence: `AND` binds tighter than `OR`.** Taken from the parser,
and so the tree of `MIT OR ISC AND 0BSD` is `MIT OR (ISC AND 0BSD)`. *Spec:*
agrees (Annex D, order of precedence: "the AND operator takes precedence
over ... the OR operator"). `WITH` binds tighter still, and is inside the
leaf here, so `(MIT OR ISC) WITH LLVM-exception` is not read at all (the
Annex also requires a simple expression on the left of `WITH`).
*Test:* [`test_exprcanon.py:179`][test-exprcanon-l179], row
`MIT AND (ISC OR 0BSD)`.

### Stage D: the canonical form, five passes

[`canonical`][exprcanon-l309] builds six texts and
compares them in pairs. A pair that differs gives a step of the matching
kind. A single input can give several steps, always in this order; the
step of a white space character that is no U+0020 comes before them all
([above](#the-rules-in-the-order-they-apply)).

| Pass | From | To | Step |
| --- | --- | --- | --- |
| D1 | operators as written | operators in upper case | `operator_case` |
| D2 | spacing as written | one space, none inside brackets | `whitespace` |
| D3 | brackets as written | brackets by precedence, chains flattened | `brackets` |
| D4 | written order | canonical order | `reorder` |
| D5 | with repeats | each operand once | `dedupe` |

**D1. Operators in upper case.** `and`, `or`, and any mixed case (`Or`)
become `AND`, `OR`. *Source:* [`_written`][exprcanon-l348].
*Example:* `MIT or ISC` gives `ISC OR MIT`, steps `operator_case`,
`reorder`.
*Test:* [`test_exprcanon.py:157`][test-exprcanon-l157]; the
check "written in upper case" is
[`test_exprcanon.py:112`][test-exprcanon-l112].
*Spec:* **differs.** Annex D has the letters of an operator "all upper case
or all lower case". The code accepts `MIT Or ISC` and a value that mixes
`AND` with `or` (`MIT AND ISC or 0BSD`), and records an `operator_case` step.
[`test_resolver_compound_limits.py:26`][mixed-case]
pins `MIT Or ISC` as `ISC OR MIT`, category `lexical`. A lower-case
operator in a value with an operand that names nothing and says nothing is
read as prose, not as a compound (`GPL-3.0 or higher`).

**D2. One space, none inside brackets.** Any run of white space between
tokens becomes one space; none after an opening or before a closing bracket.
*Source:* [`_spaced`][exprcanon-l364].
*Example:* `MIT  OR ISC` and `MIT\tOR\tISC` give `ISC OR MIT`, steps
`whitespace`, `reorder` (the tab's step is the value's, recorded before
stage B).
*Test:* [`test_exprcanon.py:158`][test-exprcanon-l158].
*Spec:* Annex D requires white space (or a bracket) around `AND`/`OR`; one
space satisfies it. `MIT OR(ISC)` becomes `ISC OR MIT`, which is valid.

**D3. Brackets by precedence only; chains flattened.** The expression is
rendered again from the tree. A bracket stays only round an `OR` inside an
`AND`, which is the one case where it changes the meaning. Brackets of any
other kind, redundant pairs and the pair round the whole value go. A chain
of one operator becomes one group (`A OR (B OR C)` is `A OR B OR C`). The
step is `brackets` for all of these. *Source:*
[`_flat`][exprcanon-l377],
[`_render`][exprcanon-l396].
*Examples:* `MIT AND (ISC OR 0BSD)` keeps its bracket (no `brackets` step);
`(MIT AND ISC) OR 0BSD` loses it (`0BSD OR ISC AND MIT`); `[MIT OR ISC] AND
0BSD` becomes `0BSD AND (ISC OR MIT)`.
*Test:* [`test_exprcanon.py:159-162`][test-exprcanon-l159].
*Spec:* Annex D: parentheses "override" precedence; removing those that do
not is meaning-preserving. Flattening uses associativity, which the Annex
does not state (it names commutativity only). **Reading of the step:**
`brackets` covers three different edits (removed, replaced, flattened);
a reader of the steps cannot tell which.

**D4. Canonical order.** In each group: every leaf before every bracketed
group. A leaf sorts by rank (a listed ID 0, a `LicenseRef-` or
`DocumentRef-` 1, a `WITH` 2), then by its text case-folded, then as is. A
group sorts by its rendered text, case-folded, then as is.
*Reason:* the code calls the case-folded key "the SPDX License List's
order, made total"; the ranks and "leaves before groups" are LicenseID's
own choice. *Source:*
[`leaf_key`][exprcanon-l298],
[`_text_key`][exprcanon-l413],
[`_ordered`][exprcanon-l418].
*Examples:* `Zlib OR MirOS OR MIT` gives `MirOS OR MIT OR Zlib` (`mirOS`
before `mit` when folded: `m-i-r` before `m-i-t`);
`LicenseRef-b OR MIT OR LicenseRef-a` gives `MIT OR LicenseRef-a OR
LicenseRef-b`; `MIT OR GPL-2.0-only WITH Classpath-exception-2.0 OR ISC`
gives `ISC OR MIT OR GPL-2.0-only WITH Classpath-exception-2.0`;
`(MIT OR Zlib) AND (MirOS OR Zlib)` gives `(MirOS OR Zlib) AND (MIT OR
Zlib)`.
*Test:* leaf order
[`test_exprcanon.py:134`][test-exprcanon-l134]; group order
[`test_exprcanon.py:173`][test-exprcanon-l173]; independence of
the hash seed
[`test_resolver_compounds.py:160`][test-resolver-compounds-l160].
*Spec:* the Annex fixes no order and states that `AND` and `OR` are
commutative, so any order is equivalent. Nothing differs; the order is a
LicenseID choice, and it is **not** the order of the tag path (see
[above](#two-canonical-orders-in-one-package)).

**D5. Remove repeats.** After sorting, each operand is kept once, by its
rendered text; a group left with one operand is that operand, and joins its
parent's operator. Done on the resolved leaf text, so `MIT OR mit` is `MIT`
and `GPL-2.0+ AND GPL-2.0-or-later` is `GPL-2.0-or-later`. *Source:*
[`_ordered`][exprcanon-l418], `dedupe` branch.
*Examples:* `(MIT OR ISC) AND (ISC OR MIT)` gives `ISC OR MIT`;
`Zlib AND ((MIT AND ISC) OR (ISC AND MIT))` gives `ISC AND MIT AND Zlib`.
*Test:* [`test_exprcanon.py:163-172`][test-exprcanon-l163].
*Spec:* the Annex does not mention duplicates or idempotence. This rule
uses `A OR A = A` and `A AND A = A`, which hold in logic and which the
Annex neither states nor contradicts.

### What the canonical form does not do

These are left as they are:

- No absorption: `MIT OR (MIT AND ISC)` gives `MIT OR ISC AND MIT`, not
  `MIT`.
- No merge of a licence with its qualifier:
  `GPL-2.0-only OR GPL-2.0-or-later` stays.
- No distribution: `(MIT AND Zlib) OR (MIT AND ISC)` gives
  `ISC AND MIT OR MIT AND Zlib`.
- A `WITH` leaf is not merged with the same licence alone:
  `GPL-2.0-only WITH Classpath-exception-2.0 AND GPL-2.0-only` keeps both.

Each of these would change the structure of what the author wrote beyond
spelling. The step list records only the five passes above, so a consumer
can tell a spelling change from a decision.

## Wider input, strict output

The canonical form is always a valid SPDX licence expression under Annex D
of SPDX Specification 3.0.1: operators in upper case, parentheses, single
spaces, the List's spellings. What differs from the Annex is the input.
LicenseID reads a wider range of spellings than the Annex allows, normalises
them, and writes the strict form.

| Input | Annex D | Read | Written | Rule |
| --- | --- | --- | --- | --- |
| Operator case | all upper or all lower | mixed case too (`MIT Or ISC`) | `AND`, `OR`, `WITH` | B4, D1 |
| Brackets | parentheses | `[]` and `{}` too | `(`, `)`, only where precedence needs one | A3, B1, D3 |
| White space | white space or parentheses round `AND`, `OR`; white space round `WITH` | any Unicode white space but a line break; a bracket of any kind | one U+0020 | B1, D2 |
| Hidden characters | not addressed | control and format characters at the ends | left off | A0 |
| Quote marks | not in the grammar | a pair round the value, or round one operand | taken off | A2, B4 |
| Reference prefix case | `licenseref-name` "is not a valid license identifier" | `LicenseRef-`, `DocumentRef-`, `AdditionRef-` in any case | SPDX's case | B4 |
| `+` | "the current version ... or any later version" | `X+` | `X-or-later` when the List has it (trust `list_data`), else `X+` | B4 |
| "or later" words | `+` only | `GPL-2.0 or later` | `GPL-2.0-or-later` (trust `author_words`) | B1, B4 |
| Order, duplicates, redundant brackets | not specified (only commutativity of `AND`, `OR`) | any | fixed order; each operand once; chains flat | D3 to D5 |

A strict reader of the Annex therefore accepts every answer, and would
refuse some of the inputs.

In four places LicenseID reads less than the Annex, or decides what it
leaves open. None makes an answer that is invalid under the Annex.

| Subject | Annex D | LicenseID | Rule |
| --- | --- | --- | --- |
| Limits | none | refuses more than 150 operators, 150 bracket levels or 2,000 characters | A4, B3 |
| Line break, hidden character inside the value | a line break forbidden in tag:value format only; hidden characters not addressed | refused inside a value of `resolve()`; a text input of `detect()` reads a line break as a space | A4, B1 |
| `NONE`, `NOASSERTION` | not discussed | refused as licences | B5 |
| Idstring case of a reference | `LicenseRef-Name` and `LicenseRef-name` are the same identifier | kept apart, each as written; neither removed as a duplicate | B4, D5 |

The last row is the one place where an answer says more than the Annex
does: two spellings that the Annex calls the same identifier come out as two
operands (`LicenseRef-Name OR LicenseRef-name` stays as written), since
LicenseID cannot know which spelling the document that defines the reference
uses. Each is still a valid identifier.

## Reproduce

Each example was run as:

```python
from licenseid import resolve

r = resolve("mit or isc")
r["expression"], [s["kind"] for s in r["steps"]]
# ('ISC OR MIT', ['id_case', 'id_case', 'operator_case', 'reorder'])
```

With no `db`, `resolve()` reads the database at the default path or the List
in the wheel, whichever is newer (an editable install ships none); with
`db`, that database. The outputs above do not depend on the List version,
except that `plus_to_or_later` needs the `-or-later` ID to be listed.

[mixed-case]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_compound_limits.py#L26

<!-- Line links at the commit this page describes -->

[exprcanon-l120]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L120
[exprcanon-l128]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L128
[exprcanon-l208]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L208
[exprcanon-l248]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L248
[exprcanon-l298]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L298
[exprcanon-l309]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L309
[exprcanon-l348]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L348
[exprcanon-l364]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L364
[exprcanon-l377]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L377
[exprcanon-l396]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L396
[exprcanon-l413]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L413
[exprcanon-l418]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L418
[exprcanon-l73]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L73
[exprcanon-l97]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprcanon.py#L97
[exprparse-l38]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprparse.py#L38
[exprtokens-l180]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprtokens.py#L180
[exprtokens-l50]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/exprtokens.py#L50
[idnormalize-l186]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/idnormalize.py#L186
[idnormalize-l251]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/idnormalize.py#L251
[resolvecompound-l112]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvecompound.py#L112
[resolvecompound-l332]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvecompound.py#L332
[resolvecompound-l424]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolvecompound.py#L424
[resolveleaf-l160]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolveleaf.py#L160
[resolver-l240]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L240
[resolver-l439]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L439
[resolver-l450]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L450
[resolver-l482]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L482
[resolver-l498]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/src/licenseid/resolver.py#L498
[test-cli-resolve-l108]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_cli_resolve.py#L108
[test-exprcanon-l112]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L112
[test-exprcanon-l126]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L126
[test-exprcanon-l134]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L134
[test-exprcanon-l157]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L157
[test-exprcanon-l158]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L158
[test-exprcanon-l159]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L159
[test-exprcanon-l163]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L163
[test-exprcanon-l173]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L173
[test-exprcanon-l179]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L179
[test-exprcanon-l51]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L51
[test-exprcanon-l75]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L75
[test-exprcanon-l81]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_exprcanon.py#L81
[test-readers-items-l237]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_readers_items.py#L237
[test-resolver-compounds-generated-l191]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_compounds_generated.py#L191
[test-resolver-compounds-l125]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_compounds.py#L125
[test-resolver-compounds-l148]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_compounds.py#L148
[test-resolver-compounds-l160]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_compounds.py#L160
[test-resolver-end-marks-l72]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_end_marks.py#L72
[test-resolver-quotes-l138]: https://github.com/bact/licenseid/blob/a6f9921d8dd87fc7f74289a40382371ae67cade4/tests/test_resolver_quotes.py#L138
