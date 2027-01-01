---
Created: 2026-12-29
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Compare a text with one licence

`detect()` names the licence nearest to a text. A copy with a changed term
("shall not" for "shall") can still be near enough to be named.
`LicenseDetector.compare(text, license_id)` lists every difference in words
between a text and the SPDX text of one licence, so that you can see such a
change.

It states facts. It gives no score and no verdict: whether a difference
matters is yours to judge. It is in the Python API only, and `detect()` does
not use it.

## An example

```python
from pathlib import Path

from licenseid import LicenseDetector

text = Path("LICENSE").read_text(encoding="utf-8")  # Apache-2.0
altered = text.replace("royalty-free", "paid", 1)

detector = LicenseDetector()
detector.compare(text, "Apache-2.0")["runs"]  # []
result = detector.compare(altered, "Apache-2.0")
result["status"]  # "compared"
[(run["kind"], run["place"]) for run in result["runs"]]  # [("replaced", "inside")]
result["runs"][0]["file_text"]  # "paid"
result["runs"][0]["license_text"]  # "royalty free"
```

The `license_id` is one licence ID of the SPDX License List, in any case. An
expression, an exception or an ID that the database does not hold raises
`InvalidInputError`. A deprecated ID may have no text (`GPL-2.0` gives the
status `no text`): use `GPL-2.0-only`. The database must be of this version:
run `licenseid update` after an upgrade.

## The result

| Key | What it holds |
| - | - |
| `license_id` | the ID, as the List writes it |
| `same_text` | the other IDs with that very text (`GPL-2.0-or-later` for `GPL-2.0-only`) |
| `status` | whether the two were compared (next table) |
| `start`, `end` | where the licence stands in the text, in characters; a name at its end is part of it, so read `runs`, not only the text behind `end` |
| `runs` | the differences, in order; `[]` for none; `None` unless `status` is `compared` |

| `status` | Meaning |
| - | - |
| `compared` | `runs` holds every difference |
| `not located` | the text holds under half of the words of the terms, or changes all over it |
| `too long` | the text has over 400,000 characters or 50,000 words |
| `limit reached` | the search of a crafted or very repetitive text was stopped |
| `no text` | the database has no text of this licence |

`not located` does not mean "not altered". Only `compared` with no runs says
that the words are the same.

## A difference

Each entry of `runs` has these keys:

| Key | What it holds |
| - | - |
| `kind` | `missing`, `added`, `replaced`, `filled` (other words, or none, in a part the licence lets you replace) or `omitted`: a part the licence lets you leave out, the start or end of one, or words of the title |
| `place` | where it stands (next table) |
| `start`, `end` | its characters in the text; the same number twice where the text has no words there |
| `file_text` | what the text has there, as written |
| `file_words`, `license_text` | the words of the text and of the licence, normalised; `None` for no word |
| `copyright` | whether the words are in a copyright notice; `True` only for `filled`, `before`, `after` and words `added` inside an `optional` disclaimer behind the terms (HPND), never in HTML |
| `accepted` | for `filled`: whether the template allows these words; else `None` |
| `open` | for `filled`: whether the template allows any words there; else `None` |
| `clause` | `Commons-Clause-1.0` where words of the run belong to that clause and the text holds the whole of it ([`CLAUSES`](detect-record.md#clauses)); else `None` |

| `place` | Meaning |
| - | - |
| `inside` | in the terms of the licence |
| `optional` | in a part a copy may leave out: a title, but in some licences terms too |
| `variable` | in a part a copy may replace, such as the copyright holder |
| `before`, `after` | outside the terms |
| `unknown` | in the terms or an optional part: the database cannot say, as its stored data is damaged (`licenseid update --force` repairs it) or the licence has no usable template |

The licence's template on the SPDX License List says which parts are optional
or replaceable.

## What to look at

- A run `inside` is a changed term, or another wording of the same term.
  `compare()` cannot tell which.
- A run `inside` that is one number or letter alone (`2`, `i`) can come from a
  line break: a list mark is ignored only where it starts a line.
- An `omitted` run is most often a title or an appendix left out, which the
  licence allows. In a file cut short it can be the last terms: LGPL-3.0 has the
  whole GPL-3.0 as an optional part. Read its words if it is more than a title or
  an appendix.
- A `missing` run in a `variable` part is a placeholder that went with a part
  left out, such as `[yyyy] [name of copyright owner]` in the appendix of
  Apache-2.0.
- Any other run in an `optional` part can be a changed term. Read its words.
- A run with a `clause` is no harmless addition, `accepted` or not: the clause
  restricts the licence. It can go over two runs or more, such as where a
  copyright line follows it.
- A `filled` run that is not `accepted` is a wording the template does not
  list.
- A `filled` run that is `open` can hold more than a name: "Example Ltd, not for
  commercial use" is one run. Read its words.
- A `filled` run with no file words (`None`) means that the licence's words
  there were taken out, such as the notice in clause 2 of PSF-2.0. It can still
  be `accepted`.
- Where the licence ends in a name (`BSD-2-Clause-Views`), the `filled` run ends
  at the first empty line, or the first line that ends in a full stop, colon,
  semicolon, `*/`, `-->`, `"""` or `'''`. All before that is in the run, a new
  term too: "Foo Ltd. Not for commercial use." on one line, or "Foo Ltd" with
  "Not for commercial use." on the next. A name that ends in the licence's own
  last word ("the Foo contributors") ends there: what follows is `added`. The
  run is still `accepted` and `open`: never pass an `open` run unread. The words
  behind it are `added`, place `after`. With no such end within 50 words, and in
  HTML, the name can be part of an `added` run.
- A `copyright` run can hold a restriction on the same line ("Copyright 2024
  Example. Commercial use is prohibited."). Read its words.
- A run `before` or `after` can belong to the first or last sentence of the
  licence where a line break stands between them, and in HTML. Read its words.
- A licence ends, for a run's place, at its last word that can neither be left out
  nor be replaced. The whole disclaimer of HPND and HPND-sell-variant can be
  left out: words put into it are `optional`, but `after` right before it, or in
  the place of a part of it left out. So it is in the last lines of X11,
  bzip2-1.0.6 and TU-Berlin-2.0, which name an owner. Read them.

## What it does not show

- Differences that SPDX matching ignores: case, punctuation, white space, list
  numbers and equivalent spellings (`licence` and `license`).
- A second copy of the licence: the best copy is compared, and the other one is
  a run `before` or `after`.
- Positions in HTML: `start`, `end` and `file_text` are `None`. Tags with
  their attributes, scripts and style sheets are not shown, nor are the page's
  declaration and the marks of Word; comments are.
