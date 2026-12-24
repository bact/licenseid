---
Created: 2026-10-06
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Cross-platform support (Windows) — what was built

A record of the Windows work in PR #77 (after the 0.4.0 release): the bug,
the rules that came out of it, how the tests deal with Windows, and what we
know from a real Windows run versus what we only simulated. Open items are
in [`../design/cross-platform-roadmap.md`](../design/cross-platform-roadmap.md).

## The bug in 0.4.0

On Windows every `detect` failed with `database: unreadable`. The readiness
check (`dbcheck.open_uri` (then `_read_only_uri`)) built
`file://C%3A%5CUsers%5C…?mode=ro`.
SQLite reads the text after `file://` up to the first `/` as the authority,
and refused it (`invalid uri authority`). `licenseid update` passed on
Windows because it never goes through the readiness check. Linux and macOS
were fine. Found in Pitloom's Windows CI.

## Rules that came out of it

- **A plain path becomes `file:///C:/…`.** `_plain_path_uri` uses
  `as_posix()` (forward slashes), puts a `/` before a drive letter, and
  quotes with `safe='/:'`. The authority stays empty, so a POSIX path that
  starts with `//` is not read as a host. A UNC path gives
  `file:////server/share/…`; SQLite parses it, but nobody has opened one.
- **A `file:` URI keeps its drive in the OS path.** `_uri_file_path` drops
  the `/` before a drive letter on Windows only (`_IS_WINDOWS`, ASCII letters
  only, as SQLite does). On POSIX `/C:/x` is a real path. Without this,
  `Path("/C:/x")` on Windows has no drive and the stat, write and delete
  guards would act on another file than SQLite opens.
- **A name Windows cannot decode names no file.** `os.fsdecode` uses UTF-8 on
  Windows, so a `%FF` byte raised `UnicodeDecodeError`; `_uri_file_path` now
  returns `None` ("cannot say which file"). Read reports `unreadable` and
  write refuses as `invalid`; both are safe, and `not found` would be more
  exact (see the roadmap).
- **`LicenseDatabase` hands a `file:` URI to SQLite as given.** `Path()`
  turned `file:///C:/x` into `file:\C:\x` on Windows (and collapsed `//` on
  POSIX, which broke `file://localhost/x`). `db_path` itself is the file the
  URI names (`dbcheck.named_file`), so `update` writes its cache beside the
  database and not in a made-up `file:/…` directory.
- **The default path needs a home directory.** `datadir.get_default_db_path`
  raises `DatabaseNotReadyError` (exit 2) when there is none, or when the
  home is empty or relative; the CLI defers that error until a command reads
  `db_path`, so `--help` and a bare run still work.
- **Windows file handles.** `update` never replaces or deletes the `.db`
  file; cache files are written to a unique `.tmp` and `os.replace`d after
  the handle is closed. The tarball is read member by member, in memory
  (`spdxdata`, `tar.extractfile`, since PR #85): no file is extracted, so
  antivirus cannot hold one and fail a finished update. A refused tarball
  write is `cache write failed`.
- **Output.** (0.7.0, PR #138, which replaced the stream-wide handler of
  0.6.0.) `console.emit` writes both streams as bytes under the text
  stream: a character the encoding cannot hold (a cp1252 or cp932 pipe) is
  a backslash escape, `--json` is UTF-8, and every line ends in `\n`, as
  Windows' text layer would have written `\r\n` for a text line and `\n`
  for a JSON one in the same run. A failed write is `output: write failed`
  (exit 2).

## Tests on Windows

CI runs Python 3.11 on `windows-latest` (Git Bash) in `test.yml`, next to the
Ubuntu legs. Rules for a test that cannot run there:

- Use `conftest.posix_only` (a `skipif` on `sys.platform == "win32"`) for a
  test that needs permission bits, symlinks, signals, `/bin/sh` or a named
  pipe. Give a reason in a comment when it is not obvious.
- Inside a fixture or builder, call `pytest.skip` (see
  `db_variants._skip_on_windows`) so every parametrised variant skips alone.
- `tests/test_cli_matrix.py` is not collected on Windows (it imports `pwd`,
  `pty`, `termios`); `tools/cli_matrix` refuses Windows before it imports
  them. The refusal test is in `test_cli_matrix_judge.py`, which Windows does
  collect.
- Build a `file://` URI from `Path.as_posix()` with a leading `/`, never
  `f"file://{path}"` (gives `file://C:\…` on Windows).
- Isolate the home with `safe_home` (patches `HOME`, `USERPROFILE` and
  `Path.home`); `Path.home()` ignores `HOME` on Windows.
- Windows paths in a regex need `re.escape`.
- A `TextIOWrapper` made in a test needs `newline="\n"` if the test compares
  bytes: Windows adds `\r`.

What is skipped, and why:

| Group | Why it cannot run on Windows |
| --- | --- |
| chmod 000 files and directories | chmod only sets a read-only flag |
| symlinks and links | creating one needs a privilege |
| `?`, `:` and newline in a file name | not allowed in Windows file names |
| non-UTF-8 file names | `fsencode` uses UTF-8 with `surrogatepass` |
| `/bin/sh`, SIGINT, exit 141, named pipes | POSIX only |
| `truncated_1` variant | expects `empty` on Unix, `unreadable` on Windows: SQLite's Unix layer reads a 1-byte file as empty, its Windows layer does not |

## Known versus simulated

Seen on a real Windows run (CI on PR #77): the URI fix, `file:///C:/…`,
`file://localhost/…` and `file:C:\…` all open; the new
`test_dbcheck_windows` tests; the tests above skip as intended; pytest's
temporary directories clean up with SQLite connections open.

Only simulated on macOS (patched `os.name`, `PureWindowsPath`, injected
`PermissionError`, `cp1252` wrappers): the `%FF` URI, a held temporary file,
a refused tarball rename, output with an unencodable character, and the
no-home behaviour. Treat them as likely, not proven, until a Windows run
shows them.

## Lookups and the database file (0.4.2)

- A lookup opens the file read-only (`open_uri`), so no handle can create it
  and tests delete, truncate or zero a file between queries. Each query still
  opens and closes its own connection; only a `reading()` block shares one.
- `update` no longer uses WAL, so no `-wal` or `-shm` remains after a lookup,
  which on Windows would make deletes and `tmp_path` clean-up noisier. A
  database built earlier is converted by the next `update`.
- A plain relative path is made absolute (`os.path.abspath`) when
  `Connections` is built, and so is a relative `file:` URI; a `\\?\` prefix is
  dropped. Still simulated, not run on Windows: a UNC path
  (`file:////server/share/x.db`).
- `reject_blocking_file` also looks at `-journal` and `-wal`: a named pipe
  there hangs the open.
- No `PRAGMA mmap_size`: a mapped page past the end of a file another program
  cut kills the process with SIGBUS (exit 138 on macOS, 135 on Linux;
  Windows refuses to cut a mapped file). Without it the cut file is a SQLite
  error, so `DatabaseNotReadyError`. The tests are `posix_only`.
- Known limit (roadmap item 53, closed 2026-11-18): SQLite maps the `-shm`
  file of a WAL database whatever `mmap_size` says. A reader dies with
  SIGBUS only when the database was built before 0.4.2 and not `update`d
  since, a connection is held open (a `reading()` block or one `detect()`
  call) and another program cuts its `-shm`. Not refused: `CHANGELOG.md`
  (#207) says so.
- Tests that need `chmod` skip as root (`IS_ROOT`) and on Windows
  (`posix_only`).

## Found by the first full run of PR #249 (2026-11-28)

Every case passed on macOS; the label `test-all-os` showed them.

- **A path in a record.** A record doubles a backslash, so a test that
  expects `PATH={path}` fails on every Windows path (22 tests). Expect the
  doubled form. To see it on macOS, run the file with a backslash in the
  temporary path: `mkdir -p X; pytest --basetemp "X/back\\slash" <file>`;
  the file before the fix must fail there.
- **Device names.** A folder named `nul` cannot be made (`con`, `aux`,
  `prn` neither).
- **Separators.** `path.split("/")[-2]` finds nothing in a Windows path:
  `Path(path).parent.name`.
- **Imports at collection.** `posix_only` skips a module's tests, not its
  imports: a module they import that needs `resource` must import it at
  use. Check with `sys.modules["resource"] = None` before the import.
- **The SQLite at hand.** CI's Linux and Windows had a SQLite that cannot
  drop an FTS5 table without its `data` shadow table; 3.50.4 and later
  can. A test of a damaged file probes a copy with `sqlite3` and holds the
  package to that answer. Other interpreters on one machine carry other
  SQLite versions, enough for the probe.

## Rules and detail moved from AGENTS.md (2026-12-03)

These bind as `AGENTS.md` does. It keeps the rule of `--db` and of the
Windows run in short, and sends a change of `dbcheck.py`, a database path
or `file:` URI, `Path.home()`, a POSIX-only test or a test Windows runs
here; this is the text it gave, as written.

### Database: --db

- `--db` can block or lie: check `stat.S_ISREG`/`S_ISDIR` before opening (a
  FIFO hangs a read-only open; test it in a child with a timeout,
  `db_asserts.probe_check_does_not_hang`). `file::memory:NAME` is a file on
  disk (only `mode=memory` and the exact base `file::memory:` are memory);
  `file://localhost/p` and `?vfs=` are valid. Resolve a path spelling
  once, in `dbcheck._os_file` (`x`, `x/`, `x/.` agree). A symlink loop
  (ELOOP) at the file or above it is `unreadable` for read and write alike,
  before any download (`dbcheck._symlink_loop`); "missing" is
  `dbcheck.is_absent`, never `os.path.exists`/`lexists`, which are False on
  ELOOP.

### Testing: the developer's SQLite

- No test is known to fail on a clean `main` on the developer's machine.
  Its SQLite is macOS's own (3.51.0), which opens no WAL file read-only
  without its `-wal`: `tests/test_unread_database.py`. Compare with `main`
  before blaming a change.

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
  - Before touching `dbcheck.py`, a database path or `file:` URI,
    `Path.home()`, or a POSIX-only test (chmod, symlinks, signals,
    `/bin/sh`), read `working-docs/implementation/cross-platform.md`. Mark
    such a test `posix_only`; build a `file://` URI with `Path.as_posix()`.
  - A path in a record has its `\` doubled: run a test that expects one
    with `--basetemp "<dir>/back\\slash"`. No folder named `nul`. A module
    a test imports must import on Windows (`resource` at use). A PR with
    new test files or database code gets `test-all-os` before its CI is
    called green.
