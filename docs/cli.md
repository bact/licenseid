---
Created: 2026-11-09
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Command line reference

Every command of `licenseid`: `update`, `detect`, `resolve`, `clear-cache`
and the `is-*` predicates, with their options, inputs and exit codes. The
format of what they print is in [output.md](output.md). The
[README](../README.md) has a quick start.

## Update the licence database

Before matching, you need to build the local licence index, and to build
it again after each upgrade of LicenseID: a lookup refuses a database an
older build made.

```bash
licenseid update
```

Progress and warnings go to standard error; standard output carries only the
result, one line per list (`--json`: one JSON object per list):

<!-- docs-example: run: licenseid update --source packaged -->

```text
LIST=spdx-license-list	VERSION=3.29.0	STATUS=updated	PATH=/home/me/.local/share/licenseid/licenses.db
```

`LIST` is the list, by the ID `resolve()` gives it in `lists[*].id`;
`VERSION` is the release the database now holds; `STATUS` is `updated`, or
`unchanged` when the database already had that release. A database an
older LicenseID built is built again from nothing, even at the release it
holds; one a newer LicenseID built is left as it is: `unchanged` at the
release it holds, else `ERROR: database: build v15 newer: current v14`
(exit 1). `--force` builds it again.

Advanced update options:

- `--list <id>[@<version>]`: The list to install, and its release
  (`--list spdx-license-list@3.29.0`); without a version, the latest.
  Repeatable; with none, every list LicenseID installs, at its latest
  release (today one: `spdx-license-list`). A release given is fetched
  without asking which release is the latest. An ID LicenseID does not
  install, a version that is not a release number (`3`, `v3.29.0`) and a list
  named twice exit 2.
- `--force`: Force update even if the local database is already at
  the target version.
- `--cache/--no-cache`: Use (default) or bypass the local cache for
  downloads.
- `--source auto|compact|upstream|packaged`: Where the licence data comes
  from. `auto` (default) tries `compact`, then `upstream`, then `packaged`;
  the other values use that one source only.
  - `compact`: our bundle of about 1.3 MB (JSON, licence texts and
    templates, no XML), from `raw.githubusercontent.com`, so `licenseid
    update` works where only that host is reachable.
  - `upstream`: SPDX's own release tarball on GitHub (about 49 MB).
  - `packaged`: the bundle shipped in the package: the SPDX License List pinned
    for that release. `licenseid update` still works with no network, with data
    that may be older. It downloads no popularity data either: without a cached
    `popularity.csv`, `--pop` knows only which licences are OSI-approved or
    FSF-libre.

## Detect a licence, or resolve a declared value

Two commands answer two questions (as `detect()` and `resolve()` do in the
[Python API](python-api.md)); [Which one to use](which-to-use.md) helps to
choose:

```bash
# Which licence is in this file? The SPDX expression, e.g. Apache-2.0.
licenseid detect LICENSE.txt

# Which SPDX expression does this declared value stand for? The expression,
# or an empty line for a refusal. An install from a wheel needs no database.
licenseid resolve "GPLv2 or later"

# The detail behind either answer (score, steps, reason): add -v.
licenseid detect -v LICENSE.txt
licenseid resolve -v "GPLv2 or later"
```

By default both print the SPDX expression alone, one line per result
(`detect --top` may give several; an empty line when there is no answer;
exit 1). `-v` / `--verbose` prints the full
record, as [Output formats](output.md) describes. `licenseid -V` prints the
version.

### One input: a file, a value or standard input

`detect` identifies licence text from a file, an ID, or a string:

```bash
# From a file (smart detection)
licenseid detect LICENSE.txt

# From an ID (smart detection)
licenseid detect MIT

# From a string (smart detection / piped); "-" names standard input
echo "Licensed under the MIT License" | licenseid detect
echo "Licensed under the MIT License" | licenseid detect -

# Explicit ID lookup (fastest, skips similarity check)
licenseid detect --id MIT
```

One input at a time: `--text` or `--id` with an argument (a file, a value
or `-`), or `--id` with `--text`, exits 2 with
`ERROR: option: invalid: --id: with --text; pass one input` (`--text: with
an argument` or `--id: with an argument` for the others). Standard input
is read only when nothing else is given, so a pipe beside an argument is not
read.

An argument names a file when one exists by that name. One that does not,
but is shaped like a path (one word with `/`, `\` or a file extension, such
as `LICENSE.txt` or `docs/LICENSE`), exits 2 with
`ERROR: input: not found: <value>; pass --text`, rather than be matched as
text. A URL, with or without its scheme, and licence IDs joined by `/`
(`MIT/Apache-2.0`) are not paths. Use `--text` to match any value as text.

`detect` and `is-*` read a file as `detect(file_path=...)` does, its name
included, so the same text piped or given by `--text` can answer
differently. A file named `LICENSE`, `LICENCE` or `COPYING`, alone or with
an extension (`LICENSE.md`, not `LICENSE-MIT`), or `UNLICENSE`, in any case,
is read as a licence text unless it states a grant of its own (a GNU
notice's "version 3", "or any later version", "v1.0 only"): a notice in a
`LICENSE` file is read as a notice. A manifest is read by its extension.

Input is read as UTF-8. Text that is not valid UTF-8 is read as Latin-1,
with a warning on standard error; binary data is rejected (exit code 2).

### A declared value, a name or a text

Input that is, as a whole, one declared value, whether an argument,
`--text`, standard input or a file, is read by `resolve()`: `--text
GPL-2.0+` is `GPL-2.0-or-later`, `MIT OR ISC` is `ISC OR MIT`. `detect`,
`resolve` and `is-*` read IDs spelt as listed and joined by `/` as `OR`
(`MIT/Apache-2.0` is `Apache-2.0 OR MIT`).

The exception is the name of a licence whose List ID is deprecated: `detect`
may give its `-only` twin (`GNU Affero General Public License v3.0` is
`AGPL-3.0-only`) or no answer (`GNU General Public License v2.0 w/Classpath
exception`).

The whole rule is in
[resolve.md](resolve.md#how-detect-uses-resolve), and what a declared value
may look like in [resolve-values.md](resolve-values.md).

Anything else is matched as text from 10 words on (any length when nine in
ten letters are Han or kana), unless a licence name matches it: `MIT but
modified heavily by us` has no answer, not MIT.

A value that is no licence, such as `GPL-2.0-only+` (a "+" after a stated
qualifier), is a "no" as text (exit 1, and `detect()` returns no result; so
is a short text with a "+" that is no operator, such as `"MIT++"` or `MIT
License++`) and a usage error as `--id` (exit 2).

### Common options

- `--db <path>`: Use a custom database path (global option: it goes before
  the command, `licenseid --db my.db detect MIT`).
  Supports SQLite `file:` URIs. An in-memory URI
  (`file:test?mode=memory&cache=shared`) names an empty database: a
  command that reads it exits 2 with `database: empty`.
- `--id <id>`: Explicitly treat input as one SPDX License ID (bypasses
  file/text matching). It declares a single licence, so it takes an ID, a
  `LicenseRef-*`, an ID with `+` (a `LicenseRef-*` takes none, nor does an ID
  that ends in `-only` or `-or-later`), and either `WITH <exception>`, in
  brackets or not: `MIT`, `(MIT)`, `Apache-2.0+`, `MIT WITH
  Font-exception-2.0`, `spdx:MIT` (the SPDX prefix). It does not take an
  `AND`/`OR` expression, a licence name, a URL
  (`https://spdx.org/licenses/MIT`) or prose — those name no single licence,
  so they exit 2 with `ERROR: option: invalid: --id: <value>; pass one license
  ID`. A file's tag may still hold any expression.
- `--text <text>`: Match the given text, taken as written: a backslash is
  a backslash (`C:\temp\new` is that path), and `\n` is two characters.
  For a line break, pass one (`--text "$(printf 'a\nb')"`) or pipe the
  text.
- `-v`, `--verbose`: Print the full record of each result ([its
  fields](detect-record.md)), not the expression alone. It changes nothing
  with `--json`, which always prints the full record.
- `--diff`: Show a word-by-word diff between the input and the top result, when
  it was matched as text and is not exact, on standard error: the input against
  the part of the licence text it was aligned with, widened to whole words. An
  exact result has no diff, so `--diff --exact` prints none, nor has a choice
  (`Apache-2.0 OR MIT`).
- `--json`: Output results as JSON Lines ([output.md](output.md#json)). It
  does not take `--diff`: both exit 2.
- `--threshold <score>`: Keep results that score at least this, from 0 to 1
  (default 0.85). A value outside 0 to 1 exits 2. `licenseid detect --threshold
  0 --top 1 -v` shows the nearest result when there is no answer; the `REASON`
  of the record says why there was none, and `TEXTS` the licence texts the
  input holds ([detect-record.md](detect-record.md#reason)). Only `below
  threshold` and `not exact` have a result to show; under any other `REASON`
  there is none at any threshold.
- `--top <n>`: Keep at most this many results (default 3); below 1 exits 2.
  Where the input holds one licence text whole, a look-alike of that text
  is listed only when the input names it (a tag, a notice, a licence the
  text itself names), so there may be fewer than `<n>`
  ([how-it-works.md](how-it-works.md)). A licence whose text holds another's
  is listed beside it: an Apache-2.0 notice alone gives `Apache-2.0`, then
  `FSL-1.1-ALv2` and `ECL-2.0`.
- `--exact`: Keep only exact results (`EXACT=true`, see
  [detect-record.md](detect-record.md#exact)).
- `--pop/--no-pop`: Weigh results by popularity, or not (default off).
- `--variant auto|as-written|only|or-later`: What to answer for a licence
  that has an `-only` and an `-or-later` form when the input does not say
  which (`GPL-2.0`, the text of the GPL). `VARIANT_STATED`
  ([detect-record.md](detect-record.md#variant_stated)) says whether the
  input said it.
  - `auto` (default) keeps a declared value as written (`GPL-2.0` stays
    `GPL-2.0`, as `resolve` gives it, with `VARIANT_STATED=false`). For a
    licence text or name it answers `-or-later` first where the input
    grants later versions of that licence (`Python 3.8 or later` grants
    nothing), else `-only` first with `WARNING: input: variant
    not stated: GPL-2.0; using GPL-2.0-only`. `-only` understates a
    licensor's "or later" grant: it is the licensee's careful reading.
  - `as-written` never decides: a bare deprecated ID stays, a text match
    too when the bare row is among its candidates, and a GNU notice that
    grants one version without saying "only" answers the bare ID
    (`GPL-2.0`); else the text is settled as under `auto`.
  - `only` and `or-later` always decide, a declared value too (for a CI
    that bans deprecated IDs): `--variant only GPL-2.0` is `GPL-2.0-only`,
    with the warning. The List name of a deprecated ID in a field or tag is
    such a declared value.

  The option is a preference, not a fact: words that state the variant
  (`GPL-2.0 or later`, `GPL-2.0+`, `-only`, `-or-later`) win, with
  `WARNING: option: overridden by input: --variant only; using
  GPL-2.0-or-later`. A variant warning is said only for a result that is
  printed (`--threshold`, `--exact`, `--top` apply first). The words "or
  later" and "only" of a licence text or a name are read in the whole
  input, but per licence: a phrase states a variant for a licence only
  when the version number before it is that licence's (`version 2 only`
  beside the GPL's name). A text with `Python 3 only` or `Python 3.8 or
  later` somewhere states nothing for the GPL: `VARIANT_STATED=false`,
  with the warning. A declared value states only the words
  beside its own licence (the tag `GPL-2.0 AND MIT only` states nothing for
  GPL-2.0). A heading or a declared `GPL-2.0+` is a statement of its own
  and stays. An unknown or empty value exits 2. The `is-*` commands take
  no `--variant`: `is-osi` and `is-fsf` judge a bare deprecated ID by its
  `-only` twin. `resolve` has none.

### The score

`detect` ranks its results by a composite score: the similarity, then small
terms for coverage, a marker's confidence, a phrase few licences share and,
with `--pop`, popularity. It prefers the tightest match: a short permissive
licence, not a superset that shares the same preamble. The score ranks
candidates; it does not measure fit: [the record](detect-record.md#score) says what
`SCORE`, `SIMILARITY` and `COVERAGE` measure.

## Resolve a declared value

`licenseid resolve VALUE` reads one value that someone wrote to declare a
licence (a `license` field, a trove classifier) with `resolve()`, and prints
the expression, or an empty line (exit 1) when the value resolves to none.
With `-v` it prints the whole resolution, one data point per line:

```console
$ licenseid resolve "GPLv2+ or MIT"
GPL-2.0-or-later OR MIT
$ licenseid resolve -v "GPLv2+ or MIT"
EXPRESSION=GPL-2.0-or-later OR MIT	CATEGORY=version_spelling	TRUST=resolver_rule
STEP=separator	FROM=GPLv2	TO=GPL-2.0
STEP=version_spelling	FROM=GPLv2	TO=GPL-2.0
STEP=operator_case	FROM=GPL-2.0-or-later or MIT	TO=GPL-2.0-or-later OR MIT
STEP=plus_to_or_later	FROM=GPLv2+	TO=GPL-2.0-or-later
```

- The first line is the answer: `EXPRESSION=` is empty when the value
  resolves to no expression. Why it did not (`REASON=`) is only in the
  verbose lines. Its category and trust are those of
  [resolve.md](resolve.md).
- `STEP=` lines are the steps applied, in order, then the qualifiers
  (`-or-later`) applied; a step that was declined is not printed.
- `REASON=` says why a value was refused (`character dropped: U+003F`).
- `OPERAND=` lines follow, each with its `EXPRESSION=` and `CATEGORY=`, for
  licences joined by `;` (`MIT ; Apache 2`), which say no operator.
- The fields are separated by one tab, as in `detect`'s lines
  ([Output formats](output.md)); read them with `cut -f` or
  `awk -F'\t'`. `--json` prints the whole result instead, as one RFC 8785
  object: `licenseid resolve --json "$v" | jq -r .expression`.

Options:

- `-v`, `--verbose`: the full resolution as the lines above, not the
  expression alone. No effect with `--json`.
- `--json`: the whole result of `resolve()`, as one JSON object.
- `--source auto|database|packaged`: the list read when `--db` is not
  given, as `resolve(source=...)` reads it (default `auto`: the database at the
  default path or the list shipped with LicenseID, whichever is newer).
- `--db <path>` (global option): read that database, as `resolve(value, db)`;
  `--source packaged` with it exits 2.

`resolve` reads a declared value, not a licence text, so it refuses what only
`detect` answers, with exit 2, nothing on standard output and
`; run 'licenseid detect'`: `--text`, `-` (standard input), a
value with a line break (U+001C to U+001E count as one:
`input: invalid: line break U+001C: MIT`), and one over 2,000 characters once
its surrounding white space is trimmed (counted as `resolve()` counts them).
A value that resolves is answered even when a file of that name exists
(`resolve MIT` beside a file `MIT`); one that resolves to nothing and names
an existing file or directory is refused (`resolve LICENSE`:
`input: invalid: path: LICENSE`). An empty argument is a usage error too
(`input: empty: argument`), as is no argument
(`input: missing; pass one declared licence value`): `resolve` never reads
standard input, so a pipe that stays open cannot hold it. Exit 0 means the
value resolved to an expression (`GPL-3.0`, kept as `assumed_only`,
included), 1 that it did not (a list joined by `;` included), with no
`ERROR` line.

`detect` and `resolve` answer different questions, so their answers to one
value can differ:

| Command | Prints | Means |
| :--- | :--- | :--- |
| `detect -v GPL2` | `EXPRESSION=GPL-2.0`, `EXACT=false`, `VARIANT_STATED=false` | the licence on the list, its variant not stated: kept as written, no guess |
| `resolve -v GPL2` | `EXPRESSION=GPL-2.0`, `CATEGORY=assumed_only` | what was declared, kept as written: no guess |

`detect --variant only GPL2` gives `GPL-2.0-only`, with `WARNING: input:
variant not stated: GPL-2.0; using GPL-2.0-only`.

## Cache management

LicenseID keeps the data it downloads in a cache beside the database, to
save bandwidth.

- `latest.json` (the compact bundle's version pointer) and `licenses.json`
  (spdx.org's): Cached for 45 days each. `--source upstream` asks spdx.org
  only, and `--no-cache` skips the caches.
- `popularity.csv`: Cached for 75 days.
- Compact bundles and upstream tarballs are versioned and never expire.

To clear the cache manually:

```console
$ licenseid clear-cache
STATUS=cleared	PATH=/home/me/.local/share/licenseid/licenses.db
```

This deletes the database and the cache files beside it, and prints one
record (`--json`: one object): `STATUS=cleared`, or `nothing` when there was
nothing of LicenseID's to delete, and the database `PATH`. Cache files are
deleted only where they are LicenseID's: in the default directory, or
beside any ready database. Beside a `--db` path with no ready
database, they are kept. It refuses a
`--db` path holding a file LicenseID did not build (exit 2,
`database: invalid`); a delete the system refuses exits 1. A database it
cannot read is still cleared: that is what the command is for.

## Licence predicates

Predicate commands are designed for shell scripting. They take one input as
`detect` does (a file or a value, `-`, `--text` or `--id`) and `--json`, as
the [common options](#detect-a-licence-or-resolve-a-declared-value) describe.
They exit with `0` (for true) or `1` (for false, or no answer), and print
one line: the licence judged and the answer (`--json`: one JSON object):

```console
$ licenseid is-osi MIT
EXPRESSION=MIT	IS_OSI_APPROVED=true
$ licenseid is-osi --json MIT
{"expression":"MIT","is_osi_approved":true}
```

For an expression, `AND` is true when every operand is, `OR` when any is,
and `X WITH Y` as `X` is. An operand that cannot be judged (a
`LicenseRef-*`, an ID not on the List) counts as unknown: an `OR` with a
true operand is still true, and an `AND` with a false one still false. The
flag is empty (`null` in JSON), exit 1, when there is nothing to judge,
never a false "no": the input names no licence (`EXPRESSION` is empty too),
or the unknown operand decides the answer:

```console
$ licenseid is-osi --text "SPDX-License-Identifier: MIT OR LicenseRef-x"
EXPRESSION=MIT OR LicenseRef-x	IS_OSI_APPROVED=true
$ licenseid is-osi --text "SPDX-License-Identifier: MIT AND LicenseRef-x"
EXPRESSION=MIT AND LicenseRef-x	IS_OSI_APPROVED=
```

| Command | Key | Description |
| :--- | :--- | :--- |
| `is-spdx` | `IS_SPDX` | True if every licence and exception ID is on the SPDX License List (a `LicenseRef-*` is not). |
| `is-osi` | `IS_OSI_APPROVED` | True if the licence is OSI-approved. |
| `is-fsf` | `IS_FSF_LIBRE` | True if the licence is FSF-libre. |

OSI-approved or FSF-libre is the two joined:
`licenseid is-osi X >/dev/null || licenseid is-fsf X >/dev/null`.

Example usage in a script:

```bash
# Check by ID
if licenseid is-osi MIT >/dev/null; then
  echo "This is an OSI-approved license."
fi

# Check by File: OSI-approved or FSF-libre
licenseid is-osi LICENSE.txt >/dev/null ||
  licenseid is-fsf LICENSE.txt >/dev/null ||
  echo "Neither OSI-approved nor FSF-libre"

# Check by Text (via stdin)
echo "Licensed under the MIT License" | licenseid is-fsf >/dev/null &&
  echo "FSF Libre!"
```

## Exit codes

The CLI follows standard Unix exit code conventions,
making it suitable for use in scripts and CI/CD pipelines.

| Exit Code | Meaning | Scenarios |
| :--- | :--- | :--- |
| **0** | Success | Confident match found; `resolve`: the value resolved to an expression; predicate is TRUE; database updated or already up-to-date; cache cleared or nothing to clear. |
| **1** | Logic Failure | No matching licence found (an empty line; with `-v` one record, every field empty but `REASON`, `CLAUSES`, `EXCEPTIONS` and `TEXTS`); `resolve`: no expression (an empty line; `-v` prints the resolution); predicate is FALSE, or cannot be judged (its record still printed); an update or a cache clear that failed (a network error, a data directory that cannot be made, a delete the system refuses). |
| **2** | Usage or Setup Error | Missing subcommand (help on standard error); missing input text/file; two inputs; `--json` with `--diff`; invalid parameters; `resolve` given a text, `-`, or a path that resolves to nothing; database not ready (for `resolve`, no list to read); output that cannot be written. |
| **130** | Interrupted | Ctrl-C (SIGINT); no message once started. |
| **141** | Reader gone | The reader closed the pipe (`head -1`); no message. |

Exit 1 of `detect`, `resolve` and the `is-*` commands prints no `ERROR` line.
A `WARNING` about the input or the database can still come with it, as with
an answer: `detect "Not a licence at all"` says `too few words for text`
and finds no match.

A database is not ready when it is missing, empty (no licences, or a table
of this version's database missing), invalid (another program's file),
unreadable (a symlink loop included), or built by an older LicenseID
(`database: build v13 outdated: current v14`, or `normalization vN
outdated`). Where `update` can put it right, the line ends in the action
`run 'licenseid update', or offline 'licenseid update --source packaged'`:
the second command needs no network. The API raises the same line. `detect`
and the `is-*` commands refuse to answer from a database that is not ready,
rather than exiting 1 for no licence or `false`; `resolve`
reads the list shipped with LicenseID instead, unless `--db` or `--source
database` asks for the database. After an upgrade of LicenseID, run
`licenseid update` once. A database a newer LicenseID built is read, with
the warning `database: build vN newer: current vM` (or `normalization vN
newer`); one in a shape this version cannot read is not ready, with that
line as an `ERROR`, and no `update` to run: use the newer LicenseID. One
without the tables this version knows LicenseID's files by is `invalid`, and
one without the licence texts is `empty`: there too, use the newer LicenseID.

`detect` and the `is-*` commands warn `database: N days old; run 'licenseid
update'` when more than 182 days have passed since `update` built the database
or found no newer list, and still answer. An `update` with nothing to install
counts where it looks up the latest list, or reads a lookup of the last 45 days.
It leaves the warning with `--list spdx-license-list@<version>`, with `--source
packaged`, where it falls back to older or packaged data, and on a database a
newer LicenseID built.

`licenseid --version` prints `licenseid <version>`.
