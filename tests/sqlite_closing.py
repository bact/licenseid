# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Open a SQLite file in a test and close it.

``with sqlite3.connect(path) as conn:`` only commits or rolls back: the
connection stays open until the garbage collector finds it, and Python 3.13
and later warn ``unclosed database`` (roadmap item 90; ``filterwarnings`` in
``pyproject.toml`` makes that an error).
"""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from typing import Any


@contextmanager
def committing(*args: Any, **kwargs: Any) -> Iterator[sqlite3.Connection]:
    """Yield ``sqlite3.connect(*args, **kwargs)``; commit on success, roll
    back on an exception, and always close."""
    conn = sqlite3.connect(*args, **kwargs)
    with closing(conn), conn:
        yield conn
