---
Created: 2026-11-09
Last-Modified: 2026-12-24
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Development

How to work on `licenseid`. The rules of the project (style, output
format, testing, pull requests) are in [AGENTS.md](../AGENTS.md).

## Setting up

From the root of the repository, install the package with its development
tools (tests, linters, type checkers) into a virtual environment:
`python -m pip install -e . --group dev` (pip 25.1 or later), or the group
`test` for the tests alone.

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

Run benchmarks and accuracy tests (expensive; CI runs the benchmarks
weekly, and a check of the must-have licences when the matching code
changes):

```bash
pytest --run-benchmark
```

## Checking the docs

The user docs (`README.md` and `docs/`) are tested against the code: each
option, field and number a page states, its links, and the examples that
show a result. After a change to a page, run
`pytest tests/test_docs_*.py tests/test_lists_page.py
tests/test_resolver_shapes.py` and the Markdown linter, `npx
markdownlint-cli2 "**/*.md"`; CI runs both. `mkdocs build
--strict` (group `docs`) builds the site as CI publishes it.

[lists.md](lists.md) is generated: change the code, then write the page
again with `python -m tools.lists_page`.
