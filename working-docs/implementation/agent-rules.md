---
Created: 2026-12-03
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Agent rules: the detail behind `AGENTS.md`

These rules bind; `AGENTS.md` says when to read them. `AGENTS.md` keeps
each rule in a line and names its section here; this note holds the rule
in full, as `AGENTS.md` gave it before it was cut to stay under its size
limit (on 2026-12-03 and 2026-12-24), and the reason where one was stated.
The sections follow those of `AGENTS.md`. Change a rule here and its line
there together. Until 2026-12-24 these parts stood at the end of the note
of each subject ("Detail moved from AGENTS.md", "Rules of the readers",
"Reasons behind rules of AGENTS.md").

Rules that bind and have a note of their own: the name tier
([name-rules.md](name-rules.md)), the terms of the sources and caches of
`update` ([data-fetching-and-caching.md](data-fetching-and-caching.md)),
Windows and paths ([cross-platform.md](cross-platform.md)), a release
([release-process.md](release-process.md)).

## CLI output

### Exit codes

Reasons: A failing standard error is pointed at the null device
because Python flushes it again at exit, and a flush that fails there
turns every status into 120.

### Diagnostics: ACTION

- `ACTION`: the fallback taken (`using stale cache`, `using stale <file>`,
  `downloading`, `downloading <file>`, `using cached <file>`,
  `using packaged data v<ver>`, `counted as 0`, `using A, B`,
  `using <answer>`) or the command to run (`run 'licenseid update'` for an
  old database; for one not ready `run 'licenseid update', or offline
  'licenseid update --source packaged'`, `dbverdict.ACTION`, the same line
  in the CLI and the API; `pass --db`, to an API caller the parameter:
  `pass db_path to LicenseDetector`, `pass db`,
  `datadir.default_db_path`), on the same line as its cause.

### Diagnostics: `warning.once()`

- `warning.once()` is once per process only to a caller whose warnings
  filter does not ask for every warning: under the action `always` (`all`
  from Python 3.14) each call gives it. So a result kept between calls (a
  database opened, a list chosen, a detector) keeps the warnings of its
  making (`with warning.kept() as said, warning.once():`) and gives them at
  each later call (`warning.again(said)`), as `listsource` and
  `keptdetector` do: a cache that opens nothing must not lose a warning. A
  warning a filter raised or ignored was not given.

Reasons: `console.emit` writes bytes because the text layer of
Windows writes `\r\n`, which breaks `awk` in Git Bash. Tests simulate
Windows with `TextIOWrapper(..., newline="\r\n")`
(`tests/test_output_encoding.py`). A test of "once per process" makes one
call a block: in one block Python's own registry hides a repeat from the
same line.

## Reading input

Reasons: SPDX data files stay strict UTF-8: a Latin-1 fallback
would hide a corrupt download.

### A declared value and the filters

- A line break inside a declared value is refused with the reason `line
  break: U+000A` (`resolver.line_break`, `exprtokens.LINE_BREAKS`). White
  space is `White_Space`, read as a space (`exprtokens.PLAIN_SPACES`).
- A filter (`exclude`, `only_common`, `only_spdx`) never makes a nearer
  miss the answer: `gramselect.beyond_bar` cuts a text that a removed one
  beats on both shared grams and score, `idoptions.free_text_hits` a name
  hit under the best one dropped; a tie stays. A name hit is held to the
  rule of a text (`retrieval.name_filter`, `gramselect.passes`), a
  deprecated ID by the flags of its `-only` twin.

### `variant`

- `variant` (`--variant auto|as-written|only|or-later`, API `variant=`,
  `licenseid.variants`): under `auto` a declared value stays as written
  (bare `GPL-2.0`, `-with-` IDs); under `auto`, `only` and `or-later` a text
  or name match never answers a deprecated ID (`variantsettle.settle_text`:
  `-or-later` first where `ranking.or_later_signal` finds a grant of that
  licence, else `-only` first, also for an `-or-later` top no grant chose
  whose ID is unwritten); `as-written` leaves a text's twins as the bare ID.
  `only` and `or-later` decide declared values too (`variants.fallback`, a
  context variable `variants.read_as` sets in `LicenseDetector._match_raw`;
  outside `detect()` it reads `only`). Stated words win, with `option:
  overridden by input`. Both warnings are only for a printed result
  (`variants.output_bar`: `--threshold`, `--exact`, `--top`; 0.85 in the
  API); a text's guess only at `variants.ANSWER_SCORE` or more.

## Expression readers

`AGENTS.md` names the one reader of each thing and sends a change of a
reader, or of a test of one, here. The record of how the readers came to
be: [spdx-expression-reading.md](spdx-expression-reading.md).

### Tag value

- The tags of an input of more than `markers.TAG_LONG_WORDS` (7,500) words, the
  first after more than `TAG_OPENING_WORDS` (200), are of bundled parts: the
  file has no answer, by any tier, but for a manifest's field
  (`tags_of_parts`): with the tags only unread, a sentence or a notice of
  another part answered. Text with no spaces is never long.
- A tag value is the rest of its line up to the next tag (`[ \t]`, never
  `\s`). `identifiers.leading_expression` decides where the expression ends:
  only AND, OR, WITH join parts, only white space between them; a token none
  of them bridges ends it; a dangling or unbalanced value is none. Never
  write the SPDX grammar as a regex; comment closers need no case of their
  own. A dash or `_` run touching its end, then the end of the value, white
  space, `.`, `,` or `+`, cuts it: no expression
  (`dropguard.cut_by_joiners`).
- A question mark right after a licence (`MIT?`, `MIT (?)`, `GPL-2.0 or later
  ?`) says that the author is not sure: no answer, as `resolve()` refuses it.
  `questions.questioned` is asked for a field and a sentence in a text,
  `ruleread.asks` for a tag and a manifest's field, `shorttext.asks_about` for
  the name hit of a value under 30 words: only a question about the licence
  answered counts ("MIT License. Need zlib?" stays `MIT`), and only where no
  other sentence states it ("It is under the MIT License. Why MIT?" is `MIT`).
  In one sentence ("under the MIT license (why MIT? it is short)") it is not
  answered: too rare for a rule.
  A GNU or MPL notice does not ask. A long name with brackets or quote marks
  inside it may still answer in a sentence or after `License:` (`Is it the BSD
  3-Clause "New" or "Revised" License?`); as a bare value it does not. None of
  19,533 real texts has the mark right after a licence, and many have a question
  beside a licence, so the rule stays small. Only this mark has a meaning:
  `MIT...` or `MIT -->` in a tag stays `MIT`. `?>` and the query of a web
  address ask nothing, nor does `MIT ? 2020 Foo` (a (c) in another encoding).

### "Or later" grant

- "Or later" grant: `classify.OR_LATER_PHRASE` is the one phrase reader
  (imported by `grantsubject`, `identifiers.disambiguate_deprecated_id`,
  `gplheaders`, `looseid`); `classify.grant_end` finds a grant and its end;
  `classify.grant_head` is the one rule for the gap between ID and grant (a dash
  between words, or ONE dash or `_` glued to the ID, is a separator; a glued run
  of two or more is dropped characters), followed by `before_grant` and the
  tag's `dash_gap`. The grant qualifies the licence beside it
  (`identifiers.qualify_trailing_grant`): `MIT OR GPL-2.0 or later` is
  `GPL-2.0-or-later OR MIT`; with WITH it belongs to the licence. A version
  number between ID and phrase (a number the phrase starts with counts too,
  unless it is the ID's own version) means another licence's grant. A grant ends
  the expression: `resolve()` refuses anything after it but an operator chain
  (`MIT or later AND ISC`), which a tag hands to it (`grantchain.chain_read`).
  `grantsubject.grants` is the one reader of whose grant a phrase is (a version
  after a licence's name, `version`, `v` or `the License`; `Python 3.8 or later`
  is a tool's): `ranking.or_later_signal` and `only_signal` ask it per licence;
  a phrase it cannot own (`has_unowned_phrase`) counts as a grant for the
  tie-breaker and leaves `settle_text`'s `-only` alone (`ranking.leave_signal`,
  as does a pure licence text). `looseid.declared_grant_id_text` only finds
  where a grant starts (bare "or later" read as after a number unless
  `classify.is_negated`). Add a phrasing to `classify.OR_LATER_PHRASE` and to
  `PHRASES` in `tests/ordering_helpers.py` (`test_match_ordering` and
  `test_resolver_shapes` hold every reader to it).

### Tag and field

- Tag and `license` field answer only with List operands or `LicenseRef-*` (`MIT
  OR Apache 2.0`: no answer). `MIT or later` is `MIT+`. No licence for: a
  detached "+", a mark `resolve()` drops before "or later" (`MIT; or later`), a
  licence right after a mark (`MIT/Apache-2.0`) or after a grant (`GPL-2.0 or
  later, ISC`; `looseid.lists_another`, `lists_after_grant`, whose item rule
  `_lists_another` shares), an "only" after an operand of a list (`MIT OR
  GPL-2.0 only`: `variants.qualify_trailing_only`). A mark glued to a grant's
  end (`or later-`, `?`) is refused by `looseid.disambiguate_whole`
  (`dropguard.glued_marks`) as by `resolve()`. So is a run of end marks
  (`or later..`, `or later.;`; `dropguard.grant_end_marks`, one reader for
  `resolvegrant.read_single`, `disambiguate_whole` and a whole field in
  `looseid.drops_words`); a tag still reads it
  (`tests/test_grant_glued_marks.py`). Keywords match in ASCII case only
  (`(?a:...)` or `re.ASCII`; `tests/test_readers_case.py`).

### "+" and Tier 0

- `plusoperator.PLUS_OPERATOR` is the one reader of "+" (`AGENTS.md` has
  the rule). `normalize_text` drops a "+" that is no operator, so
  `detector._try_tier0_short_text` returns None for a value under 30 words
  that `resolve()` refuses with a "+" reason
  (`resolvereason.is_plus_refusal`; add new reasons to its constants).
- Tier 0 asks `resolve()` first for a value under 30 words: what it reads
  is the answer; what it refuses is matched as before, except after a
  dropped mark or an unpaired bracket, or (under 10 words only) a "+" that
  ends or starts a word or stands alone in marks (`MIT++`, `GPL-2.0 (+)`;
  not `C++`): `resolvereason.refuses_text_match`.

### Marks, a cut ID and "/"

- Marks: a lone bracket or slash at an end (`(MIT`, `MIT)`, `/MIT`, `MIT/`)
  is refused, a lone quote read (`tests/test_stray_marks.py`); a reference
  keeps its trailing `-`/`.` in every channel
  (`exprtokens.expression_tokens`).
- Cut ID: a bare major (the last number all digits) whose key has a sibling
  minor on the List names no row (`versionkey.ambiguous_ids`: `loose_id`
  gives None, `resolveid.listed_id` raises `Ambiguous`, reason `version
  ambiguous: <IDs>`, in `resolvereason._NO_TEXT_CONDITIONS`). Where a grant
  was read off the text (`_plus`, `read_single`) `listed_id(granted=True)`
  exempts it. A run of `-`/`_` joined to the end of a loose ID is a dropped
  character (`dropguard.trailing_joiners`; on a head before a grant only a
  run of two or more: `least=2`).
- "/" is OR only in a whole value (`resolveslash.slash_parts`): each piece
  an exact-case List ID (a "+" read by `plusoperator`) or `LicenseRef-*`, at
  least one List ID; never a tag, never inside a `;` part. `MIT/X11` is in
  `REFUSED_PAIRS`. `tests/slash_pins.py` pins 0.8.3's answers: a move
  loosens.

### A name held whole in an input

The rules of the name tier, what follows a drop and how to add a rule:
[name-rules.md](name-rules.md).

### Licence URL

- Licence URL: one key, `urlkey.url_key` (ASCII only; scheme, `www.`, fragment,
  trailing `/`, one page suffix dropped; query kept; decodes nothing); key both
  a declared URL and the List's with it. The List's pages (`seeAlso`) are the
  `license_urls` table (`dbschema.BUILD_VERSION` 4), indexed by
  `resolveurl.list_url_key` (skips a URL with a fragment). A page naming several
  unrelated licences or only an exception is refused. `URL_ALIASES` and
  `SCANCODE_NOT_SPDX` grow only with a measured package count
  (`working-docs/paper-notes/licence-urls.md`; `docs/lists.md` shows it; the
  record of the reader: [licence-urls.md](licence-urls.md)). Take
  an ID from a path only on a host in `ID_PAGES`. `licenses.nuget.org` paths,
  for that host only, are decoded (`nugetpath`) once, every `%XX` in one pass,
  and must fit `[A-Za-z0-9.+()-]` with words one space apart, which refuses
  `%2F`, `%00`, `%C2%A0`, `%2520` without a list of escapes. Operators upper
  case; a compound is no operand of a compound (`operand names an expression`);
  `url_license_id` brackets one (`(A OR B)`) so a tag keeps precedence.

## Result values

### `evidence`

- Every result carries `evidence` (the value as written, or a text's signals),
  set where a result is made (`variants.read_from`, `settle_text`), never a
  flag. A reader that decides a form (`looseid.read_inexactly`, `mark_guessed`)
  marks it in `evidence.decided`: a decided form is never stated, whatever
  another operand says (`idnormalize` merges equal operands, so no count can).
  The one reader `variants.stated_of` gives the record field `VARIANT_STATED`,
  fail closed (no evidence, no word: false); `result.public_result` applies the
  one rule that a variant licenseid chose (`guessed_of`) is not exact. `is-*`
  lines have no `VARIANT_STATED`; `is-osi`/`is-fsf` judge a kept deprecated ID
  by its `-only` twin (`exprflags.judged_id`).

### The public form

- `detect()` returns the public form (score and coverage capped to 1, 4
  places). Code or
  a test that ranks or asks "above 1" reads `_match_raw`. `exact` is set
  where a result is made, never derived from the score or the trust: a text
  is exact when the whole non-empty normalised input equals the licence's
  `search_text`; a declared value when a list defines its reading
  (`resolvefirst.is_exact`: `EXACT_CATEGORIES`, not a rewrite rule, not a
  cut value; a tag or field through `ruleread`). White space left off or
  inside a List name (a run, a tab) and a zero-width character
  (`hiddenchars.ZERO_WIDTH`) cut nothing; any other hidden character left
  off does (`hiddenchars.cuts_hidden`). A deprecated name is inexact only when a
  row in use has the same normalised name. The one later change: a variant
  licenseid chose is never exact (`public_result`).

## Database

Reasons: No `PRAGMA mmap_size`: a file cut by another program (`cp`,
`truncate`) under a mapped page kills the process with SIGBUS, no message
([cross-platform.md](cross-platform.md)). No `LIKE` or `GLOB` pattern from
input: over 50,000 bytes SQLite refuses the pattern, which read as a
broken database
([database-readiness-gate.md](database-readiness-gate.md)). A FIFO given
as `--db` hangs a read-only open.

### Database: one shape

- One shape: licenseid reads only a database of its own build
  (`dbschema`: `TABLES`, `INDEXES`, the stamps). An older stamp (build or
  normalisation; missing or no number counts as older) is not ready,
  `build vN outdated`; a missing table, index or column, or no text row, is
  `empty` (`dbverdict.connection_refusal`, the one verdict, made once per
  handle: `check_database_ready`, then `database.judged_database` skips it).
  A row whose norm columns are not text, or a flag (`dbcache.flag`) or
  `idf_norm` that is text or a blob, is `empty` where it is read, and `update`
  rebuilds it (`dbverdict.rebuild_refusal`).
  Every caller treats both as it treats `empty`: no caller gets a rule of its
  own. Never write a reader of an older shape: a new table or column joins
  `dbschema.TABLES` and bumps `BUILD_VERSION`. A view, a table without the
  rowid it should have (`WITHOUT_ROWID`), or a key that is not its one
  `INTEGER PRIMARY KEY` (`ROWID_KEYS`), of one of these names is a missing
  one.

### Database: `license_texts`

- The texts are in the plain table `license_texts` (build 10), keyed by
  `text_id` in List order. The FTS5 table of builds 7 to 9, `license_index`
  and its shadow tables (`dbschema.RETIRED_TABLES`, `RETIRED_SHADOWS`), is
  known only so that a file of 0.9.x is `outdated`, not `invalid`, and so
  that `replace_schema` drops it; a plain table of that name is `invalid`.
  Nothing reads it.

### Database: `text_codes`

- `text_codes` and `text_code_checks`: the coded texts, read per candidate
  (`textentries`), and their checks, which `update` writes in the same
  transaction: one SHA-256 of the head (coding, `last_update_datetime`,
  vocabulary, patterns, core gram counts) and one per entry (the head's, the
  text, its core, its codes, regions and optional parts). An entry is used only
  after its check: a check that differs, a missing row, a row that does not
  read or a blob body and the stored codes of that database are dropped, the
  corpus built in memory (`TextCorpus.build`), never written back; the call
  that found it goes on with that corpus. A row SQLite cannot decode is
  `unreadable`. A call reads in one transaction (`TableCache.snapshot`), so no
  `update` lands between its postings and its entries. A text edited without a
  new `last_update_datetime` is seen only when its entry is read. A coding
  change bumps `CODING_VERSION` and `BUILD_VERSION`.

### Database: `text_postings`

- `text_postings` and `text_posting_ids`: the word 3-gram postings of the
  texts, with a stamp `update` writes in the same transaction (gram spec,
  width, counts, a copy of `last_update_datetime`). Used only when they are
  those of the rows: a stamp that differs, a count that is not the table's
  or a blob that does not read (`gramstore.Damaged`) and `gramstore` builds
  the index in memory from the texts, never written back. A change to the
  gram spec (`textgrams`) bumps `BUILD_VERSION`.

### Database: `--db`

- `--db` can block or lie: check `stat.S_ISREG`/`S_ISDIR` before opening (a
  FIFO hangs a read-only open; test it in a child with a timeout,
  `db_asserts.probe_check_does_not_hang`). `file::memory:NAME` is a file on
  disk (only `mode=memory` and the exact base `file::memory:` are memory);
  `file://localhost/p` and `?vfs=` are valid. Resolve a path spelling
  once, in `dbpath.os_file` (`x`, `x/`, `x/.` agree). A symlink loop
  (ELOOP) at the file or above it is `unreadable` for read and write alike,
  before any download (`dbcheck._symlink_loop`); "missing" is
  `dbcheck.is_absent`, never `os.path.exists`/`lexists`, which are False on
  ELOOP.

### Database: `dbcheck`

- `dbcheck`: read is fail-open (`check_database_ready` ignores `unknown`),
  write and delete fail-closed (`reject_foreign_database`). Keep the
  `Refusal` tag on a new condition and decide both policies. A file the
  read-only connection cannot read (a WAL file without its `-wal` on macOS's
  SQLite, a hot journal) is judged as it is after recovery
  (`dbcheck._stored_condition`, never the first look): with a `-journal` or
  `-wal` beside it that SQLite would replay (`_replayed`: not an empty or
  ended one), on a copy SQLite recovers in a temporary directory
  (`_recovered_condition`; a copy over `COPY_LIMIT` bytes, of a journal
  naming a super-journal, that cannot be made or does not read is
  `unknown`, and a lookup that would roll back is then refused too);
  without, as stored (`immutable=1`). `invalid` and `unknown` always stand,
  any other refusal only in place of `unreadable`; a lock stays `unknown`.
  The file itself is never opened for writing to judge it:
  `Connections.recover` judges first. A failed read is not "no tables"
  (`dbconnection.table_shape`). `newer`: a newer
  stamp on a file this build cannot read (shape, no text) refuses a read as
  `build vN newer: current vM`, no action. `update` without `--force` never
  writes a file with a newer stamp, readable or not: `unchanged` at its
  release, else that refusal (exit 1). `clear-cache` deletes it.

### Database: the packaged bundle

Raising the pin: [release-process.md](release-process.md), "The SPDX list
a release ships".

- `hatch_build.py` imports the standard library only. It puts the bundle in
  the wheel and the sdist (`src/licenseid/data/`, gitignored), steered by
  `LICENSEID_BUNDLE=skip|<path>` and `LICENSEID_REQUIRE_BUNDLE=1`; a CI job
  that only installs the package sets `skip`.
- An editable install ships none; only an unpacked sdist (it has `PKG-INFO`)
  uses that folder.
- The `offline` fixture hides the packaged bundle.
  `listindex.packaged_index()` keeps one per process; `offline` and
  `release_fakes.ship` forget it (`listindex.reset_packaged_index`).
- The hook repeats URLs and names of `spdx_source` and `spdxdata`, which it
  cannot import: `tests/test_hatch_build.py` holds the copies equal.
- Raise `BUNDLE_VERSION` and `BUNDLE_SHA256` with the snapshots in
  `tests/fixtures/license-list/` (`tests/test_releasebuild_pin.py`);
  `scripts/check_dist_bundle.py` checks `dist/`.

## Performance

### Performance: Tier 2

- Tier 2 aligns a fragment's characters on a region of the text that its
  words locate (`wordregion`: the stored codes, alignment 60 or more, 4
  words of padding), never on the region alone: `regionalign` walls its cut
  ends (RapidFuzz scores windows trimmed at a haystack's ends, a cost in the
  cube of the characters) and grows it where a window runs into a wall. No
  codes (an ID or text the corpus lacks) or a weak alignment: the whole
  text, as before. A word alignment its shared codes cannot lift to 60 is
  not made (`best_possible`; a Japanese input has a code a character). A
  region never scores above the whole text; its window may differ, so a
  change here moves near ties: run `tools.golden`.

### Performance: a fix to input reading

- The quadratic loops a fix to input reading has added: `s = s[1:-1]` once
  per bracket, and a rescan of a line once per tag
  ([spdx-expression-reading.md](spdx-expression-reading.md), "Traps").

## Lint and format

Reasons: CI's ruff is newer than a local one, so run `ruff check
--select I` too. pylint runs twice because R0801 compares files within
one run. `mypy` with the tree root on `PYTHONPATH` counts a module found
in `benchmarks/` as installed and drops its errors.

## Testing

Reasons: `with sqlite3.connect()` only commits; it does not close.
A second `autospec=True` patch over the `offline` mock fails on Python
3.14. A shared-cache memory database dies with its last connection, hence
the keep-alive connection of `make_memory_db_path`. BSD `sed -i` fails
and leaves a mutant unapplied, which then passes for a survivor. Windows
caps the length of an environment variable, and `PYTEST_CURRENT_TEST`
holds the test ID, hence `conftest.MAX_TEST_ID`. A mutant runs with the
tests and the golden runs of its own copy.

### Testing: the developer's SQLite

- No test is known to fail on a clean `main` on the developer's machine.
  Its SQLite is macOS's own (3.51.0), which opens no WAL file read-only
  without its `-wal`: `tests/test_unread_database.py`. Compare with `main`
  before blaming a change.

## User docs

Reasons: The blocks `test_docs_examples` runs: `$ licenseid`,
`licenseid ...  # result`, Python, `resolve()` JSON, and the worked
examples of `docs/resolve-flow.md`. `docs/lists.md` holds the lists
`resolve()` reads (`ALIASES`, `TITLES`, `TROVE_NAMES`, the `resolveurl`
and `resolveslash` tables, `VERSIONED_NAMES`) and the named rules (T1 to
T3, P1 to P3), each table read from its code object and each rule linked
to its function.

## Environment and CI

Reasons: Without `UV_PROJECT_ENVIRONMENT`, uv makes a `.venv`.
The label is made once with `gh label create test-all-os`.

### Environment and CI: Windows

- Windows on a pull request runs only `pytest -m platform`: the files in
  `tests/platform_files.py`. Every test runs on a push to `main` and on a
  PR labelled `test-all-os` (create it once: `gh label create
  test-all-os`). Linux runs everything.
  - When you add or change a test file, decide on purpose whether it
    belongs in `tests/platform_files.py`: add it if it touches the file
    system, streams, signals, processes, encodings, packaging, or any
    POSIX/Windows difference. `tests/test_platform_files.py` is only a
    heuristic; a missed file fails late, on `main`. Say in the PR which you
    chose.
  - Before touching `dbcheck.py`, `dbpath.py`, a database path or `file:` URI,
    `Path.home()`, or a POSIX-only test (chmod, symlinks, signals,
    `/bin/sh`), read `working-docs/implementation/cross-platform.md`. Mark
    such a test `posix_only`; build a `file://` URI with `Path.as_posix()`.
  - A path in a record has its `\` doubled: run a test that expects one
    with `--basetemp "<dir>/back\\slash"`. No folder named `nul`. A module
    a test imports must import on Windows (`resource` at use). A PR with
    new test files or database code gets `test-all-os` before its CI is
    called green.
  - A label put on within seconds of a push may get no full run: the run of the
    push, which does not know the label, cancels it. Count the tests in the
    Windows log (about 26,000, not 9,000), and rerun the cancelled run.
