---
Created: 2026-12-24
Last-Modified: 2027-01-02
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The record of `detect`

Each field of the record that `licenseid detect -v` prints, of its JSON and
of a result of `detect()`: what it says, when it is empty, and which field
answers which question. The formats themselves (the line, JSON, the word
diff, errors) are in [output.md](output.md).

## The fields

The fields of a record, in their order (in JSON each key is in lower case):

| Key | What it says |
| :--- | :--- |
| `EXPRESSION` | The answer: a licence ID or an expression. |
| `METHOD` | How the answer was found. |
| `EXACT` | Whether it was found exactly. |
| `SCORE` | The rank of the result, 0 to 1; `--threshold` reads it. |
| `SIMILARITY` | How alike the input and the licence text are, 0 to 1. |
| `COVERAGE` | The input's length over the text's, 0 to 1. |
| `VARIANT_STATED` | Whether the input says `-only` or `-or-later`. |
| `SAME_TEXT` | The other List IDs that have the answer's text. |
| `REASON` | Why there is no answer. |
| `CLAUSES` | The clauses added to a licence whose whole text the input holds. |
| `EXCEPTIONS` | The licence exceptions whose whole text the input holds. |
| `TEXTS` | The licences whose whole text the input holds. |

[Which field to read](#which-field-to-read) says which of them answers which
question.

## `EXPRESSION` and `METHOD`

`EXPRESSION` is the answer: a licence ID or an expression for `detect`
(a tag, a field, or a whole input `resolve()` reads, in its order; a
variant `--variant` chose, in the detector's).

`METHOD` is how the answer was found: `tag` (an `SPDX-License-Identifier` tag),
`field` (a manifest's `license` field), `id` (a licence ID or an expression),
`name` (a licence name) or `text` (the licence text, or a [stated
choice](choice-statements.md) of licences).

## `EXACT`

`EXACT` is `true` when the answer was found exactly:

- declared (a tag, a field or an ID);
- a whole input `resolve()` reads where a list defines the reading (a
  listed name, a trove classifier, a licence URL, a title or alias of the
  lists LicenseID keeps);
- a licence name spelt out in full (for a name a deprecated licence shares
  with its successor, only the successor);
- the whole input equal to the licence text as the SPDX License List writes
  it, after case, punctuation and white space are normalised.

A bare `GPL-2.0` kept as written is exact. A variant LicenseID chose is
not: the `-only` or `-or-later` of a text or a name, as the two have the
same text (so `--exact` gives none for the GPL), and `GPL-2.0` read as
`GPL-2.0-only` by `--variant only`.

A filled-in copyright line or an added title makes a text not exact, as
does a name that only shares the words of the input. A value that a rewrite
rule read (`Apache License, Version 2.0`, `Apache 2`, `GPL2` as `GPL-2.0`)
is not exact, except IDs joined by a slash (`MIT/Apache-2.0`): the `EXACT`
column of [the category table](resolve.md#steps-and-categories) has the
details. `--exact` keeps only the exact results.

## `SCORE`

`SCORE` is 0 to 1, capped in the output, and `--threshold` reads it. It ranks
the results; it is not a measure of how well the input fits the licence.
Several results can score 1: the order tells them apart, and `EXACT` tells an
exact one from a close one. A [stated choice](choice-statements.md) has a fixed
score, 0.9 or 0.92; the rest of this section is for one licence.

For a text it starts from `SIMILARITY`, scaled down for a short input (a
Latin text under 40 characters; a wide character, such as Han or kana,
counts two). It then takes:

- a penalty of up to 0.01 for a `COVERAGE` from 0.5 to 0.8;
- a bonus of 0.005 for a `COVERAGE` from 0.95 to 1.05;
- a bonus of up to 0.05 for a phrase that few licences share;
- last, after the marker's floor below, with `--pop` a bonus of 0.0001 for
  each power of ten of the licence's popularity.

A marker of confidence 0.85 or more adds to the score, and a short, mixed
or structural one (a notice, a heading) sets it to at least 0.95 of its
confidence. So a short notice or a pointer can score 1 with a `SIMILARITY`
well below 1. That floor does not hold where the input is longer than that
licence's text (a coverage above 1.05 before the cap) and holds whole
licence texts other than it: a notice in a file of several licence texts
does not answer for the file, and a licence whose text is not among those
found gets no result.

A text that `TEXTS` names first has a floor too: where the top result is
that text, its score is at least the fit of the part of the input that
holds it (0.95 to 1). So a licence file that holds more than its own text
(the MIT text, then a second grant) answers that text with a `SIMILARITY`
well below 1. The text need not start the input. There is no floor where
another licence text shares more than 1.1 times as many runs of three words
with the input as the text found, or where the input names another licence
(a notice, or a licence field such as `License: Apache 2.0`, also one whose
value cannot be read): [how it works](how-it-works.md#first-text). The
licences of one text keep their order under that floor.

## `SIMILARITY`

`SIMILARITY` is 0 to 1: how alike the input and the text it was compared
with are, by RapidFuzz. That text is the whole licence text, or, when
closer, the text without its optional parts (such as an appendix): all
of them (the core), or the longer ones the input leaves out. For a
fragment (a `COVERAGE` under 0.8) it is the best-aligned part of the
text; a very long fragment is compared with the whole text.

A `not`, `except`, `unless` or `irrevocable` that only one side holds costs
a text 5% when its similarity is above 0.9 and below 1. A name's
`SIMILARITY` is how alike the names are; it is not scaled for a short
input.

## `COVERAGE`

`COVERAGE` is 0 to 1, capped in the output: the input's words over the
words of the text it was compared with (the whole text, or the one without
optional parts when that one won).

- Below 0.8 the input is shorter than the text: a fragment, such as a
  copyright notice, a header or a cut file.
- From 0.95 the input is about as long as the whole licence text, or
  longer: an input longer than the text reads 1, however long it is and
  whatever it holds (a second licence text, or a notice in a long README).

So a `COVERAGE` of 1 alone is no whole text: `TEXTS` names the licence
texts a file holds, and `EXACT` says that the input is one text and nothing
more. A licence text inside a long file can read `SCORE=1.0000` and
`COVERAGE=1.0000`, as a verbatim file with its holder line does: of the
numbers only `SIMILARITY`, low for the first and near 1 for the second,
tells them apart.

The ranking reads the value before the cap: the bonus and the limit of a
marker's floor, both up to 1.05, are counted there.

`SIMILARITY` and `COVERAGE` are empty (JSON `null`) where nothing was measured:
a tag, a field, an ID, a name `resolve()` reads or a stated choice of licences
has neither, and a name the lookup of names matches has no coverage.

## `VARIANT_STATED`

`VARIANT_STATED` (JSON `variant_stated`) says whether the input states
which variant of a licence is meant, where it has an `-only` and an
`-or-later` form:

- `true` when words (`GPL-2.0 or later`), a "+" or an `-only` /
  `-or-later` ID state it;
- `false` for a guess (an `-only` chosen for a text, or by `--variant`) or
  a bare ID kept as written (`GPL-2.0`,
  `GPL-2.0-with-classpath-exception`);
- empty (JSON `null`) when no licence of the answer has a variant (`MIT`).

Of a compound it is empty when no operand has a variant, `false` when any
operand is `false` (`MIT OR GPL-2.0` is `GPL-2.0 OR MIT`, `false`), else
`true`. A script tells a guessed `-only` from a stated one without reading
standard error. The `is-*` commands have no such field: they answer a flag,
not a variant.

## `SAME_TEXT`

`SAME_TEXT` (JSON `same_text`) lists the other List IDs whose text is
identical to the answer's after normalisation, sorted, separated by one
space in the record (a list of strings in JSON). Some licences share one
text, so the text alone cannot choose between them: the text of `MPL-2.0`
is also the text of `MPL-2.0-no-copyleft-exception`, and both are exact.

It names the answer's twins, never the answer itself, and stays right when
LicenseID chose between `-only` and `-or-later` for the text. It is empty
(JSON `null`) when no other licence has that text, for any `METHOD` but
`text` (a tag, a field, an ID and a name say nothing of a text), and for a
compound answer. The `is-*` commands have no such field.

## `REASON`

`REASON` (JSON `reason`) is empty (JSON `null`) on an answer. On the record
of no answer it is never empty, and `CLAUSES`, `EXCEPTIONS` and `TEXTS` are
the only other fields that may hold a value. Its values:

- `below threshold`: a candidate was found, but none scored `--threshold`.
- `not exact`: `--exact` removed every result; the threshold is read first.
- `several texts`: no result at all, and the input holds a licence text
  beside another licence. The top result was a text match whose text is not
  the first text in the file; or it is one licence but the one whole text
  found is another's (python-dateutil's licence text on standard input;
  under its file name `LICENSE` it is `below threshold`); or every candidate
  was held back, because none of the texts found was a candidate or because
  the text stands beside another licence's notice, a choice of licences, or a
  GNU grant whose words after its version no reader reads ("version 3 or
  greater"), so `TEXTS` may name one text only. A long file with a licence text
  and the tags of bundled parts gives it too.
- `exception text`: no result at all, and the first licence text found in
  the input has the whole text of an exception right beside it, before or
  after, with at most 10 words between them, such as a heading. The file
  grants that licence with the exception, which a text match alone would
  leave out. It is read before `several texts`, which it may hide.
- `added clause`: no result at all, and the input names the [Commons
  Clause](https://commonsclause.com/), which takes away the right to sell. No
  licence it holds stands alone. `TEXTS` has the licence texts found, and
  `CLAUSES` the clause if its whole text is there. It is read first of these.
- `no match`: nothing was a candidate. No List text shares enough runs of three
  words with the input, and no heading, title or hint named a licence; or the
  input names one only to [deny it](how-it-works.md#a-licence-the-text-denies),
  or offers a [choice](choice-statements.md) with a name LicenseID cannot read,
  or it is a long file whose
  [tags](how-it-works.md#spdx-expressions) are of bundled parts.
  A `WARNING` on standard error may say why, such as `too few words for text`.
- `several licenses fit`: the input is a fragment, such as a warranty
  paragraph, that the texts of two licences or more hold equally well, and
  it names none of them, or several; look for the licence's title or the
  rest of its text.

It names no licence, as an ID in a record of no answer invites a guess; to see
the nearest candidate run `licenseid detect --threshold 0 --top 1 -v` (only
`below threshold` and `not exact` have one; under `several texts`,
`exception text` and `added clause` read `TEXTS`).

The API `detect()` returns an empty list and has no such field. The key is
a field of a `detect` line, never its kind: a line starting with `REASON=`
is a refusal of `resolve`.

## `CLAUSES`

`CLAUSES` (JSON `clauses`, a list of strings) lists the known clauses added to
a licence whose whole text the input holds. There is one: `Commons-Clause-1.0`,
the [Commons Clause](https://commonsclause.com/), which takes away the right to
sell. The name is LicenseID's own, as SPDX has none: do not write it in an SPDX
expression.

Every word of its text must be there, from "Without limiting other conditions"
to its end; the sentence before, which may name the licensor, and a heading may
differ. A name alone ("MIT with Commons Clause"), a part or a changed wording
leaves it empty. So `CLAUSES` says more than `REASON=added clause`, which any
name of the clause gives.

It is a fact about the input. Most often it stands on a record of no answer; an
answer has it where a tag or a field declares a licence beside the clause. That
licence is printed as declared: it does not cover the clause. In Python,
[`licenseid.clauses()`][clauses-function] gives it with an answer or without.

[clauses-function]: python-api.md#the-texts-exceptions-and-clauses-an-input-holds

## `EXCEPTIONS`

`EXCEPTIONS` (JSON `exceptions`, a list of strings) lists the licence
exceptions whose whole text the input holds, in the order the input first
gives each, separated by one space in the record: numpy's `LICENSE.txt`
gives `EXCEPTIONS=GCC-exception-3.1` beside its `TEXTS`. The same list is
on every `--top` line and on the record of no answer. Each ID is the
List's, a deprecated one too (`Nokia-Qt-exception-1.1`). The IDs are
printed by `-v`, `--json` and the API, as `TEXTS` is.

It is a fact about the input: an answer never joins an exception it lists,
and a declared value keeps its own `WITH`. A text answer whose licence text
has an exception text right beside it is no answer (`REASON=exception
text`; `[]` in the API): a file of the Apache License 2.0 text followed by the LLVM
exception gives no answer, with `EXCEPTIONS=LLVM-exception` and
`TEXTS=Apache-2.0`. An exception text elsewhere in the file leaves the
answer as it is.

An exception text inside a longer one the input also holds is not listed
(`Autoconf-exception-generic` inside `Autoconf-exception-generic-3.0`);
exceptions that share one text are all listed.

It is empty (JSON `null`) when no exception text is found, for a declared
`--id`, when the input has under 40 words, and when the input is too large
to search (no partial list). An exception text under 40 words is never
listed, even as the whole input (`GNOME-examples-exception`,
`GStreamer-exception-2005`).

## `TEXTS`

`TEXTS` (JSON `texts`, a list of strings; the last field) lists the List
IDs whose whole licence text, or that text without some or all of its
optional parts, the input holds, one per text, in the order the input first
gives each, separated by one space in the record. The same list is on every
`--top` line.

What counts as a whole text:

- A copy that writes its own words where the template lets the text vary
  (the copyright holder, a project's name) is named: those parts are not
  compared (SPDX matching guidelines B.3.3), as long as each matches the
  template's pattern.
- A List text under 40 words is listed only when it is the whole input (an
  exact answer, whatever its length).
- A text of an exception (the GCC exception) is never listed here:
  `EXCEPTIONS` lists it.
- A notice or a pointer, such as Apache's "Licensed under the Apache
  License" header, is not a whole text: `TEXTS` does not hold the answer,
  and `COVERAGE` is under 0.8 where the input is the notice alone.
- A text that is a close look-alike of another (two BSD-3-Clause variants
  that differ in a few words) is named only when no other text fits the
  same part about as well; else the part names nothing.

A file with several licence texts names each: `MIT Python-2.0.1
BSD-2-Clause` for mypy's `LICENSE`, whose own MIT text comes first. An
exact answer gives the answer alone.

In a file of the texts of two licences or more, a text answer stands only
when its text is the first one found (by habit a licence file gives the
project's own text first, then the bundled ones); otherwise there is no
answer (`REASON=several texts`), unless the input states a choice of them
(`ISC OR MIT`). numpy's `LICENSE.txt`, its BSD-3-Clause text and then the
texts of bundled runtime libraries, has no answer: its best match is the
GPL-3.0 text, which is not the first.

The search runs for every output, so every output gives the same answer;
the IDs are printed by `-v`, `--json` and the API (not by the `is-*`
commands, the `is_*()` functions, or `detect` without `-v` or `--json`).

A record of no answer lists the texts the input holds too: those of the top
candidate (`below threshold`), else of the whole input, each group by the
name `--variant` gives it (a file of the MIT, BSD-3-Clause and Zlib texts
gives `REASON=several texts`, `TEXTS=MIT BSD-3-Clause Zlib`, exit 1).

It is empty (JSON `null`) when no text was found, when the top result is
not a text match, when the input has under 40 words (a Han or kana
character counts as one word) and its answer is not exact, and when the
input is too large to search (the search is bounded by counts, and past one
it gives no list, never a partial one).

The answer's own text shows as the ID of `EXPRESSION`; any other text is
named as `detect` names a text whose variant is not stated under
`--variant`: `-or-later` under `or-later`, else `-only`; a group of
licences with the same text and neither form shows its shortest ID.

The API options `exclude` and `hint` leave the search and the texts it finds as
they are, but they change the answer: its own name follows it, its group wins a
tie between two groups of equal fit (so, rarely, another answer gives another
tie), and they can make the top result not a text match, so that `TEXTS` is
empty. `only_common` can change the name of a text that several IDs share (the
GFDL texts).

## More records

A record of no answer, then two licences that share one text:

<!-- markdownlint-disable MD013 -->

```text
$ licenseid detect -v --text "lorem ipsum dolor sit amet consectetur elit"
EXPRESSION=	METHOD=	EXACT=	SCORE=	SIMILARITY=	COVERAGE=	VARIANT_STATED=	SAME_TEXT=	REASON=no match	CLAUSES=	EXCEPTIONS=	TEXTS=
```

<!-- markdownlint-enable MD013 -->

<!-- docs-example: file: MPL-2.0 -->

<!-- markdownlint-disable MD013 -->

```text
$ licenseid detect -v --top 2 LICENSE
EXPRESSION=MPL-2.0	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=MPL-2.0-no-copyleft-exception	REASON=	CLAUSES=	EXCEPTIONS=	TEXTS=MPL-2.0
EXPRESSION=MPL-2.0-no-copyleft-exception	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=MPL-2.0	REASON=	CLAUSES=	EXCEPTIONS=	TEXTS=MPL-2.0
```

<!-- markdownlint-enable MD013 -->

## Which field to read

- Is there an answer? The exit code (0, or 1 for none). `--threshold` is read
  on `SCORE`, which only ranks the results.
- How well does it fit? `SIMILARITY`, from 0 to 1.
- Shorter than the text? `COVERAGE`: under 0.8 a fragment, such as a notice
  or a pointer alone; from 0.95 an input about as long as the text, or
  longer (the value is capped at 1). A long input need not hold the text.
- Which whole texts does the file hold? `TEXTS`.
- Which licence exceptions does it hold? `EXCEPTIONS`.
- Does it hold a clause that restricts the licence? `CLAUSES`, and
  `REASON=added clause` where the clause is only named.

A caller that declares one licence for a file can use this rule. In Python,
first drop a result with a `score` under 0.85, as the command does. Declare
`EXPRESSION` when `METHOD` is not `text`, when `TEXTS` is exactly `EXPRESSION`,
or when `EXPRESSION` is a choice (`ISC OR MIT`), which the input states.
Otherwise read `TEXTS`:

- empty, with `COVERAGE` under 0.8: a notice or a pointer, not a text;
- empty, with `COVERAGE` about 1: a whole text that `TEXTS` could
  not confirm (a look-alike was too close, or the wording differs from the
  List's), or a notice or a pointer inside a longer file;
- one ID other than `EXPRESSION`: the answer is in doubt;
- one ID and no `EXPRESSION` (`REASON=several texts`): the text stands
  beside another licence's notice, or a notice that offers a choice; read
  the notice;
- several IDs: the file holds several texts. With an answer, its text is the
  first ID, the text the file gives first, by habit the project's own; the
  others are bundled. Its `SIMILARITY` is then low, as it is measured on the
  whole file: read `TEXTS`, not `SIMILARITY`, for whether the text is whole.
  Without one (`REASON=several texts`), the first ID is still the text the
  file gives first, but not always the project's: a file may start with a
  vendored licence, or with terms that are no List text. Prefer the licence
  the package states (its metadata) when `TEXTS` holds it, and do not take
  the first ID of a file named `NOTICE` or of a list of third-party licences.

Record `TEXTS` as the licences found in the file, each on its own (SPDX 2.3
"License information in file", section 8.6; in SPDX 3 one
`hasDeclaredLicense` relationship to each), never joined with `AND`: an `AND`
of them is a concluded licence, which needs what LicenseID cannot see (texts
that are alternatives, exceptions, licences that are no whole text). Record
`EXCEPTIONS` beside them the same way, never joined to a licence with
`WITH`: neither the List nor the file says which licence an exception
amends.

Under `below threshold` the nearest candidate is not named on
purpose: no answer beats a doubtful guess. `licenseid detect --threshold 0
--top 1 -v` shows it.
