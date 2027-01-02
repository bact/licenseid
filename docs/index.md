---
Created: 2026-12-02
Last-Modified: 2027-01-01
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# LicenseID

A portable SPDX licence identification tool with a command line interface
and a Python API. No database daemon or server needed.

It finds the licence in a file, a licence text or a source file's
`SPDX-License-Identifier` tag, and reads a declared value (a `license` field,
a trove classifier) as an SPDX expression, or refuses: it never guesses.

```bash
pipx install licenseid
licenseid update
licenseid resolve "GPLv2 or later"
```

## Where to go

- [Which one to use](which-to-use.md): `detect`, `resolve`, `compare` or a
  check, by what you have and want to know.
- [Installation](installation.md), [how to verify a
  release](installation.md#verify-a-release) and the [command line](cli.md).
- [Output](output.md): the text record, JSON and error lines, and [the
  record of `detect`](detect-record.md), field by field.
- [Python API](python-api.md) and [the options of
  `detect()`](detect-options.md).
- [Compare a text with one licence](compare.md), to see a changed term.
- [What `resolve()` reads](resolve-values.md), [the names and URLs it
  reads](resolve-names.md),
  [its result](resolve.md) and [its reading flow](resolve-flow.md).
- [Expression canonicalisation](expression-canonicalisation.md): the
  order and form of an answer.
- [Lists](lists.md): the aliases, titles, classifiers, URLs and named rules
  `resolve()` reads, generated from the code.
- [How it works](how-it-works.md), and when an input states [a choice of
  licences](choice-statements.md).
- [Development](development.md).

The source is on [GitHub](https://github.com/bact/licenseid) and the package
on [PyPI](https://pypi.org/project/licenseid/).
