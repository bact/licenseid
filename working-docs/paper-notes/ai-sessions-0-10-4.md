---
Created: 2026-12-23
Last-Modified: 2026-12-23
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Human–AI work, release 0.10.4 (20 to 23 December 2026)

What the maintainer asked, what the agents did and what went wrong, from
the tag v0.10.3 to v0.10.4. Sources: the session transcript `7f1c72b5`
(the same lead session as [ai-sessions-0-10-2-3.md](ai-sessions-0-10-2-3.md)),
cited `[7f1c72b5 timestamp]` (UTC); PRs #349 to #358 and their bodies;
`git log v0.10.3..v0.10.4`; the lead's decision log, kept in its scratch
directory and not in the repository (summarised below). The measured
effects on answers are in [results-0-10-4.md](results-0-10-4.md).

## Setup

- One lead session; reviewers, audits and measurements ran as agents it
  started, read-only, one heavy process at a time ("be careful about cpu
  limitation on cloud machine"). The maintainer added labels, merged every
  PR, tagged and published.
- 10 PR numbers in 4 days (#349 to #358); 75 commits that are not merges
  (`git rev-list --no-merges v0.10.3..v0.10.4`), each with
  `Signed-off-by`, none with `Co-Authored-By`.
- For a hard design question the lead could ask a second, larger model
  ("If Opus is not enough for the design, you can also ask Fable as
  necessary. Be mindful about resources" [7f1c72b5 2026-12-21T11:19:33Z]).

## Evidence first, then a closed list of shapes

The maintainer asked for evidence collection before decisions, against
hand-written rules that cost code and time [7f1c72b5
2026-12-21T01:23:23Z]. The choice reader (item 91, PR #353) went through
nine review rounds; round 9 still found wrong answers from conditions
after an offer. The maintainer then chose to rewrite the offer reader as
a closed list of templates ("rewrite the offer reader as a closed list"
[7f1c72b5 2026-12-21T16:45:36Z]; "Strict templates" [7f1c72b5
2026-12-21T18:37:31Z]): a sentence in no template is not read, and the
input gets no answer. This fits the project rule that no answer beats a
doubtful guess.

## Delegated decisions with a revert path

Away for a day, the maintainer let the lead go on ("note down options,
decisions, effects, and rationale, so that when i come back i can review
and revert some. if the decisions will be hard to undo, you may wait for
that"). The lead kept a log of ten decisions (D1 to D10), each with the
question, the options, the choice, its effect, why, and the line to
change to revert it. Hard-to-undo actions (merge, release, branch
deletion, force-push) were left for the maintainer. Opening a PR was
counted as easy to undo (close it). No decision was reverted on return.

One decision (D6) went to the larger model: should "version 3 or
greater" be read as "or later"? Adding the words to the one phrase reader
would change every reader, `resolve()` included, and "or higher" is the
usual wording of a tool requirement ("Python 3.8 or higher"). The advice,
taken: leave the phrase reader alone, give no answer for that licence,
and revisit with a PyPI count.

## What reviews caught

- PR #354: a title rule's word count changed from split words to `\w+`
  tokens, so a dotted file name lost a title `main` accepted; and part
  words added to a shared list refused short titles `main` accepted.
  Fixed by keeping short titles as on `main` and giving long titles their
  own list.
- PR #355: dropping only the unread GNU licence let the next-nearest text
  answer (the GPL-3.0 text under a "version 3 or greater" grant answered
  `AGPL-3.0-only`, 0.985). Fixed: where that licence ranks first, the
  input gets no answer. Green tests had passed on the first version.
- The release sweep (an agent reading docs, notes and docstrings against
  the diff) found 12 stale statements, 6 of them must-fix (in user docs, the
  module map and the roadmap); all fixed before the tag (PR #357).

## Mistakes

- After merging `main` into PR #355 the lead reran only ruff and mypy;
  CI's pylint failed on a module-size ratchet (`detector.py` 708 lines
  against 707) [7f1c72b5 2026-12-23T09:37:42Z]. Fixed by moving the
  condition to `gplheaders.leaves_no_answer`. The lesson kept: after any
  merge, run every linter, both pylint runs included.
- A counting script took the API's results below the answer bar as
  answers (the API has no threshold; the CLI cuts at 0.85); recounted.
- An early estimate that a GNU-acronym fix would answer most of 67 kernel
  headers with no answer was wrong; checked, it reached 7, and those name
  no one BSD licence.

## Release claims

Asked whether the release notes could compare speed with the Hayaku
scanner [7f1c72b5 2026-12-23T12:35:58Z], the lead advised against a named
comparison: the measurement was on 0.10.3, on a patched copy of the other
tool, with up to 15 per cent spread, and the notes themselves say "not a
ranking". The notes claim only licenseid's own start-up time and scaling,
on "a 4-core cloud VM" (`results-hayaku-speed.md`).

## Threats to validity

- One maintainer, one lead session; the decision log is the lead's own
  account, checked against the commits.
- Review rounds were run by agents of the same model family as the
  author.
