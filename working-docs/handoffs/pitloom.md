---
Created: 2026-12-06
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Notes to Pitloom

Pitloom reads licences through licenseid and reports what it finds
(handoffs, kept in the repository `bact/pitloom` under `working-docs/`).
This file is the one place for what licenseid tells Pitloom back.

- Before working on an item Pitloom raised, read its row below.
- When such an item closes or moves, add a dated note under "Notes", newest
  first, in plain text the maintainer can paste, and update its row. Say
  which release holds the change (or that it is unreleased, with the PR).
- Send a note only for what is merged; say "once PR #N is merged" for the
  rest.
- Never edit Pitloom's files.

## Items from Pitloom

| Pitloom | Roadmap item | State |
| --- | --- | --- |
| C5, D4: exception texts (numpy, GCC exception) | 70 | PRs #325 to #327, 0.10.2; note of 2026-12-08 |
| C6, D3: certifi's MPL-2.0 notice | 69 | PR #320, 0.10.2; certifi not answered; note of 2026-12-07 |
| D1, D2: the first whole text of a file | 82 | closed, 0.10.1; note of 2026-12-06 |
| Licence families (2026-11-28) | 79, 87 | PRs #323 and #334, 0.10.2; `in_family()` gives None for a text variant, PR #342, 0.10.3; notes of 2026-12-08 and 2026-12-20; `relation()` open |
| Findings 2 to 10 on the contract | 80 | resolved; `tech-debt-resolved-0-10.md`; its leftovers are items 84 and 85, open |
| A file of one `SPDX-License-Identifier` line | 81 | resolved; `tech-debt-resolved-0-10.md` |
| Notes on 0.10.4, 1: "version 3 of the License or greater" | 92 | PR #369, 0.10.5; note of 2026-12-24 |
| Notes on 0.10.4, 2: python-dateutil 3.0.0 `LICENSE` as a text | 92 | PR #376, 0.10.5; note of 2026-12-24 |
| Notes on 0.10.4, 3: dulwich's "dual-licensed" header | 91 | PR #398, 0.10.6; note of 2026-12-24 (0.10.6) |
| Altered licence texts: every difference from the List text | none | `compare()`, PR #404, 0.11.0; note of 2026-12-29 |
| `compare()`: a name at the very end of a licence (7 of 6,352 files) | none | PR #421, 0.11.2; note of 2026-12-30 |
| Name an added clause (Commons Clause); a changed copy beside a whole one | 99 | an input that names the clause gives no answer (`REASON=added clause`), `detect` names its whole text in `CLAUSES`, `compare()` in `clause`, and `licenseid.clauses()` lists it, PRs #436, #437 and #442, 0.11.4; the second copy open |
| "available under the MIT license or the ISC license" gives none | 91 | PR #428, 0.11.3 |
| `compare()`: other names in PSF-2.0, clauses 2 and 4 (matplotlib, mplfinance) | none | PR #431, 0.11.3 |
| Candidate of 0.11.3: names of one licence ("New or Revised BSD") lost the answer; a turned-round clause 4 of BSD-4-Clause hidden; words in HPND's disclaimer `after` | 100 | the first two fixed before the release, PR #432, 0.11.3; HPND: PR #438, 0.11.4 |
| From us: the SBOM's file name takes the project name as written (`LicenseID-`), the wheel the normalised one | none | suggested 2027-01-01, low priority |
| From us: `extract_wheel_sbom.py --require-magika` skipped a file with no content type | none | fixed in Pitloom 0.26.1, which our release now pins |
| A changed HPND text accepted as unchanged | none | closed: `compare()` shows the word (`added`, place `optional`), and Pitloom ignored it; its message of 2026-12-31 |
| AFL-2.1 in simplejson 4.3.0 `LICENSE.txt` read as AFL-2.0 | none | PR #440, 0.11.4; note of 2027-01-01 |
| From us: test `magika` 2.0.0rc0, and allow `licenseid` 0.12 | 97 | its 199 tests pass with 2.0.0rc0, and it sets no limit; candidate 0.12.0rc1 sent 2027-01-02, for Pitloom 0.27 |
| Two whole texts with no title or copyright line between them: `TEXTS` empty | 78 | open |

Open on our side: `relation()` (item 79, waits for Pitloom to ask with the
packages that need it), the leftovers of the
contract findings (items 84 and 85). Roadmap items are in
`working-docs/design/tech-debt-roadmap*.md`; closed ones in
`working-docs/implementation/tech-debt-resolved*.md`.

## Notes

### 2027-01-02: the candidate of 0.12.0

Sent 2027-01-02.

```text
The candidate of licenseid 0.12.0 is ready to test: 0.12.0rc1, on the branch
python-3-15 (PR #407, a draft; not on PyPI).

  pip install "licenseid @ git+https://github.com/bact/licenseid@python-3-15"

1. Raise your limit first: with licenseid<0.12, pip puts 0.11.4 back.
2. Answers and the API are those of 0.11.4. New: Python 3.15, and a build with
   magika 2.0.0rc0. A database of 0.11.4 needs no `licenseid update`.
3. The maintainer's plan: Python 3.15 support, licenseid 0.12 and Pitloom 0.27
   go out together. So please test on 3.15 too, and let 0.27 allow 0.12. We
   release when magika 2.0 is final.
4. A correction: I wrote that our build needs a Pitloom that allows 0.12. It
   does not: 0.26.1 builds 0.12.0rc1, with licenseid 0.11.4 in the build. The
   limit stops only those who install both.

Thank you for the magika 2 tests. Please tell us what you find.
```

### 2027-01-02: `magika` 2 and Python 3.15

Sent 2027-01-02.

```text
A request from licenseid on magika 2 and Python 3.15, not urgent.

licenseid 0.12.0 will support Python 3.15 and build with magika 2. magika 1
needs onnxruntime, which has no 3.15 wheel; magika 2.0.0rc0 (2026-11-19) does
not need it. We wait for the final 2.0.

1. Could you test Pitloom with magika 2.0.0rc0: the content types it gives,
   and the magika version you write in the SBOM?
2. Pitloom 0.26.1 asks for magika>=1.0.3 with no upper limit, so a build that
   does not pin it gets 2.0 on the day it is final. If 2.0 does not fit, a
   limit (<2) in a release before then would protect those builds.
3. Pitloom 0.26.1 asks for licenseid<0.12. Our build runs Pitloom, so we need
   a Pitloom release that allows 0.12 before we release it. We plan no API
   change in 0.12.0 so far, and can give you a candidate to test.

Please tell us what you find, and if you plan a date.
```

### 2027-01-02: 0.11.4 is on PyPI

Sent 2027-01-02.

```text
licenseid 0.11.4 is on PyPI (tag v0.11.4). A database of 0.11.3 needs no
`licenseid update`.

What changed for you
1. simplejson's LICENSE.txt: its AFL part is AFL-2.1, and texts() gives MIT
   and AFL-2.1 for the whole file.
2. Free text that names the Commons Clause gets no answer (REASON=added
   clause); a tag or a field that declares a licence still answers. detect has a
   new key, clauses, for a clause held whole, compare() a key clause in each
   run, and licenseid.clauses() lists them, with no database.
3. compare(): words put into the disclaimer of HPND and HPND-sell-variant
   are `optional`, no longer `after`.
4. "MIT?" gives no answer: its author is not sure.
5. A manifest's lists of accepted licences (liccheck, licensecheck,
   pip-licenses) are not read as its own licence.
```

### 2027-01-01: AFL-2.1 in simplejson

Sent 2027-01-01. Released in 0.11.4.

```text
Your simplejson 4.3.0 report is fixed in LicenseID (PR #440), in the
release after 0.11.3. simplejson leaves out AFL-2.1's closing essay, an
optional part; a copy was compared with all the optional parts or none.

- The AFL part of LICENSE.txt alone: AFL-2.1, was AFL-2.0.
- The whole file: no single answer (two licences); texts() gives MIT and
  AFL-2.1.
- CC-BY-NC-ND-4.0 and CC-BY-NC-SA-4.0 without the closing notice answer
  as themselves, no longer CC-BY-ND-4.0 and CC-BY-SA-4.0.

No API change; no `licenseid update` is needed.
```

### 2027-01-01: 0.11.3 is on PyPI

Sent 2027-01-01, in short; the details went with the release candidates.

```text
licenseid 0.11.3 is on PyPI (tag v0.11.3). The package code is the one you
cleared at 685e086. detect, compare() and is-* refuse a database of 0.11.2
until `licenseid update`; resolve warns.

What changed for you
1. "licensed under A or B" answers both; two names of one licence ("New or
   Revised BSD") are no choice.
2. A licence only named with the Commons Clause gives no answer.
3. compare(): other names in PSF-2.0 and BSD-4-Clause are names, and a
   turned-round clause 4 is `added`.

Still open with us: words put into the disclaimer of HPND can be `after`
(item 100), a sentence before the words of clause 4 (item 100), both
licences for two GNU names with versions in full (item 91).

A suggestion, low priority: name the SBOM's file by the normalised project
name, as the wheel is, and keep the name as written inside it.
```

### 2026-12-31: 0.11.2 is on PyPI

Sent 2026-12-31.

```text
licenseid 0.11.2 is on PyPI (2026-12-31). It fits Pitloom 0.26.0
(licenseid >=0.11.1,<0.12). Same SPDX list (3.29.0): a 0.11.x database needs
no `licenseid update`.

What changes for you
1. compare(): a new name at the very end of a licence (BSD-2-Clause-Views;
   your 7 of 6,352 files) is one `filled` run, place `variable`, and `end`
   takes it in. The run is `open`, so read its words before you accept it.
2. detect(): no answer for a choice of licences that points to a file of
   other terms, and none for half of a choice in a source header with code
   after it.
3. only_common and only_spdx also filter a licence named in a short text.

Still open with us: Commons Clause (item 99), "available under the MIT
license or the ISC license" (item 91), HPND-export-US directly followed by
ISC without its title (item 78). HPND is closed on our side.

Please rerun the 6,352 files and the 457 wheels, and tell us what moved
against 0.11.1.

Two notes on Pitloom 0.26.0, neither blocks us
a. extract_wheel_sbom.py --require-magika skips a non-empty file with no
   contentType (Magika failed and the extension is unknown) as a directory.
b. With content-type.detector = "magika", a file on which identify_bytes
   raises falls back to its extension with no warning.
```

### 2026-12-31: added clauses, a second copy, a choice not read

Sent 2026-12-31.

```text
Thank you. I ran your points 1 to 3 on 0.11.1 and on the release branch of
0.11.2: both behave the same, and 0.11.2 changes none of them.

1. Commons Clause: agreed, now roadmap item 99: a small list of named clauses,
   reported beside the match, and no list of restricting phrases, as you
   advise. The field and its place are not decided. In our run MIT with the
   clause scores 1.0, not 0.834, so do not read the score as a sign of it.
   Until then compare() is the way to see it.
2. A changed copy beside a whole copy: compare() works as you describe. A mark
   for a second place is noted in item 99, at low priority.
3. "available under the MIT license or the ISC license": not intended, a
   wording we do not read yet. It gives no answer, never half of the choice.
   We count real uses before we add it (item 91).
4. HPND: we have not received the text. Please send it with the licence ID
   and what you get from compare() (status and runs), and the version.

0.11.2 is not released yet. We tell you when it is on PyPI, for your rerun
of the 6,352 files and the 457 wheels.
```

### 2026-12-30: `compare()` and a name at the end of a licence

Sent 2026-12-31.

```text
Your report on compare() is fixed on main (PR #421). It is not released yet:
0.11.1 still has the old result.

A new name at the very end of a licence (BSD-2-Clause-Views; your 7 of 6,352
files) is now one "filled" run. It was "missing" plus "added", with the words
behind the licence in the same run. Those words are now "added", place
"after".

  "... policies, either expressed or implied, of Foo Ltd.\n\nint x;"
  before: missing (the List's name), added inside "Foo Ltd.\n\nint x"
  now:    filled "Foo Ltd", added after "int x"

Check these in your rules:

- The "filled" run is accepted and open, and can hold a new term: "Foo Ltd.
  Not for commercial use." is one run. Never pass an open run unread. If you
  trust every accepted run, such a term gets past you; until now it was
  "added".
- "end" now takes the name in, so the text behind "end" is shorter. Read the
  runs, not only that text.
- The run ends at an empty line, or at the first line that ends in a full
  stop, colon, semicolon or the end of a comment. With none within 50 words,
  and in HTML, the old result can still come.

It touches the 15 List texts that end in a replaceable part, MIT among them:
its last word, changed, is now "filled" with accepted False or True as the
template says.

Not changed: words that follow the List's own ending on the same line, with
no full stop, are still "added", place "inside". That is on purpose, as they
go on with the last sentence.

Full rules: docs/compare.md. Another run on your files would be welcome once
it is released.
```

### 2026-12-29: release 0.11.0

Sent 2026-12-29.

```text
licenseid 0.11.0 is on PyPI. Pitloom 0.25.2 requires licenseid <0.11, so
its users stay on 0.10.6 until you raise the cap. No public name is
removed or renamed, and detect() and resolve() answer as in 0.10.6.

When you raise the cap: the database is a new build (13). An older one is
refused ("build v12 outdated", DatabaseNotReadyError; exit 2 in the CLI)
until "licenseid update" is run. Tell your users, or run it for them.

New: LicenseDetector.compare(text, license_id) (PR #404), which you tried
before the merge. This changed since the commit you measured
(b648c3dc):

- A new kind, "omitted": an optional part left out, whole or from its start
  or end, or words of the title. Until now it was "missing" with place
  "optional". If your rule skips "missing" + "optional", change it to skip
  "omitted" only. What is now "missing", "replaced" or "added" with place
  "optional" is a word changed in a part the file keeps, and some licences
  have terms there: LGPL-3.0 has the whole GPL-3.0 as an optional part.
- An "omitted" run is most often a title or an appendix. In a file cut short
  it can be the last terms, so read a long one that is neither.
- Words on the same line as the first or last term are "inside", no longer
  "before" or "after": the "No" of "No permission is hereby granted". After a
  line break, and in HTML, they are still "before" or "after".
- "copyright" is True only for "filled", "before" and "after" runs.

Two kinds of run stay in files nobody altered:

- "missing" + "variable": the "[yyyy] [name of copyright owner]" of an
  Apache-2.0 appendix that was cut, between two "omitted" runs.
- "missing" or "added" + "inside", one list mark alone ("2", "7", "i"): a
  line break falls before "(2)" or "7." in running text, and a mark at the
  start of a line is dropped. The FSF's GPL-2.0 and GPL-3.0 have one and two.

GPL-2.0, GPL-3.0 and LGPL-2.1 files from the FSF also have a "replaced"
"optional" run or two ("a brief" for "an", "licenses" for "philosophy"): the List
has another wording of "How to Apply These Terms".

Full rules: docs/compare.md. Your 3,407 files are worth one more run.
```

### 2026-12-24: release 0.10.6

Sent 2026-12-24.

```text
licenseid 0.10.6 is on PyPI. It fits Pitloom 0.25.2, whose requirement is
licenseid >=0.10.1, <0.11: no public name is removed or renamed, and the
database build is unchanged, so no licenseid update is needed after an
upgrade from 0.10.5. resolve() is unchanged. What can change what you
report, all in detect():

- Point 3 of your notes on 0.10.4 is in it (PR #398): dulwich's
  "dual-licensed" header answers Apache-2.0 OR GPL-2.0-or-later. 29 of its
  34 headers do, each read alone as a comment block; the other 5 have
  another line before the statement and give none. A header read with the
  code after it still gives none.
- The same for two licences named in full in such a sentence ("the MIT
  License and the Apache License, Version 2.0"), and for a README that
  writes the choice as links or as Rust's "Licensed under either of" list
  (PR #399). An SBOM may now hold an OR expression where it held none or
  one of the two. These answers have method "text" and exact false.
- A short choice with a name licenseid cannot read ("dual-licensed under
  the MIT License and the BSD License") gives no answer. It gave MIT at
  score 1 (PR #398).
- A licence that a text denies or puts in the past is no answer (PR #401):
  "not licensed under the MIT License", "no longer the MIT License", "originally
  released under the MIT License". One named outside the denial stays:
  "MIT License. The logo is not covered by the MIT License." is MIT.
- "Sublicense: GPL-3.0-only" in prose is no longer read as a licence
  field (PR #400).

A choice that the same README ends elsewhere ("As of version 2.0, foo is
licensed under the GPL-3.0-only") gives no answer; 0.10.5 answered the later
licence for some of these (PR #403).

Known limits: some ends are missed ("Foo is not dual-licensed any more"), and
the choice is still the answer. "The MIT License no longer applies" still
answers MIT. A few rare sentences lose a right answer: "In the past year the
project was relicensed under the MIT License" gives none.

If a package you scan lost an answer it should have, please send its text.

Details: CHANGELOG.md, section 0.10.6.
```

### 2026-12-24: release 0.10.5

Sent 2026-12-24.

```text
licenseid 0.10.5 is on PyPI (2026-12-24). It fits Pitloom 0.25.2, whose
requirement is licenseid >=0.10.1, <0.11: no public name is removed or
renamed, and the database build is unchanged, so no licenseid update is
needed after an upgrade from 0.10.4. Python 3.11 and later now need
RapidFuzz 4.0.1 or later. What can change what you report:

- Points 1 and 2 of your notes on 0.10.4 are in it (PRs #369, #376):
  "version 3 of the License or greater" gives no answer, and
  python-dateutil's LICENSE read as a text with no file name gives none,
  REASON=several texts.
- A bare fragment that several licences hold word for word (a BSD
  disclaimer alone) gives no answer, REASON=several licenses fit, a new
  value of that field (PR #380).
- `exact` is false for more values: "MIT License." in a manifest field
  (PR #366), and a grant beside a bare deprecated ID that resolve()
  refuses, "licensed under GPL-2.0 or later" (PR #368). The licence
  answered is the same. resolve() itself answers as in 0.10.4.
- detect(license_id=...) gives no answer for an ID with a line break
  before WITH (PR #371).

New, and perhaps of use to you: LicenseDetector(keep_answers=N) keeps the
answers of the last N texts, so a LICENSE file met again in many packages
is not matched again (PR #381; docs/python-api.md, "Keeping answers").
A lookup during a licenseid update no longer finds the database empty
(PR #370).

Still none: dulwich's "dual-licensed" header (point 3 of your notes);
planned for a later release.

Details: CHANGELOG.md, section 0.10.5.
```

### 2026-12-24: points 1 and 2 of your notes on 0.10.4 (PRs #369, #376)

```text
licenseid, on points 1 and 2 of your notes back on 0.10.4. Both are
merged and unreleased; they come with 0.10.5.

1. "version 3 of the License or greater" and "... or any version
   greater": no answer now, as for "version 3 or greater" (PR #369).

2. python-dateutil 3.0.0 LICENSE read as a text with no file name (an
   Apache-2.0 notice, then the BSD-3-Clause text): no answer now,
   REASON=several texts, where it answered Apache-2.0 (PR #376). Among
   1,013 licence files 25 answers move to none this way.

Point 3 (dulwich's header) is not built; it comes after 0.10.5.
```

### 2026-12-23: your notes on 0.10.4

```text
licenseid, on your notes back on 0.10.4 (2026-12-23):

1. "version 3 of the License or greater" and "... or any version
   greater" answering GPL-3.0-only: confirmed. Our reader of those words
   reads only what comes right after the version number. No real header
   or licence file we hold has these forms (0 of 3,019 headers, 0 of
   1,013 licence files). Planned for 0.10.5.

2. python-dateutil 3.0.0 LICENSE: detect(file_path=...) returns
   BSD-3-Clause at score 0.733, under the answer bar of 0.85. detect()
   returns candidates below the bar; the CLI shows none for them
   (REASON=below threshold). So the CLI and file_path agree: no answer.
   Read an API result as an answer only at score >= 0.85. The text path
   (detect(text=...), no file name) answers Apache-2.0 at 0.9187 with
   TEXTS=BSD-3-Clause: the file's Apache notice, half of what it grants.
   A text with no name is not read as a licence file; we will measure
   whether a notice answer should stand beside another licence's whole
   text (0.10.5).

3. dulwich: our note meant its source headers ("Dulwich is dual-licensed
   under the Apache License, Version 2.0 and the GNU General Public
   License ..."), which give none. Its COPYING holds both texts and
   answers Apache-2.0 OR GPL-2.0-or-later, as you found.

4. Exception texts: Apache-2.0 then the LLVM exception gives no licence by
   design (REASON=exception text, EXCEPTIONS=LLVM-exception,
   TEXTS=Apache-2.0); reading "exceptions" would let loom project say why.
```

### 2026-12-23: release 0.10.4

```text
licenseid 0.10.4 is on PyPI (2026-12-23); it holds PRs #353 to #357.
It fits Pitloom 0.25.1 and 0.25.2, whose requirement is licenseid
>=0.10, <0.11: no public name is removed or renamed, and the database
build is unchanged, so no licenseid update is needed after the upgrade.
Answers that move:

- A choice stated in prose beside the texts it offers answers as one
  expression ("dual-licensed under the ISC and MIT licenses" with both
  texts: ISC OR MIT); a choice the input holds half of answers none.
- A Linux kernel dual BSD/GPL header, its "Alternatively, ... GPL"
  paragraph inside the BSD text, answers the choice
  (BSD-3-Clause OR GPL-2.0-only, or -or-later where it grants later
  versions).
- A GNU grant of "version 3 or greater" (or higher, above, and later)
  gives no answer, not -only; "This project is not dual-licensed" no
  longer holds a GNU notice back.
- Still none: dulwich's "Dulwich is dual-licensed under the Apache
  License, Version 2.0 and the GNU General Public License ..." (its
  Apache text is not in the file); planned for a later release.

Details: CHANGELOG.md, section 0.10.4.
```

### 2026-12-20: release 0.10.3

```text
licenseid 0.10.3 is on PyPI (2026-12-20); it holds PRs #338 to #348.
It fits Pitloom 0.25.1 and 0.25.2, whose requirement is licenseid
>=0.10, <0.11: no public name is removed or renamed, and the database
build is unchanged, so no licenseid update is needed after the upgrade.
Answers that move:

- A GNU notice without "or later" now answers its -only ID where one
  sentence grants the licence ("you can redistribute it ... version
  2"), with the warning "variant not stated"; a GNU name near a version
  in other prose still gives none.
- A choice gives neither half: a GNU notice whose grant offers another
  licence ("version 2, or the MIT License"), a "dual licensed" notice,
  a name joined to a GNU licence ("MIT License, at your option GPL
  version 2").
- in_family() gives None, not False, for a licence whose text a
  classifier's licence shares (MPL-2.0-no-copyleft-exception against
  "Mozilla Public License 2.0 (MPL 2.0)"); test "is not True" for the
  old reading.
- licenseid detect <file> reads the file with its name, as
  detect(file_path=...) does, and a LICENSE or COPYING file holding a
  GNU notice is read as a notice: the python-dateutil 3.0.0 LICENSE of
  your rerun now gives the same answer (none) on both paths.

Details: CHANGELOG.md, section 0.10.3.
```

### 2026-12-10: release 0.10.2

```text
licenseid 0.10.2 holds the changes of our notes of 2026-12-07 and
2026-12-08 (PRs #317 to #334). It fits Pitloom 0.25.1 and 0.25.2, whose
requirement is licenseid >=0.10, <0.11: no public name is removed or
renamed. Run licenseid update once after the upgrade: a database of
0.10.1 reports "build v11 outdated". Some answers move (GNU and MPL
notices, a licence text beside an exception text): CHANGELOG.md,
section 0.10.2. A GNU notice without "or later" still gives no answer,
as in 0.10.1.
```

### 2026-12-08: licence families by name and steward (PR #334)

```text
licenseid, replacing the last paragraph of our note of 2026-12-08 on
licence families. Once our PR #334 is merged, in the same unreleased
release:

A family is a line of licences by name and steward, never by
obligations. A licence is in a family when its SPDX License List name
starts with one of the family's stems (BSD, Q Public License), or when
the family's steward publishes it. So these join: 0BSD, BSD-Protection,
BSD-Source-alt-GPL (BSD License); QPL-1.0, QPL-1.0-INRIA-2004 (Qt Public
License (QPL)); CNRI-Python (Python License (CNRI Python License));
Python-2.0, Python-2.0.1 (Python Software Foundation License). ClArtistic and
Libpng stay out: their names are another licence's.

New family "Creative Commons", named by the List prefix: no classifier
names it. 56 IDs; CC0-1.0 is in it and in its own classifier.

  family_of("0BSD")      -> ("BSD License", "Zero-Clause BSD (0BSD)")
  family_of("GPL-2.0-only WITH Classpath-exception-2.0")
      -> ("GNU General Public License (GPL)",
          "GNU General Public License v2 (GPLv2)")
  in_family("CC-BY-4.0", "Creative Commons")  -> True

A licence WITH an exception is read as its licence (it was None), and
so are the seven deprecated GPL IDs with an exception, such as
GPL-2.0-with-GCC-exception (they were in no family). The
generic family comes first: a name with no version, then a line of
versions, then the classifier of one licence (it was sorted by name). A
bare deprecated GNU ID stands for both its twins, as for -only: GPL-2.0
is in no "or later" classifier, and in_family("GPL-2.0", "GNU General
Public License v2 or later (GPLv2+)") is None (it was True).
Rules: docs/python-api.md, section "Licence families".
```

### 2026-12-08: exception texts (PRs #325 to #327)

```text
licenseid, on C5 of your handoff of 2026-11-26 and D4 of 2026-11-28
(exception texts: numpy's LICENSE.txt and the GCC exception):

Built, on main and in the next release (PRs #325, #326, #327). The
database keeps the text of each licence exception, so a database of an
older build reports "build v11 outdated" until you run licenseid update.

EXCEPTIONS (JSON "exceptions", API licenseid.exceptions()): the licence
exceptions whose whole text the input holds, in file order. In the
record it is the field before TEXTS. numpy's LICENSE.txt gives
EXCEPTIONS=GCC-exception-3.1 beside TEXTS; it still gives no answer
(REASON=several texts). An exception text under 40 words is never listed.

A new refusal, REASON=exception text: a licence text with an exception
text right beside it (at most 10 words between them, such as a heading)
gives no answer, where it answered the licence alone. A file holding the
Apache-2.0 text followed by the LLVM exception used to answer Apache-2.0;
it now gives no answer, with EXCEPTIONS=LLVM-exception and
TEXTS=Apache-2.0. Among 4,539 licence files of popular packages this
changed 12 answers, all Apache-2.0 beside LLVM-exception. An exception
text elsewhere in the file leaves the answer as it is.

licenseid never joins an exception to a licence with WITH: neither the
SPDX List nor the file says which licence an exception amends. A declared
value keeps its own WITH (a tag "GPL-2.0-only WITH Font-exception-2.0"
answers that). Record EXCEPTIONS beside TEXTS, each on its own, as you
record TEXTS; if the package declares "Apache-2.0 WITH LLVM-exception",
TEXTS and EXCEPTIONS back it. Rules: docs/output.md, the EXCEPTIONS and
REASON fields.
```

### 2026-12-08: licence families (PR #323)

```text
licenseid, on your licence-families brief of 2026-11-28:

Built, on main and in the next release (PR #323): licenseid.family_of()
and licenseid.in_family(). No database. A family is named by its trove
classifier name.

  family_of("BSD-3-Clause")      -> ("BSD License",)
  family_of("LicenseRef-Mine")   -> ()      no family
  family_of("MIT OR Apache-2.0") -> None    not one licence
  in_family("Apache-2.0", "Apache Software License")  -> True
  in_family("MIT", "Apache Software License")         -> False
  in_family("MIT-0", "MIT License")                   -> False

in_family() takes the classifier name in its exact case, or the whole
"License :: ..." classifier. It gives None for a classifier with no
members (OSI Approved, Public Domain) and for an -only licence against an
"or later" classifier of its line (GPL-2.0-only and GPLv2+): whether that
pair narrows or conflicts is yours to judge until relation() exists.
GNU classifiers hold their line: "v2 or later" holds GPL 2.0 and 3.0,
Lesser "v2" holds LGPL 2.0 and 2.1.

Your family table can go once you depend on that release. Not in any
family yet, waiting for packages that need them: 0BSD under BSD License,
Python-2.0 under either Python classifier, QPL-1.0, ClArtistic, Libpng.
relation() is not built; ask with the packages that need it. Full rules:
docs/python-api.md, section "Licence families"; members and sources:
docs/lists.md, section "Licence families".
```

### 2026-12-07: D3 revised (PR #320)

```text
licenseid, on D3 of your handoff of 2026-11-28, replacing our note of
2026-12-06:

D3 (certifi's LICENSE): gives no answer, as in 0.10.1. Read certifi's
licence from its declared value (resolve()). Once our PR #320 is merged,
an input that is an MPL notice alone answers its licence, and an MPL
notice beside another licence's notice or text gives no answer. certifi's
LICENSE holds prose beside its notice, and no rule we tried kept other
licences out of such prose.
```

### 2026-12-06: D1 to D3 (handoff of 2026-11-28)

Its D3 is replaced by the note of 2026-12-07.

```text
licenseid, on your handoff of 2026-11-28 (D1 to D3):

D1 (one whole licence text inside a longer file, scoring under 0.85):
answered since 0.10.1. Read EXPRESSION. mdurl 0.1.2 and tqdm 4.70.1 give
MIT at SCORE 1.0, and ruff and sympy answer the same way. SIMILARITY is
still measured on the whole file (0.6413 and 0.7248), so use TEXTS, not
SIMILARITY, to tell whether the file holds the whole text.

D2 (several texts, REASON=several texts: numpy, mypy, librt,
exceptiongroup): no answer, by design. The file does not say which text
is the project's and which was copied in from a dependency. Read TEXTS:
its first ID is the first text in the file. If TEXTS includes the licence
the package declares, use that one. Do not take the first ID of a NOTICE
file or of a list of third-party licences. The rule is in docs/output.md
(the paragraph starting "A caller that declares one licence"), in 0.10.1.

D3 (certifi's LICENSE, an MPL-2.0 notice): answers MPL-2.0 once our PR
#320 is merged, in the release after it. An MPL notice that names another
licence beside it still gives no answer.
```
