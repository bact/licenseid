---
Created: 2027-01-01
Last-Modified: 2027-01-01
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# A named clause beside a licence text

Status: proposal, not built, not approved. Roadmap item 99
([`tech-debt-roadmap.md`](tech-debt-roadmap.md)). Asked for by Pitloom.

## Problem

The Commons Clause takes away the right to sell the software. A file with it is
not under its licence alone. Today (0.11.2, List 3.29.0):

| Input | `detect()` | `compare()` |
| --- | --- | --- |
| "Apache License 2.0 with the Commons Clause" | no answer | not located |
| The clause above or below the MIT text | `MIT`, 1.0 | one `added` run, 136 words |
| The clause above the Apache-2.0 text | `Apache-2.0`, 1.0 | one `added` run, 136 words |
| The clause above the Apache-2.0 header | `Apache-2.0`, 0.919 | not located |

So a short name is safe, and a whole text is the licence alone at 1.0.

## Proposal

1. **A new field of `detect()`: `CLAUSES` (JSON `clauses`).** A list of the
   known clauses whose whole text the input holds, in file order, empty for
   none. It stands before `EXCEPTIONS` and is read as `EXCEPTIONS` is.
2. **Its values are names of our own**: `Commons-Clause-1.0`. SPDX has no ID for
   it, so the name is never part of an expression or joined by `WITH`.
3. **No answer where a clause stands beside the one licence text or header**:
   exit 1, `REASON=added clause`, with `TEXTS=MIT` and
   `CLAUSES=Commons-Clause-1.0`. This is the rule for an exception text right
   beside a licence today. A caller that wants `MIT` reads it from `TEXTS`.
4. **`compare()`: a key `clause` in each run**, the name when an `added` run
   holds the whole clause, else `None`. No verdict, and no other key changes.
5. **Short forms stay as they are**: no answer, and no `CLAUSES`, as a name is
   not the text. A declared value (`resolve()`, a tag, a field) is not touched.

## Which clauses, from what source

Commons Clause 1.0 only. Its text comes from its own site
(<https://commonsclause.com/>), kept in the package with a checksum: no download
and no new database build. A
second clause joins only with real files that hold it, and never as a list of
restricting phrases ("may not", "not for"). In 457 wheels, 21 of 598 licence
files hold such a phrase round a whole text, and none restricts the package's
own licence.

## What an existing caller sees

- A licence text with the clause gives no answer instead of the licence at 1.0.
- One new field in the record and in JSON, and one new key in `compare()`.
- Nothing else. None of 20,516 real files names the clause, so the gain on
  ordinary packages is nil: it is for source-available projects.

## Before it is built

- Collect real files with the clause (npm, source-available projects). Count
  the ones found, and the false ones in the 20,516.
- A file that quotes the clause in a list of other works' licences must be no
  worse than today.
- Time and start-up cost: the text is looked for only when the input has the
  words "Commons Clause".

## To decide

1. No answer (point 3), or the licence as today with `CLAUSES` beside it?
   Recommended: no answer. `MIT` with exit 0 is wrong for a caller that does not
   know the field.
2. The name `CLAUSES`, or `ADDED_CLAUSES`? Recommended: `CLAUSES`.
3. Build it now, or after real files are found? Recommended: collect first.
