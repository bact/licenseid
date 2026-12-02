---
Created: 2026-11-28
Last-Modified: 2026-12-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Human–AI work, release 0.10.0 (27 to 28 November 2026)

What the maintainer asked, what the agents did, and what went wrong, for
the new detection engine. Sources: the session transcript (session
`a46d8061`, 2026-11-27 and 2026-11-28), PR #249 (merged as `22d3670`) and
PR #250 (merged as `c01737a`, tagged `v0.10.0`), their CI runs, and
`working-docs/design/speed-0-10-plan.md` with its evidence file. The
measured results are in [results-0-10.md](results-0-10.md).

## Setup

- The request was one sentence: make detection and resolution faster, "a
  clear speed up that user can notice", with no server and fit for use as
  a library.
- Prototype first, plan second, build third. Thirteen prototype rounds ran
  on a frozen copy of the code before any plan was written; the plan was
  then reviewed against the code of the release that came out meanwhile
  (0.9.4), and nothing was built until the maintainer said so.
- One lead session planned, reviewed and integrated. Cheaper agents at low
  effort built the simple tasks from briefs; the most capable model at
  high effort took the plan, the reviews and the tasks with no clear
  answer in advance (the maintainer's instruction, saved as a rule).
- Work ran in a git worktree in 30 layers. Each layer is a tree written
  with `git write-tree` that passed the linters, the whole suite and the
  golden answers. The maintainer ran one script that turned the layers into
  22 signed commits, and did every commit, push, label, merge and tag.
- Agents ran with no network (a dead proxy in the brief) after one
  reviewer downloaded SPDX data by accident; the lead told the maintainer.

## Decisions by the maintainer

Each was put as one short question with a recommendation.

- Drop the full-text index (nothing read it); one database shape, and no
  reader of older files: users run `update` once.
- Nine open questions of the plan accepted as recommended.
- A tie rule deferred; a cure for answers under a filter built; storing
  the standard licence headers put on the roadmap.
- Three failed gates accepted: one fixture answer, two to three standard
  headers ("accept for now, then cure later"), one file at 211 ms against
  a limit of 200 ms.
- A cache of repeated inputs and a rule for texts that hold another text:
  roadmap, not this release.
- After the merge: keep a known defect flagged in the CLI matrix; release
  before the hold-out set exists; pin two ambiguous values as "no answer".

## Review yield

- Three independent reviews before the merge. One found that a selection
  rule the building agent had measured as clean lost 24 answers to gain 8
  and cost up to 24 times the call; the rule was taken out again
  (`results-0-10.md`, negative results).
- An agent given the author's hypothesis returned it confirmed; the review
  that found the loss was given the code and no conclusion.

## What only the full CI run found

Every layer passed about 20,300 tests on the developer's machine. The
first run of the whole suite on all platforms (PR #249, after the label
`test-all-os`) failed 25 tests on Windows and could not load one test
module there; one of the 25 failed on Linux too. None was a defect of the
package.

- Type checking failed first: four errors in the benchmark harness. The
  lead's own verify script had put the tree root on `PYTHONPATH`, and mypy
  then treats a module found there as installed code and drops its errors.
  Same tool version on both sides; the command differed.
- One test assumed the developer's SQLite. An FTS5 table that lacks its
  `data` shadow table can be dropped by SQLite 3.50.4 and later, not by
  3.46.0, which CI's Linux and Windows had. The test now asks SQLite
  itself, on a copy, and holds `update` to that answer.
- Windows: 22 tests expected a path as typed where a record doubles the
  backslash; one made a folder named `nul`; one helper split a path on
  `/`; one test module imported a module that needed `resource`.
- A lesson on method: a Windows path defect was reproduced on macOS by
  running the test file with a backslash in the temporary path, where the
  old file failed the same 22 tests and the new one passed.

## What the release gates found

- The CLI matrix reported nine old flags as fixed. They were not: the
  engine loads the expression parser at first use, to start faster, so a
  crash of that parser under a legacy locale moved from every command to
  commands that parse `AND` or `OR`. None of the nine cells did. A harness
  sees only what its cells run; a cell was added and the defect is flagged
  again.
- The benchmark run failed one property test, on every release back to
  the one that added it (0.8.4). Benchmarks do not run on each commit, so
  it had never been green. Of 547,600 ordered pairs of List IDs joined by
  a slash, two do not read as `A OR B`: `HPND/DOC` and `HPND/Intel`, which
  with a dash are List IDs themselves. No answer is the safe reading; the
  test now states that rule. The failure was not new: it had been roadmap
  item 63 for four days, with the opposite aim (read both orders alike).
  The lead proposed the pin, and the maintainer agreed, without that item
  in view; it was found the same day while other items were being added.
- The rules of the engine were chosen on the set they were judged on. A
  hold-out set of real licence files from another ecosystem is planned
  from a separate benchmark project; the release did not wait for it.

## Mistakes and lessons

- "Lint clean" was said of a command CI does not run. A local check
  counts only when it is the workflow's own command.
- A status list named a "hold-out set" with no explanation; the maintainer
  had to ask what it was. Name a leftover with what it is and why it
  matters.
- A measurement by the agent that built a rule is not a review of it.
- A failing test was reported as a new finding before the roadmap was
  searched for its name; a decision was then taken on half the record.
- A timing of one call ran without a byte-code cache and overstated the
  old release's cost; the harness now gives each side its own cache.
- A partial CI run was nearly read as a full one twice; the label and the
  job's own command line are read before "green on all platforms".
- Right after publishing, the package index cache on the developer's
  machine did not list the new version; the check of the published files
  needs a refreshed index.

## After the release: one lead, several side sessions (28 to 29 November)

Sources: the same session transcript (continued after `v0.10.0`), PR #251
to PR #259, and commit `6985194` on `main`.

- **Shape of the work.** Nine pull requests in about a day, none touching
  the engine: two behaviour changes built by side sessions from a plan
  (PR #256, PR #257), the rest documentation and roadmap. The lead session
  planned, briefed, checked each side session's result on disk and wrote
  the commands; the maintainer ran every commit, push and merge.
- **A consumer's report set the order.** Two handoffs from the consuming
  project (Pitloom) arrived as text pasted by the maintainer. Every case
  of the second was reproduced on 0.10.0 with identical numbers before it
  went into the roadmap; it contradicted an open question of a plan a side
  session was writing, and the plan was changed before it was built.
- **Model choice by task.** The maintainer asked whether a mechanical job
  needed the strongest model. A page of 800 lines was then split by a
  cheaper model in two minutes from a brief that fixed the cut; the lead
  checked that every line of the old page is in one of the two new ones
  (11 lines changed, all links or the introduction), ran the doc tests and
  one mutant, and replaced three links the agent had labelled "see here".
- **A side session's report is a claim.** Each report was checked against
  the files before the maintainer was told. Twice a plan session had
  written its file in the main checkout, on `main`, not in its own
  worktree; the report did not say so.
- **A commit reached `main` with no pull request.** The lead gave "switch
  to a branch", "commit" and "push" as three commands to run in turn. The
  maintainer ran the second and third without the first, twice: a plan
  file was committed on `main` and pushed there, and an empty branch was
  pushed beside it. One file of notes, signed off; no harm, no review.
  The lead now gives steps that are unsafe apart as one command line, and
  reads the checkout's state after each command the maintainer runs.
- **One side session, one behaviour change (PR #257).** The brief named
  the files, the tests to write first, the checks and what "done" is. The
  session wrote 16 tests (6 failed before the change), one helper of four
  lines, and edits to three pages. One independent reviewer, given the
  diff and the task and not the conclusion, used ten tool calls in two
  minutes and found no defect in the code and one in the documentation
  (a guide for callers that the change made wrong for a notice in a long
  file); a test and new wording followed.
- **A copy of real data was stale.** The check of the command line as a
  real process ran on a copy of the developer's own database, which
  another tool had left at an older build: 529 of 1,467 runs flagged, all
  with one message. The session read the first flag before reporting,
  built a database of the current build in a scratch directory, and the
  run then showed no new flag. The count alone would have read as a
  broken change.
- **The base was not green.** The commit the branch was cut from had one
  failed job on `main`: a test that sends an interrupt signal timed out
  on the slowest runner. It passed on the pull request's own full run.
  Reading the base's runs first kept a later failure from being blamed on
  the change, or the change from being excused by it.
- **A diff read as a file.** Asked about the pull request, the session
  said the changelog's link lines were out of order. They are grouped by
  release, and sorted in each group; the diff showed moved lines with no
  section between them. The maintainer corrected it. The rule the session
  quoted was right and its reading of the evidence wrong.
- **State moves between turns.** Three days later the lead's picture of
  the repository was 35 commits behind: other sessions had merged a dozen
  pull requests. A claim about the repository is read from it at the time
  of the claim.

## A side session from plan to merged pull request (28 November)

Sources: the transcript of the side session (`1a940837`), its plan
`working-docs/design/texts-ranking-evidence-plan.md`, PR #256 (merged as
`5e0706c`), and `working-docs/implementation/whole-text-first.md`,
section 10. Its measures are in [results-0-10.md](results-0-10.md).

- **The brief.** The lead session asked for a plan only: read three
  roadmap items and six modules, run each reproducer again, prototype the
  decided rule, count answers gained and lost, write the plan with open
  questions. The maintainer then wrote four words, "Yes, build A", and
  later "resolve conflicts first", "256 is green" and "merged".
- **A prototype behind a switch.** The rule ran in a copy of the tree,
  chosen by an environment variable read at each call, so base and rule
  ran in one process on one database: 2,803 inputs, three forms of the
  rule. No file of the repository changed.
- **The plan's recommended form was wrong, and the author's measures did
  not show it.** The form measured to move no first row on 2,803 inputs
  and in the golden was built, tested (six mutants killed), and passed the
  full suite and the CLI matrix. One independent reviewer, given the diff,
  a database and the List's texts, found in 33 minutes (38 tool calls,
  about 197,000 tokens) six kinds of defect with a recipe for each. The
  fix was a narrower rule; the docs written for the first build had also
  said more than the code did, in three pages. This is the second time in
  this release that a rule passed its author's sets and failed a review
  (the first is in [results-0-10.md](results-0-10.md), negative result 1).
- **A question answered by evidence, not by the session.** The plan's
  question 5 recommended to leave four files without an answer. While the
  build ran, the lead session sent the consumer's report asking for an
  answer exactly there. The side session added the evidence and a first
  count to the plan, kept its recommendation for this step, and said why;
  the decision stayed with the maintainer and became item 82.
- **State moved under the session three times.** The plan file was written
  uncommitted on `main`; the maintainer committed it while the session
  waited, and the session, about to build, moved the file into a new
  worktree with `mv`, which deleted a tracked file from the main checkout
  (seen in the next status line, put back at once). The lead's message
  about the plan was already out of date when it arrived (it said
  "uncommitted, build nothing" after the commit and after the go-ahead).
  The merge of `main` into the branch was committed by another hand
  between two of the session's turns, without a sign-off line; the check
  for sign-offs passed it.
- **Tools the tree does not ship.** An editable install has no packaged
  List; the session took the consumer's installed copy, read-only, after
  comparing its SHA-256 with the pinned one. The speed gate's inputs and
  the review sets live outside the repository, in the maintainer's
  folder: a measurement another reader could not repeat from the
  repository alone.
- **What was said plainly at the end.** Not run: the benchmarks, the speed
  gate against the last tag, Python 3.14, Windows (CI ran both later, on
  the labelled pull request); the confirming sweep stopped at 125 of 276
  texts; the fix had no review of its own, only the reviewer's recipes run
  again by the author.

## A docs and roadmap side session (28 November, 2 December)

One side session, started by the lead, closed roadmap items 13 and 68,
answered item 81, wrote the trust and components rules of item 80
(findings 7 and 8) into `docs/resolve.md`, and added a README sentence on
rebuilding a shared database. Two branches, `docs-roadmap-0-10-1` and
`trust-record-actions`; no file under `src/` changed. Sources: the session
transcript, PR #258 (the first branch), PR #280 (the second, commit
`1a1393d`, merged 2026-12-02).

- **Running each claim found two the docs had wrong.** The page said the
  expression parser is named in `components` "whenever it parsed the value:
  a compound, read or refused". Run on 12 values, `Apache 2.0 OR MIT` (a
  compound refused before the parse) names none, and `MIT; GPL-2.0 OR
  Apache-2.0` names it for its one compound part. The second was found
  while probing for the trust table: a compound's `trust` is its weakest
  category's, not its weakest trust (`Apache2 AND
  GPL-2.0-with-classpath-exception`: `list_data`, its operand `Apache2`
  `resolver_rule`), because `deprecated_ambiguous` sorts after the rewrite
  rules in the category order. A caller reading only the top-level `trust`
  would miss a rule. Neither shows in any test; both showed only when
  values were run, not when the code was read. The second is a contract
  finding, left open as a code question.
- **A decision the item did not record, asked once.** The roadmap said the
  table would say "record, record with a note, do not record" per trust
  value, but not which. Four values mapped without doubt; `none` did not:
  `assumed_only` gives an expression (`GPL-3.0`) that `detect()` answers as
  exact, so "do not record" would drop what the consumer asked to keep. The
  session wrote what a caller may rely on, stopped at that cell, and asked
  one question with two answers; the maintainer chose "record with a
  note". Cost: one round trip, no rework.
- **A size limit as a design input.** `docs/resolve.md` stood at 794 of
  about 800 lines; the two additions made 811. The session reflowed six
  paragraphs (no wording changed, a noisy diff) to land on exactly 800. The
  page was then split (PR #259), and the follow-up edit met a 398-line
  page. Reflowing to fit a limit was the cheaper fix at the time and the
  wrong place to stop: the split was already due.
- **A test that counts blocks counted the new one.** Adding one Python
  block to `docs/python-api.md` failed two guards, the `COUNTS` table and
  the total of stated values (7 to 11 with the block's four values): the
  guard worked as designed, and a mutation of the example (`"tag"` to
  `"text"`) failed the block, so the example is run, not only counted.
- **State moved under the session.** On the first follow-up the worktree
  was gone: the branch had merged and the worktree been removed, and the
  page had been split since. The session found the trust table on `main`,
  made a new worktree from `origin/main` and applied the decision there.
