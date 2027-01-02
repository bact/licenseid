---
Created: 2026-11-09
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Output formats

What the commands print: the default expression, the record of `-v`, JSON
Lines, the word diff, how to read them in a shell, and the format of errors
and warnings. The commands and options are in [cli.md](cli.md), and each
field of `detect`'s record in [detect-record.md](detect-record.md).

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
EXPRESSION=Apache-2.0	METHOD=text	EXACT=true	SCORE=1.0000	SIMILARITY=1.0000	COVERAGE=1.0000	VARIANT_STATED=	SAME_TEXT=	REASON=	CLAUSES=	EXCEPTIONS=	TEXTS=Apache-2.0
```

<!-- markdownlint-enable MD013 -->

The fields of a record, in their order, what each says and which to read
for which question are in [the record of `detect`](detect-record.md); in
JSON each key is in lower case.

### The line and its escapes

One tab separates the fields; a key ends at the first `=`. Read them with `cut
-f` or `awk -F'\t'`. A value is written as it is, except a tab, a carriage
return, a line feed and a backslash, written `\t`, `\r`, `\n` and `\\`, and a
character the locale of standard output cannot encode, written `\xHH`,
`\uHHHH` or `\UHHHHHHHH`; `=` is not escaped, and
`licenseid.result.read_text_field` gives a value back. `--json` is UTF-8 on
every locale. The lines of `resolve -v` and of the other commands are written
the same way.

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
{"clauses":null,"coverage":1,"exact":true,"exceptions":null,"expression":"Apache-2.0","is_fsf_libre":true,"is_osi_approved":true,"is_spdx":true,"lists":[{"id":"spdx-license-list","id_authority":true,"license":"CC0-1.0","name":"SPDX License List","provides":["deprecation","ids","names","texts"],"source":"database","url":"https://github.com/spdx/license-list-data/releases/tag/v3.29.0","version":"3.29.0"}],"method":"text","reason":null,"same_text":null,"score":1,"similarity":1,"texts":["Apache-2.0"],"variant_stated":null}
```

<!-- markdownlint-enable MD013 -->

## Word diff

Diff (visual comparison), here of an Apache-2.0 file with its copyright
line filled in:

```bash
licenseid detect -v LICENSE --diff --top 1
```

Example output (a diff is shown for the top result when it is one licence
matched as text, is not exact and its words differ from the text's, with or
without `-v`; `--diff` with `--json` is a usage error, exit 2). The results go
to standard output and the diff to standard error, so `2>/dev/null` keeps only
the results. Here with `-v`:

<!-- docs-example: run: licenseid detect -v LICENSE --diff --top 1; head;
filled: 2024 Jane Doe -->

<!-- markdownlint-disable MD013 -->

```diff
EXPRESSION=Apache-2.0	METHOD=text	EXACT=false	SCORE=1.0000	SIMILARITY=0.9978	COVERAGE=0.9987	VARIANT_STATED=	SAME_TEXT=	REASON=	CLAUSES=	EXCEPTIONS=	TEXTS=Apache-2.0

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
  nothing after the `=`, but `REASON=` with why (`no match`), `CLAUSES`,
  `EXCEPTIONS` and `TEXTS`;
  `resolve` prints `EXPRESSION=`, `CATEGORY=unresolved` and `TRUST=none`,
  then a `REASON` line; an `is-*` command its keys with nothing after the
  `=`.
- From the first stable release on, fields are only appended to a line,
  never removed, renamed or moved; until then a field may also be inserted
  (`CLAUSES`, before `EXCEPTIONS`). Read a field by its key, not its place.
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
