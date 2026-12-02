# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where licenseid keeps its database when ``--db`` names none."""

import os
import sys
from pathlib import Path

from licenseid.dbverdict import refused
from licenseid.errors import LicenseIdError, fold, shown


def get_default_db_path() -> str:
    """Return the default path for the licence database.

    A refusal names ``db_path`` of :class:`licenseid.LicenseDetector`, the
    parameter that takes another path (``licenseid.detect()`` has none).

    Public: ``from licenseid import get_default_db_path``. The file need not
    exist yet.

    Raises :class:`licenseid.errors.DatabaseNotReadyError` (exit 2, not 1,
    which means "no") when the account has no home directory: Windows ignores
    ``HOME``, and a service or a container user may have no ``USERPROFILE``
    or passwd entry either. An empty ``USERPROFILE`` or ``HOME`` makes
    ``Path.home()`` relative (the current directory), or on Python 3.10 the
    root directory ``/`` (an empty ``HOME``): that is no home either.
    """
    return default_db_path("db_path to LicenseDetector")


def default_db_path(option: str) -> str:
    """:func:`get_default_db_path` for a caller whose own way to name
    another path is *option*, which the refusal names after ``pass``:
    ``--db`` for the CLI, ``db`` for ``resolve()``."""
    home = None if _home_variable_is_blank() else _home()
    if home is None or not home.is_absolute():
        raise refused("not found", "no home directory", f"; pass {option}")
    return str(home / ".local" / "share" / "licenseid" / "licenses.db")


def _home() -> Path:
    """The home directory, relative when the account has none."""
    try:
        return Path.home()
    except RuntimeError:
        return Path()


def _home_variable_is_blank() -> bool:
    """Whether the variable ``Path.home()`` reads here is set to nothing.

    Python 3.10 turns an empty ``HOME`` into ``/``, which is absolute, so the
    relative-home test alone would put the database in ``/.local``. Windows
    reads ``USERPROFILE`` and ignores ``HOME``. An unset variable is not
    blank: ``Path.home()`` then asks the passwd database.
    """
    name = "USERPROFILE" if sys.platform == "win32" else "HOME"
    value = os.environ.get(name)
    return value is not None and not value.strip()


def make_default_dir(db_path: str) -> None:
    """Create the directory of the default database *db_path*.

    Raises :class:`licenseid.errors.LicenseIdError`
    (``directory: write failed: <dir>: <reason>; pass --db``) when it cannot
    be made: an unwritable home, or a file where a directory should be.
    """
    directory = Path(db_path).parent
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise LicenseIdError(
            f"directory: write failed: {shown(str(directory))}: "
            f"{fold(exc.strerror or type(exc).__name__)}; pass --db"
        ) from exc
