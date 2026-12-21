---
Created: 2026-12-21
Last-Modified: 2026-12-21
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# ScanCode's rules as evidence on real licence notices

One measurement, 2026-12-21: how far exact matches of ScanCode Toolkit's
licence rules go on the licence notices of real source files, against
licenseid 0.10.3 and against ScanCode itself. It asks whether known
phrasings kept as data could replace the hand-written notice readers
(`working-docs/design/evidence-and-decision.md`). Nothing was built.

## Corpus

The comment blocks of
[`licence-headers-evidence.md`](../design/licence-headers-evidence.md): the
first comment block of each source file under the Python installations,
`/usr/include`, the npm cache and `/opt` of one Debian development
container, kept where it says "licence" or "license" and has 20 words or
more. 22,548 files, 3,019 distinct blocks.

- **Truth.** 474 blocks carry an SPDX tag; the tag, read by `resolve()`, is
  the truth. Bare deprecated GNU IDs count as their `-only` form. An
  exception (`WITH`) is set aside: the words of a notice do not state the
  `Linux-syscall-note` its tag adds.
- **Bias.** 450 of the 474 are under `/usr/include`: the Linux kernel's
  user-space headers (310 tags name `Linux-syscall-note`) and the C library.
  ScanCode's rules were written from such files (rule names such as
  `gpl-1.0-plus_linux_1`), so the corpus is near their source.

## Methods

- **licenseid 0.10.3.** `detect(text=block)`, the top row at a score of 0.85
  or more (the CLI's answer bar), as in the earlier note.
- **Strict rules.** ScanCode's licence data at commit
  `3c4fddd0e14f9a21a0400683bfa8ae2a9b96da03` (the Hayaku setup of
  [`results-hayaku-speed.md`](results-hayaku-speed.md)): 36,503 `.RULE` and
  2,743 `.LICENSE` files, 36,398 kept after deprecated and false-positive
  rules are dropped. A rule matches where its whole token sequence is in the
  block, contiguous: ScanCode's tokens (lower case, punctuation dropped,
  `{{ }}` marks dropped), no gap, no partial match. Overlapping matches: the
  longest first; a match inside a span already taken is dropped (Hayaku's
  policy). The answer is the one SPDX expression the kept matches give, from
  each licence's `spdx_license_key`; two or more distinct ones are
  "several". Counted for licence texts and notices alone, and for all kinds
  of rule.
- **ScanCode 33.0.0** (PyPI, `scancode -l`): its own detection, partial
  matches and its own decisions included; `detected_license_expression_spdx`
  per file. Its data is newer than the commit above.
- **List headers.** The `standardLicenseHeaderTemplate` of the 79 headers
  in List 3.29.0: the fixed text in order, each piece contiguous, a gap only
  where the template has a variable or an optional part (80 tokens at most).

The scripts ran in a scratch directory and are not in the repository.

## Results on the 474 tagged blocks

Right: the licences of the answer are those of the tag. Variant: right but
for `-only` against `-or-later`. Half: one side of the tag's `OR` or `AND`.

| Method | Right | Variant | Half | Wrong | Several | None |
| --- | --- | --- | --- | --- | --- | --- |
| licenseid 0.10.3 | 261 | 2 | 32 | 4 | 0 | 175 |
| Strict rules, texts and notices | 331 | 1 | 3 | 7 | 14 | 118 |
| Strict rules, all kinds | 338 | 1 | 2 | 9 | 17 | 107 |
| ScanCode 33.0.0 | 353 | 1 | 2 | 11 | 0 | 107 |

licenseid's 261 right and 38 not right agree with the count of item 89
(`tech-debt-resolved-0-10-3.md`), measured by another script.

- **Where the two agree.** Both right on 255 blocks; both no answer on 116.
- **Strict rules right where licenseid is not.** 51 blocks with no answer
  from licenseid, 22 of them `Apache-2.0 WITH LLVM-exception` (one rule
  holds the whole notice, exception included); 21 halves.
- **licenseid's 32 halves are choices.** A kernel notice grants the GPL "or
  alternatively" BSD-3-Clause, MIT, BSD-2-Clause or the OpenIB licence;
  licenseid answers the permissive side, whose whole text the block holds.
  ScanCode has a rule for each whole choice notice
  (`gpl-2.0_or_bsd-new21`), which gives the compound. This is item 91 of the
  roadmap.
- **Strict rules wrong.** Five are kernel notices that name the GPL with no
  version: the rule answers `GPL-1.0-or-later`, which is what the words say;
  the tag says 2.0 because of the kernel's `COPYING`. The rule's own note
  says so: "It should be treated as GPL-2.0 but this cannot be done short of
  knowing what is the license in COPYING". One is ScanCode's data writing an
  exception with `AND` (`GPL-2.0-or-later AND Bootloader-exception`). In the
  last, a GLib header, both tools answer `LGPL-2.0-or-later` where the tag
  says `LGPL-2.1-or-later`.
- **Several.** A block that holds two kinds of notice, such as an
  Apache-2.0 notice and an MIT text, or a GNU notice and a separate grant
  sentence (`lgpl-2.1-plus` beside `lgpl-2.1_required_phrase`): the strict
  matches give both, and nothing decides.

## Results on all 3,019 blocks

| | Blocks |
| --- | --- |
| licenseid answers | 2,162 |
| ScanCode 33.0.0 detects a licence | 2,758 |
| Any strict match | 2,652 |
| Strict texts and notices give one expression | 2,051 |

There is no truth for the untagged blocks; these count answers, not right
ones.

## GNU notices

The 1,203 blocks (1,589 files) the earlier note counts as GNU notices:

| | Blocks |
| --- | --- |
| Hold a List header, read through its template | 41 |
| Strict texts and notices give one expression | 803 |
| Strict texts and notices give several | 400 |

- **The List's headers are too few.** 41 blocks: 39 `GPL-2.0-or-later`, one
  `LGPL-2.1-or-later`, one `GPL-3.0-or-later`. Real notices change the
  address line, the program name, the wrapping and the wording; the List
  keeps one form per licence. Across all 3,019 blocks the templates find
  295, 254 of them the Apache-2.0 header.
- **Most "several" are a decision, not a doubt.** 244 are the GCC headers:
  the GPL-3.0 notice with the GCC run-time exception, and a separate
  warranty disclaimer that ScanCode keys as
  `LicenseRef-scancode-warranty-disclaimer`. 102 are a notice without a
  version (`GPL-1.0-or-later`) beside one with a version
  (`GPL-2.0-or-later`). 32 add the HP permission notice of the C++ library
  headers, which ScanCode's data maps to the SPDX ID
  `Advanced-Cryptics-Dictionary`. Each needs a rule of policy: a disclaimer
  is no licence; a versioned notice says more than an unversioned one; which
  ID a text has is the List's question, not the rule's.

## How many rules

The strict matches used 214 distinct text and notice rules on the 3,019
blocks; 46 of them give 90 per cent of the matches. The most used:
`gpl-3.0-plus_with_gcc-exception-3.1_7` (532 matches),
`lgpl-2.1-plus_284` (289), `apache-2.0_7` (254), `warranty-disclaimer_50`
(245). Ten of the 214 are whole licence texts (`.LICENSE`). The rule files
take 156 MB on disk; ScanCode's data is under CC-BY-4.0.

## Findings

1. Exact matches of known phrasings, kept as data, answer more notices than
   licenseid's readers, with fewer wrong (10 wrong or half against 38): a
   notice is fixed wording, and a store of its forms reads it without a
   regular expression of its own.
2. They also give a choice whole when one rule holds the whole choice
   notice, which licenseid's readers do not yet do (item 91).
3. They do not decide. Several matches, a notice without a version, a
   reference to `COPYING`, a disclaimer: each needs a stated policy. The
   evidence is exact; the answer is a decision on top of it.
4. The List's standard headers alone cover 41 of 1,203 GNU notices: as
   evidence for item 71 they are too few.

## Threats to validity

- One container; the tagged blocks are nearly all from the kernel and the C
  library, close to the sources of ScanCode's rules. A corpus of other
  projects may favour neither.
- The strict matcher is a model of exact rule matching, not Hayaku: Hayaku
  ignores word order within a rule and was not run on these blocks.
- ScanCode 33.0.0 and the strict rules use different data versions.
- Truth is the tag, which may state more than the words (a version from
  `COPYING`, an exception).
- No timing: the strict matcher was a plain Python loop.
