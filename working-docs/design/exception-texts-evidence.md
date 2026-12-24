---
Created: 2026-12-08
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Exception texts in real licence files: the count before D3

Status (2026-12-24): a dated count, kept as measured. The rule it was made
for is built (D3, PR #327, `exceptiontexts.beside`): the record is item 70 in
[`../implementation/tech-debt-resolved-0-10.md`](../implementation/tech-debt-resolved-0-10.md).

D3 of [`exception-texts.md`](exception-texts.md) refuses a text answer when
an exception text sits right beside the answered licence text. The design
asked for a count on real licence files first, base against branch, with
every answer that turns to none read. This note gives that count, taken
on `main` after D2 (PR #326) with the 3.29.0 bundle that holds all 86
exception texts.

## Corpus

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

## Exception texts found

| Exception | Files |
| --- | ---: |
| `LLVM-exception` | 26 |
| `GCC-exception-3.1` | 5 |
| `fmt-exception` | 2 |
| `Autoconf-exception-generic` and `-3.0` (one text) | 1 |
| `LGPL-3.0-linking-exception` | 1 |

## What D3 would change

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

## Bound on "right beside"

The answered gaps are all 0 words; the headings seen are 6 and 10 words.
D3 takes a gap of at most 10 normalised words, on either side, as right
beside. A wider gap reaches into the next paragraph of a licence file,
which is where a bundled third-party notice starts.

## Recorded, not built: joining `WITH`

Answering `Apache-2.0 WITH LLVM-exception` where the exception text
follows the Apache-2.0 text with no gap would have matched all 12 expected
values. It stays rejected for now, as in the design: the pairing is a
conclusion neither the List nor the file states, and the same adjacency
would pair other texts. The count above is its evidence should it be
reopened: 12 of 12 right, all one pairing, all gap 0.
