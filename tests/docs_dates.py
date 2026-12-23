# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""When git last changed a page, for the ``Last-Modified`` check of
``test_docs_status`` (roadmap item 57).

A commit that changes only a page's ``Last-Modified`` line is no change of
the page: it dates the page to an earlier change. A merge is none either:
its changes are those of the commits it brings.

A commit is dated at UTC-12, the earliest local date its author can have
written: an author ahead of UTC writes a later date, never an earlier one."""

import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Final

_DATE_LINE: Final = "Last-Modified:"
_EARLIEST_ZONE: Final = timezone(timedelta(hours=-12))


def _git(root: Path, *args: str) -> str | None:
    """The output of ``git -C root args``, or None where git fails."""
    git = shutil.which("git")
    if git is None:
        return None
    done = subprocess.run(
        [git, "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return done.stdout if done.returncode == 0 else None


def has_history(root: Path) -> bool:
    """True where *root* is a git work tree with its whole history: a
    shallow clone (``actions/checkout`` by default) shows every page as
    changed by its first commit."""
    return _git(root, "rev-parse", "--is-shallow-repository") == "false\n"


def _changes_more_than_its_date(root: Path, commit: str, page: str) -> bool:
    diff = _git(root, "show", "--format=", "--unified=0", commit, "--", page)
    if diff is None:
        return True
    return any(
        line[:1] in "+-" and not line[1:].startswith(_DATE_LINE)
        for line in diff.splitlines()
        if not line.startswith(("+++ ", "--- "))
    )


def last_change(root: Path, page: str) -> str | None:
    """The author date (``YYYY-MM-DD`` at UTC-12) of the last commit that
    changed *page* (a path from *root*) in more than its ``Last-Modified``
    line; None for a page git does not hold."""
    log = _git(root, "log", "--no-merges", "--format=%H %aI", "--", page)
    for line in (log or "").splitlines():
        commit, instant = line.split()
        if _changes_more_than_its_date(root, commit, page):
            when = datetime.fromisoformat(instant).astimezone(_EARLIEST_ZONE)
            return when.date().isoformat()
    return None
