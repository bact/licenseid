# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
Check that a license database is ready to answer, before anything opens it.

Ready is the one shape of this build (``dbschema``): a partly built
database would answer that it knows no such licence as if it were complete,
and one of older rules or an older shape is not read at all (``build vN
outdated``; ``update`` builds it again). The check here opens the file
read-only and never writes to it. Another program's file is refused by
:func:`reject_foreign_database`, which the handle itself calls before it
writes.

Standard library, ``dbverdict`` (what the contents of an open file call
for) and ``errors`` only, so importing it does not pull in ``requests``.
"""

import contextlib
import errno
import os
import shutil
import sqlite3
import stat
import string
import tempfile
from pathlib import Path, PurePath, PureWindowsPath
from typing import cast
from urllib.parse import parse_qsl, quote, unquote_to_bytes, urlencode

from licenseid.dbverdict import (
    ACTION,
    NEWER,
    Refusal,
    connection_refusal,
    invalid_error,
    refused,
)
from licenseid.errors import DatabaseNotReadyError, InvalidInputError, fold, shown

_IS_WINDOWS = os.name == "nt"

_SQLITE_HEADER = b"SQLite format 3\x00"

# Seconds to wait for a lock. This is a pre-flight probe, and the command
# that follows opens the file with SQLite's own default wait, so waiting the
# full five seconds here (twice per command) would only stall the answer.
_BUSY_WAIT = 1.0

# The most bytes copied to judge a file that needs recovery; a real one: 18 MB.
COPY_LIMIT = 128 * 1024 * 1024

# What a rollback journal starts with. At its very end, after a name, it
# marks a super-journal: a transaction over several files.
_JOURNAL_MAGIC = b"\xd9\xd5\x05\xf9\x20\xa1\x63\xd7"


def absolute_path(path: str) -> str:
    """*path* made absolute against the working directory. On POSIX ``..`` is
    kept as written: after a symlink, ``lnk/..`` is not the directory above
    ``lnk``, which ``os.path.abspath`` would make it. Windows resolves ``..``
    by text, and a drive-relative ``C:x`` needs ``abspath``."""
    if os.name == "nt":
        return os.path.abspath(path)
    return path if os.path.isabs(path) else os.path.join(os.getcwd(), path)


def is_plain_path(db_path: str) -> bool:
    """Whether *db_path* names a file, not ``:memory:`` or a ``file:`` URI."""
    return db_path != ":memory:" and not db_path.startswith("file:")


def _drop_drive_slash(path: str) -> str:
    """``/C:/x`` as ``C:/x``: the URI form of a Windows drive path.

    On Windows, ``Path`` turns ``/C:/x`` into a path with no drive, which
    names another file.
    """
    if (
        len(path) >= 3
        and path[0] == "/"
        and path[1] in string.ascii_letters
        and path[2] == ":"
    ):
        return path[1:]
    return path


def _path_uri_part(posix_path: bytes) -> bytes:
    """The path part of ``file://`` + path, with an empty authority.

    A drive path (``C:/x``) gets a leading ``/``: SQLite reads the text up to
    the first ``/`` as the authority, so ``file://C:/x`` is refused.
    """
    return posix_path if posix_path.startswith(b"/") else b"/" + posix_path


def _plain_path_uri(path: PurePath, mode: str = "ro") -> str:
    """The URI of an absolute file path, opened with *mode*, on any OS's path
    flavour.

    ``as_posix`` gives forward slashes, so a Windows path has no ``\\`` to be
    encoded into the authority. On POSIX ``os.fsencode`` keeps a file name
    that is not valid UTF-8 (a surrogate escape in the str) intact; Windows
    has no such names. The empty authority keeps a path that starts with "//"
    from being read as a host.
    """
    posix = path.as_posix()
    if isinstance(path, PureWindowsPath):  # a POSIX path may start with //?/
        if posix.startswith("//?/UNC/"):  # \\?\UNC\host\share: the UNC name
            posix = "//" + posix[len("//?/UNC/") :]
        elif posix.startswith("//?/"):  # \\?\C:\x: the plain drive path
            posix = posix[len("//?/") :]
    uri_path = _path_uri_part(os.fsencode(posix))
    return f"file://{quote(uri_path, safe='/:')}?mode={mode}"


def _uri_file_path(base: str) -> str | None:
    """The file a ``file:`` URI names, or None when another host names it or
    no file can have that name (a byte Windows cannot decode)."""
    rest = base[len("file:") :]
    if rest.startswith("//"):
        rest = rest[2:]
        # SQLite accepts an empty authority and "localhost"; any other names
        # a machine whose files are not this one's to find.
        if rest.startswith("localhost/"):
            rest = rest[len("localhost") :]
        elif not rest.startswith("/"):
            return None
    try:
        path = os.fsdecode(unquote_to_bytes(os.fsencode(rest)))
    except UnicodeError:
        # Windows decodes file names as UTF-8: a byte such as %FF names no
        # file there, so no file can be said to be named.
        return None
    return _drop_drive_slash(path) if _IS_WINDOWS else path


def _split_file_uri(uri: str) -> tuple[str, list[tuple[str, str]]]:
    """The part of a ``file:`` URI before the query, and its query pairs.

    Split by hand: urlunsplit would rewrite "file::memory:" as a file path.
    SQLite ignores a fragment, so it is dropped here.
    """
    base, _, raw_query = uri.split("#", 1)[0].partition("?")
    return base, parse_qsl(raw_query, keep_blank_values=True)


def _is_memory_uri(base: str, query: list[tuple[str, str]]) -> bool:
    # Exactly "file::memory:": SQLite compares the whole name, so
    # "file::memory:notes" is an ordinary file called ":memory:notes".
    return ("mode", "memory") in query or base == "file::memory:"


def open_uri(db_path: str, mode: str = "ro", *, immutable: bool = False) -> str:
    """The SQLite URI that opens *db_path* with *mode* and never creates it:
    ``ro`` to read, ``rw`` to write a file that must already exist. With
    *immutable*, read-only and ``immutable=1`` in place of the caller's own
    (SQLite takes the first ``immutable`` it finds).

    ``mode=memory`` URIs (a shared in-memory database) stay as they are: they
    cannot create a file, and a ``mode`` would contradict them.
    """
    if "\0" in db_path:  # SQLite would read the name up to the NUL
        raise ValueError("embedded null byte")
    if db_path == ":memory:":
        return "file::memory:"
    if is_plain_path(db_path):
        # See _plain_path_uri for the encoding and the empty authority.
        uri = _plain_path_uri(PurePath(absolute_path(db_path)), mode)
        return f"{uri}&immutable=1" if immutable else uri
    base, query = _split_file_uri(db_path)
    if _is_memory_uri(base, query):
        return db_path
    if ("mode", "ro") in query or ("immutable", "1") in query:
        mode = "ro"  # a URI that says read-only is never opened for writing
    dropped = ("mode", "immutable") if immutable else ("mode",)
    query = [(key, value) for key, value in query if key not in dropped]
    query.append(("mode", mode))
    if immutable:
        query.append(("immutable", "1"))
    return f"{base}?{urlencode(query, quote_via=quote)}"


def pin_relative_uri(db_path: str) -> str:
    """*db_path* with a relative ``file:`` URI (``file:x.db?cache=shared``)
    made absolute, so it names one file for good as a plain path does. Any
    other path, and every in-memory database, is returned as it is."""
    if not db_path.startswith("file:") or db_path.startswith("file:/"):
        return db_path
    base, query = _split_file_uri(db_path)
    if _is_memory_uri(base, query):
        return db_path
    try:
        name = os.fsdecode(unquote_to_bytes(base[len("file:") :]))
    except UnicodeError:  # a byte this system cannot name: SQLite and the guard
        return db_path  # say so, as for an absolute URI
    absolute = PurePath(absolute_path(name))
    uri_path = _path_uri_part(os.fsencode(absolute.as_posix()))
    return f"file://{quote(uri_path, safe='/:')}{db_path[len(base) :]}"


def is_memory_database(db_path: str) -> bool:
    """Whether *db_path* is an in-memory database, which has no file."""
    if db_path == ":memory:":
        return True
    if is_plain_path(db_path):
        return False
    base, query = _split_file_uri(db_path)
    return _is_memory_uri(base, query)


def _os_file(db_path: str) -> str | None:
    """The file the operating system would open, or None when there is none
    (an in-memory database) or another host names it.

    The name is normalised, because everything that acts on it goes through
    ``Path`` (which drops a trailing separator and a ``/.``) while ``os.stat``
    does not. Without this, ``licenses.db/.`` would be checked as one file
    and then opened, written or deleted as another.
    """
    if is_memory_database(db_path):
        return None
    if is_plain_path(db_path):
        return str(Path(db_path))
    file_path = _uri_file_path(_split_file_uri(db_path)[0])
    return str(Path(file_path)) if file_path else None


def _has_own_vfs(db_path: str) -> bool:
    """Whether the URI names a VFS of its own, which licenseid cannot assume
    reads an ordinary file."""
    if is_plain_path(db_path):
        return False
    return any(key == "vfs" for key, _ in _split_file_uri(db_path)[1])


def named_file(db_path: str) -> str | None:
    """The file licenseid may act on, or None when it cannot say which one
    that is: an in-memory database, another host, or a URI with its own VFS.

    A ``vfs=`` URI still opens an ordinary file for every VFS the standard
    library ships, so the readiness check stats it (through :func:`_os_file`)
    rather than opening a named pipe read-only and waiting for ever. Writing
    to it or deleting it is another matter, and this is what guards those.
    """
    return None if _has_own_vfs(db_path) else _os_file(db_path)


def _one_line(exc: Exception) -> str:
    """The error text on one line (and no ";"); some SQLite errors have none."""
    return fold(str(exc)) or type(exc).__name__


def os_reason(exc: OSError) -> Exception:
    """The OS message alone: str(OSError) repeats the errno and the path,
    which the diagnostic line already carries."""
    return OSError(exc.strerror or type(exc).__name__)


def _stat_failure(db_path: str, exc: OSError | ValueError) -> Refusal:
    """The refusal for a name the file system would not describe.

    Nothing at that name is ``not found`` (and a ValueError means an embedded
    NUL, a name no file system can hold). A name it will not even look at is
    ``unreadable``: the database may well be there, and ``licenseid update``
    could not write it either, so pointing at that command would mislead.
    """
    looked = isinstance(exc, OSError) and not isinstance(
        exc, (FileNotFoundError, NotADirectoryError)
    )
    if looked:
        return "unreadable", unreadable_error(db_path, os_reason(cast(OSError, exc)))
    return "not found", not_found_error(db_path)


def _blocking_refusal(db_path: str, mode: int) -> Refusal | None:
    """The refusal for a file of type *mode* that is neither a regular file
    nor a directory (a FIFO, a device), or None."""
    if stat.S_ISREG(mode) or stat.S_ISDIR(mode):
        return None
    return "unreadable", unreadable_error(db_path, OSError("not a regular file"))


def _path_problem(db_path: str) -> Refusal | None:
    """The refusal for a path SQLite never gets to open, or None.

    Anything the file system can describe is left to SQLite, except a file
    it could not be a database in: opening a pipe read-only waits for a
    writer that never comes, so the command would hang with no exit code.
    """
    path = _os_file(db_path)
    if path is None:
        return None
    try:
        mode = os.stat(path).st_mode
    except (OSError, ValueError) as exc:
        # A URI with its own VFS may not name a file at all, so what the file
        # system says about the name decides nothing. The type below still
        # does: a pipe blocks whoever opens it read-only, VFS or no VFS.
        return None if _has_own_vfs(db_path) else _stat_failure(db_path, exc)
    # Reading opens read-only, and opening a FIFO that way waits for a writer
    # that never comes. A directory is left to SQLite, which says so at once;
    # nothing else can be a database.
    refusal = _blocking_refusal(db_path, mode)
    if refusal:
        return refusal
    # SQLite opens ``-journal`` and ``-wal`` too, and a pipe there hangs it.
    for name in (f"{path}-journal", f"{path}-wal"):
        try:
            refusal = _blocking_refusal(db_path, os.stat(name).st_mode)
        except (OSError, ValueError):
            continue
        if refusal:
            return refusal
    return None


def _unreadable_detail(db_path: str, exc: Exception) -> str:
    """The DETAIL of ``unreadable``: the path, and why."""
    return f"{shown(db_path)}: {_one_line(exc)}"


def unreadable_error(db_path: str, exc: Exception) -> DatabaseNotReadyError:
    """The refusal for a database that SQLite could not read."""
    return refused("unreadable", _unreadable_detail(db_path, exc))


def delete_failed_error(
    path: str, exc: OSError, subject: str = "database"
) -> DatabaseNotReadyError:
    """The line for a file the operating system would not remove: the
    database, or with its file name as *subject* a cache file beside it
    (``licenses.json: delete failed: <path>: <reason>``)."""
    detail = f"{shown(path)}: {_one_line(os_reason(exc))}"
    return DatabaseNotReadyError(
        f"{subject}: delete failed: {detail}", "delete failed", detail
    )


# What SQLite says when somebody else is holding the database, and what it
# says when only this read-only way of opening it is the problem.
_LOCKED = ("database is locked", "database table is locked")
_NEEDS_WRITING = ("attempt to write a readonly database",)  # a WAL needs -shm


def _open_failure(exc: Exception) -> str | None:
    """The condition for a read-only open that failed, or None for no verdict.

    A lock another process holds says nothing about the file, so the
    condition is ``unknown``: reading may go on and find out, but writing and
    deleting may not, because the file could be anybody's. A write-ahead log
    that cannot create its -shm is not in doubt at all — only this way of
    opening it is — so it gets no verdict, and whatever opens it next reports
    its own failure.
    """
    if not isinstance(exc, sqlite3.OperationalError):
        return "unreadable"
    if any(text in str(exc) for text in _LOCKED):
        return "unknown"
    return None if any(text in str(exc) for text in _NEEDS_WRITING) else "unreadable"


def needs_writing(exc: BaseException | None) -> bool:
    """Whether *exc* says only this read-only way of opening is the problem:
    a hot journal to roll back, or a WAL database's -shm to create."""
    return isinstance(exc, sqlite3.Error) and any(
        text in str(exc) for text in _NEEDS_WRITING
    )


def _can_rebuild(db_path: str, exc: sqlite3.Error) -> bool:
    """Whether ``licenseid update`` would put right the file that made *exc*:
    its tables are gone, or the file is. It refuses a file that is not a
    database, fails on a malformed one, and cannot open a file that is there
    but unreadable (the same SQLite text as a missing file). It has nothing
    to rebuild in memory."""
    text = str(exc)
    if "no such table" in text:
        return not is_memory_database(db_path)
    path = _os_file(db_path)
    return (
        "unable to open database file" in text and path is not None and is_absent(path)
    )


def lookup_error(db_path: str, exc: sqlite3.Error) -> DatabaseNotReadyError:
    """The refusal for a lookup that failed in a database found ready when the
    detector was built (deleted, truncated, overwritten since).

    Only a file ``licenseid update`` can rebuild is pointed at it (see
    ``_can_rebuild``). A lock another process holds says nothing about the
    file, and a read-only database that needs its -shm (``_NEEDS_WRITING``)
    cannot be helped by it.
    """
    detail = _unreadable_detail(db_path, exc)
    if _open_failure(exc) != "unreadable" or not _can_rebuild(db_path, exc):
        return refused("unreadable", detail)
    return refused("unreadable", detail, ACTION)


def not_found_error(db_path: str) -> DatabaseNotReadyError:
    """The refusal for a database that is not there."""
    return refused("not found", shown(db_path), ACTION)


def reject_blocking_file(db_path: str) -> None:
    """Raise ``DatabaseNotReadyError`` when *db_path*, or a file SQLite opens
    beside it (``-journal``, ``-wal``), is neither a regular file nor a
    directory, such as a FIFO: opening one waits for a writer that never
    comes, so the lookup would hang for good. Whatever the file system will
    not describe is left to SQLite to report."""
    path = _os_file(db_path)
    if path is None:
        return
    for name in (path, f"{path}-journal", f"{path}-wal"):
        try:
            mode = os.stat(name).st_mode
        except (OSError, ValueError):
            continue
        refusal = _blocking_refusal(db_path, mode)
        if refusal:
            raise refusal[1]


def _read_condition(db_path: str, uri: str) -> Refusal | None:
    """The refusal the contents call for, read through *uri*, or None."""
    with contextlib.closing(sqlite3.connect(uri, uri=True, timeout=_BUSY_WAIT)) as conn:
        return connection_refusal(conn, db_path)


def _replayed(path: str) -> list[str]:
    """The suffixes of the journal and the log beside *path* that SQLite
    would replay: a journal that starts as one, a log that is not empty
    (macOS's SQLite leaves an empty one at each close); one unread counts."""
    sides = []
    for side, size in (("-journal", len(_JOURNAL_MAGIC)), ("-wal", 1)):
        if os.path.isfile(path + side):
            try:
                with open(path + side, "rb") as handle:
                    head = handle.read(size)
            except OSError:
                head = _JOURNAL_MAGIC
            if head == _JOURNAL_MAGIC or (side == "-wal" and head):
                sides.append(side)
    return sides


def _sides_to_copy(path: str) -> list[str]:
    """The suffixes of *path* and of its journal and log, to copy; raise
    ``ValueError`` where no copy may stand for them: too large to copy
    (:data:`COPY_LIMIT`), or a journal that names a super-journal, which
    rolling back a copy would read and may delete."""
    sides = ["", *_replayed(path)]
    size = sum(os.stat(path + side).st_size for side in sides)
    if size > COPY_LIMIT:
        raise ValueError(f"needs recovery: {size} bytes to copy, over {COPY_LIMIT}")
    if "-journal" in sides:
        with open(path + "-journal", "rb") as journal:
            journal.seek(max(journal.seek(0, os.SEEK_END) - 8, 0))
            if journal.read() == _JOURNAL_MAGIC:
                raise ValueError("needs recovery: journal names a super-journal")
    return sides


def _recovered_condition(db_path: str, path: str) -> Refusal | None:
    """The refusal *path* calls for as SQLite would recover it from its
    journal or log, judged on a copy that SQLite recovers in a private
    directory, removed after: the file itself is never written. A copy
    that cannot be made or read leaves the file in doubt: ``unknown``."""
    scratch = None
    try:
        sides = _sides_to_copy(path)
        scratch = tempfile.mkdtemp(prefix="licenseid-")
        copy = os.path.join(scratch, "copy.db")
        for side in sides:
            shutil.copyfile(path + side, copy + side)
        return _read_condition(db_path, open_uri(copy, "rw"))
    except OSError as exc:  # the copy's failure, not the file's: say so
        why = ValueError(f"needs recovery: copy failed: {os_reason(exc)}")
        return "unknown", unreadable_error(db_path, why)
    except (sqlite3.Error, ValueError) as exc:
        return "unknown", unreadable_error(db_path, exc)
    finally:
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)


def _stored_condition(db_path: str) -> Refusal | None:
    """The refusal the file calls for after recovery, for a file the
    read-only connection could not judge (never the first look), or None
    when it calls for none or its bytes cannot be read.

    Its bytes as they lie on disk are read first: ``immutable=1`` reads the
    file alone, no lock, no ``-shm`` or ``-wal`` made beside it, nothing
    written. Another program's tables there are ``invalid`` whatever a
    journal would undo. Otherwise a file with a journal or a log beside it
    that SQLite would replay (:func:`_replayed`) is judged as SQLite would
    recover it (:func:`_recovered_condition`): they may hold what it lacks.
    """
    if is_memory_database(db_path):
        return None
    try:
        stored = _read_condition(db_path, open_uri(db_path, immutable=True))
    except (sqlite3.Error, UnicodeError, ValueError):
        stored = None
    path = _os_file(db_path)
    if (stored and stored[0] == "invalid") or not path:
        return stored
    if _replayed(path):
        return _recovered_condition(db_path, path)
    return stored


def _open_condition(db_path: str) -> Refusal | None:
    """The refusal the file's own contents call for, or None.

    Where the read-only connection cannot read them (SQLite's own of macOS
    opens no write-ahead-log file that lacks its ``-wal``; no SQLite reads
    past a hot journal), the file is judged as it is after recovery
    (:func:`_stored_condition`), and nothing is written to find it.
    ``invalid``, and ``unknown`` for a file that could not be judged so,
    always stand. Any other refusal stands only in place of ``unreadable``:
    what was left open for a connection that can write (``_open_failure``)
    stays open. A lock stays ``unknown``: somebody is writing the file.
    """
    try:
        return _read_condition(db_path, open_uri(db_path))
    except (sqlite3.Error, UnicodeError, ValueError) as exc:
        failure = _open_failure(exc)
        refusal = (failure, unreadable_error(db_path, exc)) if failure else None
    if failure == "unknown":
        return refusal
    stored = _stored_condition(db_path)
    if stored and (failure or stored[0] in ("invalid", "unknown")):
        return stored
    return refusal


def _refusal(db_path: str) -> Refusal | None:
    """Why *db_path* cannot answer, or None when it is ready."""
    return _path_problem(db_path) or _open_condition(db_path)


def _header_is_foreign(path: str) -> bool:
    """Whether the file's first bytes are not SQLite's. Read with the stat
    already done, so *path* is known to be a regular file."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(len(_SQLITE_HEADER))
    except OSError:
        return True  # it was there a moment ago: not ours to claim
    return bool(head) and head != _SQLITE_HEADER


def is_absent(path: str) -> bool:
    """Whether nothing is at *path*: no file, no link, and every directory
    above it is a directory or missing. A symlink loop on the way (ELOOP) is
    not a missing file, which ``os.path.exists`` and ``lexists`` get wrong."""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except (OSError, ValueError):
        return False
    return False


def _symlink_loop(db_path: str) -> DatabaseNotReadyError | None:
    """The ``unreadable`` refusal for a name that loops through symlinks (at
    the file or any directory above it), else None. ``update`` cannot replace
    what it cannot reach, so no action is offered. A URI with its own VFS
    names no file this can stat, and stays ``invalid``."""
    path = named_file(db_path)
    if path is None:
        return None
    try:
        os.stat(path)
    except OSError as exc:
        # Windows says a loop is WinError 1921, which has no ELOOP errno.
        if exc.errno == errno.ELOOP or getattr(exc, "winerror", None) == 1921:
            return unreadable_error(db_path, os_reason(exc))
    except ValueError:
        pass
    return None


def _not_our_file(db_path: str) -> bool:
    """Whether *db_path* holds something licenseid cannot have built.

    True for a path naming no file at all (``.``, ``/``), anything that is
    not a regular file (a directory, a FIFO, a socket, a device), a file this
    process may not look at, and a file whose first bytes are not SQLite's. A
    damaged database keeps its header, so the commands that repair one still
    work on it.

    False only for a regular SQLite-headed file, an empty one, and a path
    with nothing at it: ``update`` may create a database at any of those.
    """
    path = named_file(db_path)
    if path is None:
        # An in-memory database has no file to protect. Any other name
        # SQLite alone can resolve (a URI with its own VFS, or a host) names
        # a file this cannot check, so it is not licenseid's to touch.
        return not is_memory_database(db_path)
    if not Path(path).name:
        return True  # "." and "/" name no file of their own
    try:
        mode = os.stat(path).st_mode
    except (FileNotFoundError, NotADirectoryError):
        return False
    except (OSError, ValueError):
        # ValueError: an embedded NUL. Either way it cannot be looked at, so
        # it cannot be claimed.
        return True
    # Never open() what is not a regular file: a FIFO with no writer blocks.
    return not stat.S_ISREG(mode) or _header_is_foreign(path)


def reject_foreign_database(db_path: str | os.PathLike[str]) -> None:
    """Raise :class:`DatabaseNotReadyError` unless *db_path* is licenseid's to
    write to and delete.

    ``update`` and ``clear-cache`` change the file, so they call this
    first: one mistyped ``--db`` must not write licenseid's schema over
    another program's database, or delete somebody's notes. A missing, empty
    or damaged database is fine — that is what those two commands are for.

    A database the check could not read (``unknown``: another process holds a
    lock, or a journal or log no copy could be recovered from to judge it)
    is refused as well. Reading may go ahead on a guess; writing and
    deleting may not.
    """
    db_path = os.fspath(db_path)
    loop = _symlink_loop(db_path)
    if loop is not None:
        raise loop
    if _not_our_file(db_path):
        raise invalid_error(db_path)
    refusal = _refusal(db_path)
    if refusal and refusal[0] in ("invalid", "unknown"):
        raise refusal[1]


def require_path(value: object, name: str) -> None:
    """Raise :class:`TypeError` unless *value*, the argument *name*, is a
    :class:`str` or an :class:`os.PathLike` of one. An ``int`` is no path:
    ``open`` would take it for a file descriptor of the caller's, read it and
    close it; bytes are a path that fails late, with an odd message."""
    if isinstance(value, str) or (
        isinstance(value, os.PathLike) and isinstance(os.fspath(value), str)
    ):
        return
    raise TypeError(
        f"{name} must be str or os.PathLike[str], not {type(value).__name__}"
    )


def reject_blank_path(
    db_path: str | os.PathLike[str], name: str, *, optional: bool = True
) -> None:
    """Raise :class:`InvalidInputError` if *db_path*, the argument *name*,
    is blank: as the CLI's ``--db ""``, a blank path is a mistake, not the
    default database (which answers from a file nobody asked for) and not
    a path (SQLite opens a temporary database for ""). An *optional*
    argument may be left out instead."""
    if not os.fspath(db_path).strip():
        action = f"pass a path or drop {name}" if optional else "pass a path"
        raise InvalidInputError(f"database: missing: {name}; {action}")


def is_built(db_path: str) -> bool:
    """Whether *db_path* is a database licenseid built: ready, of older
    rules (``outdated``), or of a newer licenseid (``newer``). Judged
    fail-closed: a file the check could not read (``unknown``) is not, where
    :func:`check_database_ready` lets a read go ahead."""
    refusal = _refusal(db_path)
    return refusal is None or refusal[0] in ("outdated", NEWER)


def check_database_ready(db_path: str | os.PathLike[str]) -> None:
    """Raise :class:`DatabaseNotReadyError` unless *db_path* is a ready database.

    Ready means the ``licenses`` and ``db_metadata`` tables exist with the
    columns licenseid reads, the metadata holds a non-blank
    ``license_list_version``, ``licenses`` has a row, and every
    ``license_id`` is text (a NULL or blob key counts as not ready, because
    normalising one raises). ``update`` writes the version last, in the
    transaction of the rows and the fingerprints, so a version marks a
    finished update, and the fingerprints themselves are not checked. The
    build and normalisation stamps are not older than this licenseid's,
    every table, index and column of this build is there, and
    ``license_texts`` has a row (:func:`connection_refusal`); a file without
    them whose stamp is newer is ``build vN newer``.

    The file is opened read-only and is never created or written. A
    write-ahead-log file may get -shm and -wal files beside it, which stay
    until a writer next closes it. Where that read cannot be done at all —
    a directory that cannot be written to, a lock somebody else holds, or a
    journal or log no copy could be recovered from — the check makes no
    claim and lets the command go on to find out.
    """
    refusal = _refusal(os.fspath(db_path))  # a Path worked before this check
    if refusal and refusal[0] != "unknown":
        raise refusal[1]
