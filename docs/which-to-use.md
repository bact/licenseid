---
Created: 2026-12-31
Last-Modified: 2027-01-02
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Which one to use

Start from what you have and what you want to know.

| You have | You want to know | Use | Command line | Python |
| - | - | - | - | - |
| a file or a text | which licence it is, or states | [`detect`](cli.md#detect-a-licence-or-resolve-a-declared-value) | yes | yes |
| a value a package declares | what it means as an SPDX expression | [`resolve`](cli.md#resolve-a-declared-value) | yes | yes |
| a text, and the licence it should be | what was changed in it | [`compare`](compare.md) | no | yes |
| a file or a text | which whole licence texts, exceptions and added clauses it holds | [`texts()`, `exceptions()`, `clauses()`](python-api.md#the-texts-exceptions-and-clauses-an-input-holds) | yes, [`detect -v`](detect-record.md#which-field-to-read) | yes |
| any of the inputs of `detect` | whether its licence is OSI-approved, FSF-libre or on the SPDX List | [`is-osi`, `is-fsf`, `is-spdx`](cli.md#licence-predicates) | yes | yes, as [`is_osi()`](python-api.md#detect-a-licence) and so on |
| a licence, and a vaguer statement (`BSD License`) | whether the licence is of that family | [`in_family()`, `family_of()`](python-api.md#licence-families) | no | yes |

Run `licenseid update` first, once, and again after each upgrade: it builds the
database they read. Only the families, `clauses()` and, installed from PyPI,
`resolve` work without it.

In Python, `detect`, `resolve`, `texts`, `exceptions`, `clauses`, `in_family`
and `family_of` are functions of `licenseid`. `compare()` and `is_osi()`, `is_fsf()`, `is_spdx()` are methods of
`LicenseDetector`.

## `detect` or `resolve`

Ask where the input comes from:

- **A person wrote it to be read** (a `LICENSE` file, a README, the header of a
  source file): use `detect`. It searches the text for the licence nearest to
  it, and gives a score.
- **A tool or a form holds it as the licence** (`license` in `pyproject.toml` or
  `package.json`, a trove classifier, a licence URL): use `resolve`. It reads
  the whole value by rules or refuses it, and says how it was read. There is no
  search and no score.

| Input | `resolve` | `detect` |
| - | - | - |
| `GPLv2 or later` | `GPL-2.0-or-later` | `GPL-2.0-or-later` |
| `MIT/Apache-2.0` | `Apache-2.0 OR MIT` | `Apache-2.0 OR MIT` |
| `Licensed under the MIT License` | no answer: a sentence is no licence value | `MIT` |
| the text of the MIT License | no answer | `MIT` |
| `BSD` (which one?) | no answer | no answer |

`detect` asks `resolve` first, so a declared value gets the same answer from
both. For a declared value `resolve` is still the better choice: it starts
faster, and gives the steps and the reason for a refusal. `detect` goes on to
search for what `resolve` refuses, and you may not want to record what it finds
there as what the package declares.

```python
from licenseid import detect, resolve

resolve("GPLv2 or later")["expression"]  # "GPL-2.0-or-later"
resolve("Licensed under the MIT License")["expression"]  # None
detect("Licensed under the MIT License")[0]["expression"]  # "MIT"
```

In Python, `detect()` also returns weaker matches, which the command leaves out:
take a result only from a `score` of 0.85, as the command does.

## `detect` or `compare`

`detect` tells which licence a text is nearest to, not that the text is
unchanged. Take the MIT License with "without restriction" changed to "with
restriction": `detect` still answers `MIT`, with a score of 1, and `compare`
shows the word.

- `EXACT=true` (`exact` in Python) on a text: its words are those of the
  licence. There is nothing to compare.
- `EXACT=false`, and a changed term matters to you: call `compare()` with the
  answer, and read its differences. Many are harmless (a title, for one).

`compare` finds no licence: give it one licence ID, not an expression:

```python
from pathlib import Path

from licenseid import LicenseDetector

text = Path("LICENSE").read_text(encoding="utf-8")
LicenseDetector().compare(text, "Apache-2.0")["runs"]  # []
```

## Common tasks

- **Name the licence of a repository.** `licenseid detect --top 1 LICENSE`.
- **Record a package in an SBOM** (software bill of materials). `resolve` for
  what the package declares, `detect` for its licence file, each kept as its own
  fact. Where a package declares only `BSD License`, `in_family()` tells whether
  the licence of the file is one of those (`None`: not known). It takes one
  licence, not an expression.
- **Check that a licence text was not altered.** `detect`, then `compare`.
- **Pass or fail in a script.** `is-osi`, `is-fsf` or `is-spdx`: exit code 0 is
  yes. Exit code 1 is no (`IS_OSI_APPROVED=false`), or not known, where the
  value is empty: LicenseID found no licence to judge. In Python that is `None`.
  Exit code 2 is an error, such as a missing database.
- **List the licence texts one file holds.** `detect -v`, field
  [`TEXTS`](detect-record.md). A file of several texts often has no single
  answer: `EXPRESSION` is empty and the exit code is 1, with `TEXTS` filled.

No answer (an empty line, exit code 1) is a result too: LicenseID prefers it to
a doubtful guess. `-v` gives the reason.
