---
Created: 2026-11-28
Last-Modified: 2026-12-29
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Tech debt roadmap: data, environment, speed and docs

The open items on the database and its files, the environment (locale,
platform, concurrent calls), the cost of a call and the user docs. Split
from [`tech-debt-roadmap.md`](tech-debt-roadmap.md) on 2026-11-28 at the
size limit; that file explains the priority score and the item numbers
(shared by the three files, never reused) and links the resolved items.

## 2. `py-spdx-license` reads its data with the locale encoding — Priority 20

`py_spdx_license/ast.py` (v0.0.1) loads `data/licenses.json` and
`data/exceptions.json` at import time with `Path.open("r")` and no
`encoding`, so Python decodes the files with the locale's preferred
encoding. Both files are UTF-8 (JSON must be, RFC 8259), and
`licenses.json` holds non-ASCII text (`é` in `Licence Libre du Québec`,
the en dash `–` in `Data licence Germany – attribution – version 2.0`).

- **Symptom on a legacy locale**: `licenseid` cannot even start.
  `import licenseid.detector` imports `py_spdx_license`, and under
  `LC_ALL=ja_JP.eucJP` (macOS, checked on Python 3.10) every command dies
  with `UnicodeDecodeError: 'euc_jp' codec can't decode byte 0xe2 in
  position 103585` before any output. Other multibyte locales (cp932 on
  Windows, Big5, GBK) should fail the same way; not tested.
- **Silent variant**: a single-byte legacy encoding such as cp1252 (the
  Windows default in many Western locales) decodes without error and gives
  mojibake, for example `Data licence Germany â€“ attribution â€“ version
  2.0`. Seven license names are affected. `licenseid` uses only IDs and
  expressions from this package, so the visible effect there is none today,
  but the package's own `get_license()` data is wrong.
- **Not affected**: UTF-8 locales, `LC_ALL=C` (Python 3.7+ coerces it to
  UTF-8) and `PYTHONUTF8=1`. Python 3.15 makes UTF-8 the default
  (PEP 686), which hides the bug there.
- **Root cause**: missing `encoding="utf-8"` in two `open()` calls
  (`ast.py` lines 21 and 33). Pylint `unspecified-encoding` (W1514) and
  Python's `-X warn_default_encoding` flag exactly this.
- **Upstream fix** (report and send a pull request to
  `github.com/JPEWdev/py-spdx-license`): use
  `p.open("r", encoding="utf-8")`, or `json.loads(p.read_bytes())`, which
  lets the `json` module detect UTF-8 itself. Add a test that runs the
  import under `-X warn_default_encoding -W error`.
- **Workaround until a release**: `PYTHONUTF8=1`, documented in
  `README.md` (2026-09-28); vendoring the two JSON files was not chosen.
  Importing `py_spdx_license` lazily would only move the crash to marker
  detection, so it is not a cure.
- **Status (2026-09-28)**: upstream pull request
  <https://github.com/JPEWdev/py-spdx-license/pull/5> adds the encoding and
  a test (`tests/test_encoding.py`, import under `-X warn_default_encoding
  -W error::EncodingWarning`). With it, licenseid runs under `ja_JP.eucJP`.
  After a release, raise the minimum `py-spdx-license` version, drop the
  README section and close this item.
- **Status (2026-10-30)**: the pull request was still open and only 0.0.1 was
  on PyPI. 0.7.0 ships with the README workaround (the maintainer chose docs
  only over an import shim that would patch `Path.open` during the import,
  or a parser of our own); `licenseid detect` and `--version` fail the same
  way, at import.
- **Status (2026-11-18)**: the pull request was merged upstream on
  2026-11-10, and only 0.0.1 is on PyPI, so the floor stays and the README
  workaround stays (`docs/installation.md`).
- **Status (2026-11-28)**: 0.10.0 loads `py_spdx_license` where an
  expression is parsed (start-up time), so the crash moved, as the
  workaround note above said it would. Under `ja_JP.eucJP` (Python 3.10 and
  3.14) `--version`, a licence text, one ID, a name, a `WITH` expression, a
  tag with one ID and a predicate on one ID answer; `MIT OR Apache-2.0`,
  `MIT AND ISC` and a tag with `OR` die with the same traceback, exit 1.
  `docs/installation.md` says so.
- The CLI matrix flag of this item is `E2-109` (bash) in
  `tools/cli_matrix/baseline.txt`: `resolve 'MIT OR Apache-2.0'` under the
  eucJP locale, a cell added for 0.10.0. `E2-082` to `E2-090`, its flags up
  to 0.9.4, parse no `AND` or `OR` and pass now.
- Impact 2, Risk 3, Effort 2.

## 75. Database leftovers: a file that changes under a program — Priority 10

What is left of the 0.10.0 review; the rest is in
[`tech-debt-resolved-0-10-5.md`](../implementation/tech-debt-resolved-0-10-5.md).
None changes an answer of a normal call. Most are about a file that
changes under a kept detector or a running call:

- `database: 183 days old; run 'licenseid update'` stays after that `update`
  when there is no newer list: `database._skip` does not store the check
  (`last_check_datetime` is written only with the rows). `--force` ends it
  (found 2026-12-29).
- A readable file of a newer build put in its place is read without the
  `build vN newer` warning that opening it gives.
- A file put in place with the same `last_update_datetime` is not seen.
- Another program's file reads `unreadable: no such table: db_metadata` (the
  stamp query fails before the verdict), not `invalid`.
- The second pass of a call that an `update` landed in (`onebuild`) holds a
  read lock through Tier 2, so another `update` then waits to commit (its busy
  timeout: item 46).
- The CLI's record of no answer (`clidetect._input_searches`: `TEXTS`,
  `EXCEPTIONS`) is read after `detect()`, in transactions of its own, so it
  can see the next build.
- A read of a newer file without `license_texts`: it is
  `empty; run 'licenseid update'`, though that `update` refuses to write a
  file of a newer build. `build vN newer`, as for the other tables, would be
  true (found 2026-12-24).
- A file replaced after the handle was built and before its first lookup is
  not judged: `TableCache._stamp` is unknown until then, so `detect("MIT")`
  answers from an older build. Give the stamp `_check_ready` read to the
  cache (review of 0.10.5).
- A reader of 0.10.5 beside an `update` of 0.10.4 on the same file raises
  `database: empty` between that update's transactions, where 0.10.4 answered,
  at times wrongly. It ends when both are 0.10.5: likely decided as it is.
- Ctrl-C in the first milliseconds, while `licenseid/__init__.py` imports
  `typing`, still prints a traceback (5 of 120 runs): a plain
  `TYPE_CHECKING = False` there would close it.

Done when: each is fixed, or decided not to be, with a test.

Impact 2, Risk 3, Effort 4.

## 96. `bench_single.py` no longer runs — Priority 12

Found by the reading of item 95 (2026-12-24). `benchmarks/bench_single_db.py`
fills an in-memory database without the build stamp and the norm columns, so
`LicenseDetector` refuses it (`database: build v1 outdated`).
`bench_compare.py` uses the same modules (not run). `bench_single_matcher.py`,
which repeats the steps of `detect` to trace the tiers, also takes under 20
words as a short text, where `shorttext.SHORT_TEXT_WORDS` is 30.

- **Fix**: retire both for `benchmarks/speedgate`, once what only they
  measure (recall by fixture family, the tier trace) is in `speedgate` or
  judged not needed; or build the database with `tests/packaged_list.py`.
- Impact 2, Risk 1, Effort 2.

## 97. LicenseID 0.12.0: `magika` 2 and Python 3.15 — Priority 20

Decided 2026-12-29: both go into 0.12.0, and 0.11.x stays with `magika` 1
and Python 3.10 to 3.14, so the version tells the dependency. PR #407
(draft) holds the 3.15 work and the checklist.

- `magika` 1 needs `onnxruntime`, which has no wheel for Python 3.15; 2.0
  does not need it. Only a release candidate of 2.0 is out.
- **Fix**: when `magika` 2.0 is final, require it on every Python, check
  that a Pitloom release works with it and raise the release pins, then
  merge PR #407 after a full CI run.
- Impact 3, Risk 2, Effort 2.
