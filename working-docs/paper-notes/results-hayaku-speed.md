---
Created: 2026-12-20
Last-Modified: 2026-12-20
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Speed against the Hayaku scanner

One measurement of licenseid (0.10.3 working tree) against Hayaku
(<https://github.com/hayaku-labs/hayaku>, commit of 2026-11-29). One 4-core
container, warm caches: an indication, not a benchmark. Script:
`benchmarks/compare_hayaku.py`.

## What each tool does

- Hayaku scans a tree with YARA-X rules built from ScanCode's licence rules
  (strict matches on word sequences) and reports every match with its lines.
- licenseid gives one answer for one input, only when it is confident.

The tasks differ, so the times are not a ranking.

## Setup

- ScanCode Toolkit data at `3c4fddd0e14f9a21a0400683bfa8ae2a9b96da03`;
  rules built with `generate_yara_rules.py -s 40 -t 0` (41 MB, 31 s).
- yara-x 1.25.0, Python 3.13, `licenseid update` (SPDX 3.29.0).
- Hayaku at its HEAD fails in the misc-rules step (copyright, email, URL
  extraction) with yara-x 1.25.0, 1.8.1 and 0.15.0: it iterates a
  `ScanResults` object and reads `Rule.strings`, which are not in these
  versions. When the worker crashed, the parent waited for ever (no output
  after 13 minutes, 0 per cent CPU).
- So the runs use a one-line patch in a scratch copy
  (`misc_scanner.scan(...).matching_rules`) and a misc rule that never
  matches. Hayaku's times leave out copyright, email and URL extraction.

## Results

Median wall time of three runs, Hayaku and licenseid alternating, jobs 1, 2
and 4. licenseid ran as a pool of spawned processes (one `detect()` loop per
worker); its wall time includes starting the workers and loading the detector
in each. Hayaku's includes loading its rules.

| Corpus | Jobs | Hayaku | licenseid |
| --- | --- | --- | --- |
| 555 licence texts, 5.2 MB | 1 | 24.4 s | 21.4 s |
| | 2 | 13.0 s | 10.2 s |
| | 4 | 8.1 s | 5.2 s |
| 502 text files of packages, 6.2 MB | 1 | 9.7 s | 10.0 s |
| | 2 | 6.8 s | 6.0 s |
| | 4 | 5.1 s | 3.0 s |

- licenseid scales close to linearly with processes (21.4, 10.2, 5.2 s). The
  database is read only and each worker has its own connection, so workers
  do not wait for each other.
- Hayaku scales less on these inputs (24.4, 13.0, 8.1 s).
- One file, cold start: Hayaku about 2.7 s (rule load), the licenseid CLI
  about 0.19 s.
- An earlier set of single runs (one job, quiet machine) gave 17.2 s
  (Hayaku) and 15.6 s (licenseid) on the texts. Absolute times move by a
  third between sessions; the order did not change at equal jobs.
- That earlier set compared Hayaku at 4 jobs with licenseid at 1 and so
  showed Hayaku faster. The difference was the job count, not the tool.

## Accuracy, for context

- 555 SPDX texts (`tests/fixtures/license-text-long`, file named by ID):
  licenseid's top answer is the ID or its `-only`/`-or-later` twin for 525.
  Hayaku's output holds the ID or a twin among its detections for 477, and
  has no detection for 18. Hayaku's check is the looser one, and it reports
  ScanCode IDs (`LicenseRef-scancode-*`) too.
- 471 unique package files: Hayaku reports a licence in 397, licenseid an
  answer for 47 of 502. Short references count for Hayaku; licenseid
  refuses a doubtful guess.

## Threats to validity

- Three runs per cell, no A/A twin; spread between runs up to 15 per cent.
- Hayaku patched and without its misc rules (above).
- Four cores; 8 workers or more not measured.
- Spawned workers load the detector once each. A pool that reuses its
  workers across calls would not pay that again.
- The package corpus has no ground truth.

## Open

SBOM-MinBench (`bact/sbomminbench`) holds declared licence values and
expected answers, not file trees. A like-for-like test needs the package
archives of its PyPI and npm entries.
