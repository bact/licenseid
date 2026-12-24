---
Created: 2026-12-08
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Exception texts in a file: decisions and the count (item 70)

Status (2026-12-24): built, in 0.10.2. D1 to D4 are merged (PRs #325
to #327) and item 70 is resolved; the record is in
[`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md),
the fields in `docs/detect-record.md`. This note is kept for the decisions, the
paths rejected and the count D3 rests on
([The count before D3](#the-count-before-d3), a dated count, kept as
measured).

Item 70 of the roadmap, asked by Pitloom
(handoffs of 2026-11-26, C5, and 2026-11-28, D4): numpy's `LICENSE.txt`
holds the whole GCC Runtime Library Exception 3.1 beside the GPL-3.0 text,
and `TEXTS` names no exception. Can licenseid find exception texts and name
them, or at least flag them? The maintainer decided D1 to D4 on
2026-12-08. D1 is built (`exception_texts`, build 12; see
[`data-fetching-and-caching.md`](data-fetching-and-caching.md)), D2
(`EXCEPTIONS`, `exceptiontexts`) and D3 (`exceptiontexts.beside`, after the
count in
[The count before D3](#the-count-before-d3)). An exception
text under 40 words (`GNOME-examples-exception`,
`GStreamer-exception-2005`) is never
listed: the `TEXTS` search names no shorter text.

## What licenseid had before

Checked on `main` after PR #324, before D1, with the SPDX License List
3.29.0:

- numpy 2.2.6 (`numpy-2.2.6.dist-info/LICENSE.txt`, 47,755 bytes): no
  answer, `REASON=several texts`,
  `TEXTS=BSD-3-Clause BSD-3-Clause-Open-MPI GPL-3.0-only`. The exception
  (lines 201 to 280) was named nowhere.
- The database kept each exception's ID, name, deprecation and pages
  (tables `exceptions` and `license_urls`), never its text.
- The texts exist upstream: all 86 exceptions of 3.29.0 have one
  (`licenseExceptionText`, and `text/<ID>.txt` in the release tarball).
  `spdxdata._of_licenses` kept only the texts whose ID is a licence, so
  `update` dropped them on every source.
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
in [The count before D3](#the-count-before-d3): 12 text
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

## The count before D3

D3 refuses a text answer when
an exception text sits right beside the answered licence text
(`exceptiontexts.beside`, PR #327). The design
asked for a count on real licence files first, base against branch, with
every answer that turns to none read. This section gives that count, taken
on `main` after D2 (PR #326) with the 3.29.0 bundle that holds all 86
exception texts.

### Corpus

Two sets of package archives, each archive downloaded once and, where a
SHA-256 was known, checked against it:

- the code packages of a private benchmark of declared licences (PyPI
  sdists, npm, Cargo, Go module zips, RubyGems), each with an expected
  SPDX expression set by hand;
- the 1,000 most downloaded PyPI projects (Hugo van Kemenade's list of
  2026-12-01): the smallest wheel of the latest release, else its sdist.
  One project, pyspark, was too large to read.

From each archive: the files a licence-file name matches (`LICENSE*`,
`LICENCE*`, `COPYING*`, `UNLICENSE*`, `EULA*`, `NOTICE*`, `*license*.md`,
`*license*.txt`) at most three folders below the package root (a Go
module's root is its `module@version` folder), and every one inside a
wheel's `.dist-info`. Only counts and public package names are given here;
the benchmark's own rows stay private.

| | Count |
| --- | ---: |
| Packages | 3,882 |
| Packages with a licence file | 3,352 |
| Licence files read | 4,539 |
| Files answered at 0.85 or more | 4,198 |
| Files holding a whole exception text | 35 (29 packages) |

`detect()` ran on each file; the position of each text was read from the
spans the `TEXTS` search keeps (token offsets in the normalised input),
for the List texts and the exception texts alike.

### Exception texts found

| Exception | Files |
| --- | ---: |
| `LLVM-exception` | 26 |
| `GCC-exception-3.1` | 5 |
| `fmt-exception` | 2 |
| `Autoconf-exception-generic` and `-3.0` (one text) | 1 |
| `LGPL-3.0-linking-exception` | 1 |

### What D3 would change

**Text answers beside an exception text: 12 files, all `Apache-2.0`**
(scores 0.8854 to 1.0). In each the `LLVM-exception` text starts at the
word after the Apache-2.0 text ends: a gap of 0 normalised words. They are
eight Cargo crates (linux-raw-sys, rustix, wasi-tokio, wasip2,
wit-bindgen, wit-bindgen-core, wit-bindgen-rust-macro, wit-writer), two
files of llvmlite, and torch's licences of NVTX and the LLVM OpenMP
runtime. Every expected value of the benchmark among them is
`Apache-2.0 WITH LLVM-exception`, and seven of the files are named
`LICENSE-Apache-2.0_WITH_LLVM-exception`. So D3 refuses 12 answers, each
incomplete, and no right one.

**Declared answers: 4 files** (playwright's `Unicode-3.0` tag, pyarrow's
`Apache-2.0 OR MIT` tag). D4 keeps them; `EXCEPTIONS` lists the exception.

**No answer already: 19 files** (`several texts`). They list `EXCEPTIONS`
since D2, and D3 leaves them as they are. Most hold an exception text right
beside a List text too: in eleven (nine NVIDIA wheels, kanalizer,
lexical-write-float) `LLVM-exception` follows an Apache-2.0 text with no
gap; in the two cuDNN wheels `fmt-exception` follows an MIT text with no
gap. numpy and scipy put the GCC exception 6 words before the GPL-3.0
text (its heading, "GNU General Public License version 3"); caddy puts
the LGPL linking exception 10 words before the LGPL-3.0 text (its heading
and date).

**Not seen:** a text answer with an exception text elsewhere in the file
(pypdfium2's `icu.txt` of the design). The rule that keeps such an answer
is still needed; the corpus does not exercise it.

**Not caught: a text the search does not name.** The rule reads the
spans of the `TEXTS` search, so a licence text it does not find whole (an
edited copy, or one a look-alike doubts) keeps its text answer even with an
exception text right after it. In a sweep of 413 List texts, each with
words dropped and the `LLVM-exception` text added after it, 25 kept their
answer that way (OLDAP-1.1, MS-PL, Vim, IJG among them). The corpus above
holds no such file. Widening the rule to every text answer would refuse on
a text match of any quality: left for a measured need.

### Bound on "right beside"

The answered gaps are all 0 words; the headings seen are 6 and 10 words.
D3 takes a gap of at most 10 normalised words, on either side, as right
beside. A wider gap reaches into the next paragraph of a licence file,
which is where a bundled third-party notice starts.

### Recorded, not built: joining `WITH`

Answering `Apache-2.0 WITH LLVM-exception` where the exception text
follows the Apache-2.0 text with no gap would have matched all 12 expected
values. It stays rejected for now, as in the design: the pairing is a
conclusion neither the List nor the file states, and the same adjacency
would pair other texts. The count above is its evidence should it be
reopened: 12 of 12 right, all one pairing, all gap 0.

## Order of work

1. D1: keep the texts (data, schema, bundle), no output change. One PR.
2. D2: `EXCEPTIONS`, with `docs/output.md`, the output-pattern tests and
   the golden; numpy names `GCC-exception-3.1`. One PR.
3. D3: the refusal, after the PyPI count, with the answers it moves listed
   in `tests/harness_changes.py`. One PR.

## For Pitloom

Told on 2026-12-08, once D1 to D3 were merged: the note in
[`../handoffs/pitloom.md`](../handoffs/pitloom.md).
