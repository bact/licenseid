# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Count how often a licence file repeats in the wheels of PyPI projects.

Two steps, run as ``python -m tools.pypi_licence_files``:

``fetch``
    Reads the ``top-pypi-packages`` list, picks one wheel of the latest
    release of each project (:func:`pick_wheel`) and reads its licence files
    by HTTP range. A file is kept once, under its SHA-256. Network.

``count``
    Prints how many licence files repeat one seen before, by bytes and by
    looser keys, and with ``--time`` what ``detect()`` takes on them. No
    network; ``--time`` needs the licence database.

Standard library and ``licenseid`` only. See ``README.md`` here.
"""

import argparse
import collections
import concurrent.futures
import functools
import hashlib
import json
import lzma
import statistics
import sys
import zipfile
import zlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

from licenseid.errors import LicenseIdError
from tools.pypi_licence_files.count import (
    Call,
    Project,
    calls_of,
    folded,
    once_a_family,
    repeats,
    saving,
    seconds_of,
    without_copyright,
)
from tools.pypi_licence_files.wheel import ReplyError, get, licence_files
from tools.pypi_licence_sample.__main__ import (
    PYPI_URL,
    THREADS,
    TOP_URL,
    SampleError,
    read_projects,
)

#: What a reply that is not the one expected, or a broken or encrypted zip,
#: raises: the project is recorded as failed, and the run goes on.
_BAD_REPLY: Final = (
    ReplyError,
    ValueError,
    KeyError,
    TypeError,
    RuntimeError,
    EOFError,
    zipfile.BadZipFile,
    zlib.error,
    lzma.LZMAError,
)
#: In the folder of a sample: a line for each project, and the files.
PROJECTS: Final = "projects.jsonl"
FILES: Final = "files"


def pick_wheel(files: Sequence[dict[str, Any]]) -> dict[str, Any] | None:
    """The wheel to read of a release's *files*: the smallest one for any
    platform, else the smallest; a yanked one is no choice."""
    wheels = [
        f for f in files if f["packagetype"] == "bdist_wheel" and not f.get("yanked")
    ]
    return min(
        wheels,
        key=lambda f: (not f["filename"].endswith("-none-any.whl"), f["size"]),
        default=None,
    )


def read_project(row: dict[str, Any], out: Path) -> Project:
    """The licence files of the wheel of one project of the list, each
    written to *out*; or its ``error``."""
    project: Project = {"name": row["project"], "downloads": row["download_count"]}
    try:
        status, body = get(PYPI_URL.format(name=row["project"]))
        if status != 200:
            return {**project, "error": f"HTTP {status}"}
        release = json.loads(body)
        project["version"] = release["info"]["version"]
        wheel = pick_wheel(release["urls"])
        if wheel is None:
            return project
        project["wheel"] = wheel["url"]
        found = _read_wheel(wheel)
    except _BAD_REPLY as exc:
        return {**project, "error": f"{type(exc).__name__}: {exc}"}
    project["files"] = [{"path": path, **_keep(data, out)} for path, data in found]
    return project


def _read_wheel(wheel: dict[str, Any]) -> list[tuple[str, bytes | None]]:
    """The licence files of *wheel*. An ``OSError`` here is a broken stream
    in the zip; one of :func:`_keep` (a full disk) ends the run."""
    try:
        return list(licence_files(wheel["url"], wheel["size"]))
    except OSError as exc:
        raise ReplyError(f"{type(exc).__name__}: {exc}") from exc


def _keep(data: bytes | None, out: Path) -> dict[str, Any]:
    if data is None:
        return {"error": "too large"}
    sha = hashlib.sha256(data).hexdigest()
    (out / sha).write_bytes(data)
    return {"sha256": sha, "bytes": len(data)}


def fetch(count: int, out: Path) -> None:
    """Write the licence files of the *count* most downloaded projects."""
    status, body = get(TOP_URL)
    if status != 200:
        raise ReplyError(f"{TOP_URL}: HTTP {status}")
    try:
        top = json.loads(body)
        rows = top["rows"][:count]
    except (ValueError, KeyError, TypeError) as exc:
        raise ReplyError(f"{TOP_URL}: not the list: {exc!r}") from exc
    (out / FILES).mkdir(parents=True, exist_ok=True)
    read = functools.partial(read_project, out=out / FILES)
    with (
        concurrent.futures.ThreadPoolExecutor(THREADS) as pool,
        (out / PROJECTS).open("w", encoding="utf-8") as handle,
    ):
        for done, project in enumerate(pool.map(read, rows), 1):
            project["list_updated"] = top.get("last_update")
            handle.write(json.dumps(project) + "\n")
            if done % 500 == 0:
                print(f"{done} of {len(rows)}", file=sys.stderr, flush=True)


def _projects_lines(projects: Sequence[Project]) -> list[str]:
    ways = collections.Counter(
        "failed"
        if "error" in p
        else "no wheel"
        if "wheel" not in p
        else "with a licence file"
        if p["files"]
        else "a wheel without one"
        for p in projects
    )
    return [f"projects: {len(projects):,}"] + [
        f"  {way}: {n:,}" for way, n in ways.most_common()
    ]


def _count_lines(calls: Sequence[Call], files: Path) -> list[str]:
    data = {sha: (files / sha).read_bytes() for sha in {sha for _, sha in calls}}
    seen = collections.Counter(sha for _, sha in calls)
    once = sum(n == 1 for n in seen.values())
    by_space = {sha: folded(d) for sha, d in data.items()}
    by_text = {sha: without_copyright(d) for sha, d in data.items()}
    return [
        f"licence files: {len(calls):,}, distinct: {len(data):,}, seen once: {once:,}",
        "calls that repeat a file seen before:",
        f"  same bytes: {repeats(calls)}",
        f"  white space folded: {repeats(calls, by_space)}",
        f"  and no copyright lines: {repeats(calls, by_text)}",
        f"  same bytes, once a family: {repeats(once_a_family(calls))}",
        "most repeated:",
        *(
            f"  {n:,} times: {sha[:12]}, {len(data[sha]):,} bytes"
            for sha, n in seen.most_common(5)
        ),
    ]


def _detect(db_path: Path | None) -> Callable[[bytes], object]:
    """``detect()`` of one loaded detector on a file's bytes, its warnings
    dropped."""
    # pylint: disable=import-outside-toplevel
    import warnings

    from licenseid import LicenseDetector, LicenseIdWarning
    from licenseid.textinput import decode_input

    detector = LicenseDetector(db_path)
    detector.detect("Permission to use, copy and modify it is granted to any user.")

    def detect(data: bytes) -> object:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", LicenseIdWarning)
            return detector.detect(decode_input(data, "sample"))

    return detect


def _time_lines(calls: Sequence[Call], files: Path, db_path: Path | None) -> list[str]:
    shas = [sha for _, sha in calls]
    seconds = seconds_of(shas, lambda s: (files / s).read_bytes(), _detect(db_path))
    if len(seconds) < 2:
        return ["detect(): too few files to time"]
    tenth = statistics.quantiles(seconds.values(), n=10)[-1]
    middle = statistics.median(seconds.values())
    lines = [
        f"detect() of a file: median {middle:.3f} s, 90th percentile {tenth:.3f} s"
    ]
    for name, some in (("all", calls), ("once a family", once_a_family(calls))):
        count, total, saved = saving(some, seconds)
        lines.append(
            f"  {name}: {count:,} calls, {total:.0f} s; an answer kept by the"
            f" bytes saves {saved:.0f} s ({saved / total:.1%})"
        )
    return lines


def count_sample(sample: Path, timed: bool, db_path: Path | None) -> None:
    """Print the numbers of the sample in the folder *sample*."""
    projects = read_projects(sample / PROJECTS)
    calls = calls_of(projects)
    lines = _projects_lines(projects) + _count_lines(calls, sample / FILES)
    if timed:
        lines += _time_lines(calls, sample / FILES, db_path)
    print("\n".join(lines))


def main(argv: Sequence[str] | None = None) -> int:
    """Run ``fetch`` or ``count``."""
    parser = argparse.ArgumentParser(prog="python -m tools.pypi_licence_files")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser = commands.add_parser("fetch", help="download the licence files")
    fetch_parser.add_argument("--count", type=int, default=5000)
    fetch_parser.add_argument("--out", type=Path, required=True, help="a folder")
    count_parser = commands.add_parser("count", help="count the files that repeat")
    count_parser.add_argument("sample", type=Path, help="the folder of a fetch")
    count_parser.add_argument("--time", action="store_true", help="time detect() too")
    count_parser.add_argument("--db", type=Path, help="database (default: cache)")
    args = parser.parse_args(argv)
    try:
        if args.command == "fetch":
            fetch(args.count, args.out)
        else:
            count_sample(args.sample, args.time, args.db)
    except (SampleError, ReplyError, LicenseIdError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
