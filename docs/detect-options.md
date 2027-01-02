---
Created: 2026-12-24
Last-Modified: 2026-12-31
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The options of `detect()`

The keyword options of `licenseid.detect()` and `LicenseDetector.detect()`:
what each acts on, what a filter drops and what a hint costs. The call and
its result are in [the Python API](python-api.md).

## The options and their types

`detect()` takes the keyword options `enable_popularity`, `exclude`,
`hint`, `only_common`, `only_spdx` and `variant`, and raises
`licenseid.InvalidInputError` for any other, such as a mistyped name. A
flag must be a `bool`, and `exclude` and `hint` a list, tuple, set or
frozenset of `str`: any other value raises `TypeError` (a bare `"MIT"`, a
dict, a generator). Every call checks them. All but `variant` (below) act
only where licence text is matched: `exclude`,
`only_common` and `only_spdx` drop candidates, `hint` adds candidates (and
those three drop them too; a hinted licence not among the texts of a file of
several licences is dropped where a marker's floor is taken back), and
`enable_popularity` lets popularity nudge the score of every candidate
whose text is scored (not a short text's name or ID hit); a tie of scores
still goes by ID. The CLI has no option for
`exclude`, `hint`, `only_common` or `only_spdx`.

## What the options act on

So these have no effect on a declaration, an input answered whole: an
explicit `license_id`, a value `resolve()` reads (an ID, a name, an
expression, a licence URL), an `SPDX-License-Identifier` tag, a manifest's
`license` field, or a text under 10 words with no answer. A text with an
`SPDX-License-Identifier: MIT` tag and a GPL body answers MIT, whatever
`exclude` says. They act on free text: the candidates of the word search, and
what a title or a version phrase names. So
`exclude=["MIT"]` removes MIT from the answers for the MIT License text with
its title. Where a filter removes the name a short text holds, only a
licence text that holds the words as written can answer: a sentence naming
that licence gives no answer rather than a near one. A text that
quotes the sentence is a tie, as above: with `Apache-2.0` excluded, the first
sentence of its file header answers `FSL-1.1-ALv2`, whose text holds it.

A text under 30 words that is no declaration, but names a licence ("released
under the terms of the MIT License"), is free text: the filters drop that
name hit too. With `only_common=True`, "licensed under the JSON License" gives
no answer. With no options, `detect()` and `resolve()` agree on a short
value (not on the List name of a deprecated ID, which `detect()` does not
read as that ID), and a name hit that `resolve()` read is never dropped. An ID
with its grant is not dropped either, in a sentence too: "licensed under
AGPL-1.0 or later" answers with `only_common=True`. `resolve()` has none of
these options, so with one `detect()` may answer differently from it on
purpose.

After a filter, short prose answers no name that scores under the name dropped:
a near name is not the name the input holds. `exclude=["GPL-2.0-only"]` on
"licensed under the GNU General Public License v2.0 only" answers no name (not
`GPL-1.0-only`), and from 10 words on (`v2.0` counts as two) the word search
reads the rest. A text under 10 words with nothing left answers `[]` and warns
`too few words for text`; a longer one gives `[]` with no warning, so an empty
answer under a filter does not say that the text names no licence. A text under
10 words never uses `hint`, nor does one under 30 words that a name answers: the
lookup of names and IDs adds no candidates.

## Deprecated IDs in `exclude` and `hint`

`exclude` and `hint` compare IDs in any ASCII case (`"mit"` is MIT). A bare
deprecated ID, such as `GPL-2.0` or `AGPL-1.0`, is ambiguous: it stands for
both of its twins (`GPL-2.0-only` and `GPL-2.0-or-later`), and the call warns
`option: deprecated ID: exclude GPL-2.0; using GPL-2.0-only,
GPL-2.0-or-later` (`hint` likewise; once for each ID). A deprecated ID with a
"+", such as `GPL-2.0+`, is its `-or-later` twin, as the List reads a "+": it
warns `option: deprecated ID: exclude GPL-2.0+; using GPL-2.0-or-later`. `hint`
adds the twins only. `exclude` also drops the deprecated forms a title can
still name: the bare ID, and `GPL-2.0+` for `-or-later`, when named or when
both twins are excluded (excluding only `GPL-2.0-only` leaves the ambiguous
bare ID). A deprecated `-with-` ID (`GPL-2.0-with-classpath-exception`) has no
twin, since its successor is an expression: it is taken as written. `exclude`
compares the whole ID, so `exclude=["GPL-2.0-only"]` does not drop the
font-exception candidate `GPL-2.0-only WITH Font-exception-2.0`; name it too.
With `variant="as-written"` a bare ID in `exclude` or `hint` is kept as
written, with no upgrade and no warning (a "+" still reads as `-or-later`);
`exclude` still drops both twins of a bare ID.

## `variant`

`variant` is a `str`, one of `"auto"` (the default), `"as-written"`, `"only"`
and `"or-later"` (another `str` raises `InvalidInputError`, `option: invalid:
variant: ...`; a value that is no `str` raises `TypeError`). Unlike the other
options it acts on every input, as `--variant` does on the command line
([cli.md](cli.md), which describes each value): `"auto"` keeps a declared value
as written (`detect(license_id="GPL-2.0")` is `GPL-2.0`, `variant_stated`
`False`, as `resolve()` gives it) and answers a licence text or name
`-or-later` first where the input grants later versions of that licence, else
`-only` first, with one `variant not stated` warning. Words that state the
variant win, with `option: overridden by input: --variant only; using
GPL-2.0-or-later` (the API names the CLI option too). The API warns for results
scoring 0.85 or more (the CLI: those it prints). `variant_stated` reads as
`VARIANT_STATED` does
([detect-record.md](detect-record.md#variant_stated)): `True` when the
input states the variant, `False` for a guess or a bare ID kept, `None` where
no licence of the answer has a variant (`MIT`). `resolve()` takes no `variant`.

## `hint`

`hint` adds each ID it finds in the database as a candidate, after the
others (the word search, a heading or title), so a hint never takes the place
of the candidate a name or heading added for the same licence. An ID given
twice, or in another
case, is added once. Every filter wins over a hint: `exclude` drops a hinted
ID, `only_common=True` drops one that is not OSI-approved, FSF-libre or high
usage, and `only_spdx` (on by default) drops one not on the SPDX License List,
so a hint for such a row adds nothing unless `only_spdx=False` is given. A
database built by `licenseid update` holds only List rows, so there
`only_spdx` drops nothing.

## What a filter drops

The filters do not drop the same candidates. All of them drop a candidate of
the word search, a hint and a name a short text holds. The word search scores
each List text by the runs of three words it shares with the input: how many,
and what share of the shorter of the two. A filter takes its licences out of
those scores, and a text that a text it took out beats on both counts is no
candidate either: it fits the input less than a text you ruled out, so it is
not the text the input holds, only a near one (on a short input any long text
has a near one). So with `exclude=["MIT"]` the MIT text answers nothing, not
`JSON`. A text beaten on one count only stays: excluding BSD-2-Clause, whose
runs a BSD-3-Clause file holds nearly all of, leaves BSD-3-Clause, which shares
more of the file. A tie stays too: one your filter has settled. A call with no
filter is not cut:

<!-- docs-example: skip: needs a database holding the whole List texts -->

```python
from licenseid import LicenseDetector

detector = LicenseDetector()
detector.detect(file_path="LICENSE")  # the MIT License text
# [{'expression': 'MIT', 'score': 1.0, 'exact': True, ...}]
detector.detect(file_path="LICENSE", exclude=["MIT"])  # []
detector.detect(file_path="LICENSE", exclude=["JSON"])
# [{'expression': 'MIT', 'score': 1.0, 'exact': True, ...}]
```

`exclude` also drops the candidates a heading, title or version reading adds;
`only_common` and `only_spdx` do not. So in a text of 30 words or more, a
heading or a sentence that names a licence can still answer it, common or not
(the JSON License text, with `only_common=True`, answers `JSON` first, exact,
with or without `hint=["JSON"]`). The bar of a filter acts on the word search
only: a hint and a heading are not cut by it.

## What a hint costs

A hinted candidate has its own text, so it ranks on its similarity to the
input, as any candidate does, for the first 50 entries of `hint` (a set in
sorted order; a bare deprecated ID counts as its two twins; an ID given
twice, with no row, or dropped by `exclude`, `only_spdx` or `only_common`
uses no place). Each costs one more text
to score: on the full List the MIT text takes 0.007 s with no hint, 0.1 s
with 10 and 0.4 s with 50 (on one laptop), about 8 ms for each hinted text.
No entry beyond the fiftieth adds to it: it is added with no text and scores
0, last (0.4 s with 200 hints, and with all of the List's IDs). A deprecated row
that has no text does too: a bare `GPL-2.0` (kept as written under
`variant="as-written"`), or a `-with-` ID such as
`GPL-2.0-with-classpath-exception`. Under the other variants a bare deprecated
ID stands for its two twins, which have text.
