# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The keep-alive connection of an in-memory database (roadmap item 90).

``LicenseDatabase`` holds one open connection to a ``:memory:`` or
``mode=memory`` database, so the database outlives its queries. It was left to
the garbage collector, which on Python 3.13 and later warns ``unclosed
database``; it is closed with the handle now.
"""

import gc
import sqlite3
import threading
import warnings
from pathlib import Path

import pytest

from licenseid import LicenseDatabase

URI = "file:keep_alive_item_90?mode=memory&cache=shared"


def test_the_keep_alive_connection_closes_with_its_handle() -> None:
    """Dropping the handle closes the connection it kept."""
    db = LicenseDatabase(URI)
    keep_alive = db._keep_alive  # pylint: disable=protected-access
    assert keep_alive is not None
    keep_alive.execute("SELECT 1")  # open while the handle lives
    del db
    gc.collect()
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        keep_alive.execute("SELECT 1")


def test_a_dropped_memory_handle_leaves_nothing_for_the_collector() -> None:
    """No ``ResourceWarning`` when the handle is collected."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        LicenseDatabase(URI)
        gc.collect()
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


def test_a_handle_made_in_another_thread_closes_in_this_one() -> None:
    """A handle made in a worker thread and dropped here closes its
    connection: one tied to its thread could not be closed here."""
    made: list[LicenseDatabase] = []
    worker = threading.Thread(target=lambda: made.append(LicenseDatabase(URI)))
    worker.start()
    worker.join()
    keep_alive = made[0]._keep_alive  # pylint: disable=protected-access
    assert keep_alive is not None
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        made.clear()
        gc.collect()
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        keep_alive.execute("SELECT 1")
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


def test_a_file_database_has_no_keep_alive_connection(tmp_path: Path) -> None:
    """Only an in-memory database needs the connection."""
    db = LicenseDatabase(str(tmp_path / "licenses.db"))
    assert db._keep_alive is None  # pylint: disable=protected-access
