# Changelog

<!-- pyml disable md024 -->

All notable changes to this project will be documented in this file.

The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.12.0rc1] - 2027-01-02

### Added

- Python 3.15 support; 3.10 to 3.14 stay supported ([#407])

### Changed

- Building from source uses `magika` 2 and no longer needs `onnxruntime`
  ([#407])

## [0.11.4] - 2027-01-02

### Added

- `detect` names a clause added to a licence whose whole text the input holds
  (`CLAUSES=Commons-Clause-1.0`, JSON and API `clauses`), and `compare()` names
  it in each run with words of it (`clause`) ([#437])
- `licenseid.clauses()` lists those clauses, with an answer or without, and
  needs no database ([#442])

### Changed

- **Breaking change:** a question mark right after a licence
  (`SPDX-License-Identifier: MIT?`, `License: MIT (?)`) gives no answer, as in
  `resolve`: its author is not sure. Take the mark off where it means nothing
  ([#434])
- **Breaking change:** a text, notice or name in an input that names the
  Commons Clause gives no answer (`REASON=added clause`), not the licence
  alone; read the licence of an unchanged text from `TEXTS` ([#436])

### Fixed

- `compare()` no longer calls a sentence put into the disclaimer of HPND or
  HPND-sell-variant, or into the last lines of X11, bzip2-1.0.6 and
  TU-Berlin-2.0, `after` the licence: its place is `optional` ([#438])
- A stated choice of licences gives no answer where the work has moved to a
  licence that is not open ("the Business Source License"), where each licence is
  for a part ("MIT for the library"), or in "You may use this logo under ..."
  ([#439])
- "This crate is dual licensed under ..." and "You can use it under ..." are
  read as "This library ..." and "You may use it ..." are; a long line of many
  such sentences no longer takes time by the square of its length
  ([#439])
- A copy of a licence that leaves out some of its optional parts, not all, is
  read as that licence: CC-BY-NC-ND-4.0 without its closing notice answered
  `CC-BY-ND-4.0`, and AFL-2.1 in simplejson `AFL-2.0`; `TEXTS` names it too ([#440])
- The licences that a project accepts in its dependencies, as it lists them for
  liccheck, licensecheck or pip-licenses, are no longer read as its own:
  dinglehopper answered `LGPL-2.0-or-later` ([#443])

## [0.11.3] - 2027-01-01

### Changed

- **Breaking change:** the database keeps more replaceable parts of licence
  texts (build 14): run `licenseid update` after the upgrade, else `detect`,
  `compare()` and `is-*` refuse it (`build v13 outdated`), and `resolve` warns
  and reads the list in the package ([#431])

### Fixed

- A licence only named with the Commons Clause ("MIT License with Commons
  Clause") gives no answer. A tag, a field or a licence text beside the clause
  still answers the licence without it ([#427])
- A choice in plain words ("licensed under the Apache License, Version 2.0 or
  the MIT license") answers both licences; many Rust packages got one of them
  or none ([#428])
- A tag deep in a long file of bundled licences (the `LICENSE` of matplotlib or
  Node.js) no longer answers for the whole file: it gets no answer ([#429])
- `compare()` gives another holder's name in the PSF-2.0 notice and in its
  clause 4 as `filled`, not as `missing`, `replaced` or `added`, and so in
  clause 4 of BSD-4-Clause ([#431])

## [0.11.2] - 2026-12-31

### Changed

- **Behaviour change:** `detect` gives no answer for a choice of licences
  followed by a pointer to a file of other terms ("See LICENSE-COMMERCIAL for
  details."), not the choice ([#418])
- **Behaviour change:** `only_common=True` (and `only_spdx`) also drops a
  licence that a short text names: "licensed under the JSON License" gives no
  answer (migrate: leave the option out) ([#420])
- **Behaviour change:** `compare()` gives a new name at the very end of a licence
  as one `filled` run (was `missing` and `added`), and `end` takes it in; it can
  hold a new term, so read each `open` run ([#421])

### Fixed

- A choice of licences in a source file's header is answered with its code
  after it, and with more pointers after it ("See the LICENSE file.") ([#418])
- Half of a choice in a source file's header is no answer where code follows:
  "dual licensed under the Apache License, Version 2.0, and the BSD License."
  above code gave `Apache-2.0`

## [0.11.1] - 2026-12-29

### Fixed

- An `update` that finds no newer list ends the warning
  `database: N days old` ([#409])
- A README that names its work in its choice ("## License", "Foo is
  dual-licensed under ...") answers the choice, not one licence of it
  ([#410])
- "Either of the following licenses:" before two texts answers the choice
  where nothing else follows (the MIT and ISC texts gave none) ([#411])
- A copyright line right before or after a choice of licences is no part of
  it: jQuery's header no longer answers `GPL-2.0-only`, half its choice
  ([#412])
- A choice that names a GNU licence by its acronym and version ("the MIT or
  GPL Version 2 licenses", JSZip's "or the GPLv3 license") answers both
  ([#413])

## [0.11.0] - 2026-12-29

### Added

- `LicenseDetector.compare(text, license_id)`: every difference in words
  between a text and one licence's SPDX text, each with its place
  ([#404])

### Changed

- **Breaking change:** the database keeps the optional parts of each licence
  text (build 13): run `licenseid update` after the upgrade, else
  `detect`, `resolve` and `is-*` refuse it (`build v12 outdated`) ([#404])

## [0.10.6] - 2026-12-24

### Changed

- **Behaviour change:** `detect` answers a choice of two licences that are only
  named (`Dual-licensed under the MIT License and the Apache License, Version
  2.0`: `Apache-2.0 OR MIT`; dulwich's header: `Apache-2.0 OR
  GPL-2.0-or-later`), short inputs too; not where another sentence ends the
  choice (`no longer dual-licensed`) ([#398], [#403])
- **Behaviour change:** `detect` gives no answer for a short choice with one
  name it cannot read (`dual-licensed under the MIT License and the BSD
  License`), not `MIT` at score 1 ([#398])
- **Behaviour change:** `detect` answers a README's choice of two licences
  written as links (`Dual-licensed under [MIT](LICENSE-MIT) or [Apache
  2.0](LICENSE-APACHE)`) or as Rust's `Licensed under either of` list:
  `Apache-2.0 OR MIT` ([#399])

### Fixed

- **Behaviour change:** a licence that a text denies or puts in the past (`not
  licensed under the MIT License`, `no longer the MIT License`, `originally
  released under the Apache License 2.0`) is no answer, unless the text also
  names it ([#401])
- A word inside a longer one no longer counts: `Sublicense: GPL-3.0-only` in a
  longer text is no licence field, and a text headed `# Setupware License` is
  no README, so LGPL-2.1 answers `LGPL-2.1-only`, not `-or-later` ([#400])

## [0.10.5] - 2026-12-24

### Added

- `LicenseDetector(keep_answers=N)` keeps the answers of the last *N* texts,
  so a licence file met again is not matched again ([#381])

### Changed

- **Behaviour change:** `detect` gives no answer (`REASON=several texts`)
  where its best match is one licence but the one whole text found is
  another's (python-dateutil's licence text on standard input) ([#376])
- **Behaviour change:** `detect` gives no answer for a bare fragment that
  the texts of several licences hold word for word (a BSD disclaimer, the last
  sections of the GPL-2.0 terms) and that names none of them, not the one
  the sort picked; `REASON=several licenses fit` ([#380])
- Python 3.11 and later need RapidFuzz 4.0.1 or later: faster on long texts;
  a text's score can differ slightly from Python 3.10's ([#383])

### Fixed

- Ctrl-C while the command line loads exits 130 with no traceback ([#365])
- **Behaviour change:** a manifest `license` field that is a licence name
  with an end mark (`MIT License.`) is no longer exact, as `resolve()` reads
  it, so `--exact` gives no answer for it ([#366])
- **Behaviour change:** a short value `resolve()` refuses but `detect` reads
  by a grant beside a bare deprecated ID (`licensed under GPL-2.0 or later`,
  `# GPL-2.0 or later`) is no longer exact, so `--exact` gives no answer
  for it ([#368])
- `detect` gives no answer for a GNU grant of "version 3 of the License or
  greater" or "or any version greater", as for "version 3 or greater"
  ([#369])
- A `detect` or `resolve` started while `update` runs no longer finds the
  database `empty`, and an `update` that fails leaves the database as it was
  ([#370])
- **Behaviour change:** `detect(license_id=...)` and `--id` follow
  `resolve()`'s character rules: a line break before `WITH` gives no answer,
  and a control character U+001C to U+001F at an end is not exact ([#371])
- A `LicenseDetector` or read-only `LicenseDatabase` in use whose file is
  replaced by an older build's refuses it (`build vN outdated`) at the next
  lookup, instead of answering from it ([#372])
- `detect()` and the `detect` command match again on the new database when
  an `update` lands during the match, not from a mix of both ([#377])
- `detect(exclude=...)`: with the name a short text holds excluded, a text
  that only resembles the words left is no answer (`CAL-1.0` for a Creative
  Commons sentence) ([#378])
- `detect`, `is-*`, `detect()`, `is_*()` and `resolve()` with a database
  refuse an outdated one that a crashed writer left with a journal, as
  `build vN outdated`, instead of answering from it ([#379])

[#365]: https://github.com/bact/licenseid/pull/365
[#366]: https://github.com/bact/licenseid/pull/366
[#368]: https://github.com/bact/licenseid/pull/368
[#369]: https://github.com/bact/licenseid/pull/369
[#370]: https://github.com/bact/licenseid/pull/370
[#371]: https://github.com/bact/licenseid/pull/371
[#372]: https://github.com/bact/licenseid/pull/372
[#376]: https://github.com/bact/licenseid/pull/376
[#377]: https://github.com/bact/licenseid/pull/377
[#378]: https://github.com/bact/licenseid/pull/378
[#379]: https://github.com/bact/licenseid/pull/379
[#380]: https://github.com/bact/licenseid/pull/380
[#381]: https://github.com/bact/licenseid/pull/381
[#383]: https://github.com/bact/licenseid/pull/383
[#398]: https://github.com/bact/licenseid/pull/398
[#399]: https://github.com/bact/licenseid/pull/399
[#400]: https://github.com/bact/licenseid/pull/400
[#401]: https://github.com/bact/licenseid/pull/401
[#403]: https://github.com/bact/licenseid/pull/403
[#404]: https://github.com/bact/licenseid/pull/404
[#407]: https://github.com/bact/licenseid/pull/407
[#409]: https://github.com/bact/licenseid/pull/409
[#410]: https://github.com/bact/licenseid/pull/410
[#411]: https://github.com/bact/licenseid/pull/411
[#412]: https://github.com/bact/licenseid/pull/412
[#413]: https://github.com/bact/licenseid/pull/413
[#418]: https://github.com/bact/licenseid/pull/418
[#420]: https://github.com/bact/licenseid/pull/420
[#421]: https://github.com/bact/licenseid/pull/421
[#427]: https://github.com/bact/licenseid/pull/427
[#428]: https://github.com/bact/licenseid/pull/428
[#429]: https://github.com/bact/licenseid/pull/429
[#431]: https://github.com/bact/licenseid/pull/431
[#434]: https://github.com/bact/licenseid/pull/434
[#436]: https://github.com/bact/licenseid/pull/436
[#437]: https://github.com/bact/licenseid/pull/437
[#438]: https://github.com/bact/licenseid/pull/438
[#439]: https://github.com/bact/licenseid/pull/439
[#440]: https://github.com/bact/licenseid/pull/440
[#442]: https://github.com/bact/licenseid/pull/442
[#443]: https://github.com/bact/licenseid/pull/443

## [0.10.4] - 2026-12-23

### Changed

- **Behaviour change:** `detect` answers a choice of licences stated in prose
  beside their texts ("dual-licensed under the ISC and MIT licenses") as one
  expression (`ISC OR MIT`); a choice it holds half of answers none ([#353])
- `detect` answers a kernel BSD text with the GPL offered inside it, between
  its conditions and its disclaimer, as the choice (`BSD-3-Clause OR
  GPL-2.0-only`) ([#354])

### Fixed

- `detect` gives no answer for an input that grants a GNU licence as
  "version 3 or greater" (or higher, above, and later), not `-only`; "not
  dual-licensed" no longer doubts a notice ([#355])

[#353]: https://github.com/bact/licenseid/pull/353
[#354]: https://github.com/bact/licenseid/pull/354
[#355]: https://github.com/bact/licenseid/pull/355

## [0.10.3] - 2026-12-20

### Changed

- **Behaviour change:** a GNU notice of one version answers `-only` only from a
  grant sentence ("you can redistribute it ... version 2") ([#338])
- `--variant as-written` answers such a notice by its bare ID (`GPL-2.0`)
  ([#338])
- **Behaviour change:** the GNU notice reader answers neither half of a
  choice ("version 2, or the MIT License", "dual licensed") ([#340], [#342],
  [#343])
- **Behaviour change:** `in_family()` gives `None`, not `False`, for a variant
  against its base licence's classifier (`MPL-2.0-no-copyleft-exception`,
  `MPL 2.0`); for the old reading, test `is not True` ([#342])
- `enable_popularity` (`--pop`) acts only through the score, after a marker's
  floor; a tie of scores goes by ID ([#344])

### Fixed

- `LicenseDatabase` closes the connection of an in-memory database when the
  handle goes (`ResourceWarning` on Python 3.13 and later) ([#339])
- `detect -v` gives `REASON=several texts`, not `no match`, where a licence text
  stands beside another licence's notice ([#342])
- Wording that names two licences ("under either the MIT or Apache") doubts a
  GNU `-only` grant beside it; "in the public domain folder" no longer does
  ([#343])
- `detect` and `is-*` read a file with its name, as `detect(file_path=...)`
  does: a manifest by its extension, a GNU notice in `LICENSE` as a notice
  ([#345])
- "GPL v3 compatible" and "GNU GPL compatible" no longer drop the licence
  beside them; a choice after "GPL v3 or later" is read as a choice ([#346])

[#338]: https://github.com/bact/licenseid/pull/338
[#339]: https://github.com/bact/licenseid/pull/339
[#340]: https://github.com/bact/licenseid/pull/340
[#342]: https://github.com/bact/licenseid/pull/342
[#343]: https://github.com/bact/licenseid/pull/343
[#344]: https://github.com/bact/licenseid/pull/344
[#345]: https://github.com/bact/licenseid/pull/345
[#346]: https://github.com/bact/licenseid/pull/346

## [0.10.2] - 2026-12-10

### Added

- `family_of()` and `in_family()`: the families of one licence by name and
  steward (`BSD-3-Clause` is in `BSD License`); members on the lists page
  ([#323], [#334])
- The database and the compact bundle keep the text of each licence
  exception; a database of an older build is `build v11 outdated` until
  `licenseid update` ([#325])
- `detect`'s record has `EXCEPTIONS` before `TEXTS` (JSON `exceptions`) and the
  API `exceptions()`: the licence exceptions whose whole text the input holds,
  never joined into the answer ([#326])

### Changed

- **Behaviour change:** a GNU notice answers the version it grants: a text of
  another GNU licence (`GPL-1.0-only` for a notice of version 2 or later) is
  no answer, and a notice wrapped in comment marks is read ([#317])
- **Behaviour change:** an input that is an Exhibit B Mozilla Public License
  notice alone answers `MPL-2.0-no-copyleft-exception`; an MPL notice beside
  another licence's notice or text gives no answer ([#320])
- **Behaviour change:** a short value that is one GNU notice and nothing else
  answers an "or later" grant (`GNU General Public License, either version 2.0
  or later`: `GPL-2.0-or-later`), where it gave none ([#319], [#322])
- **Behaviour change:** a licence text with an exception text right beside it
  (the Apache License 2.0, then the LLVM exception) gives no answer,
  `REASON=exception text`, where it answered the licence alone ([#327])

[#317]: https://github.com/bact/licenseid/pull/317
[#319]: https://github.com/bact/licenseid/pull/319
[#320]: https://github.com/bact/licenseid/pull/320
[#322]: https://github.com/bact/licenseid/pull/322
[#323]: https://github.com/bact/licenseid/pull/323
[#325]: https://github.com/bact/licenseid/pull/325
[#326]: https://github.com/bact/licenseid/pull/326
[#327]: https://github.com/bact/licenseid/pull/327
[#334]: https://github.com/bact/licenseid/pull/334

## [0.10.1] - 2026-12-03

### Added

- `docs/python-api.md` names three reads of `LicenseDatabase` as stable
  (`get_metadata()`, `get_all_names_and_ids()`, `get_license_details()`) with
  their stable keys; the rest of the class may change ([#284])

### Changed

- **Behaviour change:** beside a licence text that the input holds whole,
  `detect` no longer lists a look-alike that nothing names (`Pixar` 0.99
  under a verbatim Apache 2.0 file): the results are the licences of that
  text and any a marker or `hint` names; the first result is unchanged
  ([#256])
- **Behaviour change:** `coverage` (`COVERAGE`) of a `detect` result is capped
  at 1, as `score` is. Migration: drop a clamp of your own; to learn that a
  file holds more than one text, read `texts` ([#257])
- **Behaviour change:** a file that holds more than its first licence text
  (the MIT text, then a second grant) answers that text, unless it names
  another licence (a notice, or a licence field such as `License: Apache
  2.0`): its `score` is at least the fit of the part that holds it, so a
  `score` of 1.0 can stand beside a low `similarity`, which stays as
  measured on the whole file, and `detect` on such a file exits 0, not 1.
  With `coverage` capped, only `similarity` and `texts` tell a text inside
  a long file from a verbatim one. Migration: a rule that takes `score`
  for closeness reads `similarity` or `exact` instead; one that read
  `texts` beside a low score still holds ([#282], [#290])
- **Behaviour change:** the `trust` of a compound in `resolve()` is the weakest
  of its operands', not its category's: `Apache2 AND
  GPL-2.0-with-classpath-exception` is `resolver_rule`, was `list_data`. Only
  a compound with a deprecated ID kept as written moves. Migration: none
  ([#284])
- **Behaviour change:** the line of a database that is not ready ends `run
  'licenseid update', or offline 'licenseid update --source packaged'`, in the
  CLI and the API; with no home directory the API says `pass db_path to
  LicenseDetector` (`resolve()`: `pass db`), not `pass --db`. Migration:
  match the new text, or read `DatabaseNotReadyError.condition` ([#284])
- **Behaviour change:** `resolve` reads the SPDX License List name of a
  deprecated ID as it reads the ID (`GNU Free Documentation License v1.3` is
  `GFDL-1.3`, `assumed_only`; was refused). `detect` answers as before.
  Migration: drop a table of such names of your own ([#286])
- **Behaviour change:** `resolve()` refuses a line break inside a value
  (`MIT\nOR ISC`, `GPL-2.0\nor later`; reason `line break: U+000A`): a
  declared value is one line. A break at an end, and a text title over
  several lines, are read as before, and so is a text input of `detect()`.
  Migration: replace the break with a space ([#287])
- **Behaviour change:** under the warnings filter `always`, `detect()` and
  `resolve()` give a database warning (`build vN newer`, the fallback to the
  packaged list, `spdx-bundle.json.gz: invalid`) at every call, not once per
  process; other filters are unchanged. Migration: none, or use the
  `default` filter ([#287], [#302])
- **Behaviour change:** database build 11 drops three `licenses` columns that
  nothing filled. Migration: run `licenseid update` once ([#296])
- **Behaviour change:** the `trust` of one value in `resolve()` is the
  weakest of its category's and its steps': `eCos2` and a URL read into a
  deprecated ID kept as written are `resolver_rule`, were `list_data`, and
  so is a compound with such an operand (`eCos2 OR MIT`); `eCos-2.0` stays
  `list_data`. Migration: none ([#305])
- **Behaviour change:** `resolve` and `detect` read every white space
  character inside a value that is no U+0020 and no line break as a space,
  in every reader: a prose form, a name with its short form, a trove
  classifier and IDs joined by `/` written so (`Apache License,\u00a0Version
  2.0`, `MIT License\u00a0(MIT)`, `MIT\u00a0/\u00a0ISC`) are read; were
  refused. Each answer so read, a tab or a run inside included, carries one
  `whitespace` step, after the trim, quote and bracket steps, also where
  the value was read before (`MIT\tLicense`); trust and `exact` are those of
  the value with spaces. An operand carries no `whitespace` step for it
  (`Apache-2.0\u00a0WITH LLVM-exception`, `GPL-2.0\tor later`; it had one),
  and its expansions start from the value with spaces. Migration: ignore
  the `whitespace` step where you match steps, and read it in the value's
  `steps`, not an operand's ([#305], [#306])
- **Behaviour change:** an SPDX tag reads a List name written with a
  no-break space or a tab (`SPDX-License-Identifier: The\u00a0Unlicense`)
  as a field and `resolve` do; was no answer. Migration: none ([#305])
- **Behaviour change:** `detect` gives no field answer for a manifest whose
  `license` field holds a line break inside, whatever its length (`"MIT\nOR
  ISC"`, a `setup.cfg` value continued on the next line), not even from
  another field; was `ISC OR MIT`, exact. Migration: write the field on one
  line ([#305])

### Fixed

- A diagnostic writes a character that does not print as its escape
  (`\x1b`), so an ESC in an option value, a database stamp or an error text
  no longer reaches the terminal ([#262])
- `database: update failed:` names the error type
  (`OperationalError: database is locked`), as the message grammar asks
  ([#262])
- A database whose flag, licence-page flag or fingerprint weight was edited
  into text (`'false'`) is `database: empty` (exit 2), and `update` rebuilds
  it: `is-osi` no longer reads `'false'` as true ([#262])
- `update` without `--force` no longer takes a newer licenseid's database out
  of WAL mode: it writes nothing to that file ([#262])
- A database warning ignored by a filter at the first call is given at the
  next call that does not ignore it, also when that call opens nothing ([#287])
- `resolve()` names a white space character that is no U+0020 in a value
  with an "or later" grant (`GPL-2.0\u00a0or later`, a tab) by
  a `whitespace` step, as `MIT\u00a0OR ISC` has one; the answer is unchanged
  ([#287])
- `update` and `clear-cache` refuse another program's database left in WAL
  mode without its `-wal` (macOS's SQLite), as `database: invalid`: they
  wrote licenseid's tables into it, or deleted it ([#294])
- A database that a read-only open cannot read past its hot journal or
  `-wal` is judged on a copy SQLite recovers: `update`, `clear-cache` and
  lookups refuse another program's and leave it as it was ([#294])
- `update`, `clear-cache` and lookups refuse, as `database: unreadable`, a
  database whose recovered copy cannot be read or made (over 128 MiB, a
  super-journal, a full disk), before any rollback ([#294])
- With macOS's SQLite, a licenseid database in WAL mode without its `-wal`
  is judged by its content (`empty`, `build vN newer`), and opening a newer
  one for `update` no longer adds the tables it lacks ([#294])

[#256]: https://github.com/bact/licenseid/pull/256
[#257]: https://github.com/bact/licenseid/pull/257
[#262]: https://github.com/bact/licenseid/pull/262
[#282]: https://github.com/bact/licenseid/pull/282
[#284]: https://github.com/bact/licenseid/pull/284
[#286]: https://github.com/bact/licenseid/pull/286
[#287]: https://github.com/bact/licenseid/pull/287
[#290]: https://github.com/bact/licenseid/pull/290
[#294]: https://github.com/bact/licenseid/pull/294
[#296]: https://github.com/bact/licenseid/pull/296
[#302]: https://github.com/bact/licenseid/pull/302
[#305]: https://github.com/bact/licenseid/pull/305
[#306]: https://github.com/bact/licenseid/pull/306

## [0.10.0] - 2026-11-28

### Changed

- **Behaviour change:** `detect()` with `exclude`, `only_common` or
  `only_spdx` no longer answers a text that fits the input less than a text
  the filter removed: `exclude=["MIT"]` on the MIT text answers nothing, not
  `JSON`; nor, with `exclude`, a name in short prose that scores under the
  name excluded (`Apache-1.0` for "Apache License, Version 2.0") ([#249])
- **Breaking:** licenseid reads only a database of its own build (build 10);
  an older one exits 2 with `database: build vN outdated`, and 0.9.x calls a
  build 10 database `invalid`. Migration: run `licenseid update` once after
  upgrading; before going back to 0.9.x, run `licenseid clear-cache` with
  0.10.0 (0.9.x cannot read or delete a build 10 database), which also deletes
  the downloaded data, so the 0.9.x `update` needs the network ([#249])
- `update` no longer rebuilds a database a newer licenseid built: `unchanged`
  at its release, else `database: build vN newer` (exit 1); `--force` rebuilds
  ([#249])
- A lookup refuses a newer licenseid's database it cannot read as `database:
  build vN newer`, no longer as `empty` ([#249])
- Type checkers flag a misspelt public name again (`from licenseid import
  LicenseDetecter`), and `typing.get_type_hints(licenseid.resolve)` works
  ([#249])
- `resolve` no longer loads RapidFuzz when a database exists ([#249])
- `detect()` on a declared value is about two fifths faster (462 PyPI values:
  1.39 s to 0.84 s); every answer, score and warning is unchanged ([#249])
- Database build 10 is 18 MB, 7 MB smaller than 0.9.4's: it stores the word
  3-gram postings of every licence text and a check of each stored text, and
  drops the full-text index, which nothing read ([#249])
- `import licenseid` and `licenseid --version` start in about a third of the
  time (87 to 29 ms); `resolve MIT` saves 30 ms; a call on a licence text
  file saves 5 ms (MIT 101 to 96 ms, BSD-3-Clause 117 to 111 ms) by loading
  the SPDX expression parser, `gzip` and `fractions` only where used; every
  output is unchanged ([#249])
- `detect()` on free text finds its candidates by the word 3-grams it shares
  with each licence text, and aligns a fragment where its words place it in
  a text: 17 times faster on 868 licence texts and files (340 s to 20 s of
  CPU), from 7 to 24 times by kind of input ([#249])
- A text near several GNU licences is about twice as fast (`GPL-CC-1.0` with
  8 % of its words changed: 0.91 s to 0.36 s of CPU), and a 300,000 character
  Han text peaks at 90 MB, not 130 MB: `detect()` scores a shared text once
  ([#249])
- `detect()` looks for whole licence texts first: an MIT file with a few more
  lines answers `MIT`, not `JSON`; the rows under it are three near texts, each
  scoring under it ([#249])
- `detect()` on free text no longer lists a far, low-scoring row; an input that
  shares too few runs of three words with any text has `REASON` `no match`, no
  longer `below threshold`, and lists nothing ([#249])
- Mixed content (a licence text inside code or prose) is no longer cut into
  sections searched one by one; the word grams find its texts whole ([#249])
- `detect --diff` shows the part of the licence text from a whole word to a
  whole word, no longer from inside one ([#249])
- `detect()` on free text reads only the stored licence texts it compares,
  each checked on its own: one `licenseid detect` of an MIT file takes 93 ms
  (770 ms in 0.9.4) ([#249])

[#249]: https://github.com/bact/licenseid/pull/249

## [0.9.4] - 2026-11-27

### Added

- A record of no answer gives `TEXTS`; `REASON` `several texts`; `texts()`
  in the API lists the texts an input holds ([#246])

### Changed

- `TEXTS` lists the texts in the order the file gives them, no longer by ID:
  the first is the file's first text ([#246])
- Database build 7 (0.3 MB more) stores the variable parts of each licence
  template; `licenseid update` rebuilds an older database, which still
  answers ([#247])

### Fixed

- A file of several licence texts no longer answers a bundled licence
  (numpy's `LICENSE.txt` answered `GPL-3.0-only`): a text answer stands only
  when its text comes first ([#246])
- `TEXTS` names a licence text whose copyright holder or project name is not
  the List's (sympy's BSD-3-Clause, Pillow's MIT-CMU) ([#247])

[#246]: https://github.com/bact/licenseid/pull/246
[#247]: https://github.com/bact/licenseid/pull/247

## [0.9.3] - 2026-11-26

### Added

- `detect` gives `TEXTS` (JSON `texts`): the List texts the input holds
  whole (`BSD-2-Clause MIT Python-2.0.1` for mypy's LICENSE) ([#241])

### Changed

- Database build 6 (3 MB more) stores coded licence texts for `TEXTS`;
  `licenseid update` rebuilds an older database, which still answers ([#241])

### Fixed

- Copies of the Apache-2.0 text, or Apache-2.0 beside a BSD text, no longer
  answer `BSD-4-Clause`: its "4. Redistribution." is no BSD condition
  ([#242])
- A file of several licence texts no longer answers the one licence a notice
  in it names (Pillow's `LICENSE` answered `GPL-2.0-or-later`, pandas'
  `BSD-2-Clause`); a look-alike it does not hold no longer takes its place
  (a BSD-3-Clause and a BSD-2-Clause text answered `Sleepycat`) ([#243])

[#241]: https://github.com/bact/licenseid/pull/241
[#242]: https://github.com/bact/licenseid/pull/242
[#243]: https://github.com/bact/licenseid/pull/243

## [0.9.2] - 2026-11-24

### Added

- `detect` gives `SAME_TEXT` (JSON `same_text`): the other List IDs whose
  text is the same as the answer's, such as `MPL-2.0-no-copyleft-exception`
  for `MPL-2.0` ([#239])
- `detect` gives `REASON` (JSON `reason`) on no answer: `below threshold`,
  `not exact` or `no match` ([#239])

### Changed

- `COVERAGE` is counted over the words of the text the match rests on: the
  whole text, or the licence's core when that is the closer one, so a copy
  without an optional part (Apache-2.0's appendix) is measured against its
  core ([#239])
- The data bundle carries each licence's template, and a bundle without them
  is refused. Database build 5 stores the core texts: `licenseid update`
  rebuilds an older database ([#239])

### Fixed

- A run of end marks after an "or later" grant (`MIT or later..`) gives no
  answer in `resolve()`, the argument and a JSON field, as `MIT;;` does; it
  was `MIT+`, exact ([#238])
- `detect` on a plain MIT text with a title and a long copyright line gives
  MIT; it gave MIT-advertising, FSL-1.1-MIT, Xnet or no answer ([#239])
- `detect` on Apache-2.0 text without its appendix gives Apache-2.0; it gave
  Pixar ([#239])
- `detect` on a copy of the LGPL-3.0 text without the GPL-3.0 text it quotes
  gives LGPL-3.0-only; it gave no answer ([#239])

[#238]: https://github.com/bact/licenseid/pull/238
[#239]: https://github.com/bact/licenseid/pull/239

## [0.9.1] - 2026-11-21

### Fixed

- `detect https://licenses.nuget.org/GPL-2.0%2B` (an encoded "+") is `exact`
  and has `VARIANT_STATED` true, as the URL with a literal "+" has; both
  flags were false ([#231])
- `detect` on a bare `MIT++`, `MIT +`, `GPL-2.0-only+` or `(MIT)+` warns
  `too few words for text: <reason>`; it gave no answer and no warning
  ([#232], [#234])
- `MIT or later.` (one end mark after an "or later" grant) is a `separator`
  with an `end mark` step and is not `exact`, as `MIT.` is; it was exact
  ([#233])
- `GNU General Public License version 2.0, requires Python 3.8 or later` and
  `GNU General Public License v2.0 or MIT License` give no answer; they
  gave `Python-2.0` and `MIT` ([#235])

[#231]: https://github.com/bact/licenseid/pull/231
[#232]: https://github.com/bact/licenseid/pull/232
[#233]: https://github.com/bact/licenseid/pull/233
[#234]: https://github.com/bact/licenseid/pull/234
[#235]: https://github.com/bact/licenseid/pull/235

## [0.9.0] - 2026-11-19

### Added

- `docs/lists.md`: the lists `resolve()` reads (BSD names, titles, classifier
  names, licence URLs) and its named rules, generated from the code
  (`python -m tools.lists_page`) ([#214])

### Changed

- `detect()` options are typed (`licenseid.types.DetectOptions`, was
  `DetectRequest`); a type checker now rejects an unknown option ([#210])
- **Breaking:** `exact` is false for a value a rewrite rule read, such as
  `Apache License, Version 2.0` (migrate: `exact` means a list defines the
  reading; for confidence read `trust` and `category`) ([#212])
- **Breaking:** `detect GPL-2.0` keeps `GPL-2.0` as written, with new last
  field `VARIANT_STATED`; a GPL text warns once; `--exact` on one has no answer
  (migrate: `--variant only` for `-only`; read fields by key; drop `--exact`)
  ([#212])
- `detect --variant auto|as-written|only|or-later` (API `variant=`), and the
  last record field `VARIANT_STATED` (JSON `variant_stated`) ([#212])
- `is-osi` and `is-fsf` judge a bare deprecated ID by its `-only` twin, and
  `GPL-2.0-with-classpath-exception` as `GPL-2.0-only WITH` its exception
  ([#212])
- **Breaking:** `is-osi` and `is-fsf` print `GPL-2.0`, was `GPL-2.0-only`;
  they take no `--variant` (migrate: `detect --variant only` gives the `-only`
  form) ([#212])
- **Breaking:** a cut ID gets no answer: `Apache-1`, `LGPLv2` (a bare major
  the List has another minor of), `MIT-`, `GPL-2.0-` (a dash at the end);
  `LGPLv2+` stays (migrate: write the minor version, `Apache-1.0`, and no
  trailing dash) ([#217])
- **Breaking:** `detect` gives no name answer for two licences, a cut version,
  `with <exception>`, a fragment, another ID or a glued dash (migrate: declare
  an expression, `GPL-2.0-only WITH Classpath-exception-2.0`, or the full
  version) ([#219])
- **Breaking:** tied names answer the most specific (`CC-BY-4.0` becomes
  `CC-BY-NC-4.0`); a name written whole beats a name of scattered words; a name
  `v3` for `v3.0` answers `-only` (migrate: declare the SPDX ID) ([#219])
- **Breaking:** no answer for `GPL-2.0-- or later`, `GPL-2.0 or later-` and the
  tags `GPL-2.0 or later, ISC`, `MIT OR GPL-2.0 only`; a tag's `LGPLv2 or
  later` is not exact (migrate: write `GPL-2.0-or-later`; join operands with
  `OR` or `AND`) ([#221])
- **Breaking:** a grant counts for the licence it names: `Requires Python 3.8 or
  later` beside a GPL name gives `-only` with a warning, not `-or-later`
  (migrate: state the grant beside the licence, or pass `--variant or-later`)
  ([#222])
- **Breaking:** `licenseid.ToolInfo` replaces `Resolver` and `Component` of
  `licenseid.resolvertypes`; `ToolInfo`, `DetectOptions`, `Variant` are
  exported (migrate: `from licenseid import ToolInfo`; the JSON keys stay)
  ([#224])
- **Breaking:** `detect()` `hint` no longer undoes `exclude`, `only_common` or
  `only_spdx`; it is scored on its text (first 50) (migrate: take the ID out of
  `exclude`, or drop the `only_*` filter) ([#224], [#227])
- **Breaking:** no name answer for a cut version with a tool's grant or number
  (`Apache License 1. Requires Java 1 or later`), or for an LGPL or AGPL name
  read as GPL (migrate: declare the SPDX ID or the full version) ([#225])
- **Breaking:** a List name in marks (`*Apache License 2.0*`, `# Apache License
  2.0`) gets no answer, as `*MIT License*` had none (migrate: drop the marks)
  ([#226])

### Fixed

- A database file cut short by another program (`cp`, `truncate`) while a
  lookup runs, or inside a `reading()` block, raises `DatabaseNotReadyError`;
  it killed the process with SIGBUS and no message (a database still in the
  old WAL mode keeps that risk for its `-shm` file until `update`) ([#207])
- `detect()` on thousands of `License:` or malformed INI lines is faster (10,000
  real IDs: reader 7.5 s to 0.05 s, `detect()` 13 s to 3.3 s); more than 48
  field licences keep the first 48 ([#208])
- `update` words an unmakeable data directory `directory: write failed: ...`; a
  symlink loop in a database path is `unreadable`; `clear-cache` removes a
  looped cache link ([#209])
- `detect()` `exclude` and `hint` act on free text only, ignore case and read a
  deprecated ID (`GPL-2.0`, `GPL-2.0+`) as its twins, with a warning ([#211])
- `detect()` on a text with one very long word is fast (60,000 characters of
  `the`: 20 s to 0.2 s) ([#216])
- `"MIT\u200b"` and a TOML `"\"MIT\""` are read; a tag or field keeps
  `LicenseRef-a-` in `MIT OR LicenseRef-a-` (refused before a `-->`); `LGPL-2
  WITH ...+` and `LGPLv2 or above` give a clearer reason ([#220])
- `detect` and `resolve` no longer call a value exact when it needed an
  unquote or a dropped end mark (`"MIT`, `(MIT).`) ([#228])
- A List name with a run of white space inside (`MIT  License`, a tab, a
  no-break space) reads as that name: `listed_name`, exact, in `detect()` as in
  0.8.4 and now in `resolve()` too ([#228])
- A control or bidi character at an end (`MIT\x07`, `MIT\u200e`) is a cut, not
  exact, in tags and fields too; a zero-width one (`MIT\u200b`, a BOM) is white
  space, exact, with the new `trim` detail `zero-width characters` ([#228])
- A TOML comment or string holding `license =` after U+2028, U+0085 or a form
  feed is no field; a JSON `\udXXX` escape in a manifest gives no answer, not a
  traceback ([#228])
- A tag reads `MIT (or later) AND Apache-2.0` as `resolve()` does,
  `Apache-2.0 AND MIT+` (was `MIT+`, dropping Apache-2.0); `GPL-2.0 or
  later?`, a mark glued to the grant, still gives no answer, as in `resolve()`
  ([#228])
- A short text naming two licences (`Apache License 2.0 or Zlib`) gives no
  answer from the name tier; no deprecated ID is listed after its replacement
  was excluded or dropped; the `variant not stated` warning names the licence
  ([#228])
- `detect(file_path=Path(...))`, the `is_*()` predicates, a blank path-like
  `db_path` and `clear_cache(<os.PathLike>)` take an `os.PathLike` as
  documented (were `AttributeError`, `TypeError` or no delete); a NUL in the
  database path of `resolve()` is `database: not found`, not `ValueError`
  ([#229])

[#207]: https://github.com/bact/licenseid/pull/207
[#208]: https://github.com/bact/licenseid/pull/208
[#209]: https://github.com/bact/licenseid/pull/209
[#210]: https://github.com/bact/licenseid/pull/210
[#211]: https://github.com/bact/licenseid/pull/211
[#212]: https://github.com/bact/licenseid/pull/212
[#214]: https://github.com/bact/licenseid/pull/214
[#216]: https://github.com/bact/licenseid/pull/216
[#217]: https://github.com/bact/licenseid/pull/217
[#219]: https://github.com/bact/licenseid/pull/219
[#220]: https://github.com/bact/licenseid/pull/220
[#221]: https://github.com/bact/licenseid/pull/221
[#222]: https://github.com/bact/licenseid/pull/222
[#224]: https://github.com/bact/licenseid/pull/224
[#225]: https://github.com/bact/licenseid/pull/225
[#226]: https://github.com/bact/licenseid/pull/226
[#227]: https://github.com/bact/licenseid/pull/227
[#228]: https://github.com/bact/licenseid/pull/228
[#229]: https://github.com/bact/licenseid/pull/229

## [0.8.4] - 2026-11-09

### Added

- `resolve()`, `detect()`, the CLI and a `license` field read List IDs spelt as
  listed and joined by `/` as `OR` (`MIT/Apache-2.0` is `Apache-2.0 OR MIT`);
  a name or path with a `/`, `zlib/libpng` and `MIT/X11` stay refused ([#194])
- `resolve()` reads `「MIT」` and `『MIT』` (corner brackets) as quote marks, and
  `BSD (3 clause)` and `BSD (3-clause)` as `BSD-3-Clause` ([#195])

### Changed

- `detect()` answers `MIT/Apache-2.0` as `Apache-2.0 OR MIT` (0.8.3: no
  answer); a `Cargo.toml` `license` in lower case (`mit/apache-2.0`) is no
  longer read as `OR`; a tag never reads a `/` ([#194])

### Fixed

- A short value `resolve()` refuses gets no text match after a dropped mark
  or a "+" ending a word: `「MIT++」`, `<MIT>`, `*MIT*` and `Licensed under
  the MIT++ license` no longer answer `MIT`, nor `<GPL-2.0+>`
  `GPL-2.0-only` ([#195], [#197])
- A quoted INI field `GPL-2.0+` is `GPL-2.0-or-later` (was `GPL-2.0-only`);
  a field `resolve()` reads (`MIT OR ISC`, a title, a name) answers as it does
  ([#195], [#197])

[#194]: https://github.com/bact/licenseid/pull/194
[#195]: https://github.com/bact/licenseid/pull/195
[#197]: https://github.com/bact/licenseid/pull/197

## [0.8.3] - 2026-11-09

### Added

- `resolve()` reads a `licenses.nuget.org` URL whose path is a licence
  expression (`(MIT)`, `(Apache-2.0+)`, `MIT%20OR%20Apache-2.0`); so is
  `licenses.nuget.org/MIT+` (`MIT+`, was `not found`) ([#188])
- A tag or field word that is such a URL of a compound is one bracketed word:
  `ISC AND <url of A OR B>` is `ISC AND (A OR B)`; `resolve()` refuses it
  ([#188])

### Fixed

- `detect()` raises `TypeError` for an option of the wrong type (`exclude="MIT"`
  was read as a string, not a list of IDs); the README and API guide say which
  options an exact answer ignores ([#190])
- A tag or field with "or later" right after a bracketed group of several
  licences (`(MIT OR ISC) or later`) gives no answer, as `resolve()` does,
  not the last licence with a "+" ([#188])
- A tag with a non-ASCII letter in an ID (`LicenseRef-café`, `MIT-ü`) warns
  `input: invalid: <value>`; it was refused in silence ([#191])

[#188]: https://github.com/bact/licenseid/pull/188
[#190]: https://github.com/bact/licenseid/pull/190
[#191]: https://github.com/bact/licenseid/pull/191

## [0.8.2] - 2026-11-09

### Added

- `-V` is short for `--version` ([#183])

### Changed

- **Breaking:** `detect` and `resolve` print the SPDX expression alone (an
  empty line for none); `-v`/`--verbose` prints the old record. `--id-only` is
  removed. Use `-v`, or `--json` ([#183])

### Fixed

- `detect(file_path=...)` raises `InvalidInputError` (`input: not found:
  <path>`), not `OSError`, for a missing or non-regular file ([#184])
- `detect` no longer answers a licence, exact, for a short text with a "+" that
  is no operator (`"MIT++"`, `MIT License++`, `Apache 2.0 +`) ([#186])

[#183]: https://github.com/bact/licenseid/pull/183
[#184]: https://github.com/bact/licenseid/pull/184
[#186]: https://github.com/bact/licenseid/pull/186

## [0.8.1] - 2026-11-09

### Changed

- `resolve()`, SPDX tags and manifest fields leave a control or format character
  off either end of a value, and read one beside a space as that space
  (`MIT\u200b`, `\ufeffMIT`, `MIT OR\u200b ISC`); a bidi control first, or a
  hidden character between two others, is still refused ([#181])

[#181]: https://github.com/bact/licenseid/pull/181

## [0.8.0] - 2026-11-08

### Added

- `resolve()` and `detect()` read a licence URL as its licence (category
  `license_url`): `https://www.apache.org/licenses/LICENSE-2.0` is
  `Apache-2.0`, `spdx:MIT+` is `MIT+`; a page of several licences, or of a
  licence and an exception, is refused ([#177])

### Changed

- The database build is v4 (a `license_urls` table): `update` rebuilds an
  older database, which until then reads only ID pages (`spdx:MIT`) ([#177])

[#177]: https://github.com/bact/licenseid/pull/177

## [0.7.3] - 2026-11-08

### Changed

- `resolve()` reads one rule for a name and a version: `Apache Version 2.0`,
  `Apache, Version 2.0`, `Apache License (2.0)` and `Apache Software License
  2.0` are `Apache-2.0`; `ASL 2.0` stays unresolved ([#172])

[#172]: https://github.com/bact/licenseid/pull/172

## [0.7.2] - 2026-11-06

### Changed

- `detect` reads a whole input with `resolve()` first: `MIT OR Apache-2.0`
  is `Apache-2.0 OR MIT` (was `ECL-2.0`), `Apache 2+` is `Apache-2.0+`
  ([#161])
- A short input (under 10 words) that `resolve()` refuses and no name
  matches gets no text match and warns `too few words for text`; Chinese
  and Japanese are exempt ([#161])
- `resolve()` reads a licence's own title (`CC0 1.0 Universal`, `Mulan PSL
  v2`), a bare `CC0` and the UPL trove name; `detect` reads them as a whole
  input ([#163], [#165])
- A List name without its grant (`GNU General Public License v3.0`, was
  `AGPL-3.0-only`) is the `-only` guess, not exact, and warns `variant not
  stated` ([#168])
- `resolve()` reads the BSD aliases (`New BSD`, `Simplified BSD`, `BSD-3`)
  as category `alias_name`; `detect` reads them as a whole input, not yet
  in a tag or field ([#170])

### Fixed

- `resolve()` refuses a 20 MB value with no outer brackets as too long in
  0.1 s (was 1.4 s) ([#161])
- `resolve()` and `detect()` no longer raise `AttributeError` under
  Python's default warning filters when they warn ([#162])
- `detect()` narrows a split ID before `WITH AdditionRef-*` and warns:
  `GPL-3.0 WITH AdditionRef-x` is `GPL-3.0-only WITH AdditionRef-x`
  ([#167])
- The DETAIL of `variant not stated` is cut to 60 characters ([#167])
- Python 3.14's context-aware warnings: a warning ignored in a
  `catch_warnings` block is given again by the next detector to open the
  database ([#167])
- `detect` gives no answer for words a licence name only holds: `BSD` and
  `BSD License` were `0BSD` at 1.0 ([#168])
- An input under 40 columns counts less in a text match: `著作権`
  (copyright) was `CC-BY-SA-2.1-JP` at 1.0; MulanPSL's Chinese title line
  now scores 0.5 ([#168])
- `detect -` with standard input closed exits 2 with `input: missing`; it
  was a traceback and exit 1 ([#171])

[#161]: https://github.com/bact/licenseid/pull/161
[#162]: https://github.com/bact/licenseid/pull/162
[#163]: https://github.com/bact/licenseid/pull/163
[#165]: https://github.com/bact/licenseid/pull/165
[#167]: https://github.com/bact/licenseid/pull/167
[#168]: https://github.com/bact/licenseid/pull/168
[#170]: https://github.com/bact/licenseid/pull/170
[#171]: https://github.com/bact/licenseid/pull/171

## [0.7.1] - 2026-11-05

### Changed

- `is-osi`, `is-fsf`, `is_osi()` and `is_fsf()` answer a compound that one
  judged operand decides: `MIT OR LicenseRef-x` is OSI-approved,
  `CC-BY-4.0 AND LicenseRef-x` is not; it was empty ([#157])
- A dash between words beside a grant is a separator everywhere:
  `GPL-2.0 - or later` and `GPL-2.0 - or - later` are `GPL-2.0-or-later`
  in `resolve()`, a tag and a field ([#158])

### Fixed

- A tag with a licence right after a mark (`MIT/Apache-2.0`, `MIT, ISC`)
  gives no answer; it was the first licence alone, exact ([#158])
- `resolve()` reads any white space before "or later" as a space (a
  no-break space was `qualifier stated twice`), and says `plus after an
  exception` for `++` too ([#158])

[#157]: https://github.com/bact/licenseid/pull/157
[#158]: https://github.com/bact/licenseid/pull/158

## [0.7.0] - 2026-11-03

### Added

- `resolve()` works with no database: it reads the SPDX List shipped in the
  wheel, with the same answers; `source=` (`auto`, `database`, `packaged`)
  picks the list, `lists[*].source` says which
  ([#119])
- `DatabaseNotReadyError.condition` and `.detail`: why a database cannot be
  read (`not found`, `empty`, `invalid`, `unreadable`)
  ([#119])
- `resolve()` result has a `reason` (`None` unless refused), such as
  `character dropped: U+003F`; a `drop` step not applied names the reading it
  stopped
  ([#120])
- `resolve()` reads a value in quotes (`"MIT"`, `“MIT”`, `"MIT`) with an
  `unquote` step; `"MIT'` and quotes inside a value are still refused
  ([#121])
- `resolve()` reads compounds of one-word operands, each as it reads alone,
  in canonical order (`mit or "Apache2"` is `Apache-2.0 OR MIT`); one
  unresolved operand leaves the whole unresolved, with a one-line `reason`
  ([#122], [#125])
- `resolve()` result has `schema` (2), `operands` and `components`; it reads
  `[MIT]`, `AdditionRef-*` after `WITH`, and "or later" on an ID with no
  `-or-later` form as `+` (`MIT or later` is `MIT+`)
  ([#122], [#125])
- `resolve()` reads PyPI trove classifier names and paths (`License :: OSI
  Approved :: MIT License`) and `MIT License (MIT)`; category `trove_name`
  ([#126])
- `resolve()` reads prose forms of one licence (`BSD 3-Clause License`,
  `Apache License, Version 2.0`, `The MIT License (MIT)`); category
  `prose_form` ([#128])
- `resolve()` lists the licences of a value joined by `;` (`MIT ; Apache 2`)
  as `operands`, with no expression and the reason `operator not stated: ;`
  ([#131])
- `licenseid resolve VALUE` prints the resolution of one declared value as
  tab-separated `KEY=VALUE` lines or `--json`, with no database needed; exit
  0 resolved, 1 not, 2 for a text or a path that resolves to nothing
  (`run 'licenseid detect'`); `licenseid --version`
  ([#138])
- `licenseid` exports the types of a result (`Resolution`, `Category`,
  `Trust`, `Step`, `Operand`, `ListInfo`, `ListSource`, `Source`) and
  `json_line` ([#141])
- `resolve(value, db)` takes the path of a database as well as a
  `LicenseDatabase`, opened read-only; a missing file is never created ([#141])
- `licenseid clear-cache` prints `STATUS=cleared` or `nothing`, and `PATH`
  ([#141])
- `detect -` and `is-* -` read standard input ([#141])
- `licenseid.LicenseIdWarning`, a `UserWarning`: every library warning, its
  `subject`, `condition`, `detail` and `action` as attributes ([#146])
- `Detection.lists` and `lists` in `detect --json`: the list a result rests
  on, as `resolve()` describes it; `null` in the no-answer record ([#146])

### Changed

- **Breaking:** `licenseid match` no longer exists; its job is
  `licenseid detect`. `AggregatedLicenseMatcher.match()` is
  `LicenseDetector.detect()`; `licenseid.detect()` is new. Migration:
  `licenseid detect`; `from licenseid import LicenseDetector, Detection`
  ([#134])
- `resolve()` keeps its choice of list while the default database file is
  unchanged: about 10 times faster per value, with no connection to choose
  ([#132])
- `resolve()` refuses a value read only by dropping a list or comment marker
  (`REM MIT`, `1. MIT`: `word dropped: rem`) or a mark at the start (`-MIT`,
  `.GPL-3.0-only`), two or more at the end (`MIT...`) or a lone dash; one
  `;` or `:` at the end (`MIT;`) is left off and read ([#128]); also after a
  `+`, an exception or a `LicenseRef-*`; `GPL-2.0+?` is refused with a reason
  ([#131])
- `resolve()` with no database reads the newer of the default database and
  the shipped list (a tie: the database, if this build made it); an unusable
  default database falls back to the shipped list with a warning
  ([#119])
- `resolve()` says the `build vN outdated` or `newer` warning of the default
  database once per process
  ([#119])
- **Breaking:** `resolve()` drops the `expression` category; an unbalanced
  or dangling compound (`(MIT`, `MIT AND`) is `malformed`, not `unresolved`.
  Migration: a compound has a category of its own; read `operands`
  ([#122])
- `resolve()` categories: `Apache-2.0 with LLVM-exception` is `lexical`, not
  `exact`; `GPL-2.0 or-later` is `stated_qualifier`, not `separator`
  ([#122])
- `resolve()` caps each half of a `WITH` at 100 characters, not the whole
  ([#122])
- The sdist ships only the source, docs and project metadata: no tests, CI
  files or internal notes, and no links to files it leaves out ([#130])
- **Breaking:** `licenseid detect` separates fields by a tab and names its
  answer `EXPRESSION` (`expression` in `--json` and `Detection`); lines
  end in `\n` on Windows too. Migration: `cut -f1`, read `["expression"]`
  ([#138])
- **Breaking:** `is-*` print `EXPRESSION=<id>` and their flag
  (`IS_OSI_APPROVED=true`), `update` prints `STATUS`, `VERSION` and `PATH`;
  both take `--json`; `detect --diff` writes the diff to standard error.
  Migration: test the exit code
  ([#138])
- `clear-cache` exits 1, not 2, when the system refuses a delete
  ([#138])
- **Breaking:** `is-open`, `is-free` and `LicenseDetector.is_open()` are
  removed. Migration:
  `licenseid is-osi X >/dev/null || licenseid is-fsf X >/dev/null` ([#141])
- **Breaking:** `update --version V` is `update --list
  spdx-license-list@V`, repeatable; the record starts with `LIST=`.
  Migration: `--list spdx-license-list@3.29.0`; read fields by key ([#141])
- **Breaking:** the global flag `--clear-cache` is the command
  `clear-cache`, which prints its record. Migration: `licenseid clear-cache`
  ([#141])
- **Breaking:** `detect --bold` is `detect --id-only`. Migration: rename
  the flag ([#141])
- **Breaking:** `--text` is taken as written: `\n`, `\t` and `\u00e9` are no
  longer decoded. Migration: pass a real line break, or pipe the text ([#141])
- **Breaking:** two inputs (`--text` or `--id` with another), `--json` with
  `--id-only` or `--diff`, and `--top` below 1 exit 2; one used to win
  unsaid. Migration: pass one input, one output ([#141])
- **Breaking:** `resolve` with no value never reads standard input, and
  `resolve -` exits 2. Migration: `licenseid resolve "$value"` ([#141])
- **Breaking:** `detect` with no answer prints one record with every field
  empty (`null` in JSON), exit 1; `--id-only` an empty line. Migration: test
  the exit code, or an empty `EXPRESSION` ([#141])
- **Breaking:** the flags of an expression are judged per operand: `AND`
  all, `OR` any, `WITH` the licence's; `None` (an empty flag, exit 1) when
  no licence is found or an operand cannot be judged; `is_spdx` is false
  for a `LicenseRef-*`. Migration: treat `None` as "unknown", not "no" ([#141])
- **Breaking:** a deprecated ID that states no variant (`GPL-2.0`,
  `GPL-2.0-with-classpath-exception`), as an argument, `--id`, a tag or a
  manifest field, is read as its `-only` form with `EXACT=false` and
  `WARNING: input: variant not stated`, as `GPL2` is. Migration: write
  `GPL-2.0-only` or `-or-later` ([#141])
- **Breaking:** every `resolve()` refusal has a `reason` (`not found: Foo`,
  `empty`, `special value: NONE`, `exception not found: Y`). Migration:
  none; `reason is None` no longer means "refused without one" ([#141])
- **Breaking:** a step's `list` and `detail` are `None` when empty (they
  were `""`), and `by` is gone. Migration: test `is None` ([#141])
- **Breaking:** `normalize_text` and `DetectRequest` are no longer
  exported; `resolve_record()` and `diff_pair()` are private. Migration:
  `from licenseid.normalize import normalize_text` ([#141])
- **Breaking:** `detect()` raises `InvalidInputError` for no input or two of
  `text`, `license_id`, `file_path` (it returned `[]`, or let one win), and
  `TypeError` for a text or ID that is no `str`, before it opens a database;
  `is_osi()`, `is_fsf()` and `is_spdx()` take only those named inputs.
  Migration: pass exactly one ([#141])
- **Breaking:** `resolve(db=...)` checks a database is ready before reading
  it; a blank `db`, or a blank path to `LicenseDetector` or
  `LicenseDatabase`, is `InvalidInputError`, not the default database.
  Migration: build it with `licenseid update`; pass a path or none ([#141])
- The wheel and sdist ship the SPDX list pinned for the release (3.29.0), not
  the newest on the build day; `LICENSEID_BUNDLE=skip` with
  `LICENSEID_REQUIRE_BUNDLE=1` now fails the build ([#144])
- **Breaking:** library warnings go through Python's `warnings`, no longer
  to standard error; the CLI prints them as before. Migration: record them
  with `warnings.catch_warnings(record=True)` ([#146])
- **Breaking:** `report=` of `LicenseDatabase` and `LicenseDetector` is
  removed. Migration: a `warnings` filter or `catch_warnings` ([#146])
- **Breaking:** an SPDX tag or `license` field answers only with IDs on the
  List or `LicenseRef-*`: `MIT OR Apache 2.0` and `Apache2 OR isc` give no
  answer, as in `resolve()`. Migration: write SPDX IDs ([#149])
- `resolve()` writes a `LicenseRef-`, `DocumentRef-` or `AdditionRef-` prefix in
  SPDX's case (`licenseref-foo` is `LicenseRef-foo`); a tag or field too
  ([#147], [#149])
- A tag or field reads a bare "or later" after an ID as the grant (`MIT or
  later` is `MIT+`, not `MIT OR later`); a grant after a renamed ID follows the
  rename (`StandardML-NJ or later` is `SMLNJ+`) ([#149])
- `detect --text`, standard input and a file read U+001C to U+001F as white
  space, as `resolve` does; a refused `--id` names its code points ([#149])
- **Breaking:** `LicenseDatabase(path)` refuses a file licenseid did not build
  (`invalid`), whatever `create` is, and makes a missing file only at its first
  write ([#151]). Migration: run `licenseid update` to make one
- **Breaking:** `DatabaseNotReadyError.condition` and `.detail` are `None`
  when nothing was said, not `""` ([#151]). Migration: test `is None`
- `clear-cache` names the cache file it could not delete as the subject
  (`licenses.json: delete failed: ...`) ([#151])

### Fixed

- `resolve()` answers `unresolved` for a lone surrogate (it raised
  `UnicodeEncodeError`) and for a value read only by dropping a mark
  (`Apache 2.0?`, `MIT*`, U+FFFD)
  ([#117], [#120])
- `resolve()` raises `TypeError` for a value that is no `str` (`None`, `bytes`,
  a number); it raised `AttributeError`
  ([#139])
- `resolve()` gives a reason (`character dropped: U+002D`) for a dash or
  underscore joined to the end: `MIT+-`, `MIT+-?`, `MIT License--`; they were
  refused with none
  ([#139])
- `resolve()` reads one end mark after a `LicenseRef-*` or `AdditionRef-*` that
  ends in a dot or dash (`LicenseRef-a.;`) as an ending, as after any ID
  ([#139])
- `resolve()` reads one end mark after closing quote marks (`"MIT".`, `"MIT",`,
  `'MIT';`), also with a mark on one end only (`MIT".`, `Apache-2.0'.`),
  as it reads `MIT,"`; `"MIT"..` and `"MIT.".` are still refused
  ([#139])
- A build from the sdist needs Pitloom 0.21.2 or later: an older one accepts
  licenseid 0.7 and its build hook then fails to import
  ([#135])
- `detect` keeps every operand of `GPL-2.0+ OR GPL-2.0-only`,
  `GPL-2.0 OR GPL-3.0-only` and `GPL-2.0 OR LGPL-2.1-only` in a tag (it read
  the `+` or `-only` of one ID as prose about another); as an argument,
  `GPL-2.0+ or later` and `LGPL-2.1+ only` now find nothing, as in `resolve()`
  ([#141])
- `detect` and `is-*` give no answer for a compound with a prose qualifier
  (`MIT AND GPL-2.0 only`, `Apache-2.0 OR GPL-2.0 or later` as an argument,
  `LicenseRef-GPL-2.0 or later`); one operand answered alone, exact ([#141])
- `GPL-2.0-with-classpath-exception+` is `GPL-2.0-or-later WITH
  Classpath-exception-2.0`; `GPL-2.0+,` as an argument or manifest field is
  `GPL-2.0-or-later` (it lost the `+`); a tag `LGPL-2.1+ only` finds nothing,
  as in `resolve()` ([#141])
- A deprecated ID without a text (`wxWindows`, `eCos-2.0`, `GPL-2.0+` in an
  expression) has the OSI and FSF flags the List gives it, not false; a
  database built before warns `build v2 outdated`: run `licenseid update`
  ([#141])
- `clear-cache` deletes cache files only in the default directory or beside
  a ready database: `--db proj/typo.db` deleted `proj/licenses.json` and
  `popularity.csv` ([#141])
- `detect` gives no `GPL-4.0-only WITH Font-exception-2.0` for a font
  exception under a GPL version the List does not have ([#141])
- `HOME=` (empty) on Python 3.10 no longer puts the default database in
  `/.local`; a blank `HOME` (Windows: `USERPROFILE`) is no home directory
  (exit 2) ([#145])
- `resolve()` gives the reason `empty` to quote marks around nothing (`""`,
  `"".`); a `reason` keeps the `;` of its value; an operand and its value get
  the same reason ([#147])
- `resolve()` reads one end mark after brackets, a trove name or path, a prose
  form or a listed name as an ending (`(MIT).`, `MIT License :`); marks after
  a bracket or in a malformed core (`(MIT)-`, `LicenseRef-a+-`) get a
  `character dropped` or `malformed` reason ([#147])
- `resolve()` refuses U+001C to U+001F anywhere in a value, and `licenseid
  resolve` names the line break it refuses (`invalid: line break U+001C: MIT`);
  a refused value with a lone surrogate no longer breaks `json_line` ([#147])
- A tag refuses an "or later" grant after `-only`, `-or-later` or a
  `LicenseRef-*` however it is written (`GPL-2.0-only, or any later version`);
  an ID cut by a non-ASCII letter (`LicenseRef-café`) names no licence; an ID
  followed by Han, kana, Hangul or Thai is read again ([#147])
- A BSD-1-Clause text with its copyright line filled in (year and owner) is
  answered as BSD-1-Clause, not a BSD-2-Clause variant; a truncated BSD-2 or
  BSD-3 text keeps its answer ([#148])
- Detection no longer slows down quadratically in the BSD marker on a text
  with a long run of blank lines (20,000 lines took about 3 s) ([#148])
- `resolve()` names the version of the trove classifier list it read; it was
  `null` ([#149])
- A "+" after a space is no operator: `resolve()` refuses it (`plus after a
  space`) and a tag with one names no licence ([#149])
- A "+" apart from its ID (`MIT +`, `(MIT)+`, `MIT ++`) gets no answer from
  text, a field or `is-*`, as from `resolve()`; a mark before "or later" that
  `resolve()` drops (`MIT; or later`) gets none from a tag or field ([#149])
- Keywords ignore case in ASCII only (`MIT WİTH X` is refused); "or" in a
  grant must be a word (`MIT ora later` is no grant) ([#149])
- A tag or field keeps an "or later" grant on an ID with no `-or-later` form
  as `+` (`MIT, or any later version` is `MIT+`); a field naming another
  licence beside a granted deprecated ID (`GPL-3.0, LGPL-2.1 or later`) gets no
  answer ([#149])
- `detect` reads a run of blank lines in linear time; 20,000 took 7 s ([#149])
- `resolve()` names `pypi-trove-classifiers` in `lists` when only an operand
  cites it ([#152])
- `resolve()` gives a "+" after a listed exception (`MIT WITH
  Classpath-exception-2.0+`) or a bracket in a compound (`(MIT)+ OR ISC`) its
  own `malformed` reason; a grant on a `LicenseRef-*` is `malformed` always
  ([#152])
- `exception not found` no longer names an AND/OR or words after a listed
  exception as the exception ([#152])
- `detect(file_path=...)` and `LicenseDetector(db_path)` raise `TypeError`
  unless given a `str` or path (an `int` was read and closed as a file
  descriptor) ([#151])
- Every write of a `LicenseDatabase` handle refuses a file licenseid did not
  build, a locked one included; a file made after the handle opened is judged
  again ([#151])
- An `update` into a missing folder fails at once (`database: update failed:
  OperationalError: unable to open database file`) and makes nothing ([#151])

[#117]: https://github.com/bact/licenseid/pull/117
[#119]: https://github.com/bact/licenseid/pull/119
[#120]: https://github.com/bact/licenseid/pull/120
[#121]: https://github.com/bact/licenseid/pull/121
[#122]: https://github.com/bact/licenseid/pull/122
[#125]: https://github.com/bact/licenseid/pull/125
[#126]: https://github.com/bact/licenseid/pull/126
[#128]: https://github.com/bact/licenseid/pull/128
[#130]: https://github.com/bact/licenseid/pull/130
[#131]: https://github.com/bact/licenseid/pull/131
[#132]: https://github.com/bact/licenseid/pull/132
[#134]: https://github.com/bact/licenseid/pull/134
[#135]: https://github.com/bact/licenseid/pull/135
[#138]: https://github.com/bact/licenseid/pull/138
[#139]: https://github.com/bact/licenseid/pull/139
[#141]: https://github.com/bact/licenseid/pull/141
[#144]: https://github.com/bact/licenseid/pull/144
[#145]: https://github.com/bact/licenseid/pull/145
[#146]: https://github.com/bact/licenseid/pull/146
[#147]: https://github.com/bact/licenseid/pull/147
[#148]: https://github.com/bact/licenseid/pull/148
[#149]: https://github.com/bact/licenseid/pull/149
[#151]: https://github.com/bact/licenseid/pull/151
[#152]: https://github.com/bact/licenseid/pull/152

## [0.6.0] - 2026-10-27

### Added

- `match` reads loose IDs: `Apache2`, `Apache_2.0` are `Apache-2.0`;
  `GPL 2.0+`, `GPLv2 or any later version` are `GPL-2.0-or-later` ([#96])
- `GPLv3` (no `-only`/`-or-later`) is `GPL-3.0-only`, not exact, with
  `WARNING: match: variant not stated` ([#96])
- `licenseid.resolve(value)` gives the SPDX expression for a declared
  licence, `WITH` an exception or a `LicenseRef-*`, each step taken, the
  resolver and the list version; `GPL-3.0` is never narrowed to `-only`
  ([#97])

### Removed

- `LicenseDatabase.get_license_by_id_prefix()`: a "+" base is read by its
  version key; no replacement in the public API ([#99])

### Fixed

- `GPL 2+` and `GPL-v2+` in a source file count as or-later; `GPLv2++` and
  `GPL-2.0+foo` do not ([#96])
- A database build records a renamed deprecated ID's successor
  (`StandardML-NJ` is `SMLNJ`); `update` rebuilds a database built by older
  rules (`build v1 outdated`) without `--force`, and keeps one built by newer
  rules (`build v3 newer`) ([#97], [#101])
- `GPL-2+` is `GPL-2.0-or-later`, not the invalid `GPL-2.0-only+`; `MI+`
  names no licence; `GPL-2.0-only+` answers none, not a near name, and is a
  usage error as `--id` (exit 2) ([#99], [#101])
- A missing file named as an argument (`match LICENSE.txt`) exits 2 with
  `input: not found`, not a confident text match; use `--text` ([#99])
- An expression over 150 operators or 150 levels of brackets is refused on
  every Python, not only where 3.10's recursion limit fell ([#99])

[#96]: https://github.com/bact/licenseid/pull/96
[#97]: https://github.com/bact/licenseid/pull/97
[#99]: https://github.com/bact/licenseid/pull/99
[#101]: https://github.com/bact/licenseid/pull/101

## [0.5.0] - 2026-10-22

### Added

- `update --source auto|compact|upstream|packaged`: `update` fetches a 1 MB
  compact bundle from `raw.githubusercontent.com`, else SPDX's upstream
  tarball, else the packaged bundle; it works where only that host is
  reachable ([#90], [#95])
- `update --source packaged` refuses to replace a newer database with an older
  snapshot unless `--force` ([#90])
- Each wheel and sdist ships the SPDX bundle of its build date; `update` uses
  it when no network source answers ([9e789d1])

### Changed

- `update` stores no SPDX XML (`xml_template` is NULL); the database is about
  7 MB smaller ([#85])
- A release without `licenseListVersion` fails as `cache unusable` ([#85])
- `update` fails fast on a host that does not answer: connect timeout 10 s;
  `latest.json` is cached for 45 days, like `licenses.json` ([#90])

### Fixed

- `update` stores the same fingerprints on every run: ties between n-grams sort
  by n-gram, not set order; `update --force` rebuilds an older database ([#86])
- A text with a lone surrogate (an argument of invalid UTF-8, or an API string)
  is `input: invalid` (exit 2), not a `UnicodeEncodeError` ([#94])

[#85]: https://github.com/bact/licenseid/pull/85
[#86]: https://github.com/bact/licenseid/pull/86
[#90]: https://github.com/bact/licenseid/pull/90
[#94]: https://github.com/bact/licenseid/pull/94
[#95]: https://github.com/bact/licenseid/pull/95
[9e789d1]: https://github.com/bact/licenseid/commit/9e789d1

## [0.4.3] - 2026-10-07

### Fixed

- An overlong licence ID ending in `+` (in an ID or a text) is no match, not
  `DatabaseNotReadyError` ([#82])

[#82]: https://github.com/bact/licenseid/pull/82

## [0.4.2] - 2026-10-07

### Added

- `get_default_db_path` is public; `LicenseDatabase(path, create=False)` opens a
  database that must exist, as the matcher now does ([#80])

### Changed

- A failing lookup raises `DatabaseNotReadyError`, not a raw `sqlite3.Error`
  (catch it instead); the CLI exits 2, also for `ProgrammingError` ([#80])
- `update` no longer uses WAL mode and takes an older database out of it; until
  then a lookup on that database still leaves `-wal` and `-shm` ([#80])

### Fixed

- A lookup no longer creates a missing database file or writes to it, no longer
  hides a locked or damaged database as "no candidates", and no longer hangs on
  a FIFO in place of the database, its `-journal` or `-wal` ([#80])
- A failed `update` is no longer skipped next time, and processes opening an
  older database at once no longer fail with `duplicate column name` ([#80])

[#80]: https://github.com/bact/licenseid/pull/80

## [0.4.1] - 2026-10-06

### Added

- The release SBOM has a Sigstore bundle and a build provenance attestation;
  `SECURITY.md` shows how to verify release files ([#76])

### Changed

- Pull request and release builds pin Pitloom and its checks through
  `.github/requirements-release.txt`; the SBOM check runs once per pull
  request ([#77])

### Fixed

- Windows: a plain database path opens read-only (no "invalid uri authority"),
  `file:` URIs (`file:///C:/...`, `file://localhost/...`) reach SQLite as
  given, and `update` writes its cache beside the database ([#77])
- No home directory exits 2 with an error line, not a traceback; a locked
  temporary file no longer fails a finished `update`; unencodable output is
  escaped, not a traceback ([#77])

[#76]: https://github.com/bact/licenseid/pull/76
[#77]: https://github.com/bact/licenseid/pull/77

## [0.4.0] - 2026-10-05

### Added

- Release files carry Sigstore signatures and build provenance attestations
  ([#39])
- `licenseid.LicenseIdError` and its subclass `InvalidInputError` for
  licenseid's own failures ([#53])
- `tools/cli_matrix`, a manual harness that runs the real CLI across shells,
  locales and streams ([#54])
- `licenseid.DatabaseNotReadyError` for a missing, empty, invalid or unreadable
  database ([#55])
- `match --exact` keeps only exact results, and `licenseid.Method` types a
  result's `method` ([#68])

### Changed

- Requires `click>=8.5.0` and `py-spdx-license<0.1`; building needs
  `hatchling>=1.32.3` and `pitloom[content-type]>=0.20.0` ([#46], [#56], [#74])
- `update` sends a licenseid `User-Agent`, tries each source once and warns on
  every fallback, such as a stale cache; `--no-cache` never falls back ([#51])
- `update` and `--clear-cache` write progress and warnings to standard error;
  standard output carries only the result ([#53])
- Errors and warnings use one format,
  `LEVEL: SUBJECT: CONDITION[: DETAIL][; ACTION]`, one per line, usage errors
  included; an `update` failure is no traceback. Scripts matching old text
  need updating ([#53], [#73])
- `match` and `is-*` exit 2 with `ERROR: database: <condition>` when the
  database is not ready; the API raises `DatabaseNotReadyError` ([#55])
- `update` and `--clear-cache` refuse a database licenseid did not build
  (exit 2) instead of overwriting or deleting it ([#55])
- Read commands no longer create `~/.local/share/licenseid` or crash on an
  unwritable `HOME` ([#55])
- `--clear-cache` clears a database SQLite cannot read, with its `-wal`, `-shm`
  and `-journal` files. **Breaking (Python API):** call
  `LicenseDatabase.clear_cache(path)` ([#55])
- **Breaking (Python API):** `match()` rejects an unknown option with
  `InvalidInputError`; drop or correct it ([#57])
- Text quoting an "or any later version" notice resolves to `-or-later`, as the
  GPL family already did ([#58])
- A `WITH` expression matches even when the local database lacks its license or
  exception ([#61])
- **Breaking:** `--id` and `match(license_id=...)` take one license: an ID or
  `LicenseRef-*`, with `+` or `WITH`. Anything else exits 2 or raises; match it
  as text instead ([#61])
- **Breaking:** every match has the same keys, adding `method` and `exact`;
  `score` is 0 to 1, `similarity` and `coverage` may be `null`, and ranking-only
  keys are gone. Read `exact`, not a score above 1 ([#68])
- **Breaking:** `--json` prints JSON Lines in RFC 8785 form, not one array
  (`jq -s .` makes the array). Adds the `rfc8785` dependency ([#68])
- **Breaking:** the text line adds `METHOD=`, `EXACT=` and `SCORE=`;
  `SIMILARITY=` and `COVERAGE=` are empty where not measured. Read fields by key
  ([#68])
- **Breaking:** `--threshold` takes 0 to 1, else exits 2; use `--exact` to keep
  exact answers ([#68])
- `--diff` shows only for a top text match that is not exact, and leaves out the
  input's SPDX tags ([#68])
- With no subcommand, the help goes to standard error, as a usage error
  (exit 2) ([#73])
- The release attaches the SBOM the wheel carries, built by the Pitloom build
  hook with content types detected by magika, and no longer re-embeds it
  ([#74])

### Removed

- **Breaking:** the Java validation tier: `--java`, `licenseid[java]`,
  `SPDX_TOOLS_JAR`, `enable_java` and `java_verified`. Results are unchanged;
  drop them ([#54], [#57])
- **Breaking:** `AggregatedLicenseMatcher(enable_popularity=...)` is
  keyword-only ([#54])

### Fixed

- Deeply nested JSON no longer crashes detection; free text in a `license`
  field is no SPDX candidate; extensionless INI/TOML text is read ([#50])
- `update` no longer crashes on a short popularity row, a corrupt cache or an
  unwritable cache directory, nor caches a bad download ([#51])
- Cache files are written atomically; a corrupt cached tarball is downloaded
  again; a future-dated cache no longer stays valid ([#51])
- A database built from a single license no longer fails with
  `ZeroDivisionError` ([#51])
- Input that is not UTF-8 is read as Latin-1 with a warning,
  by the CLI and the API; binary, empty or unreadable input exits 2 or
  raises `InvalidInputError` ([#53], [#59])
- `--text` keeps non-ASCII text and decodes only backslash escapes;
  `update --version` with a bad value exits 2 ([#53])
- A blank `--db` is a usage error, not the default database ([#55])
- An "or any later version" grant in any wording reads as `-or-later` on every
  path; it qualifies the license beside it, after `WITH` or in brackets too
  ([#58], [#61])
- The `-only`/`-or-later` tie-breaker treats a 0.01 gap alike at every score
  and never ranks a deprecated ID above its replacement ([#58])
- A tag with no known license ID is no certain match; tags and `license`
  fields decide by one rule, and `is-*` answers as `match` does ([#60])
- An `SPDX-License-Identifier` tag is read as one whole expression,
  and may hold a license name or SPDX URL ([#61])
- `--id` accepts `LicenseRef-*`, `+` and `+ WITH` forms;
  a bare argument that is no ID is matched as text ([#61])
- Long tokens, embedded base64, overlong expressions or long runs of spaces no
  longer take seconds to minutes ([#61], [#62], [#65], [#66])
- A small `package.json`, `pyproject.toml` or `Cargo.toml` answers from its
  `license` field, never by name; `MIT/Apache-2.0` is no longer just MIT
  ([#65])
- PEP 639, Poetry, Cargo and written-out PEP 621 license forms are read,
  as are npm's old `license` object and `licenses` array ([#65])
- A TOML or INI `license` field is a certain match, as JSON is,
  and every result carries its SPDX, OSI and FSF flags ([#65])
- A short input answers from its `SPDX-License-Identifier` tag, not by license
  name; a tag that names no license is no match ([#66], [#67])
- `GPL-2.0-with-classpath-exception` and the deprecated `GFDL-1.x` IDs answer
  their current forms, with `+` and "or later" ([#66], [#67])
- A lone SPDX expression in any input is read as `--id` reads it:
  `--text GPL-2.0+` answers `GPL-2.0-or-later` ([#67])
- `LicenseRef-x+` is no expression; `--id LicenseRef-x+` exits 2 ([#67])
- A file of thousands of distinct tags matches over 20× faster, and a short
  input of one very long word about 9× faster ([#69], [#72])
- A failure no longer passes for an answer: Ctrl-C exits 130, not 1; a
  closed pipe exits 141 quietly; output or help that cannot be written exits
  2, not 0 or 120; a closed stdin is no input; a failing stderr no longer
  turns the exit status into 120 ([#70])
- A long-lived matcher sees a database that `licenseid update` rebuilt
  meanwhile ([#72])

### Security

- `--version` and the downloaded `licenses.json` version are validated before
  use in a path or URL; the SPDX tarball is extracted with path-traversal
  checks ([#51])

[#39]: https://github.com/bact/licenseid/pull/39
[#46]: https://github.com/bact/licenseid/pull/46
[#50]: https://github.com/bact/licenseid/pull/50
[#51]: https://github.com/bact/licenseid/pull/51
[#53]: https://github.com/bact/licenseid/pull/53
[#54]: https://github.com/bact/licenseid/pull/54
[#55]: https://github.com/bact/licenseid/pull/55
[#56]: https://github.com/bact/licenseid/pull/56
[#57]: https://github.com/bact/licenseid/pull/57
[#58]: https://github.com/bact/licenseid/pull/58
[#59]: https://github.com/bact/licenseid/pull/59
[#60]: https://github.com/bact/licenseid/pull/60
[#61]: https://github.com/bact/licenseid/pull/61
[#62]: https://github.com/bact/licenseid/pull/62
[#65]: https://github.com/bact/licenseid/pull/65
[#66]: https://github.com/bact/licenseid/pull/66
[#67]: https://github.com/bact/licenseid/pull/67
[#68]: https://github.com/bact/licenseid/pull/68
[#69]: https://github.com/bact/licenseid/pull/69
[#70]: https://github.com/bact/licenseid/pull/70
[#72]: https://github.com/bact/licenseid/pull/72
[#73]: https://github.com/bact/licenseid/pull/73
[#74]: https://github.com/bact/licenseid/pull/74

## [0.3.7] - 2026-08-20

### Added

- Releases attach the sdist and wheel, and the SBOM is validated in the
  built wheel ([#36])

### Fixed

- `LicenseDatabase` no longer leaks a SQLite connection per query ([#37])

[#36]: https://github.com/bact/licenseid/pull/36
[#37]: https://github.com/bact/licenseid/pull/37

## [0.3.6] - 2026-08-19

### Added

- Releases attach the SBOM ([#33])

### Fixed

- Free-text bare deprecated license IDs (`GPL-2.0` -> `GPL-2.0-only`) ([#34])

[#33]: https://github.com/bact/licenseid/pull/33
[#34]: https://github.com/bact/licenseid/pull/34

## [0.3.5] - 2026-08-18

### Added

- Pitloom embed-wheel support in the PyPI publish workflow ([#32]).

[#32]: https://github.com/bact/licenseid/pull/32

## [0.3.4] - 2026-08-11

### Fixed

- License expression operator casing normalisation ([#31]).

[#31]: https://github.com/bact/licenseid/pull/31

## [0.3.3] - 2026-07-28

### Added

- License expression support ([#28]).

[#28]: https://github.com/bact/licenseid/pull/28

## [0.3.2] - 2026-07-20

### Changed

- Matching pipeline performance optimisation ([#25]).

[#25]: https://github.com/bact/licenseid/pull/25

## [0.3.1] - 2026-07-09

### Added

- SBOM building support ([#24]).

[#24]: https://github.com/bact/licenseid/pull/24

## [0.3.0] - 2026-07-09

Faster license matching, and now comes with a software bill of
materials (SBOM) embedded in the wheel.

### Added

- SBOM generation, embedded in the built wheel ([#22]).

### Changed

- Query speed optimisation ([#19]).
- Text normalisation updated to follow SPDX matching guidelines ([#21]).

[#19]: https://github.com/bact/licenseid/pull/19
[#21]: https://github.com/bact/licenseid/pull/21
[#22]: https://github.com/bact/licenseid/pull/22

## [0.2.3] - 2026-05-13

### Added

- `is-spdx`, `is-open` CLI commands ([#11]).
- License marker detection ([#12]).

### Changed

- Predictable exit codes ([#10]).
- Matcher now uses the default database when none is specified ([#16]).

[#10]: https://github.com/bact/licenseid/pull/10
[#11]: https://github.com/bact/licenseid/pull/11
[#12]: https://github.com/bact/licenseid/pull/12
[#16]: https://github.com/bact/licenseid/pull/16

## [0.2.2] - 2026-04-29

### Changed

- Package marked as PEP 561 typed (`py.typed`) ([#8]).

[#8]: https://github.com/bact/licenseid/pull/8

## [0.2.1] - 2026-04-28

### Added

- `--bold` CLI output option ([#5]).

[#5]: https://github.com/bact/licenseid/pull/5

## [0.2.0] - 2026-04-28

### Changed

- Matching logic revised ([#4]).

[#4]: https://github.com/bact/licenseid/pull/4

## [0.1.1] - 2026-04-28

### Added

- Local caching of downloaded SPDX license data ([#3]).

## [0.1.0] - 2026-04-28

### Added

- First release.

### Known issues

- `Apache-2.0` vs `Pixar` matching confusion: `Pixar` is essentially
  `Apache-2.0` with a modified section 6, and license text for one is
  sometimes misidentified as the other.

[#3]: https://github.com/bact/licenseid/pull/3

[0.11.4]: https://github.com/bact/licenseid/compare/v0.11.3...v0.11.4
[0.11.3]: https://github.com/bact/licenseid/compare/v0.11.2...v0.11.3
[0.11.2]: https://github.com/bact/licenseid/compare/v0.11.1...v0.11.2
[0.11.1]: https://github.com/bact/licenseid/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/bact/licenseid/compare/v0.10.6...v0.11.0
[0.10.6]: https://github.com/bact/licenseid/compare/v0.10.5...v0.10.6
[0.10.5]: https://github.com/bact/licenseid/compare/v0.10.4...v0.10.5
[0.10.4]: https://github.com/bact/licenseid/compare/v0.10.3...v0.10.4
[0.10.3]: https://github.com/bact/licenseid/compare/v0.10.2...v0.10.3
[0.10.2]: https://github.com/bact/licenseid/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/bact/licenseid/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/bact/licenseid/compare/v0.9.4...v0.10.0
[0.9.4]: https://github.com/bact/licenseid/compare/v0.9.3...v0.9.4
[0.9.3]: https://github.com/bact/licenseid/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/bact/licenseid/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/bact/licenseid/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/bact/licenseid/compare/v0.8.4...v0.9.0
[0.8.4]: https://github.com/bact/licenseid/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/bact/licenseid/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/bact/licenseid/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/bact/licenseid/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/bact/licenseid/compare/v0.7.3...v0.8.0
[0.7.3]: https://github.com/bact/licenseid/compare/v0.7.2...v0.7.3
[0.7.2]: https://github.com/bact/licenseid/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/bact/licenseid/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/bact/licenseid/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/bact/licenseid/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/bact/licenseid/compare/v0.4.3...v0.5.0
[0.4.3]: https://github.com/bact/licenseid/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/bact/licenseid/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/bact/licenseid/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/bact/licenseid/compare/v0.3.7...v0.4.0
[0.3.7]: https://github.com/bact/licenseid/compare/v0.3.6...v0.3.7
[0.3.6]: https://github.com/bact/licenseid/compare/v0.3.5...v0.3.6
[0.3.5]: https://github.com/bact/licenseid/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/bact/licenseid/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/bact/licenseid/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/bact/licenseid/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/bact/licenseid/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/bact/licenseid/compare/v0.2.3...v0.3.0
[0.2.3]: https://github.com/bact/licenseid/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/bact/licenseid/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/bact/licenseid/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/bact/licenseid/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/bact/licenseid/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/bact/licenseid/releases/tag/v0.1.0
