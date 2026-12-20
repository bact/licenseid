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
(<https://github.com/hayaku-labs/hayaku>, commit of 2026-11-29). Single runs
on one 4-core container, warm caches: an indication, not a benchmark. Script:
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

| Corpus | Hayaku, 4 jobs | Hayaku, 1 job | licenseid, in process |
| --- | --- | --- | --- |
| 555 licence texts, 5.2 MB | 6.2 s | 17.2 s | 15.6 s (median 14 ms, p95 88 ms) |
| 502 text files of installed packages, 6.2 MB | 3.9 s | 7.3 s | 8.6 s (median 7.5 ms) |
| One file, cold start | about 2.7 s | | about 0.19 s (CLI) |

Hayaku's cold start is its rule load. licenseid ran in one process.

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

- One run, no repeats, no A/A twin.
- Hayaku patched and without its misc rules (above).
- licenseid not parallel; Hayaku's `-j` is.
- The package corpus has no ground truth.

## Open

SBOM-MinBench (`bact/sbomminbench`) holds declared licence values and
expected answers, not file trees. A like-for-like test needs the package
archives of its PyPI and npm entries.
