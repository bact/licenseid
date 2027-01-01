---
Created: 2026-12-24
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# The names and URLs `resolve()` reads

The licence names `licenseid.resolve()` reads as one licence: the names of the
SPDX License List, classifier names, titles, BSD names, licence URLs and prose
forms. [The values `resolve()` reads](resolve-values.md) has the IDs, the
compound values and the marks round a value; [the lists page](lists.md) holds
each table, row by row.

## Names of the List

- The List's own licence names are read, where a run of white space reads
  as one space (`MIT  License` is `MIT`, `listed_name`).
- The List name of a deprecated ID is read as that ID is, unless an ID in
  use has the name too (`GNU Free Documentation License v1.3` is `GFDL-1.3`;
  `detect()` does not take this reading for a whole input, see [how
  `detect()` uses `resolve()`](resolve.md#how-detect-uses-resolve)).
- A name followed by a parenthesis (`MIT License (MIT)`) is read as the
  name when the name and the parenthesis are each an ID, a List name or a
  [prose form](#prose-forms) and are one expression (`trailing_name` step);
  if they differ, or only one reads, the value is not read. Where the List
  backs both parts this is read before the classifier table, so `Eclipse
  Public License 2.0 (EPL-2.0)` is `listed_name`.

## Classifier names, titles and BSD names

- The PyPI trove classifier names of the `License ::` family are read from a
  table that records what each name states (`GNU General Public License v3 or
  later (GPLv3+)` is `GPL-3.0-or-later`, category `trove_name`); a name that
  writes a version but not "only" or "or later" (`... v3 (GPLv3)`) is the bare
  ID, `assumed_only`; a name that names no single licence (`BSD License`, `W3C
  License`) or only by usage (`Apache Software License`) stays `unresolved`; a
  name that leaves out the version of its licence is `unresolved` too, even
  where the List holds only one (`Common Public License`), except `Universal
  Permissive License (UPL)`, which is `UPL-1.0`. The table matches case and
  spacing exactly, except that a name it reads as no licence is refused
  however it is written. A path in its real form (`License :: OSI Approved ::
  MIT License`) is read as its name is read alone, with a `trove_path` step.
- The title a licence's own text gives itself is read as that licence,
  from a table (category `text_title`, a `text_title` step): `CC0 1.0
  Universal` is `CC0-1.0`, `Mulan PSL v2` is `MulanPSL-2.0`, and the title
  line `GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007` is the bare
  `GPL-3.0`, `assumed_only`, on one line or several as the text writes it,
  and `CC0` is `CC0-1.0`, the only CC0. Case does not matter, in ASCII
  only, and a run of white space reads as one space.
- Another name a BSD licence is known by is read as that licence, from a table
  (category `alias_name`, an `alias_name` step): `New BSD`, `Revised BSD`,
  `Modified BSD`, `3-clause BSD`, `BSD-3`, `BSD 3`, `BSD3`, `BSD (3 clause)`
  and `BSD (3-clause)` are `BSD-3-Clause`; `Simplified BSD`, `2-clause BSD` and
  `Two-clause BSD` are `BSD-2-Clause`. Each word is the List's (`BSD 3-Clause
  "New" or "Revised" License`) or the OSI's, or the clause count of the ID. A
  final `License` is read as a [prose form](#prose-forms): `New BSD License` is
  `New BSD`, and `New BSD License (BSD-3-Clause)` is read as a prose form with
  its short form, while `New BSD (BSD-3-Clause)` is not. A name with no clause
  count (`BSD`, `BSD License`), `FreeBSD` (the List has a `FreeBSD-DOC` too)
  and a spelling no project declares (`BSD 2`, `BSD 4`) are not read; nor is a
  version (`BSD License v3`). Case does not matter, in ASCII only, and a run of
  white space reads as one space (`New BSD`).

## Licence URLs

A licence URL is read as the licence it names, first of the name readers
(category `license_url`, a `license_url` step, then the steps of the ID
read alone, so a rename reads as it does for the ID). A URL is compared by
a key, not as written: `http` or `https` (or neither, `www.apache.org/...`),
`www.`, a port, a `#fragment`, a trailing `/`, `index.html` and one `.html`,
`.htm`, `.txt` or `.php` are dropped, and case is folded; a query is kept.
What it reads:

- the List's own page of an ID (`https://spdx.org/licenses/MIT`, with
  `.html` or `.json`) and `spdx:MIT`; the pages of NuGet
  (`licenses.nuget.org/MIT`), choosealicense.com and ScanCode LicenseDB,
  which end in an ID (the `detail` of the step is `list page`, or `id in
  path`). On the List's own page, an ID and a `+` is read as the ID with
  the `+` is (`spdx:MIT+` is `MIT+`); NuGet reads one as an expression
  (below), and the other pages read none. A `+` the ID cannot take
  (`GPL-2.0-only+`) names nothing;
- on `licenses.nuget.org`, a path that is a licence expression,
  URL-encoded (NuGet's `licenseUrl` of an expression: `(MIT)`,
  `(Apache-2.0+)`, `MIT%20OR%20Apache-2.0`; detail `expression in path`).
  The path is decoded for that host only, every `%XX` once, and the
  decoded text must hold only letters, digits, `.`, `+`, `-`, brackets and
  single spaces: `%2F`, `%3F`, `%00`, `%C2%A0` and a doubled `%2520` name
  nothing. `AND`, `OR` and `WITH` are in upper case, and each word is a
  licence ID of the List, or an exception ID after `WITH` (a `LicenseRef-*`
  or a loose spelling such as `Apache2` is not). The expression is written
  as `resolve()` writes it
  (`https://licenses.nuget.org/(MIT)%20OR%20ISC` is `ISC OR MIT`). The
  URL is one operand. As an operand of a compound it is refused when it
  names an expression (`ISC AND https://licenses.nuget.org/MIT%20OR%20ISC`:
  `operand names an expression`); a tag reads it as one bracketed word;
- a page the List gives a licence in `seeAlso`
  (`https://www.apache.org/licenses/LICENSE-2.0`, detail `see also`):
  one licence, or a licence and the ID it was renamed to. The GNU pages
  of a family (`X`, `X-only`, `X-or-later`) are the bare deprecated `X`,
  `assumed_only` with both candidates, as the bare ID is read
  (`https://www.gnu.org/licenses/gpl-3.0.html` is `GPL-3.0`);
- a small table of pages the List lacks or gives a licence with its
  variants (`https://opensource.org/license/mit-license` is `MIT`,
  `https://www.mozilla.org/MPL/2.0/` is `MPL-2.0`; detail `alias`);
- one pair of angle brackets round the URL comes off (a `brackets` step),
  and a URL is an operand of a compound (`https://spdx.org/licenses/MIT OR
  ISC`).

A fragment is dropped from a declared URL: it names a place on a page,
so a URL with one reads as its page. A List URL with a fragment adds its
licence to the owners of its page: `Licensing/MIT#enna` and the bare
`Licensing/MIT` page are both refused, as the List gives that page to
`mpich2` and its places to three other licences. A page the List gives
only with a fragment names nothing (`gpl-faq.html`).

What it refuses:

- a page of several licences (`url names several licences: Unicode-3.0,
  Unicode-DFS-2016`), and a page the List gives one licence that offers a
  choice of several (the GlassFish pages: CDDL-1.1 or GPL 2 with the
  Classpath exception);
- a page of exceptions (`url names an exception:
  Classpath-exception-2.0`), and a page of a licence and an exception (`url
  names a licence with an exception: wxWindows, WxWindows-exception-3.1`),
  unless the licence is one of the List's old IDs of both, which is read as
  it is (`https://www.gnu.org/software/classpath/license.html` is the
  deprecated `GPL-2.0-with-classpath-exception`);
- a URL that names nothing (`not found`), and so a host that is not ASCII,
  any other scheme, user information, an IP address or a port above 65535:
  `https://evil.com/licenses/MIT` names no licence, whatever its path ends
  in, and nor does `https://opensource.org/licenses/<ID>` for an ID the OSI
  does not publish;
- a URL inside prose.

## Prose forms

The prose form of one licence is read last, as category `prose_form` (a
`prose_form` step, then the steps of what it reduces to):

- a final `license` or `licence` after a value that names one licence (not
  after a title: `CC0 License` is refused), with a `+` or a `WITH` if it
  has one (`BSD 3-Clause License`, `MIT+ License`);
- `<name> License[,] (Version|v) N` as `<name> N`, or as the List name
  `<name> License N` if both name the same licence (`Apache License,
  Version 2.0`, `Mozilla Public License, Version 2.0`); the word `License`
  may be left out (`Apache Version 2.0`, `Apache, Version 2.0`) and the
  version put in brackets (`Apache License (2.0)`); `Apache Software
  License` and `Academic Free License` with a version are `Apache N` and
  `AFL-N` (a fixed table, and the ID must be listed); `ASL 2.0` stays
  `unresolved`;
- a leading `The` goes with either, or with a List name (`The MIT License`;
  `The MIT` is not read).

One [mark at the end](resolve-values.md#marks-and-end-marks) is left off, as
for any value (`MIT License.`, `MIT License;`). A name that states no licence
(`BSD License`, `W3C License`) and a bare family (`BSD`) stay `unresolved`,
and a prose form is no operand of a compound (`BSD 3-Clause License OR MIT`:
`operand of several words`).
