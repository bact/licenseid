---
Created: 2026-09-20
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Database readiness gate (PR #55)

What shipped is in `CHANGELOG.md`; none of its items is open (item 10 in
[`tech-debt-resolved-0-10-3.md`](tech-debt-resolved-0-10-3.md)).
This file records what was counter-intuitive, what took several rounds to
find, and the habits that produced or caught those findings.

## The shape of the answer

`src/licenseid/dbcheck.py` answers two different questions, and they are
not symmetric:

- **Read** (`detect`, the `is-*` commands, the API constructor) is
  **fail-open**: `check_database_ready` refuses only a condition it is sure
  of. A wrong refusal costs the user an answer they could have had.
- **Write and delete** (`update`, `clear-cache`,
  `LicenseDatabase.clear_cache`) are **fail-closed**:
  `reject_foreign_database` refuses anything it could not inspect. A wrong
  acceptance destroys or overwrites somebody else's file.

The bridge between them is the internal condition tag `unknown` (a locked
database, which cannot be told apart from a hot rollback journal the probe
may not replay). Read ignores it; write and delete refuse it. A `Refusal`
is `tuple[str, DatabaseNotReadyError]` — tag plus the exception — so the
two callers can apply different policy to the same finding. Without the
tag, every attempt to serve both callers from one boolean produced a bug in
one of them.

## SQLite and path traps

Each of these cost at least one review round.

- **A named pipe hangs the process.** `open(O_RDONLY)` on a FIFO blocks
  until a writer appears, so `--db` naming one produced no output, no exit
  code and no traceback. Check the file type with `stat.S_ISREG` /
  `S_ISDIR` **before** opening. This is the only failure mode in the PR
  that no test could have caught by assertion — the test would have hung
  too.
- **One file has many spellings.** `licenses.db`, `licenses.db/` and
  `licenses.db/.` are the same file to the OS; `file:`, `file://` and
  `file://localhost/` are the same file to SQLite. The first fix was an
  `endswith("/")` patch, which was wrong at the next depth (`/.`).
  Normalise once, in `_os_file` (`str(Path(...))`), and let every caller
  read that. An anti-pattern worth naming: patching the spelling at the
  call site instead of at the resolver.
- **`file::memory:NAME` is a file on disk**, not a memory database. Only
  `mode=memory` and the exact base `file::memory:` are memory. Treating the
  prefix as memory made `clear-cache` silently do nothing and a read
  create a file.
- **Two notions of "the path" are needed**, and merging them broke a
  legitimate case. `_os_file` is what the OS would open (used for the
  blocking-file-type check, so a `vfs=` URI is still checked); `named_file`
  is what licenseid may act on, and is `None` for a URI with its own VFS,
  another host or in-memory. Deleting what `_os_file` returns would delete
  a file a `vfs=memdb` database never used.
- **`mode=ro` cannot create `-shm` or replay a hot journal.** Until 0.4.2
  every database was in WAL mode ("No WAL" below), so a read-only mount
  fails at the real open with `attempt to write a readonly database`. The
  gate gives no verdict for that text (`_NEEDS_WRITING`), deliberately:
  refusing there would also stop `clear-cache` removing a damaged WAL file.
  `immutable=1` was tried and dropped — it turns locking off, so a read
  during an `update` could see a torn file.
- **`database is locked` is not an error to report.** It means "ask again
  later", so it maps to `unknown`, not `unreadable`. The probe waits
  `_BUSY_WAIT = 1.0` s rather than SQLite's default 5 s, because the real
  command re-opens and waits again straight after.
- **Table names collide with other programs.** `licenses` and
  `db_metadata` are common enough to appear in a seat inventory or an asset
  register. Classifying such a file as `empty` printed
  `run 'licenseid update'`, and `update` then wrote licenseid's schema into
  somebody's database. A table of ours whose columns are not ours is
  `invalid`, with no hint (`_foreign_schema`). The check also verifies that
  `license_index` is FTS5, since a plain table of that name passes a naive
  existence test. Build 10 (0.10.0, task T7) keeps that last check only to
  tell a file of 0.9.x from another program's: the texts are in the plain
  table `license_texts` ([plain-text-table.md](plain-text-table.md)).

## Test traps

- **`Path.unlink(missing_ok=True)` swallows `FileNotFoundError` only.** A
  path whose parent is a file raises `NotADirectoryError` straight through
  it. Use `contextlib.suppress(OSError)` where any missing-path shape is
  acceptable.
- **`HOME` alone does not protect the real cache.** `Path.home()` is
  patched too, in the autouse `safe_home` fixture in `tests/db_asserts.py`.
  Any new database test file must import that fixture (and needs
  `# noqa: F401  # pylint: disable=unused-import`, since it looks unused).
- **Splitting a test file trips pylint R0801.** Shared fixtures and helpers
  move to `tests/db_asserts.py`; do not copy them into both halves.
- **Mutation-check every new guard.** Breaking one line of
  `_foreign_schema` and of the views variant in `tests/db_variants.py` both
  showed tests that passed for the wrong reason.

## Process notes

- **Do not run a mutation agent while another agent edits `src/`.** One
  round produced a snapshot of `src/` that had captured a live mutant of
  `database.py`; the finding was a phantom. Diff any snapshot against the
  working tree before trusting a result taken from it.
- **A `FIXED_FLAG` from `tools/cli_matrix` is not proof of a fix.** Cell
  `E4-028` (`ulimit -f 0`) stopped flagging because the command now fails
  *earlier*, at the database open, not because the unhandled standard
  output write was fixed. Read the recorded cell output before removing a
  baseline line, and say in the roadmap why the line went.
- **A ceiling is a ratchet.** `database.py` crossed `max-module-lines`
  three times during this work. The fix each time was to move a cohesive
  piece out (cache clearing went to `spdx_source.clear_cache_files`), never
  to raise the number; afterwards the ceiling was lowered to the new exact
  maximum (931 → 926).
- **Judging convergence.** Review rounds 4 to 7 each found something, which
  looks like a gate that will not stabilise. Reading where the findings
  came from told a different story: the readiness gate itself was clean for
  the last two rounds, and every new finding came from the write/delete
  guard added in round 4 — code being reviewed for the first time. Count
  findings per surface, not per round.

## After the gate: lookups (0.4.2)

The gate runs once, at construction. A database that failed later used to
raise a raw `sqlite3.Error`, and a lookup re-created a deleted file as an
empty one, so the next matcher said `empty` instead of `not found`.

- **Read-only by default.** `Connections.connect(write=False)` opens
  `dbcheck.open_uri(path)` (`mode=ro`). A write opens the file as given only
  when the database was made to `create` it (`update`, tests); the matcher's
  `create=False` opens `open_uri(path, "rw")`, which fails on a file that is
  gone. A user URI that says `mode=ro` or `immutable=1` is never upgraded. A
  write inside a `reading()` block gets its own connection, since the shared
  one is read-only.
- **One wording, at the one place every read passes.**
  `Connections.connection` words a `sqlite3.Error` of a read as
  `DatabaseNotReadyError` through `dbcheck.lookup_error`: `detect`, the `is_*`
  calls, a direct `LicenseDatabase` read and a standalone `MarkerDetector`
  agree (a first version wrapped three matcher methods and left the rest raw).
  Every `sqlite3.Error` is wrapped, `ProgrammingError` and `InterfaceError`
  too, and the CLI does the same; the original is the `__cause__`. A write of
  a database made with `create` keeps its error: `update` words it
  (`database: update failed: <Type>: <text>`, exit 1, since `update` failures
  exit 1; a `DatabaseNotReadyError` without a cause passes unchanged).
- **The action** `run 'licenseid update'` is only for a file `update` can
  rebuild (`dbcheck._can_rebuild`: `no such table`, or `unable to open` a
  file that is gone). `update` refuses a file that is not a database, fails
  on a malformed one, and cannot open one that is there but unreadable.
- **The constructor**: without `create` (the matcher) `_check_ready` reads
  `dbverdict.connection_refusal` through its own read-only connection and
  raises what it says, writing nothing, so a file deleted between the
  readiness check and the constructor raises `not found`, where it used to
  be re-created empty and answer `false`. With `create` (`update`),
  `_init_schema` makes the tables of a file that has none (only if
  `reject_foreign_database` finds it licenseid's own) and leaves every other
  file to `update`. Until 0.10.0 an older schema was migrated in place
  (`schema_state`'s `older`, `ALTER TABLE`); see "One shape" below. A hot
  journal, or a WAL without its `-shm`, makes the read-only open fail with
  `readonly`; the constructor opens once for writing and reads
  (`Connections.recover`) to heal it. A journal that appears after the
  constructor is not healed: the lookup says so.
- **No WAL.** `update` wrote in WAL mode (`journal_mode=WAL`, `synchronous=
  NORMAL`) for no recorded reason: the same write took 430 ms in rollback
  mode and 473 ms in WAL on this machine. A read-only connection cannot
  remove the `-wal` and `-shm` files a WAL database gets, a read-only mount
  cannot create them, and switching a database to WAL needs a lock a reader
  holds. `update` now leaves WAL (`Connections.leave_wal`, never waiting for
  a lock) at its start, also when there is nothing to download.
- **Rows without norm columns** were normalised in memory until 0.10.0
  (`TableCache.names_and_ids`). A row whose norm columns are not text is
  now `empty`: `update` always writes them, and a test that seeds rows by
  its own SQL fills them (`tests/seed_sql.fill_norm_columns`).
- **Searches forgive nothing.** `search_candidates` (gone with the FTS5
  table in 0.10.0) quoted each word, so an FTS5 operator in the text was a
  phrase and no query failed for its own text; every `sqlite3.Error` is the
  database's. `find_fingerprint_hits` forgives nothing either: its table is
  in the one shape (`dbschema.TABLES`), so a file without it is `empty`.
- **The FIFO.** A read-only open of a named pipe, or of its `-journal` or
  `-wal`, waits for ever; `reject_blocking_file` stats the three before every
  connection, and the gate's own open (`_path_problem`) stats the sidecars
  too.
- **Version last.** `update` stamps `license_list_version` last, after the
  fingerprints, in the one transaction that writes the rows (since
  2026-12-23, PR #370; before, the fingerprints and the version had commits of
  their own, and a reader that failed the fingerprint commit with `database
  is locked` would, with the version stamped first, have made the next plain
  `update` skip the missing fingerprints for ever). `create_schema`
  is one `BEGIN IMMEDIATE` transaction, so two processes making the tables
  of a new file do not interleave.
- **One path, for reads and writes.** `Connections` makes a plain relative
  path absolute (and pins a relative `file:` URI) once, and
  `LicenseDatabase.db_path` is absolute, so the cache follows the database
  after a `chdir`. A `\\?\` prefix is dropped from the URI, and a NUL in a
  path is refused, as SQLite would read the name up to it.
- **Left open.** A lock is worded `unreadable` (a new condition would change
  the closed set in `AGENTS.md`); a hot journal that appears after the
  constructor is not healed; a database that lacks `idx_licenses_name`
  or the fingerprint table is refused (`empty` since 0.10.0, "One shape"
  below, and `update` rebuilds it); a lookup on a
  database an earlier version left in WAL mode creates `-shm` and `-wal`
  (the read-only connection cannot remove them) until `update` converts it.

## One shape (0.10.0)

Decision D6 of the 0.10.0 speed plan
(`working-docs/design/speed-0-10-plan.md`): licenseid reads only a database
of its own build, and keeps no code that reads or migrates an older one.

- **The rule.** `dbschema` holds the one shape (`TABLES` with every column,
  `INDEXES`) and the stamps (`BUILD_VERSION`, `NORMALIZATION_VERSION`,
  moved there from `records` and `database` so that `dbcheck` can judge a
  file without importing the builder). `dbverdict.connection_refusal` is the
  one verdict: after `invalid` and `empty` as before, an older stamp is
  `build vN outdated` (normalisation first; a missing or non-numeric stamp
  is older), then a missing table, index or column, or a row whose norm
  columns are not text, is `empty`. Its tag is `outdated`; read and write
  policies: a read refuses it, `update` and `clear-cache` accept it.
- **One rule for every caller.** `check_database_ready` and
  `LicenseDatabase(path, create=False)` use the same verdict, so `detect`,
  `resolve`, `is-*`, `LicenseDetector`, `licenseid.detect()` and
  `resolve()`'s choice of list treat an outdated file exactly as an empty
  one: exit 2 in the CLI; with no database given, `resolve()` reads the
  packaged list after the warning `database: build vN outdated: current vM;
  using packaged data v<ver>`, whatever List the database holds (until then
  an older build still won when its List was newer). A newer stamp still
  warns (`build vN newer`) and is read. A newer stamp on a file this build
  cannot read (a missing table, index or column, or no text) is not
  `empty` but its own tag, `newer` (0.10.0): a read refuses it as
  `build vN newer: current vM` with no action, `clear-cache` deletes it
  with its cache. One rule for `update`: without `--force` it never writes
  a file with a newer stamp, readable or not (`dbverdict.rebuild_refusal`
  calls a readable one `newer` before it judges a retired table or a norm
  row): `unchanged` at the release it holds, the `newer` refusal (exit 1)
  at another, where it used to build a readable one again as this build.
  Else a 0.10 and a later version sharing a data directory would build each
  other's file in turn. A newer file that fails `_not_ready` (no list
  version, no licence rows: an interrupted update) is still `empty` and
  rebuilt. A stamp is shown through `errors.one_line`: the file may hold
  any text there.
- **Rebuilt from nothing.** `update` drops licenseid's tables and makes the
  shape inside the transaction that fills it (`dbschema.replace_schema`), so
  a failed rebuild leaves the old file as it was. It rebuilds any file the
  verdict refuses even at the release it holds (it used to rebuild only an
  older stamp). `clear-cache` deletes the cache beside a file of older rules
  too (`dbcheck.is_built`), as beside a ready one.
- **What went.** `schema_state` and its `older` migration,
  `_ADDED_COLUMNS`, `_BUILD_COLUMNS`, `add_build_columns`,
  `OPTIONAL_OBJECTS`, `create_url_table` and `create_text_table`; the
  outdated warning of `LicenseDatabase.__init__`; in `dbcache` the norm
  columns filled in memory, the "no core, no twin" reading of a file without
  the build-5 columns and the `license_urls` and `text_codes` tables read as
  missing; `dbcheck.empty_error`. Damage is not age and stays as it was: a
  stored value that fails its check (`textstore.read_entry`) is rebuilt in
  memory, never written back.
- **Left.** `Connections.recover` still opens for writing to roll back a hot
  journal (a journal, not a shape), and `leave_wal` stays for a file an
  earlier version left in WAL mode.

## A file the read-only connection cannot read (2026-12-02)

The gate left two verdicts open, and the write policy took an open verdict
for licenseid's own file: `update` wrote licenseid's tables into another
program's database, and `clear-cache` deleted it. Not a regression: 0.10.0
does the same.

### What SQLite does (measured, on copies)

Probed with `sqlite3` alone, each open on a fresh copy of a database with
one table, in WAL mode (header bytes 18 and 19 are `2 2`; `1 1` in rollback
mode), the main file alone as `cp` leaves it.

| Open | macOS's SQLite 3.51.0 | SQLite 3.50.4 (uv's Python) |
| --- | --- | --- |
| `mode=ro` | `unable to open database file` | reads; leaves `-shm`, `-wal` |
| `mode=ro`, empty `-wal` beside it | reads; leaves `-shm`, `-wal` | same |
| `mode=rw` | reads; leaves `-shm`, `-wal` | reads; leaves nothing |
| `immutable=1` | reads; leaves nothing | reads; leaves nothing |
| `mode=ro`, directory read-only | `unable to open database file` | `attempt to write a readonly database` |

- The difference is the build, not the version: the `licenseid310`
  interpreter links `/usr/lib/libsqlite3.dylib`, Apple's, which keeps
  `-wal` (0 bytes) and `-shm` after the last connection closes and opens no
  WAL file read-only without its `-wal`. So "a WAL file without side files"
  is the state after `PRAGMA journal_mode = WAL` alone there, and after any
  clean close on other builds.
- No open changed a byte of the main file. The header tells WAL mode, not
  whose file it is, and not whether a `-wal` is missing for good: it decides
  nothing.
- A hot journal (any build): `mode=ro` fails with `attempt to write a
  readonly database`, which the gate gives no verdict (`_NEEDS_WRITING`).
  This was the same hole on every SQLite: `update` and `clear-cache` took
  another program's database with a leftover `-journal` for their own.
- `LicenseDatabase._init_schema` read a failed read as "no tables" and ran
  `create_schema`: on a newer licenseid's WAL file it made the index or
  table that file lacks, against "`update` writes nothing to that file".

### What was built

- **One second look, as stored** (`dbcheck._stored_condition`): where the
  read-only connection fails, `_open_condition` reads the file through
  `immutable=1`: no lock, no journal, no log, no side file, nothing
  written. Three results, each with its reason:
  - `invalid` always stands, for a read and a write alike. Another
    program's tables are in the file whatever a journal or a log holds, and
    licenseid's own file never stores one. The converse is false: a file
    with none may get them back from its journal (the review below).
  - Any other refusal (`empty`, `outdated`, `newer`) stands only in place
    of `unreadable`. What `_open_failure` left open for a connection that
    can write (a hot journal, a `-shm` to make) stays open: the journal may
    hold the rows the file lacks. The handle judges the file once it has
    rolled it back, even one `check_database_ready` passed
    (`judged_database`): before 2026-12-23 that one did not, and answered
    from an outdated file with a hot journal.
  - A lock stays `unknown`, unread: somebody is writing the file.
- **Both policies, unchanged in code.** Read: refuses the stored refusal
  where it refused `unreadable`, and `invalid` where it had no verdict.
  Write and delete (`reject_foreign_database`): still refuse `invalid` and
  `unknown` only; the stored look is what now finds `invalid`. A file that
  cannot be read either way, with SQLite's header (malformed), is still
  accepted: `clear-cache` deletes it, `update` fails on it, as before.
- **A failed read is not "no tables"** (`dbconnection.table_shape`, for
  `LicenseDatabase._init_schema`): the file is opened once for writing
  (`Connections.recover`) and read again; only a file that still cannot be
  read gets `create_schema`.
- **`Connections.recover` judges first** (`reject_foreign_database`): it
  opens for writing, and rolling back a journal writes the file. So a
  lookup (`_check_ready`) no longer rolls back another program's journal.

| State | Command | Before | After |
| --- | --- | --- | --- |
| Other's WAL file alone (macOS) | `update`, `--force` | tables written | `invalid`, exit 2 |
| Other's WAL file alone (macOS) | `clear-cache` | deleted | `invalid`, exit 2 |
| Other's WAL file alone (macOS) | lookup | `unreadable` | `invalid` |
| Other's file with tables, hot journal | `update`, `--force` | tables written | `invalid`, exit 2 |
| Other's file with tables, hot journal | `clear-cache` | deleted | `invalid`, exit 2 |
| Other's file with tables, hot journal | lookup | journal rolled back, `invalid` | `invalid`, journal kept |
| Own WAL file alone, no rows (macOS) | lookup | `unreadable` | `empty` |
| Own newer WAL file alone (macOS) | lookup | `unreadable` | `build vN newer` |
| Own newer WAL file alone (macOS) | `update` | index or table made | not written |
| Own WAL file alone, ready (macOS) | lookup | `unreadable` | `unreadable` |
| Own WAL file alone, any (macOS) | `update` | rebuilt | rebuilt |
| Own WAL file alone, any (macOS) | `clear-cache` | deleted | deleted |
| Own file, hot journal | all | healed, read | healed, read |
| Malformed, SQLite header | `clear-cache` | deleted | deleted |

### Paths rejected

- **Judge again through `mode=rw`.** It reads the lone WAL file, but leaves
  `-shm` and `-wal` beside another program's database on macOS, and rolls
  back a hot journal: a write to a file in order to judge it.
- **Refuse `unreadable` for an existing file that is not empty.** It also
  refuses licenseid's own lone WAL file and every malformed database, which
  `update` and `clear-cache` exist to fix, and it does not close the hot
  journal hole, which is no verdict at all, not `unreadable`.
- **Read the header.** Bytes 18 and 19 say WAL; they do not say whose.
- **`immutable=1` as the first look** (dropped once before, see above): it
  ignores locks, journals and logs. As a second look it answers only when
  the first could not, and decides only what the main file alone can prove.
- **A list of SQLite's error texts**, or a check of its version: Apple's
  3.51.0 and upstream's differ under one number.

### Left open

- A copy's own verdict (`outdated`, `empty`, `newer`) stands only in place
  of `unreadable`: where the read-only open left the file open
  (`failure is None`), licenseid's outdated file with a hot journal is
  still judged by the handle after its rollback, as before this change
  (second review, 2026-12-02; no wrong write follows from it). Decided
  2026-12-23 (roadmap item 75): kept. The rolled-back file is the one to
  trust; the copy is not taken atomically, and the two verdicts differ only
  under a concurrent writer. Pinned in `tests/test_decided_limits.py`.
- A ready licenseid database in WAL mode without its `-wal` (built before
  0.4.2, copied) is `unreadable` to a lookup on macOS's SQLite, with no
  action named; `update` rebuilds it and takes it out of WAL mode.
  `LicenseDatabase(path, create=False)`, which does not pass the gate,
  says `unreadable` for every lone WAL file there.
- A file neither look can read, with SQLite's header, is still licenseid's
  to delete: it may be another program's malformed database. With a
  journal or a log beside it, it is now refused (the review below).

## A file that needs recovery is judged on a recovered copy (2026-12-02)

An independent review of the fix above found the hole still open on both
SQLite builds, as before it: another program's database whose main file as
stored has no tables, while its hot journal would restore them. Built for
real: `PRAGMA synchronous = OFF`, `BEGIN IMMEDIATE`, `DROP TABLE notes`, the
`-journal` copied aside, `COMMIT`, the copy written back. The read-only open
fails (`attempt to write a readonly database`, no verdict), the stored read
finds no table (`empty`, not `invalid`), so `reject_foreign_database`
passed: `clear_cache` deleted the file, `LicenseDatabase(p, create=False)`,
`detect` and `update` rolled the journal back into it (a write) before they
said `invalid`. It also found a caller's `file:` URI with `immutable=0`
read through its journal and log: SQLite takes the first `immutable` of a
URI, and `&immutable=1` was appended after it.

### The rule

A file the read-only connection cannot read is judged as it is after
recovery, without touching it (`dbcheck._stored_condition`):

1. Its bytes as stored (`immutable=1`, now through
   `open_uri(..., immutable=True)`, which drops the caller's `immutable`).
   `invalid` there stands: the case of a program whose first table is not
   yet committed, where the journal would empty the file, stays refused.
2. With a `-journal` or `-wal` beside it that SQLite would replay
   (`_replayed`: a journal that starts with the journal magic, a log that
   is not empty; the second review found that an empty `-wal`, which
   macOS's SQLite leaves at each close, or an ended journal put licenseid's
   own malformed file in doubt, so `clear-cache` refused it), the file and
   those two are copied
   into a `tempfile.mkdtemp` directory, removed in a `finally`, and the copy
   is opened read-write: SQLite recovers the copy, and the one verdict
   (`dbverdict.connection_refusal`) is taken of it
   (`_recovered_condition`). `invalid` stands for the real file: nothing is
   rolled back, written or deleted.
3. A copy that cannot be made or read is `unknown` (fail-closed for a write
   and a delete, fail-open for the gate of a read, which then reaches
   `Connections.recover`, whose own gate refuses before any rollback): more
   than `COPY_LIMIT` bytes to copy, a journal that names a super-journal, a
   copy SQLite cannot read after recovery, or an `OSError` (disk full),
   worded `needs recovery: copy failed: <reason>`: the fault is not the
   file's.
4. A copy that is licenseid's (ready, `empty`, `outdated`, `newer`) changes
   nothing: recovery and repair go on as before, so `update` still repairs
   licenseid's own file after a crashed write and `clear-cache` deletes it.

A ready database never fails its read-only open, so nothing is copied on
the normal path (`test_a_ready_file_is_never_copied`).

### What SQLite does (measured)

On macOS's SQLite 3.51.0 and upstream 3.50.4 (uv's Python 3.10), alike:

- A journal copied with the file under another name, in another
  directory, is rolled back into the copy: the journal header stores no
  path. The copy of the `DROP` case reads `notes`; the real file and
  journal are byte for byte as they were.
- A journal taken before `COMMIT` of an `INSERT` alone holds page 2 only:
  SQLite journals page 1 at commit, for its change counter. With page 1
  then torn, no recovery restores it; the copy is `malformed`, so the file
  is `unknown` and refused as `database: unreadable: ...: database disk
  image is malformed`. A transaction that changed page 1 itself (`CREATE
  INDEX`) journals it first: the torn copy is restored and refused as
  `invalid`.
- A WAL file whose tables are only in its `-wal`, `-shm` missing: the
  read-only open reads the `-wal` on both builds (making `-shm`), so it was
  `invalid` before this change; no hole. Where that open fails (a test
  that blocks it), the same rule copies the `-wal` and finds `invalid`.
- A super-journal record (a transaction over several files) ends a
  journal with the journal's magic number. Not measured with a real
  transaction (licenseid never attaches a second file, so its own journal
  never has one); by SQLite's `pager.c`, rolling back a copy would read the
  super-journal at its absolute path and may delete it. Refused unread
  (`unknown`); the test appends a made-up record.
- A real licenseid database weighs 17,879,040 bytes (the developer's, 0.10).
  `COPY_LIMIT` is 128 MiB (134,217,728 bytes): room for the file, a journal
  as large, and growth. Over it: `unknown`, with `needs recovery: N bytes to
  copy, over 134217728`.

| State (another program's) | Command | First fix | Now |
| --- | --- | --- | --- |
| Tables only in the journal (`DROP`) | `clear-cache`, `clear_cache` | deleted | `invalid`, kept |
| Tables only in the journal (`DROP`) | `update`, `--force`, lookup | rolled back, then `invalid` | `invalid`, journal kept |
| Page 1 torn, not in the journal | all | deleted or rolled back | `unreadable`, kept |
| Page 1 torn, in the journal | all | deleted or rolled back | `invalid`, kept |
| Tables only in `-wal`, open blocked | `clear-cache`, `update` | deleted, written | `invalid`, kept |
| First table not committed | all | `invalid` | `invalid` |
| Lone WAL, URI with `immutable=0` (macOS) | `clear_cache` | deleted | `invalid`, kept |

| State (licenseid's) | Command | Now |
| --- | --- | --- |
| Hot journal of a crashed write | `update` | repaired |
| Hot journal of a crashed write | `clear-cache` | deleted |
| Hot journal of a crashed write | lookup | rolled back, read |
| Hot journal, over `COPY_LIMIT` | all | `unreadable`, nothing rolled back |
| Hot journal, copy fails (disk full) | all | `unreadable`, nothing rolled back |
| Malformed, empty `-wal` or ended journal | `clear-cache` | deleted |
| Malformed, empty `-wal` or ended journal | `update` | `update failed` (as before) |

### Paths rejected

- **`unknown` for every hot journal.** licenseid's own file after a crashed
  first `update` could not be repaired by `update` nor deleted by
  `clear-cache`: the user would delete files by hand.
- **The recovered copy alone, without the stored look.** A program whose
  first table is not yet committed would have its file rolled back to
  empty and filled with licenseid's tables.
- **Parse the journal** (its page records, which page it restores): a
  second reader of SQLite's format, where SQLite itself can be asked.
- **A list of states or a check of SQLite's version.** One rule: what
  recovery would make of the file.

### Left open

- The copy is not atomic: a writer that changes the file or its journal
  while they are copied can make the copy judge a state that never was.
  The same race was open for the stored read; a writer at work holds a
  lock, and the read-only open then says `unknown`.
- A lookup of a file that needs recovery copies it twice (the gate, then
  `Connections.recover`'s gate): only on a recovery, about 36 MB at most
  for a real database.
- `LicenseDatabase(path, create=False)` of another program's lone WAL file
  blocked from reading is refused as `unreadable`, not judged: it does not
  pass the gate first.
- A malformed file with SQLite's header and no journal is still licenseid's
  to delete, as before.

## Input never builds a SQL pattern

An overlong licence ID ending in `+` (via `detect(license_id=...)`, an
SPDX-License-Identifier tag, a `License:` line, or a JSON/TOML field)
made a healthy database look broken: `LicenseDatabase.get_license_by_id_prefix`
built a LIKE pattern from input, and SQLite refuses a pattern over 50,000 bytes
with `LIKE or GLOB pattern too complex`. `Connections.connection()` reports
every read `sqlite3.Error` as `DatabaseNotReadyError`, so the result was
an avoidable `DatabaseNotReadyError` on a working database.

The fix moves the prefix match into memory. (Gone since 0.6.0, PR #99: a
"+" base is read by its version key, `versionkey.named_row`, and the
prefix lookup below was removed.)
`dbcache.TableCache.active_id_with_prefix` scans the cached ID list (ASCII
case fold like LIKE, active IDs only, same shortest-unambiguous rule) and
finds the prefix. The exact row is then read from the database with `=` on
the ID. Inside a `reading()` block an unknown prefix costs no query;
outside one, only the stamp check runs. Input of any length is handled.
The active IDs are kept case folded and sorted, once per rebuild stamp, and
a prefix is found by bisection: folding every ID on each call made 4,000
distinct unknown `Foo-N+` tags take 2.0 s, against 1.4 s with the old `LIKE`
and 1.2 s now.

A length guard on the LIKE pattern was rejected: it would keep an input-built
pattern in SQL, require a magic constant or an extra MAX(LENGTH) query,
and still allow other characters through; no pattern from untrusted input
should reach SQLite.

Three differences from the old query are deliberate. A backslash is now an
ordinary character: the old `ESCAPE '\'` made `Apache\-2` match `Apache-2.0`.
A NULL `is_deprecated` counts as active, as Tier 0 reads the same rows; the
old `is_deprecated = 0` left it out.
Inside a `reading()` block, a database broken after the stamp check gives
"no match" for an unknown prefix rather than an error, as every other cached
lookup there already does; the next block's stamp check raises.

## Detail moved from AGENTS.md (2026-12-03)

`AGENTS.md` kept the rule; this is the detail it gave, as written.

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

### Database: dbcheck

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
