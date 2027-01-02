---
Created: 2027-01-01
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# A named clause beside a licence text

Status: built (2027-01-01). Point 3 is simpler than first planned: a name of the
clause anywhere is enough (`addedclause`), not its whole text. Real files
decided it (item 99 of [`tech-debt-roadmap.md`](tech-debt-roadmap.md)): 7 of the
46 files answered wrongly do not hold the clause's text. Asked for by Pitloom.

## Problem

The Commons Clause takes away the right to sell the software. A file with it is
not under its licence alone. In 0.11.3 (List 3.29.0):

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
3. **No answer where the input names the clause** (built): exit 1,
   `REASON=added clause`, with `TEXTS=MIT` where the MIT text is held. A caller
   that wants `MIT` reads it from `TEXTS`.
4. **`compare()`: a key `clause` in each run**, the name where words of the run
   belong to the clause and the file holds the whole of it, else `None`. Not only
   in an `added` run that holds all of it: a copyright line after the clause
   splits it, and its end is then a `filled` run that is `accepted`. No verdict,
   and no other key changes.
5. **A function: `licenseid.clauses()`**, as `texts()` and `exceptions()` are:
   `detect()` has no result to hold the clause where there is no answer. It
   reads the input alone, so it needs no database.
6. **Short forms**: no answer, and no `CLAUSES`, as a name is not the text. A
   declared value (`resolve()`, a tag, a field) is not touched.

## Which clauses, from what source

Commons Clause 1.0 only. Its text comes from its own site
(<https://commonsclause.com/>), kept in `addedclause`: no download and no new
database build. Its first sentence is left out, as some files name their company
there. 40 of 42 real files that give the text hold the rest word for word. A
second clause joins only with real files that hold it, and never as a list of
restricting phrases ("may not", "not for"). In 457 wheels, 21 of 598 licence
files hold such a phrase round a whole text, and none restricts the package's
own licence.

## What an existing caller sees

- A licence text with the clause gives no answer instead of the licence at 1.0.
- One new field in the record and in JSON, and one new key in `compare()`.
- Nothing else. None of 20,516 real files names the clause, so the gain on
  ordinary packages is nil: it is for source-available projects.

## Decided

1. No answer where the clause is named (point 3). `MIT` with
   exit 0 is wrong for a caller that does not know the field.
2. The field is `CLAUSES`.
3. A name of the clause is enough. The cost: a file that says it dropped the
   clause has no answer. None of 19,533 ordinary files names it.
