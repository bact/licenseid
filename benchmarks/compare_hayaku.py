# SPDX-FileCopyrightText: 2026 Art
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Time licenseid and the Hayaku scanner on one directory of text files.

licenseid runs in this process, one ``detect()`` call per file. Hayaku
(https://github.com/hayaku-labs/hayaku) runs as a subprocess and its wall
time includes loading its rules. Files named ``<SPDX-ID>.txt`` also give a
top-answer check for licenseid. Setup and caveats:
``working-docs/paper-notes/results-hayaku-speed.md``.
"""

import argparse
import statistics
import subprocess  # nosec B404
import sys
import tempfile
import time
import warnings
from pathlib import Path

import licenseid


def time_licenseid(files: list[Path]) -> None:
    """Print per-file timing, and accuracy when names are SPDX IDs."""
    warnings.simplefilter("ignore")
    licenseid.detect("MIT License permission is hereby granted, free of charge")
    seconds: list[float] = []
    correct = 0
    for path in files:
        start = time.perf_counter()
        try:
            found = licenseid.detect(file_path=path)
        except licenseid.LicenseIdError:
            found = []
        seconds.append(time.perf_counter() - start)
        expected = path.stem
        got = found[0]["expression"] if found else None
        if got in (expected, f"{expected}-only", f"{expected}-or-later"):
            correct += 1
    total = sum(seconds)
    ordered = sorted(seconds)
    print(
        f"licenseid: files={len(files)} total={total:.2f}s "
        f"mean={total / len(files) * 1000:.1f}ms "
        f"median={statistics.median(ordered) * 1000:.1f}ms "
        f"p95={ordered[int(len(ordered) * 0.95)] * 1000:.1f}ms "
        f"top_answer_matches_name={correct}"
    )


def time_hayaku(corpus: Path, args: argparse.Namespace, jobs: int) -> None:
    """Print the wall time of one ``license-scan`` run."""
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


def main() -> int:
    """Run the comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path, help="directory of text files")
    parser.add_argument("--hayaku-dir", type=Path, help="Hayaku checkout")
    parser.add_argument("--hayaku-python", default=sys.executable)
    parser.add_argument("--rules", type=Path, help="compiled licence rules")
    parser.add_argument("--misc", type=Path, help="compiled misc rules")
    parser.add_argument("--jobs", type=int, nargs="*", default=[1, 4])
    args = parser.parse_args()
    files = sorted(p for p in args.corpus.rglob("*") if p.is_file())
    if not files:
        print("ERROR: input: empty: no files in corpus", file=sys.stderr)
        return 2
    time_licenseid(files)
    if args.hayaku_dir and args.rules and args.misc:
        for jobs in args.jobs:
            time_hayaku(args.corpus, args, jobs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
