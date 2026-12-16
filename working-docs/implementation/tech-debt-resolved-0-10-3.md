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
- the rest of the sentence after the version offers no more terms ("or",
  "with", "except", "but", "plus": "or the Mozilla Public License", "with
  this exception") and asks no question;
- the input is no Debian `copyright` file of several `License:` stanzas,
  each of which covers some files only;
- nothing doubts it (`HeaderGrant.doubted`, item 73).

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

Known risk: the notice's "it" is not read. A notice quoted for a dependency
("It uses the readline library. The readline library is free software; you
can redistribute it ...") is read as the input's.

Measured on `main` and the branch (List 3.29.0; answer at 0.85):

| Set | Base | Branch |
| --- | --- | --- |
| Real header blocks with an SPDX tag (304): right / wrong | 122 / 3 | 150 / 3 |
| GNU notice blocks (791): answered | 665 | 669 |
| Files naming a GNU licence in full (101): answered | 86 | 94 |
| The List's 86 exceptions alone: answered | 0 | 2 |

Every moved answer was read by hand: each is a grant sentence of the licence
answered (lazr, launchpadlib, wadllib, zscheduler's "LGPL V3"; Debian
`copyright` files of netbase, hostname, linux-libc-dev; the Linux kernel's
Ubuntu copyright). The two exceptions are `389-exception` and
`CLISP-exception-2.0`, whose List texts open with a GPL-2.0 notice:
`GPL-2.0-only`, with the exception in `EXCEPTIONS`. The 15 exceptions that
answered under PR #319 (`Qt-LGPL-exception-1.1` gave `LGPL-2.1-only`) give none.
Beside a GPL-2.0, GPL-3.0 or LGPL-2.1 notice, each exception text answers the
notice's own version. The prose of the 0.10.2 review (an FAQ, "NOT licensed
under", a migration note, "install CMake version 3") gives none. In the golden,
two mixed-content READMEs and four short values go from 0.836 to 0.855
(`tests/harness_changes_notice.py`, `harness_changes_shortnotice.py`).

## Item 88: no half of a choice of licences answers (2026-12-16)

A GNU notice or a licence name that is one half of a choice ("LGPL version
2.1 or the Mozilla Public License version 1.1") answered that half. Now none
answers, wherever the half came from:

- The notice reader (`gplheaders`): a grant sentence whose rest, after its
  version and "or later" phrase, holds "or", "but" or "plus" is
  `HeaderGrant.shared`, "or later" or not. "With" and "except" (an
  exception) are no choice: the grant is not sure, as before, but the
  input still answers. A header with no full stop ends its sentence at a
  new line that starts with a capital, not "Or". A "dual licensed" input
  (also "dual-license") doubts an "or later" grant too.
- The text tier: it matched the notice's own words in the List's header
  texts (`GPL-2.0-only` 0.9421 for "GPL version 2 ..., or the Mozilla
  Public License version 1.1"). Where a grant sentence is shared
  (`offers_a_choice`), no Tier 1 or 2 result answers (`detector`), as an
  MPL notice beside another licence gives none (`markerfloor`).
- The name tier (`namegnu.joins_a_gnu_licence`, a rule of
  [`name-rules.md`](name-rules.md)): a name joined to a GNU licence in its
  sentence, the joining word touching both names. A GNU short name ("GPL
  version 2") names no ID of the List, so the "another ID" rule did not see
  it.

A grant sentence also accepts "modify it either under" (cairo's header), and
the "or later" phrase that the GPL's appendix holds is no grant of the input
(`sample`). Measured base (item 89's branch) against branch:

| Set | Moved |
| --- | --- |
| PyPI licence values (462) | none |
| Files naming a GNU licence in full (101) | CKEditor's "dual-license model" (`GPL-2.0-or-later`) gives none |
| GNU notice blocks (791) | none |
| Real header blocks with an SPDX tag (474) | three Xen headers, `(GPL-2.0 WITH Linux-syscall-note) OR MIT`, no longer answer `MIT` |
| Golden | none |

An independent adversarial review found two false drops in the first
draft, both fixed with a test row each: a join anywhere in the sentence
("MIT License and is GPL compatible", "Apache License 2.0 / not GPL") and a
header with no full stop whose next line held "but" or "with" (base and
branch now both answer `GPL-2.0-only`). Every List text (708 licences, 86
exceptions) keeps its answer.

Leftovers (a choice read as `X OR Y`, the tie nudge over the bar, a short
input that names two GNU licences answering `MPL-2.0`) are item 91 of the
roadmap.
