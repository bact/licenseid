---
Created: 2026-11-09
Last-Modified: 2026-11-10
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Development

How to work on `licenseid`.

## Running tests

Regular test suite:

```bash
pytest
```

Run it in parallel (about three times faster; needs `pytest-xdist`, which
`uv sync --group test` installs):

```bash
pytest -n auto
```

Run only the files that depend on the operating system, as CI does on
Windows for a pull request (the list is `tests/platform_files.py`; a plain
`pytest` runs every file):

```bash
pytest -m platform
```

To make CI run every test on Windows for a pull request, give it the label
`test-all-os`.

Run benchmarks and accuracy tests (expensive; CI runs them weekly and when
the matching code changes):

```bash
pytest --run-benchmark
```
