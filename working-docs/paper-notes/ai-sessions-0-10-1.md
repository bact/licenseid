---
Created: 2026-12-03
Last-Modified: 2026-12-03
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Human–AI work and findings, release 0.10.1 (2 to 3 December 2026)

What the maintainer asked, what the agents did, what was measured and what
went wrong, from the last readers' change to the tag. Sources: the session
transcript (session `a46d8061`, 2026-12-02 and 2026-12-03); PR #305 (merged
as `27122d5`), PR #306 (`ade8756`), PR #299 (`a6f9921`, the release
preparation), PR #310 (`090ce03`, the user docs) and PR #311 (`b115c72`);
the tag `v0.10.1` on `a8b2ac0`; `CHANGELOG.md`, section 0.10.1; roadmap
items 72 and 85 in `working-docs/design/`. Numbers below were produced in
the session's scratch runs and are not stored in the repository unless a
file is named; treat them as session measurements.

## Setup

One lead session coordinated; it wrote no commit, push, label or merge (the
maintainer ran each command it was given). Work was handed to agents by
kind: a cheaper model for mechanical runs (the release gates), the stronger
one for adversarial review and for reading heuristic code. Every agent
worked in an extracted tree or a git worktree, with a scratch home
directory and a copy of the build-11 database, since the developer's own
cache held an older build.

## One rule for a declared value

The maintainer's rule, stated in the session on 2026-12-02: "for license ID
and license expression, we follow resolve(). but for free text, detect()
can have their own judgement". PR #305 applied it to the SPDX tag, the
manifest field and the whole input.

- **Measured before the refusal.** A line break inside a declared value is
  refused. Of 9,825 declared values in a local benchmark corpus (public and
  restricted parts; totals only are cited), none under 30 words held a line
  break inside; 51 values with breaks were whole licence texts (166 to 588
  words) pasted into the PyPI `License` field. The refusal lost no value.
- **A grid as the test.** `tests/test_declared_channels.py` runs each value
  through each channel (350 cells) and lists the cells that differ from
  `resolve()` as data (128), each equal to the behaviour of 0.10.0. The
  exceptions are visible and counted, not hidden in code.
- **A general rule tried and withdrawn.** "Not exact whenever a rewrite
  rule read the value" moved 53 of 3,598 cells from exact to not exact,
  among them eight common names of BSD licences. The maintainer first said
  yes, then, shown the 53, chose to leave `EXACT` as it was (roadmap item
  85). Evidence changed a decision already taken.

## A small fix, reviewed anyway

PR #306 changed eight lines: the one `whitespace` step of a value ends
where the next step starts. The author's measure (3,333 written forms of
627 values, base against branch) showed only that field moving.

- An independent reviewer, given the diff and told to break it, ran 2,192
  values on both trees and found one shape where the step ended at a value
  no reader had seen (one of two `WITH` leaves rewritten, the other not).
  The fix became all or nothing; a mutant without the guard fails one test.
- The reviewer also counted what the fix did not reach: 29 values whose
  steps still do not chain, and 113 that do not chain with plain spaces
  either. Recorded as a leftover, not fixed before the release.

## Gates as a difference from the last gated tree

The earlier gate run stood for commit `59beaac`. After PRs #300 to #306 the
gates ran once more on `ade8756` and compared answers with the stored
outputs of the earlier run: full suite 21,958 passed; benchmarks 22,010
passed; golden answers unchanged; CLI matrix no new and no fixed flag; of
8,985 compared records, 5 differed, all `resolve()` records of grant values
with a tab or no-break space, all explained by PRs #305 and #306. The
speed gate was skipped by the maintainer's decision, and the release notes
do not claim a speed.

## The user docs: rerunning examples is not an audit

This is the main process finding of the release.

- A sweep before the release PR ran about 300 claims on 12 pages and fixed
  five statements. It was a sample.
- After the release PR had merged, the maintainer asked for one page
  (`docs/expression-canonicalisation.md`) to describe 0.10.1. All 67 of its
  examples already gave the stated results. Its rules did not all hold:
  the order of steps, the definition of white space, three functions that
  had moved module, and what a refusal is called.
- The maintainer then asked for every user page. One agent a page read the
  code behind each rule and probed each sentence with its example and the
  boundary it implies (N and N+1; read and refused; each channel). Claims
  run, and statements corrected: `resolve-values.md` about 330 and 8;
  `resolve.md` about 230 and 9; `python-api.md` about 150 and 11;
  `how-it-works.md` about 120 and 4; `cli.md` about 110 and 9;
  `output.md` about 95 and 7; `resolve-flow.md` about 90, its flow grown
  from 9 to 11 steps.
- Examples of what a passing test suite had left in the docs: a reason
  string that no input produces (`word dropped: rem 1`); an example file
  that now gets an answer where the page said none; `texts` called sorted
  where it is in file order; U+001F called a line break.
- The audits found seven places where the docs were right by the project's
  rules and the code was not, none new in this release. Two were rerun by
  the lead: ten words of the MIT grant answer `Adobe-Glyph` at score 1.0
  with coverage 0.04 (roadmap item 72, already measured there on 12,136
  slices); `licensed under GPL-2.0 or later` is `EXACT=true` though words
  were dropped. All went to the roadmap; none held the release.
- The section on the SPDX specification was reframed at the maintainer's
  word: the output is always a valid expression under Annex D; LicenseID
  reads a wider input and writes the strict form. One row stays a real
  difference: `LicenseRef-Name` and `LicenseRef-name` are kept apart.

For a paper: documentation tested by running its examples can be wholly
green and still describe an earlier release. The cost of the line-by-line
audit was seven agent runs of five to seven minutes each.

## Mistakes and lessons

- **A report of an action is not the action.** Twice the maintainer
  answered "Pushed" before the command had run. The lead checked the
  worktree and the remote each time and said so. Earlier in the same
  session, side sessions had pushed work the lead believed uncommitted.
- **The branch moved under the release.** A workflow pushed a
  `CITATION.cff` commit to the release PR, whose runs then waited for
  approval; a README pull request and two direct README commits landed on
  `main` between the last full CI read and the tag. The tagged commit ran
  no unit tests (README only) and failed the Markdown lint on one long
  line; the code it holds was tested one commit earlier.
- **The lead used an orchestration tool the maintainer had not asked
  for** to start five audits at once, and said so afterwards. The result
  was the same as five separate agents; the rule it broke is about consent
  to scale, not about outcome.
- **A text-masking script hid a hit.** A rule meant for front matter
  matched the text between two horizontal rules of the README, so one
  lower-case product name was missed and found by a later grep.
- **Agents leave traces.** One audit left two stray files in the worktree
  (and removed them), another wrote a literal no-break space into a page.

## Threats to validity

- The counts of claims are the agents' own counts of their probes; no
  second count was made.
- The corpus of 9,825 values is local and partly restricted; only totals
  are given, and the corpus is not in the repository.
- Three of the seven code findings were reported by an audit and not rerun
  by the lead; the roadmap text marks them.
- No speed was measured for this release.
