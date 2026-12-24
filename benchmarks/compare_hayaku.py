# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Time licenseid and the Hayaku scanner on one directory of text files.

licenseid runs in this process or in a pool of spawned workers, one
``detect()`` call per file. Hayaku
(https://github.com/hayaku-labs/hayaku) runs as a subprocess and its wall
time includes loading its rules. Files named ``<SPDX-ID>.txt`` also give a
top-answer check for licenseid. Setup and caveats:
``working-docs/paper-notes/results-hayaku-speed.md``.
"""

import argparse
import multiprocessing
import statistics
import subprocess  # nosec B404
import sys
import tempfile
import time
import warnings
from pathlib import Path

import licenseid


def _warm() -> None:
    """Load the detector in a worker before its first file."""
    warnings.simplefilter("ignore")
    licenseid.detect("MIT License permission is hereby granted, free of charge")


def _detect_one(path: Path) -> tuple[float, bool]:
    """Return the seconds one file took and whether the answer matches."""
    start = time.perf_counter()
    try:
        found = licenseid.detect(file_path=path)
    except licenseid.LicenseIdError:
        found = []
    seconds = time.perf_counter() - start
    got = found[0]["expression"] if found else None
    expected = path.stem
    return seconds, got in (expected, f"{expected}-only", f"{expected}-or-later")


def time_licenseid(files: list[Path], jobs: int) -> float:
    """Print the timing of one run and return its wall time.

    The wall time includes starting the workers and loading the detector in
    each (spawned processes, as a user's pool would start them).
    """
    start = time.perf_counter()
    if jobs == 1:
        _warm()
        results = [_detect_one(path) for path in files]
    else:
        context = multiprocessing.get_context("spawn")
        with context.Pool(jobs, initializer=_warm) as pool:
            results = pool.map(_detect_one, files, chunksize=8)
    wall = time.perf_counter() - start
    ordered = sorted(seconds for seconds, _ in results)
    print(
        f"licenseid: jobs={jobs} files={len(files)} wall={wall:.2f}s "
        f"median_file={statistics.median(ordered) * 1000:.1f}ms "
        f"p95_file={ordered[int(len(ordered) * 0.95)] * 1000:.1f}ms "
        f"top_answer_matches_name={sum(ok for _, ok in results)}"
    )
    return wall


def time_hayaku(corpus: Path, args: argparse.Namespace, jobs: int) -> float:
    """Print the wall time of one ``license-scan`` run and return it."""
    with tempfile.TemporaryDirectory() as out:
        command = [
            args.hayaku_python,
            str(args.hayaku_dir / "hayaku_scanner.py"),
            "license-scan",
            "-i",
            str(corpus),
            "-r",
            str(args.rules),
            "-m",
            str(args.misc),
            "-j",
            str(jobs),
            "-o",
            out,
            "--purl=pkg:generic/bench@1",
        ]
        start = time.perf_counter()
        subprocess.run(command, check=True, timeout=1800)  # nosec B603
        wall = time.perf_counter() - start
    print(f"hayaku: jobs={jobs} wall={wall:.2f}s")
    return wall


def main() -> int:
    """Run the comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path, help="directory of text files")
    parser.add_argument("--hayaku-dir", type=Path, help="Hayaku checkout")
    parser.add_argument("--hayaku-python", default=sys.executable)
    parser.add_argument("--rules", type=Path, help="compiled licence rules")
    parser.add_argument("--misc", type=Path, help="compiled misc rules")
    parser.add_argument("--jobs", type=int, nargs="*", default=[1, 4])
    parser.add_argument("--repeat", type=int, default=3, help="runs per setting")
    args = parser.parse_args()
    files = sorted(p for p in args.corpus.rglob("*") if p.is_file())
    if not files:
        print("ERROR: input: empty: no files in corpus", file=sys.stderr)
        return 2
    walls: dict[str, list[float]] = {}
    for jobs in args.jobs:
        for _ in range(args.repeat):
            walls.setdefault(f"licenseid jobs={jobs}", []).append(
                time_licenseid(files, jobs)
            )
            if args.hayaku_dir and args.rules and args.misc:
                walls.setdefault(f"hayaku jobs={jobs}", []).append(
                    time_hayaku(args.corpus, args, jobs)
                )
    print("\nmedian wall of", args.repeat, "runs")
    for name, values in sorted(walls.items()):
        print(f"{name}: {statistics.median(values):.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
