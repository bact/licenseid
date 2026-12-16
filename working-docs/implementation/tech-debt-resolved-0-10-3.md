---
Created: 2026-12-16
Last-Modified: 2026-12-16
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolved tech debt, from item 89 (2026-12-16)

Items of [`../design/tech-debt-roadmap.md`](../design/tech-debt-roadmap.md)
resolved from item 89 on, split from
[`tech-debt-resolved-0-10.md`](tech-debt-resolved-0-10.md) at the size limit.

## Item 89: a GNU notice's "-only" needs a grant sentence (2026-12-16)

PR #319 scored a GNU notice without "or later" 0.90 (answer 0.855), but
`gplheaders.header_grants` paired any GNU name with any version within 1,000
characters, so prose answered; 0.10.2 put the score back to 0.88 (no
answer). Now an "-only" grant scores 0.90 only where its sentence grants the
licence (`HeaderGrant.granted`, `gplheaders._grant_sentence`):

- the words between the sentence's start and the GNU name end in a grant
  lead: a subject that is the text itself ("This program is", "The file
  is", optionally "free software" and "made") and a verb ("licensed",
  "released", "distributed", "available", "provided"), or "you can (may)
  redistribute it and/or modify it", then "under", "the terms (and
  conditions) of", "the"; or the sentence's first word is the verb
  ("Licensed under the GNU ...") where its start is within 300 characters;
- the version is in the same sentence, after the name: no full stop, "!" or
  "?" before white space, or blank line, between them (";" and "," do not
  end it: "Foundation; version 2");
- nothing doubts it (`HeaderGrant.doubted`, item 73).

A word between verb and name ("is NOT licensed under", "code under", "the
MIT licence, unlike the GNU ...") is no lead. `licence_grants` gives each
licence once by its surest grant, so a mention before the notice does not
hide it. A whole input that is one notice (`sole_grant`, item 47) is a
declaration, granted as a sentence is. Under `--variant as-written` a notice
that never says "only" answers the bare deprecated ID (`GPL-2.0`), with its
`-only` twin's text and similarity (the bare row has none;
`variants.notice_id`, `MarkerDetector._notice_candidate`).

Measured on `main` and the branch (List 3.29.0; answer at 0.85):

| Set | Base | Branch |
| --- | --- | --- |
| Real header blocks with an SPDX tag (304): right / wrong | 122 / 3 | 150 / 3 |
| GNU notice blocks (791): answered | 665 | 673 |
| Files naming a GNU licence in full (101): answered | 86 | 94 |
| The List's 86 exceptions alone: answered | 0 | 2 |

Every moved answer was read by hand: each is a grant sentence of the licence
answered (lazr, launchpadlib, wadllib, zscheduler's "LGPL V3"; Debian
`copyright` files of ucf, netbase, hostname, linux-libc-dev). Three Debian
files that name other licences too (liblqr, libselinux, libaudit-common)
answer their first granted licence, as their "or later" notices did before.
The two exceptions are `389-exception` and `CLISP-exception-2.0`, whose
List texts open with a GPL-2.0 notice: `GPL-2.0-only`, with the exception in
`EXCEPTIONS`. The 15 exceptions that answered under PR #319
(`Qt-LGPL-exception-1.1` gave `LGPL-2.1-only`) give none. Beside a GPL-2.0,
GPL-3.0 or LGPL-2.1 notice, each exception text answers the notice's own
version. The prose of the 0.10.2 review (an FAQ, "NOT licensed under", a
migration note, "install CMake version 3") gives none. In the golden, two
mixed-content READMEs and four short values go from 0.836 to 0.855
(`tests/harness_changes_notice.py`, `harness_changes_shortnotice.py`).
