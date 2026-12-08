---
Created: 2026-12-08
Last-Modified: 2026-12-08
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Exception texts in a file: design for item 70

Built: D1 to D4 are merged (PRs #325 to #327) and item 70 is resolved; the
record is in
[`../implementation/tech-debt-resolved-0-10.md`](../implementation/tech-debt-resolved-0-10.md).

Item 70 of [`tech-debt-roadmap.md`](tech-debt-roadmap.md), asked by Pitloom
(handoffs of 2026-11-26, C5, and 2026-11-28, D4): numpy's `LICENSE.txt`
holds the whole GCC Runtime Library Exception 3.1 beside the GPL-3.0 text,
and `TEXTS` names no exception. Can licenseid find exception texts and name
them, or at least flag them? The maintainer decided D1 to D4 on
2026-12-08. D1 is built (`exception_texts`, build 12; see
`working-docs/implementation/data-fetching-and-caching.md`), D2
(`EXCEPTIONS`, `exceptiontexts`) and D3 (`exceptiontexts.beside`, after the
count in
[`exception-texts-evidence.md`](exception-texts-evidence.md)). An exception
text under 40 words (`GNOME-examples-exception`,
`GStreamer-exception-2005`) is never
listed: the `TEXTS` search names no shorter text.

## What licenseid has today

Checked on `main` after PR #324, with the SPDX License List 3.29.0:

- numpy 2.2.6 (`numpy-2.2.6.dist-info/LICENSE.txt`, 47,755 bytes): no
  answer, `REASON=several texts`,
  `TEXTS=BSD-3-Clause BSD-3-Clause-Open-MPI GPL-3.0-only`. The exception
  (lines 201 to 280) is named nowhere; `docs/output.md` says so.
- The database keeps each exception's ID, name, deprecation and pages
  (tables `exceptions` and `license_urls`), never its text.
- The texts exist upstream: all 86 exceptions of 3.29.0 have one
  (`licenseExceptionText`, and `text/<ID>.txt` in the release tarball).
  `spdxdata._of_licenses` keeps only the texts whose ID is a licence, so
  `update` drops them on every source.
- Their size: 83 KB of text, 21 KB gzipped, about 1.6 % of the 1.3 MB
  compact bundle. The shortest is 30 words, the median 108, the longest
  667; none is under `resolvefirst.MIN_TEXT_WORDS`.

## What real files hold

Corpus: the licence files on this machine, 696 distinct files after 749
copies were dropped: 833 Debian `copyright` files and the `LICENSE`,
`COPYING`, `NOTICE` and `licenses/` files of every installed Python
distribution. An exception text counts as held when at least 90 % of its
word 6-grams are in the file (a rough probe, not a matcher).

- 47 files hold at least one whole exception text: 43 Debian files and 4
  Python ones (numpy 2.2.6 and 2.5.3, GCC exception; pypdfium2's
  `icu.txt`, Autoconf exceptions; pypdfium2's `llvm-libc.txt`, LLVM
  exception).
- 25 of the 86 exceptions appear. The most frequent, by files that hold
  the whole text: `Autoconf-exception-generic` 14, `Autoconf-exception-
  generic-3.0` 8, `Bison-exception-2.2` 7, `Autoconf-exception-macro` 7,
  `GCC-exception-3.1` 6, `LLVM-exception` 6, `Libtool-exception` 5,
  `Font-exception-2.0` 4.
- 12 files hold two or more. Some of that is one text inside another:
  `Autoconf-exception-generic` is wholly inside
  `Autoconf-exception-generic-3.0` (all of its 6-grams), and
  `Classpath-exception-2.0-short` inside `Classpath-exception-2.0`;
  `Libtool-exception` and `Autoconf-exception-generic` share 57 to 59 %.

### An answer that drops an exception

pypdfium2's `llvm-libc.txt` is the Apache License 2.0 with the LLVM
exception. `detect` answers `Apache-2.0` at 0.9992, `TEXTS=Apache-2.0
NCSA`: the exception is lost without a sign. By the rule "no answer beats a
doubtful guess", that answer is doubtful: the file's licence is
`Apache-2.0 WITH LLVM-exception`.

The Debian files give answers too (15 at 0.85 or more), but each covers
many parts of a package, and an exception there usually belongs to one
part (a `configure` script): they say little about a project's own
licence file. The PyPI sample of October 2026 holds declared values, not
files, so it cannot count this; a corpus of PyPI licence files would.

## Decisions (the maintainer, 2026-12-08)

Backward compatibility was not weighed: the project is in private alpha.

**D1. Keep the exception texts. Decided: yes.** `spdxdata` keeps them,
`records` writes them to a new table (`exception_texts`, as
`license_texts`), the compact bundle carries them. A new table bumps
`dbschema.BUILD_VERSION`, so every database is rebuilt by `update`; the
bundle and `BUNDLE_VERSION` / `BUNDLE_SHA256` change with the snapshots in
`tests/fixtures/license-list/`. Cost: about 21 KB of bundle and one
rebuild. Every other decision depends on it.

**D2. A field `EXCEPTIONS`, just before `TEXTS`. Decided.** The exception
IDs whose whole text the input holds, in file order (JSON `exceptions`, a
list, `null` when empty), never joined into a `WITH`. A text wholly inside
another that the input also holds is not listed
(`Autoconf-exception-generic` under `-3.0`), as a shorter licence text
inside a longer one is not; two IDs with one text are both listed, as
`SAME_TEXT` lists licences. Found by the `TEXTS` locator (`textlocate`) run
over the exception texts, inside its count limits.

```text
REASON=several texts	EXCEPTIONS=GCC-exception-3.1	TEXTS=BSD-3-Clause ...
```

The two text findings sit side by side and `TEXTS`, the one open-ended
list, stays last. This moves `TEXTS` one place, against "fields are only
appended" (`AGENTS.md`, `docs/output.md`): that rule is restated to hold
from the first stable release. Rejected: after `TEXTS` (it stops being
last for no gain); exception IDs inside `TEXTS` (a reader of `TEXTS` would
take an exception for a licence, or filter on every read); JSON only (the
record would hide a finding that changes how `EXPRESSION` reads).

**D3. No answer when the exception text sits right beside the answered
text (option 2b). Decided, measured first.** Right beside: nothing between
the answered licence text and the exception text but blank lines,
separators or a heading, before or after it. Then `EXPRESSION` is empty,
`REASON=exception text`, exit 1, and `EXCEPTIONS` names it. An exception
text elsewhere in the file leaves the answer as it is and is listed.

| File | Today | With 2b |
| --- | --- | --- |
| pypdfium2 `llvm-libc.txt` (exception 3 lines after the Apache text) | `Apache-2.0`, 0.9992 | none, `exception text`, `EXCEPTIONS=LLVM-exception` |
| pypdfium2 `icu.txt` (exception 300 lines on, in its third-party part) | `Unicode-3.0`, 1.0 | `Unicode-3.0`, `EXCEPTIONS` lists it |
| numpy `LICENSE.txt` | none, `several texts` | none, `several texts`, `EXCEPTIONS=GCC-exception-3.1` |

Before the rule: count on the licence files of the 1,000 most downloaded
PyPI wheels, base against branch, and read each answer that turns to none;
if 2b refuses right answers, fall back to listing only (option 1). Counted
in [`exception-texts-evidence.md`](exception-texts-evidence.md): 12 text
answers turn to none, all `Apache-2.0` beside `LLVM-exception`, none of
them right; "right beside" is a gap of at most 10 normalised words.
Rejected: refusing on any exception text in the file (it refuses
`icu.txt`'s right answer); answering `Apache-2.0 WITH LLVM-exception` (a
conclusion: neither the List nor the file states the pairing, and the
same rule would give `Unicode-3.0 WITH Autoconf-exception-generic-3.0`).

**D4. Declared values stay as they are. Decided.** A tag, field or
`license_id` with `WITH` already resolves (`fonts-wqy-zenhei`'s tag gives
`GPL-2.0-only WITH Font-exception-2.0`). A declaration is never amended by
a text: a file tagged `Apache-2.0` that holds the LLVM exception text
answers `Apache-2.0`, and `EXCEPTIONS` lists the exception beside it.

## Order of work

1. D1: keep the texts (data, schema, bundle), no output change. One PR.
2. D2: `EXCEPTIONS`, with `docs/output.md`, the output-pattern tests and
   the golden; numpy names `GCC-exception-3.1`. One PR.
3. D3: the refusal, after the PyPI count, with the answers it moves listed
   in `tests/harness_changes.py`. One PR.

## For Pitloom, meanwhile

numpy's licence file keeps giving no answer, and nothing names the GCC
exception. Read numpy's declared value through `resolve()`. Once step 2 is
merged, read `EXCEPTIONS` beside `TEXTS`.
