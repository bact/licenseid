---
Created: 2026-11-03
Last-Modified: 2027-01-02
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The Python API

How to call `licenseid` from Python: `detect()` and `LicenseDetector`, the
predicates, `resolve()`, licence families, the results, errors and warnings.
The options of `detect()` have [a page of their own](detect-options.md).
Every public name is imported from `licenseid` itself.
The [README](../README.md) gives the overview; [resolve.md](resolve.md)
describes every field of `resolve()`'s result, and
[Which one to use](which-to-use.md) helps to choose a function.

## Detect a licence

`licenseid.detect()` uses a
`LicenseDetector` on the database at the default path, kept while that file
is unchanged; make your own `LicenseDetector(db_path)` for another database.
The constructor also takes two keyword arguments: `enable_popularity`
(`False`), the default of the `detect()` option of that name, and
`keep_answers` (0, [Keeping answers](#keeping-answers)):

```python
from pathlib import Path

from licenseid import LicenseDetector

detector = LicenseDetector()  # on the database at the default path

# 1. Detect by Raw Text (Positional or Keyword)
# Programmatic API is explicit: positional 'text' is always treated as text.
results = detector.detect(Path("LICENSE.txt").read_text())  # a whole text
results = detector.detect(text="Licensed under the MIT license")  # a name

# 2. Detect by SPDX License ID (Explicit)
# This performs a fast database lookup and returns full metadata.
results = detector.detect(license_id="MIT")

# 3. Detect by File Path (Explicit)
# The file is read as the CLI reads it: UTF-8, else Latin-1 with a warning;
# binary data raises licenseid.InvalidInputError. Its name counts, as in
# the CLI (docs/cli.md): a LICENSE file that states no grant of its own is
# read as a licence text, which its text alone may not be.
results = detector.detect(file_path="LICENSE.txt")

# 4. Predicates: the same one input, named as for detect()
if detector.is_osi(license_id="MIT"):
    print("OSI Approved!")

# OSI-approved or FSF-libre; None means an operand could not be judged
if detector.is_osi(file_path="LICENSE.txt") or detector.is_fsf(file_path="LICENSE.txt"):
    print("Open Source!")

if detector.is_spdx(text="Creative Commons Zero v1.0 Universal"):
    print("SPDX Match Found!")
```

### One input, and what a wrong one raises

`detect()` takes exactly one input, `text`, `license_id` or `file_path`:
none, or two, raise `licenseid.InvalidInputError` (a `RuntimeError`); a
`text` or `license_id` that is not a `str` raises `TypeError`, and a
`file_path` that is missing, is not a regular file, cannot be read, or is
binary raises `InvalidInputError` too (`input: not found: <path>`,
`input: unreadable: <path>: <reason>`, `input: binary file: <path>`).
`license_id` declares one licence, as `--id` does ([cli.md](cli.md)): an
`AND` or `OR` expression, a name of several words or a URL there raises
`InvalidInputError` (`option: invalid: license_id: ...`); pass such a
value as `text`.
`is_osi()`, `is_fsf()` and `is_spdx()` take the same inputs and no
options, and return `None` when no result scores 0.85 or more; `is_osi()`
and `is_fsf()` also when an operand of the expression cannot be judged and
the others do not decide it
(`MIT OR LicenseRef-x` is `True`, `MIT AND LicenseRef-x` is `None`).

### What `detect()` returns

`detect()` applies no threshold and no top: it returns every candidate it
ranks, best first: one for most files that hold one licence text whole (the
licences of that text, those the file or `hint` names, and no other
look-alike of it), more for a fragment.
Filter
on `score` and `exact` yourself; the `is_*()` predicates use a bar of 0.85.
A file of the texts of several licences whose first text is not the top
result's returns `[]` ([detect-record.md](detect-record.md#texts), `TEXTS`).
A file that holds
more than its first text (a project's text, then a second grant or bundled
texts) answers that text, where it is the top result and the file names no
other licence (in a notice or a licence field such as `License: Apache
2.0`), with a `score` of 0.95 or more and a low `similarity`, which
is measured on the whole file: `texts` says the text is whole. A `score`
of 1 with a `coverage` of 1 is then no verbatim file: read `similarity`
or `exact`.

A licence file that holds only an SPDX tag is read as the tag: one result,
its `method` `"tag"`, the expression as declared. Take such a result as the
licence the file states:

```python
from pathlib import Path

import licenseid

Path("COPYING").write_text("SPDX-License-Identifier: MIT OR Apache-2.0\n")
results = licenseid.detect(file_path="COPYING")
len(results)  # 1
results[0]["expression"]  # "Apache-2.0 OR MIT"
results[0]["method"]  # "tag"
results[0]["exact"]  # True
```

### The keys of a result

Each result is a `licenseid.Detection` with the same keys, `expression`,
`method` (a `licenseid.Method`), `exact`, `score`, `similarity`, `coverage`,
`is_spdx`, `is_osi_approved`, `is_fsf_libre`, `lists`, `variant_stated`,
`same_text`, `clauses`, `exceptions` and `texts`, as in the CLI's JSON
([output.md](output.md#json)), which adds `reason`; `similarity` and
`coverage` are `None` where nothing was measured. `same_text` is a list of
`str`, sorted, and `None` when there is none, for any other `method` than
`"text"`, and for a compound. `texts` is a list of `str`, in the order the
input gives them (`None` when none was found, the top result is not a text
match, the input has under 40 words and no exact answer, or is too large to
search; `is_*()` does not search). `exceptions` is a list of `str`, in the
order the input gives them, the same whatever the answer (`None` when none was
found, for a `license_id`, an input under 40 words, or one too large to
search). `clauses` is a list of `str`, or `None`: the clauses added to a licence
that the input holds. Most such inputs have no answer, so no result to hold it:
`licenseid.clauses()` lists it then, and `clause` in the runs of
[`compare()`](compare.md) names it where the licence is located. What each key
holds is in [the record of `detect`](detect-record.md),
under its name in upper case: [`COVERAGE`](detect-record.md#coverage),
[`SAME_TEXT`](detect-record.md#same_text),
[`CLAUSES`](detect-record.md#clauses),
[`EXCEPTIONS`](detect-record.md#exceptions) and
[`TEXTS`](detect-record.md#texts). `lists` names the list the answer rests on,
in the shape of `resolve()`'s `lists` (a `licenseid.ListInfo`): the database's
SPDX License List, its `version`, `source` `"database"`. For
`detect(text="MIT")`:

<!-- docs-example: shape: licenseid.detect(text="MIT") -->

```python
[
    {
        "expression": "MIT",
        "method": "id",
        "exact": True,
        "score": 1.0,
        "similarity": None,
        "coverage": None,
        "is_spdx": True,
        "is_osi_approved": True,
        "is_fsf_libre": True,
        "lists": [...],  # one ListInfo: the database's SPDX License List
        "variant_stated": None,  # True, False, or None: no variant to judge
        "same_text": None,  # other List IDs of the same text, or None
        "clauses": None,  # clauses added to a licence, or None
        "exceptions": None,  # exceptions whose whole text the input holds
        "texts": None,  # List IDs whose whole text the input holds, or None
    }
]
```

### The texts, exceptions and clauses an input holds

`texts()` (`licenseid.texts()`, or `LicenseDetector.texts()`) lists the
List texts an input holds whole, with no answer to name first, as the
record of no answer prints them (`TEXTS`): in the order the input gives
them, a licence of an `-only` and an `-or-later` form named as `variant`
says (`"auto"` and `"as-written"`: `-only`), or `None`. It takes one `text`
or `file_path`, and `variant`:

<!-- docs-example: skip: needs a database holding the whole List texts -->

```python
import licenseid
from licenseid import LicenseDetector

detector = LicenseDetector()
detector.detect(file_path="LICENSE.txt")  # numpy's: [], several texts
detector.texts(file_path="LICENSE.txt")
# ["BSD-3-Clause", "BSD-3-Clause-Open-MPI", "GPL-3.0-only"]
licenseid.exceptions(file_path="LICENSE.txt")  # ["GCC-exception-3.1"]
```

`licenseid.exceptions()` lists the licence exceptions whose whole text an
input holds, as the record of no answer prints them (`EXCEPTIONS`), or
`None`. It takes one `text` or `file_path`.

`licenseid.clauses()` lists the clauses added to a licence whose whole text an
input holds ([`CLAUSES`](detect-record.md#clauses)), or `None`. It takes one
`text` or `file_path`, and needs no database. A clause that is only named is
not listed:

```python
import licenseid

licenseid.clauses(text="MIT License with Commons Clause")  # None
```

### Compare a text with one licence

`LicenseDetector.compare(text, license_id)` lists every difference in words
between a text and the SPDX text of one licence: [its own page](compare.md).

## The options of `detect()`

`detect()` takes the keyword options `enable_popularity`, `exclude`,
`hint`, `only_common`, `only_spdx` and `variant`. [The options of
`detect()`](detect-options.md) says what each takes and acts on, what a
filter drops and what a hint costs.

## Resolve a declared value

To record a licence a package *declares* (a `license` field, a model card),
use `licenseid.resolve()`. It returns the SPDX expression and each step taken,
so a caller can tell a changed case from a re-spelt ID. A bare deprecated ID
such as `GPL-3.0` is never narrowed to `-only`: it comes back as written
(category `assumed_only`) with both candidates.

`resolve()` needs no database, with an installed wheel (an editable install
ships no list). With none given (`source="auto"`), it reads the
database at the default path or the List shipped in the wheel, whichever is
newer; `source="database"` or `source="packaged"` picks one, and
`resolve(value, db)` reads `db`, a `LicenseDatabase` or its path
([how it chooses][resolve-doc-list]). `resolve()` never raises for what a
value holds: one that names nothing has the category `unresolved`.

A value that is not a `str` (`None`, bytes, a number) raises `TypeError`
before any list is read, as does a `db` that is neither a `LicenseDatabase`
nor the path of one (a `str` or `os.PathLike`); a blank path raises
`InvalidInputError` (`database: missing: db; pass a path or drop db`). A path
is opened read-only, and every database is checked ready before it is read: a
missing file raises `DatabaseNotReadyError` (`not found`) and is never
created.

```python
from licenseid import resolve

r = resolve("Apache2")
r["expression"]  # "Apache-2.0"
r["category"]  # "version_spelling"
[s["kind"] for s in r["steps"]]  # ["separator", "version_spelling"]
r["resolver"]["purl"]  # who resolved it
r["lists"][0]["version"]  # from which list version
r["lists"][0]["source"]  # read from the "database" or the "packaged" list
```

The whole result, its categories and their trust and the reasons for a
refusal are in [resolve.md](resolve.md); licences joined by a `;`
(`r["operands"]` lists each) and how quote marks are read are in
[resolve-values.md](resolve-values.md).
`licenseid resolve -v VALUE` prints the same result on the command line
([Resolve a declared value](cli.md#resolve-a-declared-value);
without `-v` only `r["expression"]`), and
`licenseid resolve --json VALUE` prints the line that
`licenseid.json_line(resolve(VALUE))` returns.

### `exact` in `detect()` and in `resolve()`

`detect()` and `resolve()` both say `exact`, and the two can differ:
`detect()`'s `exact` is per result, true when that answer was found exactly
(declared, unless a rewrite rule read it as for `Apache2`; a name in full;
or the whole text); `resolve()`'s `exact` is a
category, the value written as the ID itself, with no step at all
([the `EXACT` column](resolve.md#steps-and-categories) links the two).
`license_id` reads its one ID as `resolve()` does (`CC0` is `CC0-1.0`).
[How `detect()` uses `resolve()`](resolve.md#how-detect-uses-resolve) says
what `detect()` answers for a whole input, for a short value `resolve()`
refuses, and for a tag or a manifest field.

[resolve-doc-list]: resolve-values.md#which-list-and-its-warnings

## Exported types

The types of a result and of the options are exported, for annotations:

| Name | What it is |
| - | - |
| `Detection`, `Method` | a result of `detect()`, and the values of its `method` |
| `DetectOptions`, `Variant` | the keyword options of `detect()`, and the values of `variant` |
| `TextComparison`, `TextRun` | the result of `compare()`, and an entry of its `runs` |
| `Resolution` | the result of `resolve()` |
| `Category`, `Trust` | the values of its `category` and `trust` |
| `Step`, `Operand` | an entry of its `steps` and `expansions`, and of its `operands` |
| `ListInfo`, `ListSource` | an entry of `lists`, and the values of its `source` |
| `Source` | the values of `resolve()`'s `source` parameter |
| `ToolInfo` | a tool of an answer (`resolver`, an entry of `components`): `name`, `version`, `url`, `purl` |

## Errors

`licenseid.LicenseIdError` (a `RuntimeError`) is the base of
`licenseid.InvalidInputError` and `licenseid.DatabaseNotReadyError`. The
`LicenseDetector` constructor raises `DatabaseNotReadyError` when the
database is missing, empty, invalid (another program's file), unreadable,
built by an older LicenseID, or built by a newer one in a shape this one
cannot read, for example before the first `licenseid update` or after an
upgrade; its `condition` (`not found`, `empty`, `invalid`, `unreadable`,
`build v13 outdated`, `build v15 newer`) and `detail` say which, apart from
the message, and are `None` when nothing was said. A `file_path` or
`db_path` takes a `str` or an `os.PathLike[str]`; any other type raises
`TypeError`.
Any later call, such as `detect()`, raises `DatabaseNotReadyError` too if the
file is deleted, truncated or damaged in the meantime; then the `sqlite3`
error is its `__cause__`. A file rebuilt or replaced since (a new
`last_update_datetime`) is judged again as at opening: one of an older build
put in its place raises it with condition `build v7 outdated`. A licence
row whose normalised ID or name is not text, found when a lookup first reads
the names, raises it with condition `empty`. A lookup creates nothing and
writes nothing: it refuses a database that an older build made, so a
program that upgrades LicenseID runs `licenseid update` (or
`LicenseDatabase(path).update_from_remote()`) once before its first lookup.

`licenseid.get_default_db_path()` returns the path used when none is given
(or raises `DatabaseNotReadyError` for an account with no home directory).

## Keeping answers

A program that reads the licence files of many packages meets the same file
again and again. `LicenseDetector(keep_answers=N)` keeps the answers of the
last *N* texts, and answers a text it met before from them:

<!-- docs-example: skip: needs a database holding the whole List texts -->

```python
from licenseid import LicenseDetector

detector = LicenseDetector(keep_answers=256)
detector.detect(file_path="a/LICENSE")
detector.detect(file_path="b/LICENSE")  # the same text: not matched again
```

Only the time differs. A kept answer is for the same text, options and kind
of file name, and an `update` or another file at the database's path ends it.
Each call gets its own copy of the results, and gives the text's warnings.
The file is still read. A few things are never kept: a declared
`license_id`, an answer over 64 KB as JSON, and any answer of an in-memory
database. The texts themselves are not kept. Threads may share the detector.

The default is 0: nothing is kept. A negative number raises
`InvalidInputError`, anything but an `int` raises `TypeError`.
`licenseid.detect()` and the command line keep none.

## Reading the database

`licenseid.LicenseDatabase(path)` is a handle, to open once and pass to
`resolve(db=...)` or `LicenseDetector`. It refuses a file LicenseID did not
build (`DatabaseNotReadyError`, condition `invalid`), whatever `create` is. A
missing file is made by the first write (`update`), not by opening or
reading it: `resolve(value, handle)` on a missing file raises `not found`.

Three reads of a `LicenseDatabase` are stable: a release that changes one
says so in the changelog as a breaking change. They let a caller record the
List it detected against, without a query of its own.

| Call | Gives | Stable keys |
| - | - | - |
| `get_metadata()` | the List of the database | `license_list_version`, `release_date` |
| `get_all_names_and_ids()` | a list, one entry for each licence | `license_id`, `name`, `is_deprecated` |
| `get_license_details(license_id)` | one licence, or `None` | `license_id`, `name`, `is_deprecated`, `superseded_by`, `is_spdx`, `is_osi_approved`, `is_fsf_libre` |

<!-- docs-example: skip: needs a database holding the List -->

```python
import licenseid

db = licenseid.LicenseDatabase(licenseid.get_default_db_path(), create=False)
db.get_metadata()["license_list_version"]
# "3.29.0"
{row["license_id"]: row["name"] for row in db.get_all_names_and_ids()}
# {"0BSD": "BSD Zero Clause License", ...}
db.get_license_details("gfdl-1.3")
# {"license_id": "GFDL-1.3", "name": "GNU Free Documentation License v1.3",
#  "is_deprecated": True, "superseded_by": None, ...}
```

Each result is a `dict` that holds more keys than these; only the keys of
the table are stable. `release_date` is as the List writes it.
`get_all_names_and_ids()` lists the licences the database keeps, deprecated
IDs too, and no exception. `get_license_details()` takes the ID in any ASCII
case, with white space round it left off; `superseded_by` is the ID that
replaced a deprecated one, or `None` where the List names none or several.
Open the handle with `create=False` to read: it then raises
`DatabaseNotReadyError` for a database that is not ready, and writes nothing.

Every other method and attribute of `LicenseDatabase` serves `detect()` and
`resolve()` and may change in any release, as may the tables of the file.

## Licence families

A package may state a family (`License :: OSI Approved :: BSD License`) where
its licence file names one licence of it (`BSD-3-Clause`). `family_of()`
names the families of one licence, `in_family()` asks whether a licence is in
one; whether a pair is a narrowing or a conflict is yours to judge. A family
is a line of licences by name and steward: the licences whose SPDX License
List name starts with one of the family's stems (`BSD License` holds `0BSD`,
"BSD Zero Clause License", by the stem `BSD`), and those the family's
steward publishes (the Python Software Foundation publishes `Python-2.0`).
It says nothing about obligations: `0BSD` asks for no attribution. A family
is named by its trove classifier, or, where no classifier names it, by the
prefix its members' List names share (`Creative Commons`); never by a name
of LicenseID's own. Neither function needs a database:

```python
from licenseid import family_of, in_family

family_of("BSD-3-Clause")  # ("BSD License",)
family_of("GPL-3.0-or-later")[0]  # "GNU General Public License (GPL)"
family_of("CC0-1.0")[0]  # "Creative Commons"
family_of("MIT-0")  # ("MIT No Attribution License (MIT-0)",)
family_of("Apache-2.0 WITH LLVM-exception")  # ("Apache Software License",)
family_of("LicenseRef-Mine")  # ()
family_of("MIT OR Apache-2.0")  # None
in_family("BSD-2-Clause", "License :: OSI Approved :: BSD License")  # True
in_family("CC-BY-4.0", "Creative Commons")  # True
in_family("MIT-0", "MIT License")  # False
in_family("MIT", "Public Domain")  # None
```

`family_of()` gives one name for each family that holds the licence, the
generic family first: a name with no version, then a line of versions, then
the classifier of one licence, by name within each. `GPL-3.0-or-later` is in
four, `GNU General Public License (GPL)`, the `v2 or later` one, the `v3`
one and the `v3 or later` one; `CC0-1.0` is in `Creative Commons` and its
own classifier. It takes one SPDX ID, white space round it left off, in any
ASCII case. It reads the `+` form of an ID, and the `-only` and `-or-later`
forms of a GNU licence, as the licence, with one exception: a GNU licence
that states no "or later" is in no "or later" classifier, so `GPL-3.0-only`
is in the GPL and the `v3` classifiers alone. So is the bare deprecated
`GPL-3.0`, which stands for both its twins. An `-or-later` or `+` form is in
the classifier of its version too (`GPL-2.0-or-later` in `GNU General Public
License v2 (GPLv2)`).
An ID `WITH` one exception is read as the ID, whatever the exception (an
`AdditionRef-`, or an ID that is not checked against the List; `WITH` in
upper case), and so is a deprecated ID with an exception
(`GPL-2.0-with-classpath-exception`). An empty tuple is an ID in no family,
an ID LicenseID does not know, or a form no ID takes (`MIT-only`); `None` is
anything else: an `AND` or `OR` expression, a value with a bracket or `/`,
a `DocumentRef-` licence, a `LicenseRef-` or malformed exception (an
operator word), a lower-case `with`, or an empty value. An exception may
start with a digit (`389-exception`).

`in_family()` takes the family as a name `family_of()` gives or a whole
`License ::` classifier, in its exact case. It gives `None` for a family with
no members (a category such as `OSI Approved`, a name that is no family),
for an input `family_of()` gives `None` for, and for a GNU licence that
states no "or later" against an "or later" classifier of its line
(`GPL-2.0-only` or `GPL-2.0` and `v2 or later`), or for a variant that
shares its text and its List page with another licence, against a family of
that licence (`MPL-2.0-no-copyleft-exception` and `Mozilla Public License 2.0
(MPL 2.0)`), whose reading is left to you. `family_of()` gives such a variant
no family: `()`.
The members of each family, with their
evidence, are in [the lists page](lists.md#licence-families).

## Warnings

LicenseID warns through Python's `warnings` module, never by writing to
standard error: a guess said aloud (`input: variant not stated: GPL-2.0;
using GPL-2.0-only`), a database of a newer build, Latin-1 input, a
fallback to the shipped list or a cached file. Each is a
`licenseid.LicenseIdWarning` (a `UserWarning`), its text the line the CLI
prints after `WARNING:`, its parts the attributes `subject`, `condition`,
`detail` and `action` (`None` when not stated). Record, silence or raise
them as any warning:

```python
import warnings
from licenseid import LicenseIdWarning, detect

with warnings.catch_warnings(record=True) as given:
    warnings.simplefilter("always", LicenseIdWarning)
    detect(text="SPDX-License-Identifier: GPL-2.0", variant="only")
[(w.message.condition, w.message.action) for w in given]
# [("variant not stated", "using GPL-2.0-only")]

warnings.simplefilter("ignore", LicenseIdWarning)  # or "error" to raise
```

What `detect()` and `resolve()` say about the database they open (`build vN
newer`) and `resolve()`'s fallback to the shipped list are given once per
process, not once per call: a loop over many values warns once. Your
warnings filter is the switch. Under the action `always`
(`warnings.simplefilter("always", LicenseIdWarning)`, as above) every call
that reads that database gives the warning, also a call that opens nothing
because the database was kept; so a call with no warning had none to give.
Under any other filter a warning is given once, by the first call that is
not told to ignore it (a filter that turns it into an error raises at each
call until then). A warning about one input (`variant not stated`,
Latin-1) comes with each call. The shipped list's own
`spdx-bundle.json.gz: invalid` follows the same rule: the list is kept, so
under `always` each call that reads it gives the warning.

The command line prints each one as a `WARNING:` line on standard error.
