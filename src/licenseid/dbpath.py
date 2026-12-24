# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
What a database path or ``file:`` URI names, and how SQLite opens it to read.

Nothing here opens or judges a file: ``dbcheck`` does. Each spelling of one
file is resolved here once (:func:`os_file`), so that what is checked is what
is opened, written or deleted.

Standard library only.
"""

import os
import string
from pathlib import Path, PurePath, PureWindowsPath
from urllib.parse import parse_qsl, quote, unquote_to_bytes, urlencode

_IS_WINDOWS = os.name == "nt"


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


def os_file(db_path: str) -> str | None:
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


def has_own_vfs(db_path: str) -> bool:
    """Whether the URI names a VFS of its own, which licenseid cannot assume
    reads an ordinary file."""
    if is_plain_path(db_path):
        return False
    return any(key == "vfs" for key, _ in _split_file_uri(db_path)[1])


def named_file(db_path: str) -> str | None:
    """The file licenseid may act on, or None when it cannot say which one
    that is: an in-memory database, another host, or a URI with its own VFS.

    A ``vfs=`` URI still opens an ordinary file for every VFS the standard
    library ships, so the readiness check stats it (through :func:`os_file`)
    rather than opening a named pipe read-only and waiting for ever. Writing
    to it or deleting it is another matter, and this is what guards those.
    """
    return None if has_own_vfs(db_path) else os_file(db_path)
