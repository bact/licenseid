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

- the sentence starts with a grant: a subject that is the text itself
  ("This program is", "This file is", optionally "free software" and
  "made") and a verb ("licensed", "released", "distributed", "available",
  "provided"), or the verb alone as its first word ("Licensed under the GNU
  ..."), then "under", "the terms (and conditions) of", "the"; or the
  sentence holds the notice's "you can (may) redistribute it and/or modify
  it under"; its start is within 300 characters of the name;
- between the name and its version stand only a comma, the short name
  ("(the "GPL")") or "as published by the Free Software Foundation" (then
  ",", ";", "only" or "in"): the only gaps of the measured notices; any other
  words may be another thing's version ("..., and requires Python version
  3");
- the rest of the sentence after the version holds only "of the License",
  "only", the short name, "as published by the Free Software Foundation",
  "dated June, 2007", the name again in brackets ("(GPLv2)"), and marks; any
  other words may grant more ("or the Mozilla Public License", "with this
  exception", "and newer", "onwards"), and the sentence asks no question;
- the input is no Debian `copyright` file of several `License:` stanzas,
  each of which covers some files only;
- nothing doubts it (`HeaderGrant.doubted`, item 73): a grant no reader
  reads ("or greater"), "dual licensed", and anywhere in the input an
  exception or an added permission ("As a special exception", "Additional
  permission under GNU GPL version 3 section 7"; the font exception aside,
  read into the answer) or another licence by name, in its own case ("a dual
  BSD/GPLv2 license", "Everything else is MIT licensed").

A word before the subject ("None of the code is", "If this library is") or
between verb and name ("is NOT licensed under", "code under") is no grant,
nor is "The library is", in a README often a dependency. A sentence ends at
a full stop, "!" or "?" before white space, or a blank line (`\r\n` too);
";" and "," do not end it ("Foundation; version 2"). `licence_grants` gives
each licence once by its surest grant, so a mention before the notice does
not hide it. A whole input that is one notice (`sole_grant`, item 47) is a
declaration, granted as a sentence is, unless it holds a "?". Under
`--variant as-written` a notice that states no "only" of its licence
(`ranking.only_signal`) answers the bare deprecated ID (`GPL-2.0`, and
`GPL-2.0 WITH Font-exception-2.0`), with its `-only` twin's text (the bare
row has none; `variants.notice_id`, `MarkerDetector._notice_candidate`).

Known risks: the notice's "it" is not read. A notice quoted for a dependency
("It uses the readline library. The readline library is free software; you
can redistribute it ...") is read as the input's. An "or later" past the
1,000 characters read after the name is not seen.

Measured on `main` and the branch (List 3.29.0; answer at 0.85):

| Set | Base | Branch |
| --- | --- | --- |
| Real header blocks with an SPDX tag (474): licence part right / wrong | 151 / 123 | 176 / 123 |
| GNU notice blocks (791): answered | 665 | 669 |
| Files naming a GNU licence in full (101): answered | 86 | 90 |
| PyPI licence values (462): answered | | 3 more |
| The List's 86 exceptions alone: answered | 3 | 3 |

Every moved answer was read by hand: each is a grant sentence of the licence
answered (lazr, launchpadlib, wadllib, zscheduler's "LGPL V3"; Debian
`copyright` files of netbase, hostname, linux-libc-dev; the Linux kernel's
Ubuntu copyright; 25 Linux `uapi` headers tagged `GPL-2.0 WITH
Linux-syscall-note`, whose text holds the notice only; PyPI's "GNU Lesser
General Public License (LGPL), Version 3"). The 15 exceptions that answered
under PR #319 (`Qt-LGPL-exception-1.1` gave `LGPL-2.1-only`) give none.

A second, independent review found wrong `-only` answers in the first
draft, now refused, each with a test row: a grant worded as no reader reads
("and newer", "onwards"), an exception or a second licence in another
paragraph, "a dual BSD/GPLv2 license". It also found the gap between name
and version quadratic on a run of spaces (two classes side by side).
Beside a GPL-2.0, GPL-3.0 or LGPL-2.1 notice, each exception text answers the
notice's own version. The prose of the 0.10.2 review (an FAQ, "NOT licensed
under", a migration note, "install CMake version 3") gives none. In the golden,
two mixed-content READMEs and four short values go from 0.836 to 0.855
(`tests/harness_changes_notice.py`, `harness_changes_shortnotice.py`).
