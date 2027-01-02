# Agent instructions

Each rule is binding, and so is `working-docs/implementation/agent-rules.md`,
which holds in full what this file keeps in a line. Reasons and history are in
`working-docs/` (internal; user docs never link into it: cite a PR or issue).
Edit `AGENTS.md`: `CLAUDE.md`, `GEMINI.md` and
`.github/copilot-instructions.md` are its symlinks. At most 800 lines
(`tests/test_agent_instructions.py`): the detail of a rule goes in
`agent-rules.md`. A note named without a folder is in
`working-docs/implementation/`.

## Project

- `licenseid` detects licence IDs by hybrid search: Tier 0 short text (IDs,
  names), Tier 1 recall (stored word 3-grams), Tier 2 precision (RapidFuzz).
  `resolve()` reads a declared licence value as an SPDX expression.
- Private alpha, one developer. No backward compatibility needed yet. Build:
  `hatchling`, PEP 621 `pyproject.toml`.
- `update` takes a release from one of three sources: `compact` (our 1.3 MB
  bundle on the `data` branch), `upstream` (SPDX's tarball), `packaged` (the
  bundle in the wheel). "Bundle" names only the file format (`spdxdata`,
  `spdx-bundle*.json.gz`); say `compact` or `packaged` for a source.
- Which values `resolve()` should read next: measure, do not guess
  (`tools/pypi_licence_sample/README.md`; findings in
  `working-docs/implementation/resolver-0-7-evidence.md`).
- Precision over recall: no answer beats a doubtful guess. Before a refusal,
  measure what it loses (real values or List windows, base against branch).

### Where things are

- `working-docs/design/`: plans and sketches, not built, may be discarded.
  `working-docs/implementation/`: what was built, why, paths rejected; start at
  its `README.md`. `working-docs/paper-notes/`: sourced material for a paper;
  add publishable findings; start at its `README.md`. Pitloom's items and our
  notes back: `working-docs/handoffs/pitloom.md` (read it first; add a note when
  one closes).
- User docs: `README.md` and `docs/` (rules in "User docs"). Test fixtures:
  `tests/fixtures/README.md`.
- Read the note first (each in `working-docs/implementation/`): a rule kept here
  in a line, `agent-rules.md` (by the sections of this file); a release,
  `release-process.md` (gates compare with the last tag, not only `main`; review
  habits), and for one of many changes `pre-release-review.md`; `dbcheck.py`,
  `dbpath.py`, a database path or `file:` URI, `Path.home()`, a POSIX-only test
  or one Windows runs, `cross-platform.md`; the sources and caches of `update`
  (their terms too), `data-fetching-and-caching.md`; a closed roadmap item,
  `tech-debt-resolved-index.md`. Other sections name their notes.

### Modules (`src/licenseid/`)

Keep `detector.py` under 800 lines: logic that needs no detector state goes in
another module. What each module holds:
`working-docs/implementation/module-map.md`; update it when a module is added,
split, moved or given a new job. Bounds that bind:

- `detect()` resolves through `listlookup.NamesInUse` (`ruleread.detect_read`),
  never `resolve_with` in a detect path.
- Imports: the contracts in `[tool.importlinter]` (`pyproject.toml`), checked by
  `lint-imports`: no cycle, only the CLI imports the CLI and `click`, and which
  modules import no third-party package, no `db*` module or `sqlite3`. A new
  rule of this kind is a contract, not a line here.

## SPDX matching

- Follow the SPDX matching guidelines and templates (normative):
  <https://spdx.github.io/spdx-spec/v3.0/annexes/license-matching-guidelines-and-templates/>
- Text transformations are order-sensitive. Document each step in the code with
  its rationale and reference. A step of `normalize_text` after the HTML one goes
  in `normalize.rewrites`, the one list: `wordoffsets` runs it too, keeping
  positions for `compare()`.

## CLI output

Unix philosophy: consistent, predictable, parseable; works with `awk`, `wc`,
`xargs`. `tests/test_output_pattern.py` runs every command (text with `-v`, and
`--json`) against these rules, and the default output against the `-v` record.

### Results (standard output)

- Standard output carries only the result, written by `output.echo` or
  `output.echo_json`; never `print`, `click.echo` or `json.dumps`.
- `detect` and `resolve` print the expression alone: one line per result
  (`--top N` in rank order), an empty line for none. `-v`/`--verbose` prints the
  record. `--json` always prints the full object (`-v` beside it is a no-op).
  `is-*`, `update`, `clear-cache` take no `-v`. `-V` is `--version`.
  `--id-only` is gone (`terse-cli-output.md`).
- The record: one record per line. The first key names its kind (`EXPRESSION`
  the answer, first; `STEP`, `REASON`, `OPERAND`, `LIST`, `STATUS`). No answer
  still prints the record, every field empty but `REASON`, `CLAUSES`,
  `EXCEPTIONS` and `TEXTS`. `detect`'s last fields: `SAME_TEXT` (after
  `VARIANT_STATED`; the other List IDs of a text answer's normalised text),
  `REASON` (CLI only: empty on an answer, else `below threshold`, `not exact`,
  `several texts`, `several licenses fit`, `exception text`, `added clause` or
  `no match`), `CLAUSES` (the added clauses whose whole text the input holds,
  `addedclause`; a name of our own, never part of an expression), `EXCEPTIONS`
  (the exceptions whose whole text the input holds, `exceptiontexts`; never
  joined by `WITH`), `TEXTS` last, in file order (a field, not a kind).
- Fields: `KEY=VALUE`, upper-case key, no spaces round `=`, one tab between
  fields (`result.fields_line`); a key ends at the first `=`. From the first
  stable release, fields are only appended at the end: never removed, renamed or
  reordered. Until then one may be inserted (`CLAUSES`, before `EXCEPTIONS`).
- Escaping (`result.text_field`, read back by `result.read_text_field`): tab,
  CR, LF, backslash as `\t`, `\r`, `\n`, `\\`; a character the stream cannot
  encode as `\xHH`, `\uHHHH`, `\UHHHHHHHH` (`output.echo`).
- Nothing is an empty value. A flag is `true`, `false`, or empty when there is
  nothing to judge: never a false `false`. The API gives None, never `""`.
- `--json` and every JSON the CLI writes: one RFC 8785 (JCS) object per line,
  only through `result.json_line`, as UTF-8 bytes on every locale. Each text key
  appears in lower case, a flag is a boolean, and `null` exactly where text is
  empty. JSON may hold more (`resolve --json` the whole resolution,
  `detect --json` the flags and `lists`); an added key is `null` when empty. The
  text-to-JSON key map of `resolve` (`STEP` to `steps[].kind` and
  `expansions[].kind`, `OPERAND` to `operands[].text`) is in `docs/resolve.md`.
- Only exceptions to the pattern: the default output of `detect` and `resolve`,
  `--version` (`licenseid <version>`), `--help`.

### Exit codes

- 0: an answer, yes, done. 1: no answer, no, or a failed action (`update`, a
  delete `clear-cache` could not make). 2: usage error (two inputs, `--json`
  with `--diff`), unusable input, database not ready, or a result that could not
  be written (`output: write failed: <reason>`). 141: the reader closed the
  pipe. 130: Ctrl-C, also while options are parsed (`cli.main()` runs click
  outside standalone mode) and while the CLI loads (`clistart`). 141 and 130
  print nothing (`DatabaseErrorGroup`).
- Exit 1 of `detect` and `resolve` prints no `ERROR` line: "no" is an answer.
  `update` and `clear-cache` print no record on exit 1, only their `ERROR` line.
  A `WARNING` about input or database (`variant not stated`, `N days old`) may
  come with any outcome.
- A closed standard input is no input. A failing standard error is pointed at
  the null device.

### Diagnostics (standard error)

- Through `licenseid.console` (`status`, `warn`, `error`), never `print` or
  `click.echo`. `console.emit` is the one writer of both streams: bytes under
  the text stream, so every line ends in `\n` on every platform, in the stream's
  encoding with backslash escapes (UTF-8 for `--json`).
- One event per line: `LEVEL: SUBJECT: CONDITION[: DETAIL][; ACTION]`. No
  trailing period, no "Please", no sentences.
  `tests/conftest.py::check_diagnostic_grammar` fails a test that prints a line,
  or gives a `LicenseIdWarning`, off this grammar.
  - `LEVEL`: `ERROR` (command fails, non-zero exit) or `WARNING` (a fallback
    lets it continue).
  - `SUBJECT`: lower-case word or cache file name: `command`, `database`,
    `directory` (the default data directory), `input`, `option`, `output`,
    `usage`, `version`, `cache` (a cache file with no plain name),
    `latest.json`, `licenses.json`, `popularity.csv`,
    `spdx-bundle-v<ver>.json.gz`, `spdx-bundle.json.gz` (packaged),
    `spdx-data-v<ver>.tar.gz`.
  - `CONDITION`: short lower-case fragment, reused across subjects. The full set
    (add new ones here): `not found`, `invalid`, `missing`, `empty`,
    `unreadable`, `binary file`, `not UTF-8, read as Latin-1`, `N days old`,
    `normalization vN outdated`, `normalization vN newer`, `build vN outdated`,
    `build vN newer`, `download failed`, `cache read failed`,
    `cache write failed`, `cache unusable`, `download unusable`,
    `stale cache unusable`, `parse failed`, `variant not stated`,
    `deprecated ID`, `N rows with missing or non-numeric num_pushers`,
    `update failed`, `delete failed`, `write failed`, `compact failed`,
    `older than the database`, `too few words for text`, `overridden by input`.
  - `DETAIL`: one line. A path through `errors.shown` (control characters
    escaped, `;` as `,`), a value through `errors.one_line` (folded, cut to 60;
    so is a stamp read from the database file), an exception through
    `errors.typed`. Each escapes a character that does not print (`\x1b`). Not
    result escaping: a backslash stays, so a Windows path reads as typed.
  - `ACTION`: the fallback taken (`using stale cache`) or the command to run
    (`run 'licenseid update'` for an old database), on the same line as its
    cause. One not ready gives `dbverdict.ACTION`, the same line in the CLI and
    the API; a path to pass names `--db` in the CLI, the parameter in the API.
- Raise a failure as `licenseid.errors.LicenseIdError` (`SUBJECT: CONDITION…`,
  no prefix): the CLI prints it after `ERROR:` and exits 1, or 2 for
  `InvalidInputError`. `DatabaseNotReadyError` (missing, empty, invalid,
  unreadable, outdated) exits 2 in `detect`, `resolve`, `is-*`. `update` and
  `clear-cache` refuse only an `invalid` database (not built by licenseid) or an
  `unreadable` symlink loop: they exist to fix the rest. Any other exception in
  `update`, RuntimeError subclasses such as RecursionError included, becomes
  `SUBJECT: update failed: <Type>: <text>`. A default directory `update` cannot
  make is `directory: write failed: <dir>: <reason>; pass --db`.
- A step printing partial progress (`status(..., end="")`) that can fail calls
  `console.end_line()` in a `finally`.
- click's usage errors use the grammar too (`ERROR: option: not found: --jsn;
  did you mean --json`): `usage.py` re-raises them as `UsageLineError` in
  `parse_args` (option callbacks included) and in the group's `invoke` (unknown
  command, `BadParameter`). Wrap a command run
  outside the group too. No subcommand: help to standard error, exit 2, through
  `console.write`. `--help` and `--version` go through `echo`
  (`output.EchoHelpCommand`).
- Library code never writes a warning: it gives a `LicenseIdWarning` through
  `warning.warn` (attributed to the caller; `warning.once()` for once per
  process). The CLI prints each as a `WARNING:` line through `console.warn`
  (`clicommon.printed_warnings`, entered in `DatabaseErrorGroup.main`), in
  order, never deduplicated (filter `always`); other warnings are left to
  Python. Only the CLI's own warnings (`N days old`) call `console.warn`
  directly, and only the progress of `update` and `clear-cache`
  (`console.status`) is written by the library.
- `warning.once()` gives its warning at every call under the filter `always`
  (`all` from Python 3.14). So a result kept between calls keeps the warnings of
  its making (`warning.kept()`) and gives them again at each later call
  (`warning.again(said)`), as `listsource` and `keptdetector` do. A warning a
  filter raised or ignored was not given.
- Tests: a library call's warning is asserted with the `given` fixture or
  `pytest.warns`; a step of `update` called alone uses the `printed` fixture.
  Both record under `always`, so a test of "once per process" asks
  `conftest.said_by_default(call)`, one call a block. An unrecorded
  `LicenseIdWarning` is a test error (`filterwarnings` in `pyproject.toml`).

## Reading input

- One reader for user input: `textinput.read_text_file` / `decode_input` (UTF-8,
  BOM dropped, else Latin-1 with a warning; NUL means binary, `reject_binary`,
  which `--text` also calls). Never `open()` a user file elsewhere
  (`tests/test_textinput.py` checks `cli*.py` and `detector.py`). `--text` is
  taken as written: no escape decoded. SPDX data files stay strict UTF-8.
- A lone surrogate (API string, invalid UTF-8 argument) cannot bind to SQLite:
  `textinput.reject_lone_surrogate` raises `InvalidInputError` where the
  detector takes a text; `clicommon.reject_unencodable` exits 2 first for
  `--text` and the argument.
- Input with no extension starting `[` or `{` is tried as JSON, then TOML/INI.
  Every licence value (tag, JSON, TOML, INI, explicit `license_id`) resolves
  through `MarkerDetector.resolve_license_value`, and every expression through
  `_synthetic_candidate`: a candidate only for a valid expression or
  `LicenseRef-*` with at least one recognised ID. `is_*()` and `is-*` answer
  from `LicenseDetector._resolve_record`; never look a record up on the side.
- A declared value is one line: `resolve()` refuses a line break inside it
  (`resolver.line_break`; breaks at the ends are trimmed; a licence text's title
  is read over any number of lines). A declared value (tag, field, `license_id`,
  a whole input) follows `resolve()`'s character rules (`exprtokens`;
  `agent-rules.md`, "A declared value and the filters"); its
  channel decides only where it starts and ends
  (`tests/test_declared_channels.py` lists what differs). A manifest with a
  broken licence field gives no field answer (`ruleread.declared_values`); a
  whole input of `detect()` is a text whose lines are its layout. A rule added
  to a reader of `resolve()` is measured on `detect()` too, base against branch,
  before it is kept.
- A whole input (argument, `--text`, stdin, file, `detect(text=...)`) is read by
  `resolve()` first (`resolvefirst.as_resolved`): its expression, compound too,
  is the answer. The rest goes through the tiers. One under
  `resolvefirst.MIN_TEXT_WORDS` (10) words that the name tier does not answer
  gets no text match and warns `too few words for text` (not after a tag was
  taken out; also where `namehits` dropped the hit). Han and kana text is never
  cut by word count.
- `--id` and `detect(license_id=...)` declare ONE licence, judged only by
  `identifiers.is_simple_expression` (an ID, `+` unless `-only`/`-or-later`, or
  `LicenseRef-*` without `+`; optionally `WITH` an exception, any brackets).
  `cliinput.reject_compound_id` exits 2 (`errors.invalid_id_error`);
  `LicenseDetector._try_explicit_id_match` raises, so ask the predicate first.
  Never widen `--id` to expressions. The CLI makes no ID guess of its own.
- `exclude` and `hint` are `detect()` API options only (no CLI flag; `resolve()`
  has neither) and act on free text only: a declaration (tag, field,
  `license_id`, a whole input `resolve()` reads) is never filtered or hinted.
  Upgrade their bare deprecated IDs once per call (`idoptions.upgraded_options`,
  warning `deprecated ID`). A filter (`exclude`, `only_common`, `only_spdx`)
  never makes a nearer miss the answer (`gramselect.beyond_bar` for a text,
  `idoptions.free_text_hits` for a name hit; a tie stays). All three
  filter a name hit (`retrieval.name_filter`); only `exclude` cuts a marker
  (roadmap item 74).
- `variant` (`--variant auto|as-written|only|or-later`, API `variant=`,
  `licenseid.variants`): under `auto` a declared value stays as written; under
  `auto`, `only` and `or-later` a text or name match never answers a deprecated
  ID (`variantsettle.settle_text`); `as-written` leaves a text's twins as the
  bare ID; `only` and `or-later` decide declared values too. Stated words win,
  with `option: overridden by input`. Both warnings are only for a printed
  result (`variants.output_bar`); a text's guess only at `variants.ANSWER_SCORE`
  or more. Before changing it: `agent-rules.md`, "`variant`" (the record:
  `item-52-variant-and-exact.md`).

### Expression readers (one reader each; do not write another)

What each reader reads and refuses:
`working-docs/implementation/agent-rules.md` ("Expression readers"); read it
before changing a reader or a test of one. The one reader of each thing:

- Where a tag's expression ends: `identifiers.leading_expression`. A tag value
  is the rest of its line up to the next tag (`[ \t]`, never `\s`). Never write
  the SPDX grammar as a regex. A tag and a `license` field answer only with List
  operands or `LicenseRef-*`. Keywords match in ASCII case only (`(?a:...)` or
  `re.ASCII`; `tests/test_readers_case.py`).
- "Or later" grant: `classify.OR_LATER_PHRASE` is the one phrase reader;
  `classify.grant_end` finds a grant and its end; `classify.grant_head` is the
  one rule for the gap between ID and grant; `grantsubject.grants` is the one
  reader of whose grant a phrase is (`ranking.or_later_signal` and `only_signal`
  ask it per licence); `looseid.declared_grant_id_text` only finds where a grant
  starts. Add a phrasing to `classify.OR_LATER_PHRASE` and to `PHRASES` in
  `tests/ordering_helpers.py` (`test_match_ordering` and `test_resolver_shapes`
  hold every reader to it).
- A question mark right after a licence (`MIT?`): no answer, as `resolve()`
  refuses it (`questions`; `ruleread.asks` for a tag or a manifest's field,
  `asks_about` for a name hit). It must be about the licence answered: "MIT
  License. Need zlib?" stays `MIT`.
- "+": `plusoperator.PLUS_OPERATOR` (`strip_plus_operator`,
  `replace_plus_operator`, `plus_after_qualifier`; standard library only): right
  after an ID, never after a space, a "+", an exception or a `LicenseRef-*`.
  `versionkey.version_key`, `is_simple_expression` and `classify`'s shorthand
  ("GPLv2+") follow it; `tests/test_plus_readers.py` holds all four to one
  table: change one, run it.
- "/": OR only in a whole value (`resolveslash.slash_parts`), never in a tag or
  a `;` part. `tests/slash_pins.py` pins 0.8.3's answers: a move loosens.
- Sort order: ranking and the tie-breaker sort with `ranking.ranking_key`;
  short-text results sort by `(-score, license_id)`.
- A value under 30 words: Tier 0 asks `resolve()` first. What it reads is the
  answer; what it refuses is matched as before, except where
  `resolvereason.refuses_text_match` bars it; `detector._try_tier0_short_text`
  returns None for a "+" reason (`resolvereason.is_plus_refusal`; add new
  reasons to its constants).
- A cut ID: `versionkey.ambiguous_ids` (a bare major with a sibling minor on the
  List names no row) and `dropguard` (what a loose reading must not drop:
  `trailing_joiners`, `cut_by_joiners`, `glued_marks`, `grant_end_marks`).
- A name held whole in an input (token set): `namehits.settle` drops the hit
  where the rest of the input names something else; `namerules` judges the words
  that touch the name, never the whole input, and `namerules.GENERIC` words are
  no evidence. The rules, what follows a drop and how to add a rule (with a
  made-up row in `tests/test_namehits.py`): `name-rules.md`.
- Licence URL: one key, `urlkey.url_key` (ASCII only; decodes nothing), for a
  declared URL and the List's alike. `URL_ALIASES` and `SCANCODE_NOT_SPDX` grow
  only with a measured package count; an ID is taken from a path only on a host
  in `ID_PAGES`; a `licenses.nuget.org` path is decoded once, in one pass,
  against a set of characters, never a list of escapes (`nugetpath`). The other
  rules: `agent-rules.md`, "Licence URL".

### Result values

- `detect()` returns the public form, which `result.public_result` builds at its
  one exit and its JSON (`json_line`) and text line (`result.text_line`) print:
  score and coverage capped to 1, 4 places. Tiers rank on the raw score (above 1
  for a Tier 0 hit, look-alikes too, and a close text with bonuses), never on
  the public one: code or a test that ranks or asks "above 1" reads
  `_match_raw`.
- `exact` tells results at 1 apart. It is set where a result is made, never
  derived from the score or the trust: a text when the whole normalised input
  equals the licence's `search_text`; a declared value when a list defines its
  reading (`resolvefirst.is_exact`), and no hidden character but white space or
  a zero-width one was left off (`hiddenchars.cuts_hidden`). A variant licenseid
  chose is never exact (`public_result`).
- Every result carries `evidence` (the value as written, or a text's signals),
  set where a result is made, never a flag. A reader that decides a form marks
  it in `evidence.decided`: a decided form is never stated, whatever another
  operand says. The one reader `variants.stated_of` gives `VARIANT_STATED`, fail
  closed. `is-*` lines have no `VARIANT_STATED`; `is-osi`/`is-fsf` judge a kept
  deprecated ID by its `-only` twin (`exprflags.judged_id`). In full:
  `agent-rules.md`, "Result values".
- `detect`'s `lists` (`Detection.lists`) come from `resolverinfo.list_info`, the
  builder of `resolve()`'s `lists`: never a second copy.
- `LicenseDetector.compare()` states facts: no score, no verdict, and it never
  changes `detect()`. Its runs, put in place of their licence words, rebuild the
  normalised file. Read `compare.md` before a change.
- `answercache` keeps answers only for `LicenseDetector(keep_answers=N)`. A new
  input of a text's match (an option, a use of its file name, a context
  variable) joins `TextMatch.key` or `matchcontext.name_says`.

## Database

Read before a change: `agent-rules.md`, "Database" (these rules in full); the
records: `database-readiness-gate.md` (shape, stamps, `dbcheck`),
`plain-text-table.md`, `texts-per-candidate.md` (`text_codes`),
`gram-postings.md` (`text_postings`).

- One shape: licenseid reads only a database of its own build (`dbschema`).
  Never write a reader of an older shape: a new table or column joins
  `dbschema.TABLES` and bumps `BUILD_VERSION`. A missing table, index or column,
  no text row, or a row of the wrong type where it is read, is `empty`.
  `dbverdict` gives the one verdict (`connection_refusal`, once per handle;
  `rebuild_refusal`): no caller gets a rule of its own.
- Stamps: a change to the rows `records` builds or to the shape bumps
  `dbschema.BUILD_VERSION`; to `normalize_text`,
  `dbschema.NORMALIZATION_VERSION`; to the coding of the texts, `CODING_VERSION`
  and `BUILD_VERSION`; to the gram spec (`textgrams`), `BUILD_VERSION`. Stamps
  compare as numbers; an older or missing one is not ready (`build vN outdated`,
  exit 2) and `update` rebuilds it; a newer one this build can read warns
  `build vN newer` and is read; one it cannot read is refused with
  `build vN newer: current vM`. `update` without `--force` never writes a file
  with a newer stamp (exit 1); `clear-cache` deletes it. Only a database opened
  without `create` warns.
- The texts are in the plain table `license_texts`; nothing reads the retired
  FTS5 `license_index` (`dbschema.RETIRED_TABLES`: known only so that an older
  file is `outdated`, not `invalid`). `update` writes `text_codes` and
  `text_postings` in the transaction of the rows, each with its check
  (`text_code_checks`; for `text_postings` and `text_posting_ids`, a stamp). A
  lookup uses them only after that check, else it builds them in memory
  (`TextCorpus.build`, `gramstore`) and never writes them back. A call reads in
  one transaction (`TableCache.snapshot`).
- A lookup never creates or writes. `Connections.connect` opens read-only
  (`dbpath.open_uri`); `LicenseDatabase(path, create=False)` only reads (but
  `Connections.recover` for a hot journal). `LicenseDatabase(path)` makes the
  tables of a file with none, makes a missing file at the first write
  (`_ensure_schema`), and refuses a file licenseid did not build, whatever
  `create` is. `update` drops licenseid's tables and builds this shape in the
  transaction that fills it (`dbschema.replace_schema`). No WAL mode: `update`
  leaves it (`Connections.leave_wal`).
- Every `sqlite3.Error` of a read becomes `DatabaseNotReadyError` in
  `Connections.connection` (`dbcheck.lookup_error`): never wrap per method or
  swallow one. `run 'licenseid update'` only for a file update can rebuild
  (`dbcheck._can_rebuild`).
- One connection per `detect()` call via `LicenseDatabase.reading()` (per
  thread, opened at the first query): query through `_connection()`, never
  `sqlite3.connect`; wrap a new multi-lookup entry point. Only the outermost
  query ends its transaction; each starts with the default `row_factory`. Count
  connections with the `opened` fixture.
- Lookups by ID never scan: `dbcache.TableCache` reads each table's IDs once
  (folded by `listlookup.fold_case`; an unknown ID costs no query), drops them
  when `last_update_datetime` changes (checked once per `reading()` block and at
  every lookup outside one), and keeps no read made during a clear
  (`_generation`). A new write to `licenses` or `license_texts` calls
  `self._tables.clear()`, as `_write_db_records` does.
- Never set `PRAGMA mmap_size`. Never build `LIKE` or `GLOB` patterns from
  input: compare in memory.
- `--db` can block or lie (a FIFO, a `file::memory:NAME` that is a file on disk,
  a symlink loop, one file spelled three ways): check `stat.S_ISREG`/`S_ISDIR`
  before opening, resolve a path spelling once, in `dbpath.os_file`, and ask
  `dbcheck.is_absent` for "missing", never `os.path.exists`/`lexists`; a symlink
  loop is `unreadable` for read and write alike, before any download
  (`agent-rules.md`, "Database: `--db`"). `Path.unlink(missing_ok=True)`
  swallows only `FileNotFoundError`: a parent that is a file still raises
  `NotADirectoryError`.
- `dbcheck`: read is fail-open (`check_database_ready` ignores `unknown`), write
  and delete fail-closed (`reject_foreign_database`). Keep the `Refusal` tag on
  a new condition and decide both policies. A file the read-only connection
  cannot read is judged as it is after recovery, on a copy
  (`dbcheck._stored_condition`): never by the first look, never by opening it
  for writing. `invalid` and `unknown` always stand. A failed read is not "no
  tables" (`dbconnection.table_shape`).
- `database.py` imports `spdx_source` lazily; `spdx_source.py` never imports
  `licenseid.__version__` at module level.
- Packaged bundle: `hatch_build.py` (standard library only; it repeats URLs and
  names of `spdx_source`/`spdxdata`, `tests/test_hatch_build.py`) puts it in the
  wheel and sdist. An editable install ships none, and the `offline` fixture
  hides it. Before changing the hook or a test of the packaged list:
  `agent-rules.md`, "Database: the packaged bundle"; before raising its pin:
  `release-process.md`, "The SPDX list a release ships".

## Performance

- `textlocate` bounds the `TEXTS` search by counts, never a clock: past a limit,
  None, never a partial list.
- RapidFuzz costs time in characters, not words. Guard by
  `similarity.build_probe` and `similarity.alignment_affordable`, never by
  characters per word (Japanese and Chinese have no spaces). Before changing a
  limit, sweep real licence texts, Japanese included, at several offsets and
  lengths, on the branch and on `main`, and compare the top answers (item 16 in
  `tech-debt-resolved.md`). Tier 0 scorers take `score_cutoff=threshold`.
- Tier 2 aligns a fragment's characters on a region of the text that its words
  locate (`wordregion`), never on the region alone (`regionalign`). A region
  never scores above the whole text; a change here moves near ties: read
  `agent-rules.md`, "Performance: Tier 2" (the record: `word-region.md`), run
  `tools.golden`.
- Tier 1 cost is in distinct word 3-grams: `gramselect.GRAM_LIMIT` (50,000,
  `textlocate.MAX_INPUT_TOKENS`) bounds those looked up; past it `TEXTS` is
  None. No List text comes near it (`tests/test_gram_candidates.py`). Time an
  input of many distinct words against the real-sized fixture database
  (`tests/long_text_db.py`); a 5-row one cannot fail.
- `\s+` followed by a class that also matches white space (`\s+[\s/*#]*`) is
  quadratic: write `\s[\s/*#]*`. Time every prose regex on `"x" + " " * N` (see
  `test_the_phrase_regex_does_not_backtrack`).
- A fix to input reading can add a quadratic loop. Time `detect()` end to end
  (each kept candidate costs a Tier 1/2 score) against `main`, with distinct
  values and balanced payloads; report a case over 2x `main`, do not judge it
  fine. Keep deep nesting away from the parser.
- Start-up: `import licenseid`, `--version` and `--help` load no detector,
  RapidFuzz, SQLite or `requests`; `resolve` of a value loads no detector or
  RapidFuzz. A public name goes in the `_HOME` table of `__init__` (with
  `__all__` and its `TYPE_CHECKING` import), a command in `clicommands.COMMANDS`
  with the first paragraph of its help. An import moved into a function, or
  under `TYPE_CHECKING`, for start-up carries a comment saying so.
  `tests/test_startup.py` lists what must stay unloaded.
- Timing tests: 10x headroom; a bound is `slack(seconds)` (`tests/timing.py`,
  scales for `coverage` and `-n`), never for a ratio of sizes. A large input or
  tight bound is `@pytest.mark.benchmark` with a small size in the normal run;
  `pytest tests/ --run-benchmark` runs them, before a release's preparation PR;
  run a failing one on the last tag, and search `working-docs/` for its name,
  before blaming the release or proposing a fix. Rerun a timing failure alone
  before calling it a regression. Details: `spdx-expression-reading.md`.

## Python

- Python 3.10 minimum; `requires-python` matches. Idiomatic; built-in types
  unless `collections` is clearly better.
- Full annotations (mypy strict; pyright or pytype for a second opinion);
  minimise `Any`; heavy type-only imports under `if TYPE_CHECKING:`. Annotations
  may be omitted only for: simple literal constants (prefer `Final`), enum
  values, type aliases, `self`/`cls`, `__init__`'s return, module dunders.
  Generic bases take type arguments. Recheck every `# noqa:` and
  `# type: ignore`; reset the mypy cache on odd errors.
- Missing stubs: typeshed, else derive from the source. Docstrings use fully
  qualified names for non-stdlib types (`numpy.ndarray`).
- Never: `assert` outside tests, mutable defaults, wildcard imports, `pickle`,
  `eval()` (unless provably safe), hard-coded secrets.
- Check `None`/empty and handle exceptions for all external input.
  `time.monotonic()` for durations. Config in `pyproject.toml`. Zip-safe where
  possible. Packaging metadata follows the Core metadata spec.
- Regexes: mind flags, look-arounds, greediness, multi-line. Imports: stdlib,
  third-party, local; alphabetical in each; keep an order a comment explains
  (cycles, init).

## Code health

- Boy Scout Rule: leave the code cleaner; refactor during small changes. Extract
  duplicated logic and cohesive pieces early; no dumping-ground modules.
- File size, all files (source, tests, docs): soft ~400-500 lines, hard
  ~800 (this file: only the hard limit). Split before the soft limit. Backlog:
  `working-docs/design/complexity-and-file-size-roadmap.md`.
- Complexity targets (pylint defaults): Args≤5, Locals≤15, Nesting≤5,
  Branches≤12, Returns≤6, Statements≤50, McCabe≤10, Cognitive≤15. The ceilings
  in `pyproject.toml` and `.flake8` are exact ratchets at the current max: never
  raise one; refactor, and lower it when its last holder is gone (re-measure
  across `src/`, `tests/`, `scripts/`, `benchmarks/` and `tools/`).
- Refactor with characterization tests first: pin a bug (`# BUG:`), refactor
  purely, fix in a separate step, flip the pin to a regression test.

## Lint and format

Run and fix before committing, with CI's own commands: `ruff check`,
`ruff check --select I` (CI's ruff is newer), `mypy`, `pylint`, `flake8`,
`ruff format`, `vulture` (`src/`, `vulture_whitelist.py`), `lint-imports`. Ruff,
flake8 and pylint cover `src/ tests/ scripts/ benchmarks/ tools/`; pylint runs
twice (`src/ tests/`, then the rest). Max line length 88.

- Judge `pylint` by its exit code (`pylint src/ tests/ >/dev/null; echo $?`): it
  can print `10.00/10` and exit 16.
- R0801 flags similar inline scripts across test files: put probe scripts in
  `tests/db_asserts.py`.
- Check `ruff --version` before calling an error known. Remove unused imports
  and trailing whitespace.
- Run `mypy` plain, as CI does: with the tree root on `PYTHONPATH` it drops the
  errors of `benchmarks/`.

## Testing

- New behaviour gets tests: success, failure, edge cases. pytest style, no
  `unittest.TestCase`; `spec`/`autospec` mocks; `time_machine` for time;
  `@pytest.mark.parametrize` for similar inputs.
- A new CLI option or API parameter becomes an axis (or a value) in
  `tests/test_option_matrix.py` (a large axis in a file it names, as
  `test_option_matrix_variant.py` and `test_option_matrix_resolve.py`).
- Run plain `pytest tests/` (no `-m 'not benchmark'`), and the full suite alone
  (beside mutants or `tools.golden`, 1 s bounds fail).
- In a fix-and-review loop, run the full suite, the full `tools.golden` and
  `tools.cli_matrix` once, before a push, after the last clean review round, not
  after every fix. Each round runs the linters, the new tests, the tests of the
  changed modules, a mutation check of the new fix, and these always:
  `test_option_matrix` (and `test_option_matrix_resolve` for `resolve()`),
  `test_output_pattern`, `test_resolver_shapes`. A change in a shared module
  (`detector`, `result`, `types`, `exprflags`) adds a wider `pytest -n 8` run.
- No `tests/__init__.py`: `from conftest import ...` (helpers
  `make_memory_db_path`, `fake_requests_get`, `leftover_tmp_files`). A shared
  fixture goes in `tests/conftest.py` (importing one trips `F811`); plain
  helpers in a module (`ordering_helpers`, `db_asserts`).
- The autouse `verbose_cli` fixture (`tests/conftest.py`, helpers in
  `tests/cli_verbose.py`) adds `-v` to `detect` and `resolve` under `CliRunner`
  (not a subprocess). A test of the default output or the exact command line
  carries `@pytest.mark.terse_cli`. The CLI golden and `tools/cli_matrix` name
  `--verbose` themselves.
- A test closes every SQLite connection it opens, with
  `sqlite_closing.committing` or `contextlib.closing`, never
  `with sqlite3.connect()` alone. `filterwarnings` makes `unclosed database`
  (Python 3.13 and later) an error.
- No network: the autouse `offline` fixture mocks `requests.get`; use
  `conftest.fake_requests_get` and `assert_not_called()`, never a second
  `autospec=True` patch over that mock. Never modify or clear the real cache
  `~/.local/share/licenseid/` (reading it is fine). Database tests import the
  autouse `safe_home` from `tests/db_asserts.py` (`# noqa: F401  # pylint:
  disable=unused-import`).
- `make_memory_db_path` opens its keep-alive connection before building
  `LicenseDatabase`: keep that order.
- A negative test on a seeded database passes trivially if its rows have no
  `search_text`. Seed the real near neighbours with text
  (`Lic(..., search_text=...)`, as `tests/test_qualified_plus.py`), mutate the
  fix to see it fail, probe a full database too. A test database has every table
  of this build (`make_memory_db_path`, `create_database` or
  `packaged_list.database_of`); rows a test inserts by its own SQL get their
  norm columns from `seed_sql.fill_norm_columns`, else the file is `empty`.
- Mutation-check new tests: break a line, rerun; clear `__pycache__` between
  mutants; "no tests ran" is no kill. Run a mutant, tests and golden runs
  included, in a copy (`src`, `tests`, `tools`, `pyproject.toml`) or a git
  worktree with `PYTHONPATH` set as in "Environment and CI", made by a Python
  script that asserts the old text is there, never `sed -i`. A survivor in a
  helper that tests reach only through `resolve()` needs a unit row on the
  helper. Never run a mutation agent while another edits `src/`; diff any
  snapshot first.
- A boundary test writes the number literally (48), not the constant; a timing
  test the old code also passes is inert (assert lookup counts). Heuristic code
  (name rules, readers) gets one independent adversarial review of the finished
  diff: green tests pin the author's reading. A change to a signal that readers
  share (`ranking`, `grantsubject`): grep every caller, rerun the full golden.
- Give a huge parameter a short `id` (`conftest.MAX_TEST_ID` is 300). Keep long
  single words short: Tier 1 cost grows with length.
- A SIGINT test restores the child's handler (`signal.default_int_handler`) and
  signals at a point the child reports (`test_cli_streams._READY`).
- `python -m tools.golden` lists golden answers that moved; a PR that moves one
  lists it with the reason in `tests/harness_changes.py` (a large change in a
  module of its own, `harness_changes_<topic>.py`, merged there). Regenerate
  only when the release is frozen (`tools/golden/README.md`).
- Before a PR touching the CLI, exit codes, streams, input handling or the
  database path, run `python -m tools.cli_matrix --db <copy of a real database>
  --check` (read `tools/cli_matrix/README.md`). A `baseline.txt` flag that stops
  flagging may fail earlier instead, or later after an import became lazy: read
  `.cli-matrix/results.json` before deleting it, record why, and add a cell that
  reaches the defect.
- SQLite versions differ (3.46.0, 3.50.4; macOS's own: `agent-rules.md`,
  "Testing: the developer's SQLite"): a
  test of what SQLite does with a damaged file probes the SQLite at hand on a
  copy. No test is known to fail on a clean `main` on the developer's machine:
  compare with `main` before blaming.
- Accuracy: `test_accuracy.py::test_core_accuracy` every commit; `accuracy.yml`
  on matching-code PRs and weekly. A new module on the text-matching path goes
  into that workflow's `paths`.

## User docs

- `README.md` is short: the PyPI long description and the Citation block, so its
  links are absolute. Detail goes in `docs/` (its pages in `docs/index.md`),
  which is also the site <https://bact.github.io/licenseid/> (`mkdocs.yml`,
  published by `pages.yml`): a new page joins `nav` there.
- A change to `resolve()`'s fields, categories, trust or refusal reasons updates
  `docs/resolve.md`; to quote marks or the look of a value,
  `docs/resolve-values.md` (names, titles, URLs: `docs/resolve-names.md`;
  category table: `tests/test_resolver_shapes.py`). A field of `detect`'s
  record: `docs/detect-record.md`; an option of `detect()`:
  `docs/detect-options.md`; a key or a value of `compare()`: `docs/compare.md`.
- `docs/lists.md` is GENERATED, never edited by hand:
  `python -m tools.lists_page` writes it (`--check` tests it);
  `tests/test_lists_page.py` fails when the page and the code differ. A new or
  changed row, list or named rule: change the code, add its source to
  `tools/lists_page/evidence.py` (a rule: `rules.py`; a new list: its section in
  `render.py`, its `CATEGORY` and `EXACT` value), run the command. What can be
  measured (the PyPI counts, the answer and `EXACT` of an example) is computed,
  never typed.
- User docs are tested: `docs.yml` runs the doc tests and
  `markdownlint-cli2 "**/*.md"` on a Markdown change, which the other workflows
  skip. Each option, step kind, detail, reason, result key and number is in its
  page (`test_docs_vocabulary`, `test_docs_numbers`), and links and anchors
  resolve. Line numbers and releases stand only on `PINNED` pages; a time-bound
  sentence (`yet`, an upstream link) is in `TIME_BOUND`, reread for each
  version; one version everywhere (`test_docs_status`). A block that shows a
  result runs, else is marked `<!-- docs-example: skip: <why> -->`, or
  `run: <command>; head` for an output block; `COUNTS` holds the blocks of each
  page (`test_docs_examples`; which blocks run: `agent-rules.md`, "User docs").

## Environment and CI

- Local: the pyenv virtualenv in `.python-version` (`licenseid310`, Python 3.10,
  editable); no `.venv`. If it lags `pyproject.toml`, build a scratch one:
  `UV_PROJECT_ENVIRONMENT=<scratch> uv sync --python 3.10 --all-groups`. Always
  set `UV_PROJECT_ENVIRONMENT` for `uv run`/`uv sync` (else uv makes `.venv`).
  Stdlib-sensitive changes: also `uv run --python 3.15 --group test pytest ...`.
  Simulate an older Python with a module flag, never by deleting stdlib
  attributes.
- In a git worktree the editable install imports the main checkout: set
  `PYTHONPATH=<worktree>/src:<worktree>/tests:<worktree>` in the same command
  (shell state does not persist; never after a `&&` that can fail), or use a
  scratch `uv` environment (`tools.cli_matrix` needs one). Print
  `licenseid.__file__` when a result looks old.
- Never run the CLI or `tools.cli_matrix` cells with `HOME` unset: Python then
  resolves the real cache.
- CI tests Python 3.10, 3.14 and 3.15 (Ubuntu) and 3.11 (Windows); builds on
  3.10-3.15 (Ubuntu). CI's 3.10 runs under `coverage`, several times slower.
- Windows on a pull request runs only `pytest -m platform`: the files in
  `tests/platform_files.py`. Every test runs on a push to `main` and on a PR
  labelled `test-all-os`. Linux runs everything. Decide on purpose whether a new
  or changed test file belongs in that list (file system, streams, signals,
  processes, encodings, packaging, any POSIX/Windows difference) and say so in
  the PR: a failure on `main` after a merge points to a file missing from it. A
  PR with new test files or database code gets `test-all-os` before its CI is
  called green. Marks, URIs and paths of such a test: `agent-rules.md`,
  "Environment and CI: Windows".
- **Green CI is not always full CI.** Asked "is it ready to merge?" or "is CI
  green?", count a PR as passing on all platforms only after a full run: check
  the labels (`gh pr view <n> --json labels`) and that the Windows job ran the
  whole suite (`gh pr checks <n>`, the job log), or ask the user. Without
  `test-all-os`, or with commits after its full run, its CI is partial: say so
  and ask the user to add the label (never add it or merge yourself).

## Git, pull requests and metadata

- Branch names say what the branch changes, in a few lower-case words joined by
  `-` (`typed-reasons`, `test-input-errors`): no prefix, no hash, no session or
  tool ID.
- Commit messages: user impact, not implementation
  (<https://chris.beams.io/posts/git-commit/>). Every commit carries
  `Signed-off-by` (DCO check; `git commit -s`).
- Every PR states **What changed?** / **Why?** / **Breaking changes?** Asked for
  a PR title and summary: each in its own fenced block, title under 60
  characters, summary under 280 as Markdown bullets (code spans for flags and
  keys).
- `CHANGELOG.md` (Keep a Changelog) for significant changes; breaking changes
  marked with short migration steps. An untagged release keeps its section open:
  a PR merged before the tag goes there, not a new `[Unreleased]`. Link the PR
  once it has a number (never guess). Bullets ~160 characters, no rationale
  (link the PR); merge related PRs (`[#1], [#2]`); sort by lowest PR number;
  skip docs, version bumps and CI noise. In a merge conflict keep every link
  line, sorted.
- Keep in sync across `pyproject.toml`, `codemeta.json` and other metadata:
  name, version, authors and contributors, licence, description, repository URL,
  keywords (same order).
- `CITATION.cff` is generated from `codemeta.json`
  (`.github/workflows/codemeta2cff.yml`): never edit it. On a release update
  `version`, `dateModified` (becomes `date-released`) and `datePublished` in
  `codemeta.json`.

## Dependencies, security and boundaries

- Dependencies sorted in `pyproject.toml` (no `requirements.txt` or legacy setup
  files), each at the latest secure, compatible version, updated regularly, and
  checked to exist before it is suggested; prefer SemVer. Verify names
  (typosquatting); remove unused ones; flag abandoned packages with a maintained
  replacement.
- No deprecated or insecure libraries or APIs. Validate all input (SQL
  injection, XSS, overflows, path traversal CWE-22). No secrets in code:
  environment or secret manager. Strong, established crypto; OAuth2/OIDC for
  auth.
- Ask first: large cross-package refactors, new dependencies with broad impact,
  destructive data or migration changes.
- Never: commit secrets, hand-edit generated files, destructive git operations
  unless asked.

## Style and file headers

- Writing: British English in docs, comments, text; American English in code.
  Active voice, concise, no jargon or idioms, consistent terms, acronyms defined
  on first use, parallel lists, Chicago citations. Short comments; do not
  restate the obvious.
- Markdown: YAML front matter; standard Markdown, no GitHub extensions;
  sentence-case headings; lines ≤80; no bidi control character (GitHub warns;
  write it `\u202e`, `test_docs_status`); run `markdownlint-cli2 "**/*.md"`.
- File headers: every source file starts with SPDX tags, keys sorted
  (`SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul`,
  `SPDX-FileType: SOURCE` or `DOCUMENTATION`,
  `SPDX-License-Identifier: Apache-2.0`). A `working-docs/` or `docs/` file
  carries them in its YAML front matter, with `Created` and `Last-Modified`
  (`YYYY-MM-DD`) in the same block above them, and no date in its name; a change
  to the file sets `Last-Modified` (`docs/`: `test_docs_status`;
  `docs/lists.md`: in its generator).
- Names: ASCII letters, digits, `-`, `_`; language conventions; singular for one
  entity, plural for collections and utility modules.
- Shell: mind GNU/BSD/macOS differences; quote variables and paths; mind single
  versus double quotes. zsh (the macOS default) does not word-split `$VAR`: use
  an array or a bash script. `awk length` counts bytes.
- ASCII diagrams: count characters; misalignment is a bug.
