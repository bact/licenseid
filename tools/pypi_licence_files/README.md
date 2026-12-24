---
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Licence files of PyPI wheels

Counts how often a licence file repeats, byte for byte, in the wheels of the
most downloaded PyPI projects, and what `detect()` takes on those files.

## Why it exists

A process that reads many packages meets the same licence file again and
again. `LicenseDetector(keep_answers=N)` was built on these numbers (roadmap
item 76); the findings are in `working-docs/paper-notes/results-0-10.md`
("how often a licence file repeats"). The files are also a sample of real
inputs for a change to the matching.

## How to run it

```shell
# 1. Download the licence files (network, about ten minutes for 5,000).
python -m tools.pypi_licence_files fetch --count 5000 --out sample

# 2. Count (no network). --time also runs detect() once on each distinct
#    file; it needs the licence database (licenseid update).
python -m tools.pypi_licence_files count sample --time
```

The folder holds `projects.jsonl`, one line for each project in download
order, and `files/`, each distinct file under its SHA-256. The files are other
people's: keep the folder out of the repository.

## What is counted

- **The wheel.** Of the project's latest release, the smallest
  `none-any` wheel, else the smallest wheel; no yanked one, no sdist. It is
  read by HTTP range: the zip's directory and the licence files only.
- **A licence file.** In the root `*.dist-info/`, in any case: all under
  `licenses/`, and `LICENSE*`, `LICENCE*`, `UNLICENSE*`, `UNLICENCE*`,
  `COPYING*`, `NOTICE*` and `COPYRIGHT*` beside it. One over 2 MiB is
  recorded and not read.
- **A repeat.** Each file after the first one with the same bytes; then with
  white space folded; then also without the lines that name a copyright.
- **Once a family.** A file counted once for one publisher's packages:
  `types-*`, `mypy-boto3-*` with `boto3-stubs*`, else the projects whose name
  starts with the same word.
- **The time.** One `detect()` a distinct file, of one detector kept loaded.
  The saving is the time of the repeats. A binary file is left out.

A project that could not be read has an `error` and counts as failed. Run
`fetch` again for a whole new sample; PyPI changes, so numbers of two days
differ.

Standard library and `licenseid` only.
