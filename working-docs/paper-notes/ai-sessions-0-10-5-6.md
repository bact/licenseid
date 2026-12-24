---
Created: 2026-12-24
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Human–AI work, releases 0.10.5 and 0.10.6 (23 to 24 December 2026)

What the maintainer asked, what the agents did and what went wrong, from the
tag v0.10.4 to the preparation of 0.10.6. Sources: the lead session `7f1c72b5`
(the same as [ai-sessions-0-10-4.md](ai-sessions-0-10-4.md)); the PRs from #365
to #401 and their bodies; `git log v0.10.4..main`. The measured effects on
answers are in [results-0-10-5-6.md](results-0-10-5-6.md).

## Setup

- One lead session; reviews and measurements ran as agents it started. 101
  commits that are not merges for 0.10.5 and 45 for the work after it
  (`git rev-list --no-merges`), none with `Co-Authored-By`.
- New in this period: the lead merged pull requests itself, under conditions
  the maintainer set ("you can merge if it met criteria": CI green, the
  Windows run where it is required, enough reviews, no conflicts, a compact
  description). Tags and publishing stayed with the maintainer.
- For a hard question with the maintainer away, the lead asked a second,
  larger model for its pick and wrote it in a decision log. PRs #376 and #380
  list the options, the pick and how to revert it.

## From one report to a class of defects

- One downstream report (dulwich's header) became a general rule. The
  maintainer asked whether the fix would hold for other packages with such a
  header; the lead then measured on 21,432 texts, and the README forms
  followed (PRs #398 and #399).
- "mpl" found inside "example.org" was one bug (lead session; no PR names it).
  The maintainer asked for care, and guessed that others failed the same way. A
  sweep of every pattern found more (PR #400). The first fix was too strict at
  the edges and lost right answers ("License:" after a line break in a source
  file).

## What reviews and tests caught (PR #401)

The rule for a denied licence took three rounds. Each time the author's own
new tests and the real texts were green.

| Version | Found by | What it lost |
| --- | --- | --- |
| 1 | three tests of older rules; review 1 | one denial cancelled a licence granted elsewhere in the text |
| 2 | review 2 | "up to 100 users and is licensed under": a rule widened to answer review 1 |
| 3 | review 3 | nothing blocking; rare sentences, recorded |

Version 2 is the lesson: its defect came from taking up the reviewer's list of
missed denials, none of them blocking. A wider rule needs a new review, also
when the reviewer asked for it.

PR #403 (a choice of licences that the input ends) repeated it before the
release: four rounds by one resumed reviewer, the author's tests and the real
texts green in each. None of the 1,273 real texts that state a choice moved
under any version, so only made-up input found these:

| Version | What it lost |
| --- | --- |
| 1 | choices whose own text says "You may no longer exercise" (AFL, OSL); a part's new licence became the answer |
| 2 | "Switched to OpenSSL 3" ended a choice; one word of 80,000 characters took 169 s |
| 3 | nothing blocking; "Lesser GPL" read as the GPL, "MIT License alone" as an end |
| 4 | nothing blocking; rare sentences, recorded |

Each step made the rule narrower. A sweep of all licence texts and long words
without a space are now tests.

## Mistakes

- **A check that hid its own failure.** The script that runs the golden
  comparison printed only lines that matched a pattern, and a failing group's
  line did not match. An answer PR #398 moved went in unlisted, and
  later runs were read as clean. It showed when a group was missing from the
  list; the row is in PR #401. Print what failed, or the exit code, never only
  what is expected.
- **A comparison with itself.** "Main" was once read from the working folder,
  which held the branch. The base now has a folder of its own.
- **A mutation run on a red baseline.** Mutants "killed" while a test was
  failing already prove nothing; the script now runs the unbroken code first.
- **Examples not run.** Six changelog examples of 0.10.6 did not hold as
  written, most by a word: 0.10.5 already gave the new answer for them. The
  lead found two by running claims on both versions; the release review, told
  to run every one, found four more.

## Threats to validity

- One maintainer, one lead session; this account is the lead's own.
- The reviewers are models of the same family as the author. The review of
  PR #401 was one agent, resumed: rounds 2 and 3 knew round 1.
