# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The numbers of a sample of licence files: how many calls of ``detect()``
meet a file seen before, and what keeping answers would save."""

import collections
import hashlib
import re
import time
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final, NamedTuple

Project = dict[str, Any]
#: A project's name and the SHA-256 of one of its licence files.
Call = tuple[str, str]

_COPYRIGHT: Final = re.compile(rb"copyright|\(c\)|\xc2\xa9", re.IGNORECASE)
#: Name starts that are one publisher's many packages, by the family.
_FAMILIES: Final = {
    "types-": "types",
    "mypy-boto3-": "boto3-stubs",
    "boto3-stubs": "boto3-stubs",
}


class Repeats(NamedTuple):
    """The calls of one pass over the files, and those that repeat one."""

    calls: int
    repeated: int

    def __str__(self) -> str:
        share = self.repeated / self.calls if self.calls else 0.0
        return f"{self.repeated:,} of {self.calls:,} ({share:.1%})"


def calls_of(projects: Iterable[Project]) -> list[Call]:
    """One call for each licence file of each project, in order."""
    return [
        (project["name"], file["sha256"])
        for project in projects
        for file in project.get("files", ())
        if "sha256" in file
    ]


def repeats(calls: Iterable[Call], key: Mapping[str, str] | None = None) -> Repeats:
    """How many of *calls* have a file seen before, files being the same when
    *key* of them is (their bytes, with none)."""
    seen = [sha if key is None else key[sha] for _, sha in calls]
    return Repeats(len(seen), len(seen) - len(set(seen)))


def folded(data: bytes) -> str:
    """A key of *data* with each run of white space as one space."""
    return hashlib.sha256(b" ".join(data.split())).hexdigest()


def without_copyright(data: bytes) -> str:
    """:func:`folded` of *data* without its lines that name a copyright."""
    lines = data.splitlines()
    return folded(b"\n".join(n for n in lines if not _COPYRIGHT.search(n)))


def family(name: str) -> str:
    """The packages *name* is published with: a known family, else the
    first word of the name."""
    name = re.sub(r"[-_.]+", "-", name).lower()
    known = (of for start, of in _FAMILIES.items() if name.startswith(start))
    return next(known, name.split("-", 1)[0])


def once_a_family(calls: Iterable[Call]) -> list[Call]:
    """*calls* with a file counted once in each :func:`family`."""
    return list(dict.fromkeys((family(name), sha) for name, sha in calls))


def seconds_of(
    shas: Iterable[str],
    read: Callable[[str], bytes],
    detect: Callable[[bytes], object],
) -> dict[str, float]:
    """The time of one *detect* of each distinct file. A binary file (one
    with a NUL) has none: ``detect()`` refuses it."""
    seconds = {}
    for sha in dict.fromkeys(shas):
        data = read(sha)
        if b"\0" not in data:
            start = time.perf_counter()
            detect(data)
            seconds[sha] = time.perf_counter() - start
    return seconds


def saving(
    calls: Iterable[Call], seconds: Mapping[str, float]
) -> tuple[int, float, float]:
    """The calls timed, the time of them all, and the part of it that repeats
    a file: what an answer kept by the bytes would save."""
    count = collections.Counter(sha for _, sha in calls if sha in seconds)
    total = sum(seconds[sha] * n for sha, n in count.items())
    return count.total(), total, total - sum(seconds[sha] for sha in count)
