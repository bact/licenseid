---
Created: 2026-10-27
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Resolving a declared value (PR #97 and the 0.6.0 review)

The 0.7.0 state (compounds, prose and trove names, the packaged list, the
rename) is in
[declared-value-resolver-0-7.md](declared-value-resolver-0-7.md). The names
below are those of 0.6.0: `match()` is `resolve()` since 0.7.0, and
`detect` then meant the old matcher. Points a later release changed are
marked "since".

`licenseid.match(value)` (`resolver.py`, types in `resolvertypes.py`)
answers which SPDX expression a declared licence value stands for, and
lists each step taken. `detect` answers which licence a text is. The two
differ on purpose in one place: `match` never narrows a bare deprecated ID
(`GPL-3.0` is category `assumed_only`, both variants offered), while `detect`
narrowed it to `-only` and warned (since 0.9.0, roadmap item 52, `detect`
keeps a declared value as written under the default `--variant auto`:
[item-52-variant-and-exact.md](item-52-variant-and-exact.md)).

## Decisions from the pre-release review

The review before 0.6.0 found nine issues, and a second review of PR #99
seven more. What was decided:

- **WITH.** `X WITH exception` names one licence. `_with` reads `X` as a
  value of its own (a "+", a grant, a loose ID, a `LicenseRef-*`) and the
  exception by its ID, with its case and deprecation read as a licence's.
  Only AND and OR make an `expression` of several licences. An unknown
  exception gives `unresolved`. A grant written after the exception
  (`GPL-2.0 WITH Classpath-exception-2.0 or later`) was also `unresolved`:
  `detect` gave that grant to the licence, but `match` did not move
  words (today `resolve()` reads it too, as `GPL-2.0-or-later WITH
  Classpath-exception-2.0`: with WITH the grant belongs to the licence).
- **LicenseRef.** A whole `LicenseRef-*` (with `DocumentRef-*:`, idstrings
  as SPDX defines them, so no "_") names itself, as written: category
  `exact`. It takes no "+" (`malformed`) and had no `-or-later`
  (`unresolved`; today a grant in words after it is `malformed`, and
  `LicenseRef-x-or-later` is a reference of that name, `exact`).
  The predicate is `exprtokens.is_license_ref`.
- **A qualifier stated twice** is `malformed` on every path: "+" twice,
  a grant twice, a "+" and then a grant (`GPLv3+ or later`), and
  `-only`/`-or-later` with either. A value that names no licence stays
  `unresolved`.
- **"+" after a bracket.** SPDX gives "+" to a licence ID only, so
  `(GPL-2.0)+` is `malformed`. PR #97 had pinned it as accepted.
- **Hidden characters.** A format character (category Cf: a zero-width space, a
  bidi override, a soft hyphen, a BOM) makes a value `unresolved`, as a control
  character does. The loose-ID key used to fold one away as a separator, so
  `MIT<U+200B>` resolved to MIT. White space such as a no-break space is still
  trimmed. *Changed in 0.8.1* (`hiddenchars.py`): at the START or END of the
  value a control or format character is left off, as white space is (one `trim`
  step, detail `invisible characters`, floor `separator`, so the answer is
  `resolver_rule`, never `identity`). Why ends only: nothing that shows is lost
  at an end, and no text stands beyond it for a bidi control to reorder; inside,
  a character joins or splits words (`M`, U+200B, `IT`; `MIT`, U+200B, `OR ISC`)
  and the value would read other than it shows. Why not a bidi control at the
  start: U+202E before `MIT` shows as `TIM`, so the text reads other than it
  shows; a trailing one is trimmed. NUL is never trimmed: it is the sign of
  binary data. Inside, a format character (not a bidi control, not a control
  character) in a run that touches white space is made a space, one code point
  for one (`space_out_hidden`, a second `trim` step), so `MIT OR<ZWSP> ISC`
  reads and the spans still index the raw input. A value of hidden characters
  alone stays refused (nothing is left
  to read). The refusal runs on the value after the trim, and `operands[].span`
  adds the characters left off at the start, so it still indexes the raw
  `input`. The length limit and `resolver.read_length` (the CLI's check) count
  the value after the trim; a first version of the change left `read_length`
  out, so the CLI refused `MIT` and 5,000 zero-width spaces as too long, which
  the library read. `detect(license_id=...)` and `--id` still refuse such a
  value (`is_simple_expression` is exact on purpose). A tag already took a
  trailing one; a leading one, and a trailing one on a compound `license` field,
  still give no answer (`markers.py`).
- **Names** come from `TableCache.ids_by_name`, built once per
  database generation, not from a scan of every row on each call. Since
  0.10.1 `listlookup.ids_named` asks the names of the deprecated IDs too
  (`ids_by_name(deprecated=True)`), after the names in use: `resolve()` reads such
  a name as its ID, and `detect()` does not (it resolves through
  `ruleread.detect_read`, on `listlookup.NamesInUse`; roadmap item
  80, finding 6). The
  comparison is still the exact case-folded name, the List's own name.
  `detect` compares normalised names: a value that only normalises to a
  name is `detect`'s to guess, not a `listed_name` step.
- **The declared "or later" reader.** `looseid.declared_grant_id_text` no
  longer has a regex of its own. It finds the last "or" after white space
  or a bracket and lets `classify.OR_LATER_PHRASE` judge the rest. That
  reader wants a number before a bare "or later" (prose says "sooner or
  later"), so the declared reader reads the phrase as if after one, unless
  `classify.is_negated`. `tests/test_resolver_shapes.py` holds it and
  `granted_id_text` to `PHRASES` (`tests/ordering_helpers.py`), the table
  the tie-breaker and the ID path already follow. The shared grant tail now
  takes "]", so `[or later]` is a grant on both paths, as the table said.
- **Older databases.** The rename successor is written at build time.
  Before, a database already at the release `update` found was skipped,
  and nothing told the user to rebuild. Each build now stores
  `build_version` (`dbschema.BUILD_VERSION`) beside `normalization_version`.
  An older stamp, or none, warned
  `database: build v1 outdated: current v2; run 'licenseid update'` (since
  0.10.0 it is not ready, exit 2:
  [database-readiness-gate.md](database-readiness-gate.md), "One shape"), and
  `update` rebuilds such a database at the release it has. The
  normalisation stamp works the same way now, so neither needs `--force`.
- **A "+" after a qualifier in an expression.** `MIT OR GPL-2.0-only+`
  is `malformed`, as `GPL-2.0-only+` is on its own; it was `unresolved`,
  because the expression check parsed through `parse_declared`, which
  answers None for both. `--id GPL-2.0-only+` is a usage error (exit 2):
  `is_simple_expression` refuses it. `--id MI+` is well formed and names
  no licence, so it exits 1, as `--id Foo` does.
- **A path that names no file** (`cliinput.get_input_content`,
  `textinput.looks_like_path`). A URL without its scheme
  (`www.apache.org/licenses/LICENSE-2.0`) is no path: a host name before
  the first "/" says so. Licence IDs joined by "/" (`MIT/Apache-2.0`) are
  not either: the CLI asks the database. An extension is any word of
  letters and digits after a full stop, so `COPYING.LESSER` is a path; no
  SPDX ID ends in one.
- **The second review of PR #99** (after the merge). `detect(text=...)` of
  a "+" after a qualifier fell through to Tiers 1 and 2, which answered a
  near name (`GPL-2.0-only+` gave `LGPL-3.0-only` at 0.755). Tier 0 now
  stops at a value that is wholly such an expression
  (`identifiers.is_qualified_plus`, not parsed, so one too large to parse
  stops too). The seeded test had four rows with no text, which Tiers 1
  and 2 never reach: `tests/test_qualified_plus.py` gives its near
  neighbours a text, and fails without the stop. The build stamps compare
  as numbers, a newer one is not rebuilt, and `update` does not warn about
  the database it rebuilds.
- **Version number.** The release was first planned as a patch. A new
  public API makes it a minor release under SemVer, so it is 0.6.0.

## Traps

- `Pattern.match(text, pos)` lets a lookbehind see the text before `pos`,
  which slicing does not: the declared reader uses it so that "not" before
  the grant still takes it back.
- A test seeder that writes `db_metadata` by hand must write both stamps,
  or every database it makes warns.
