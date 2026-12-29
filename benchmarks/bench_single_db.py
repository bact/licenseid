# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Database for ``bench_single.py``: built by the ``update`` of the source tree
under test, from a file of the SPDX License List in the licenseid cache.

Import only after the source tree under test is on ``sys.path``.
"""

import contextlib
import json
import os
import re
import shutil
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final, NoReturn, cast
from unittest import mock

from licenseid.database import LicenseDatabase
from licenseid.errors import LicenseIdError

if TYPE_CHECKING:
    from licenseid.types import UpdateSource

CACHE: Final = Path(".local/share/licenseid")
#: The List files ``update`` caches: its source, and how the file is named.
LIST_FILES: Final = (
    ("compact", re.compile(r"spdx-bundle-v(\d[\w.]*)\.json\.gz")),
    ("upstream", re.compile(r"spdx-data-v(\d[\w.]*)\.tar\.gz")),
)
_DEAD_PROXY: Final = "http://127.0.0.1:9"
#: With them no request leaves the machine; ``no_proxy`` would let one out.
_OFFLINE: Final = {
    **dict.fromkeys(("http_proxy", "https_proxy", "all_proxy"), _DEAD_PROXY),
    **dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"), _DEAD_PROXY),
    "no_proxy": "",
    "NO_PROXY": "",
}


def _fail(message: str) -> NoReturn:
    """Print *message* as the JSON result and exit 1."""
    print(json.dumps({"error": message}))
    sys.exit(1)


def source_of(path: Path) -> tuple[str, str] | None:
    """The source of ``update`` that reads *path*, and its List version."""
    for source, pattern in LIST_FILES:
        if match := pattern.fullmatch(path.name):
            return source, match.group(1)
    return None


def version_key(path: Path) -> tuple[tuple[int, ...], bool]:
    """Sort key: the List version as numbers, then the compact file."""
    source, version = source_of(path) or ("", "")
    numbers = tuple(int(part) for part in re.findall(r"\d+", version))
    return numbers, source == "compact"


def find_list_file(cache: Path) -> Path:
    """Return the newest List file in *cache*, or exit 1."""
    found = [p for p in cache.glob("spdx-*") if source_of(p)] if cache.is_dir() else []
    if not found:
        _fail(
            "No SPDX License List in ~/.local/share/licenseid/."
            " Run 'licenseid update' or pass --list-file PATH."
        )
    return max(found, key=version_key)


def build_database(list_file: Path, folder: Path) -> str:
    """Build a database in the empty *folder* from a copy of *list_file*, with
    no download (a dead proxy), and return its path."""
    named = source_of(list_file)
    if named is None:
        _fail(f"Not a List file of the licenseid cache: {list_file.name}")
    if not list_file.is_file():
        _fail(f"No such file: {list_file}")
    source, version = named
    shutil.copy2(list_file, folder)
    popularity = list_file.with_name("popularity.csv")
    if popularity.is_file():
        shutil.copy2(popularity, folder)
    path = str(folder / "licenses.db")
    with mock.patch.dict(os.environ, _OFFLINE):
        try:
            LicenseDatabase(path).update_from_remote(
                version=version, source=cast("UpdateSource", source)
            )
        except LicenseIdError as e:
            _fail(f"{list_file.name} gives no database: {e}")
    return path


def licence_ids(db_path: str) -> frozenset[str]:
    """The licence IDs in the database."""
    with contextlib.closing(
        sqlite3.connect(f"{Path(db_path).as_uri()}?mode=ro", uri=True)
    ) as conn:
        rows = conn.execute("SELECT license_id FROM licenses")
        return frozenset(row[0] for row in rows)
