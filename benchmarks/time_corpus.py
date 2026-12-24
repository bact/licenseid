# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Time the installed licenseid on a directory of files.

One ``detect()`` call per file, in this process or in a pool of spawned
workers. The wall time includes starting the workers and loading the detector
in each. It measures speed only: outcomes are counted, not judged.

The files may be anything (binary, empty, huge): a file that licenseid refuses
is counted and its time kept. How to get the corpus of the speed line in
``README.md``: ``benchmarks/README.md``.
"""

import argparse
import multiprocessing
import os
import platform
import random
import statistics
import sys
import time
import warnings
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import licenseid


class Timed(NamedTuple):
    """What one file took and how it ended."""

    seconds: float
    outcome: str
    size: int


def _warm() -> None:
    """Load the detector in a worker before its first file."""
    warnings.simplefilter("ignore")
    licenseid.detect("MIT License permission is hereby granted, free of charge")


def _time_file(path: Path) -> Timed:
    """Detect one file. An error that is not a refusal stops the run."""
    start = time.perf_counter()
    try:
        outcome = "answer" if licenseid.detect(file_path=path) else "no answer"
    except licenseid.LicenseIdError:
        outcome = "refused"
    return Timed(time.perf_counter() - start, outcome, path.stat().st_size)


def _run(files: list[Path], jobs: int) -> tuple[float, list[Timed]]:
    """Return the wall time of one pass over the files, and each file's result."""
    start = time.perf_counter()
    if jobs == 1:
        _warm()
        results = [_time_file(path) for path in files]
    else:
        context = multiprocessing.get_context("spawn")
        with context.Pool(jobs, initializer=_warm) as pool:
            results = pool.map(_time_file, files, chunksize=8)
    return time.perf_counter() - start, results


def _report(jobs: int, wall: float, results: list[Timed]) -> None:
    """Print one pass on one line."""
    ordered = sorted(result.seconds for result in results)
    outcomes = Counter(result.outcome for result in results)
    slowest = max(results)
    print(
        f"jobs={jobs} wall={wall:.2f}s "
        f"median_file={statistics.median(ordered) * 1000:.1f}ms "
        f"p95_file={ordered[int(len(ordered) * 0.95)] * 1000:.1f}ms "
        f"slowest_file={slowest.seconds:.2f}s ({slowest.size} bytes) "
        f"outcomes={dict(sorted(outcomes.items()))}",
        flush=True,
    )


def _files(corpus: Path, sample: int | None, seed: int) -> list[Path]:
    """Return the files of the corpus, or a repeatable random sample of them."""
    files = sorted(path for path in corpus.rglob("*") if path.is_file())
    if sample is not None and sample < len(files):
        files = sorted(random.Random(seed).sample(files, sample))  # nosec B311
    return files


def _positive(text: str) -> int:
    """Read an option that must be 1 or more."""
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main() -> int:
    """Run the timing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path, help="directory of files")
    parser.add_argument("--jobs", type=_positive, nargs="+", default=[1, 4])
    parser.add_argument("--repeat", type=_positive, default=3, help="runs per setting")
    parser.add_argument("--sample", type=_positive, help="time N random files only")
    parser.add_argument("--seed", type=int, default=0, help="seed of --sample")
    args = parser.parse_args()
    files = _files(args.corpus, args.sample, args.seed)
    if not files:
        print("ERROR: input: empty: no files in corpus", file=sys.stderr)
        return 2
    print(
        f"licenseid {licenseid.__version__} ({licenseid.__file__})\n"
        f"Python {platform.python_version()}, {platform.platform()}, "
        f"{os.cpu_count()} CPUs\n"
        f"{len(files)} files, {sum(path.stat().st_size for path in files)} bytes",
        flush=True,
    )
    walls: dict[int, list[float]] = {jobs: [] for jobs in args.jobs}
    for _ in range(args.repeat):
        # Settings alternate, so a slow spell of the machine hits them alike.
        for jobs, times in walls.items():
            wall, results = _run(files, jobs)
            times.append(wall)
            _report(jobs, wall, results)
    print(f"\nwall time of {args.repeat} runs")
    for jobs, times in walls.items():
        print(
            f"jobs={jobs}: median {statistics.median(times):.2f}s "
            f"(min {min(times):.2f}s, max {max(times):.2f}s)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
