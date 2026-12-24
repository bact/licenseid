---
Created: 2026-11-09
Last-Modified: 2026-12-24
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Output formats

What the commands print: the default expression, the record of `-v`, JSON
Lines, the word diff, how to read them in a shell, and the format of errors
and warnings. The commands and options are in [cli.md](cli.md).

## Default and verbose text

Default (Unix-friendly): `detect` and `resolve` print the SPDX expression
alone, one line per result, best first, and an empty line when there is
none:

```console
$ licenseid detect --top 1 LICENSE
Apache-2.0
```

With `-v` (`--verbose`), one record per result per line, best first. A
file that holds one licence text whole has no look-alike of it among its
results unless the file names one (`ECL-2.0` and `Pixar` are near copies
of this text, and this file names neither):

<!-- docs-example: run: licenseid detect -v LICENSE; head -->

<!-- markdownlint-disable MD013 -->

```text
EXPRESSION=Apache-2.0	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=	REASON=	EXCEPTIONS=	TEXTS=Apache-2.0
```

<!-- markdownlint-enable MD013 -->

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
| `EXCEPTIONS` | The licence exceptions whose whole text the input holds. |
| `TEXTS` | The licences whose whole text the input holds. |

[Which field to read](#which-field-to-read) says which of them answers which
question.

### The line and its escapes

One tab separates the fields; a key ends at the first `=`. Read them with
`cut -f` or `awk -F'\t'`. A value is written as it is, except a tab, a
carriage return, a line feed and a backslash, written `\t`, `\r`, `\n` and
`\\`, and a character the locale of standard output cannot encode,
written `\xHH`, `\uHHHH` or `\UHHHHHHHH`. `--json` is UTF-8 on every
locale.

### `EXPRESSION` and `METHOD`

`EXPRESSION` is the answer: a licence ID or an expression for `detect`
(a tag, a field, or a whole input `resolve()` reads, in its order; a
variant `--variant` chose, in the detector's).

`METHOD` is how the answer was found: `tag` (an `SPDX-License-Identifier`
tag), `field` (a manifest's `license` field), `id` (a licence ID or an
expression), `name` (a licence name) or `text` (the licence text).

### `EXACT`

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

### `SCORE`

`SCORE` is 0 to 1, capped in the output, and `--threshold` reads it. It
ranks the results; it is not a measure of how well the input fits the
licence. Several results can score 1: the order tells them apart, and
`EXACT` tells an exact one from a close one.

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

### `SIMILARITY`

`SIMILARITY` is 0 to 1: how alike the input and the text it was compared
with are, by RapidFuzz. That text is the whole licence text, or its core
(the text without its optional parts, such as an appendix) when the core is
the closer one. For a fragment (a `COVERAGE` under 0.8) it is the
best-aligned part of the text; a very long fragment is compared with the
whole text.

A `not`, `except`, `unless` or `irrevocable` that only one side holds costs
a text 5% when its similarity is above 0.9 and below 1. A name's
`SIMILARITY` is how alike the names are; it is not scaled for a short
input.

### `COVERAGE`

`COVERAGE` is 0 to 1, capped in the output: the input's words over the
words of the text it was compared with (the whole text, or the core when
the core won).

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

`SIMILARITY` and `COVERAGE` are empty (JSON `null`) where nothing was
measured: a tag, a field, an ID or a name `resolve()` reads has neither,
and a name the lookup of names matches has no coverage.

### `VARIANT_STATED`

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

### `SAME_TEXT`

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

### `REASON`

`REASON` (JSON `reason`) is empty (JSON `null`) on an answer. On the record
of no answer it is never empty, and `EXCEPTIONS` and `TEXTS` are the only
other fields that may hold a value. Its values:

- `below threshold`: a candidate was found, but none scored `--threshold`.
- `not exact`: `--exact` removed every result; the threshold is read first.
- `several texts`: no result at all, and the input holds a licence text
  beside another licence. The top result was a text match whose text is not
  the first text in the file; or the one text found is another licence's (an
  Apache-2.0 notice, then the BSD-3-Clause text); or every candidate was
  held back, because none of the texts found was a candidate or because the
  text stands beside another licence's notice, a choice of licences, or a
  GNU grant whose words after its version no reader reads ("version 3 or
  greater"), so `TEXTS` may name one text only.
- `exception text`: no result at all, and the first licence text found in
  the input has the whole text of an exception right beside it, before or
  after, with at most 10 words between them, such as a heading. The file
  grants that licence with the exception, which a text match alone would
  leave out. It is read before `several texts`, which it may hide.
- `no match`: nothing was a candidate. No List text shares enough runs of
  three words with the input, and no heading, title or hint named a
  licence; a `WARNING` on standard error may say why, such as `too few
  words for text`.
- `several licenses fit`: the input is a fragment, such as a warranty
  paragraph, that the texts of two licences or more hold equally well, and
  it names none of them, or several; look for the licence's title or the
  rest of its text.

It names no licence, as an ID in a record of no answer invites a guess; to
see the nearest candidate run `licenseid detect --threshold 0 --top 1 -v`
(under `several texts` there is none: read `TEXTS`; under `several licenses
fit` there is none either).

The API `detect()` returns an empty list and has no such field. The key is
a field of a `detect` line, never its kind: a line starting with `REASON=`
is a refusal of `resolve`.

### `EXCEPTIONS`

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
text`): a file of the Apache License 2.0 text followed by the LLVM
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

### `TEXTS`

`TEXTS` (JSON `texts`, a list of strings; the last field) lists the List
IDs whose whole licence text, or its core (the text without its optional
parts), the input holds, one per text, in the order the input first gives
each, separated by one space in the record. The same list is on every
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

The API options `exclude` and `hint` leave the search and the texts it
finds as they are, but they change the answer: its own name follows it, its
group wins a tie between two groups of equal fit (so, rarely, another
answer gives another tie), and they can make the top result not a text
match, so that `TEXTS` is empty. `only_spdx` and `only_common` do not touch
it.

### More records

A record of no answer, then two licences that share one text:

<!-- markdownlint-disable MD013 -->

```text
$ licenseid detect -v --text "lorem ipsum dolor sit amet consectetur elit"
EXPRESSION=	METHOD=	EXACT=	SCORE=	SIMILARITY=	COVERAGE=	VARIANT_STATED=	SAME_TEXT=	REASON=no match	EXCEPTIONS=	TEXTS=
```

<!-- markdownlint-enable MD013 -->

<!-- docs-example: file: MPL-2.0 -->

<!-- markdownlint-disable MD013 -->

```text
$ licenseid detect -v --top 2 LICENSE
EXPRESSION=MPL-2.0	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=MPL-2.0-no-copyleft-exception	REASON=	EXCEPTIONS=	TEXTS=MPL-2.0
EXPRESSION=MPL-2.0-no-copyleft-exception	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=MPL-2.0	REASON=	EXCEPTIONS=	TEXTS=MPL-2.0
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

A caller that declares one licence for a file can use this rule: declare
`EXPRESSION` when `METHOD` is not `text`, or when `TEXTS` is exactly
`EXPRESSION`. Otherwise read `TEXTS`:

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

## JSON

JSON (the full record, with or without `-v`):

```bash
licenseid detect LICENSE.txt --json
```

Example output, in JSON Lines: one object per result per line, in the
JSON Canonicalization Scheme (RFC 8785), so equal results print equal bytes
(`jq -s .` makes an array of them):

<!-- docs-example: run: licenseid detect --json LICENSE.txt; head -->

<!-- markdownlint-disable MD013 -->

```json
{"coverage":1,"exact":true,"exceptions":null,"expression":"Apache-2.0","is_fsf_libre":true,"is_osi_approved":true,"is_spdx":true,"lists":[{"id":"spdx-license-list","id_authority":true,"license":"CC0-1.0","name":"SPDX License List","provides":["deprecation","ids","names","texts"],"source":"database","url":"https://github.com/spdx/license-list-data/releases/tag/v3.29.0","version":"3.29.0"}],"method":"text","reason":null,"same_text":null,"score":1,"similarity":1,"texts":["Apache-2.0"],"variant_stated":null}
```

<!-- markdownlint-enable MD013 -->

## Word diff

Diff (visual comparison), here of an Apache-2.0 file with its copyright
line filled in:

```bash
licenseid detect -v LICENSE --diff --top 1
```

Example output (a diff is shown for the top result when it was matched as
text, is not exact and its words differ from the text's, with or without
`-v`; `--diff` with `--json` is a usage error, exit 2). The
results go to standard output and the diff to standard error, so
`2>/dev/null` keeps only the results. Here with `-v`:

<!-- docs-example: run: licenseid detect -v LICENSE --diff --top 1; head;
filled: 2024 Jane Doe -->

<!-- markdownlint-disable MD013 -->

```diff
EXPRESSION=Apache-2.0	METHOD=text	EXACT=false	SCORE=1.0000	SIMILARITY=0.9978	COVERAGE=0.9987	VARIANT_STATED=	SAME_TEXT=	REASON=	EXCEPTIONS=	TEXTS=Apache-2.0

WORD DIFF:
--- DATABASE
+++ INPUT
@@ -1502,11 +1502,9 @@
 party
 archives
 copyright
-yyyy
-name
-of
-copyright
-holder
+2024
+jane
+doe
 licensed
 under
 the
```

<!-- markdownlint-enable MD013 -->

## Reading the output

Every command prints its result in one pattern, so one reader serves them
all:

- One record per line, `KEY=VALUE` fields with an uppercase key, one tab
  between fields, and `\t`, `\r`, `\n` and `\\` for a tab, a line break
  or a backslash inside a value.
- The first key of a line names its kind: `EXPRESSION` the answer, `STEP` a
  step of `resolve`, `REASON` a refusal, `OPERAND` a licence of a value
  that names several without an operator, `LIST` the list `update` read,
  `STATUS` what `clear-cache` did.
- The answer is the first line. A command with no answer still prints its
  record: `detect` on exit 1 prints `EXPRESSION=` and the other keys with
  nothing after the `=`, but `REASON=` with why (`no match`), `EXCEPTIONS`
  and `TEXTS`;
  `resolve` prints `EXPRESSION=`, `CATEGORY=unresolved` and `TRUST=none`,
  then a `REASON` line; an `is-*` command its keys with nothing after the
  `=`.
- From the first stable release on, fields are only appended to a line,
  never removed, renamed or moved; until then a field may also be inserted
  (`EXCEPTIONS`, before `TEXTS`). Read a field by its key, not its place.
- `--json` prints the same record as one RFC 8785 JSON object per line,
  with every text key in lower case (`EXPRESSION` is `expression`).
  `null` means nothing: where the text line has an empty value, and in a
  key JSON adds that holds nothing. JSON may hold more than the text line:
  `detect --json` adds the flags and the `lists` of each result, and
  `resolve --json` prints the whole result as one object, its keys mapped to
  its text lines in [resolve.md](resolve.md).

This is the output of `-v` and `--json`. The only exceptions are the
default output of `detect` and `resolve` (the expression alone, one per
line), `--version` (`-V`) and `--help`.

```bash
# The answer alone, by default
licenseid detect --top 1 LICENSE.txt                  # Apache-2.0

# The second field of the line, its value after the "="
licenseid is-osi MIT | cut -f2 | cut -d= -f2-          # true

# The answer: the first field of the line whose first key is EXPRESSION
# (an OPERAND= line, as for a refused list, also holds EXPRESSION=)
licenseid resolve -v "GPLv2+ or MIT" | awk -F'\t' '
  $1 ~ /^EXPRESSION=/ { print substr($1, length("EXPRESSION=") + 1); exit }'

# The same with jq
licenseid detect --json LICENSE | jq -r .expression
licenseid resolve --json "GPLv2+" |
  jq -r '(.steps + .expansions)[] | select(.applied) | .kind'
licenseid update --json | jq -r '"\(.status) \(.version)"'
```

## Errors and warnings

Errors and warnings go to standard error, one per line, in a fixed format:

<!-- docs-example: skip: the grammar of a line, not a line -->

```text
LEVEL: SUBJECT: CONDITION[: DETAIL][; ACTION]
```

For example:

<!-- docs-example: skip: failures, pinned by tests/test_cli_errors.py,
tests/test_cli_usage.py and tests/test_spdx_source.py -->

<!-- markdownlint-disable MD013 -->

```text
ERROR: database: not found: /tmp/x.db; run 'licenseid update', or offline 'licenseid update --source packaged'
ERROR: option: not found: --jsn; did you mean --json
WARNING: popularity.csv: download failed: ConnectionError: x; using stale cache
```

<!-- markdownlint-enable MD013 -->

`LEVEL` is `ERROR` (the command fails) or `WARNING` (it continues).
`SUBJECT` is the thing affected, such as `database`, `directory`, `input`
or a cache file name, so `cut -d: -f1-3` gives the level, subject and condition.
