---
Created: 2026-12-20
Last-Modified: 2026-12-20
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Human–AI work, releases 0.10.2 and 0.10.3 (3 to 20 December 2026)

What the maintainer asked, what the agents did, what the reviews found and
what went wrong, from the tag v0.10.1 to the 0.10.3 docs pass. Sources: the
session transcript `7f1c72b5` (one lead session, 2026-11-30 to 2026-12-20;
no other transcript of this period exists), cited `[7f1c72b5 timestamp]`
(UTC); PRs #312 to #347 and their bodies; `git log v0.10.1..origin/main`;
`working-docs/implementation/tech-debt-resolved-0-10.md` (TDR-10) and
`tech-debt-resolved-0-10-3.md` (TDR-103), with line numbers; roadmap items
91 and 92 of `working-docs/design/tech-debt-roadmap.md`. The measured
effects on answers are in [results-0-10-2-3.md](results-0-10-2-3.md).

## Setup

- One lead session coordinated; reviewers, measurements and audits ran as
  agents it started, read-only, each in a worktree or an extracted tree,
  with a scratch home and a copy of the database. In this period the lead
  committed, pushed and opened PRs when asked ("Commit, push and open PR
  for the licence family work. Review and fix it until stable or converge"
  [7f1c72b5 2026-12-07T23:21:02Z]); the maintainer added labels and merged
  every PR.
- 35 PR numbers in 17 days (#312 on 2026-12-03 to #346 on 2026-12-20), 150
  commits that are not merges (`git rev-list --no-merges
  v0.10.1..origin/main`). Every one carries `Signed-off-by` (checked
  commit by commit); none carries a `Co-Authored-By` line.
- The maintainer was away for hours at a time ("I will be away for many
  hours" [7f1c72b5 2026-12-06T10:20:53Z]; again 2026-12-08T03:16:20Z), and
  the session paused on a usage limit on 2026-12-07 ("the session was
  paused because of limit reached" [7f1c72b5 2026-12-07T09:11:37Z]).

## Independent reviews found what green tests did not

The project rule: heuristic code gets one independent adversarial review of
the finished diff (`AGENTS.md`, Testing). In this period the lead usually
ran more than one round, until a round found nothing important.

| PR (item) | Rounds | What the rounds found | Source |
| --- | ---: | --- | --- |
| #317 (86) | 1 | two right answers lost by a misread grant | TDR-10:336-344 |
| #320 (69) | 13 | wrong answers each round; two rounds super-linear regexes; the reader then cut to its core | TDR-10:368-578 |
| #322 (47) | 3 | joiners read as notice words; grant and phrases disagreeing | TDR-10:661-683 |
| #323 (79) | 3 | `-only`/`-or-later` only on GNU stems; brackets; `None` pairs | TDR-10:217-220 |
| #327 (70) | 2 | the second: no correctness bug | TDR-10:256 |
| #334 (87) | 2 or more | two real defects in the `WITH` exception reader | [7f1c72b5 2026-12-09T03:38:17Z] |
| 0.10.2 candidate | 1 | release blocker: prose answered `-only` (#319) | [7f1c72b5 2026-12-10T06:50:35Z] |
| #336 (import contracts) | 1 | two contracts weaker than the rule they name | [7f1c72b5 2026-12-15T08:45:55Z] |
| #338 (89) | 5 | wrong `-only` answers; three rounds super-linear regexes | TDR-103:101-119 |
| #340 (88) | 5 | false drops; halves still answered; one exponential regex; the fifth found no wrong answer | TDR-103:174-194 |
| #345 (78) | 3 | own review none; pre-release blocker; then a regression of the fix | see below |
| #346 | 1 | none in about 3,300 cases | [7f1c72b5 2026-12-17T16:34:42Z] |

The rounds of #320 and #340 are counted in TDR; "2 or more" for #334 is two
review reports in the transcript (2026-12-09T03:28:33Z and 03:38:17Z).

### Regexes that grew super-linear under green tests

The repository already had the rule (a `\s+` followed by a class that also
matches white space is quadratic) and a timing test per reader. Still, six
review rounds over three PRs found patterns the branch itself had added that
were quadratic or exponential:

1. #320, eighth round: the capital word before "License" (400 KB took
   5.3 s, then 0.4 s against `main`'s 0.2 s) and the e-mail line (80,000
   characters, 11.5 s): both quadratic (TDR-10:490-494).
2. #320, eleventh round: a pattern starting with the frame's stars
   restarted at each star (40,000 stars, 8 s); the line-end marks pattern
   backtracked (16 s); after the fix 160 KB took 0.03 s (TDR-10:533-537).
3. #338, second round: the gap between name and version, quadratic on a
   run of spaces (two classes side by side) (TDR-103:104-105).
4. #338, third round: the "name again" piece of the tail backtracked
   exponentially; it was replaced by `otherterms` (TDR-103:108-112).
5. #338, fourth round: a name pattern quadratic on "A.A.A."
   (TDR-103:113-116).
6. #340, fourth round: in the clean tail, `(?a:versions?)\b` overlapped
   `(?:version ...)?only`, so each "version only" could be read two ways
   and a failed match doubled its work with every pair: exponential
   [7f1c72b5 2026-12-16T11:51:21Z]; TDR-103:187-188.

So two rounds found exponential backtracking and four found quadratic. A
later docs review called these "five adversarial reviews that each found
exponential backtracking" [7f1c72b5 2026-12-20T03:03:14Z]; the sources do
not bear out "each" or "exponential". The first review of #338 also found
`_RE_GRANT_FIRST` quadratic under `.search` (2.2 s on a lead and 5,000
spaces and tabs), safe in use because the code calls `.match` on at most 300
characters, and its timing test inert, since it timed 300 characters only
[7f1c72b5 2026-12-16T08:12:35Z]. An earlier review of #320 timed every
pattern on 50,000-character runs and found none quadratic, at that version
[7f1c72b5 2026-12-06T06:02:50Z]: the patterns of rounds 8 and 11 came later.

For a paper: a timing rule in the instructions and a timing test per reader
did not stop super-linear patterns from entering; an adversarial reviewer
who timed each pattern on long built inputs did, each time.

### The file-name rule: a blocker, then a regression of its fix

PR #345 made the CLI pass a file's name to the detector, as the API does.

- Its own independent review found no bugs: across 208 file cases and 480
  variant and `is-*` cases, the CLI and the API gave the same answer, score
  and warnings [7f1c72b5 2026-12-17T15:03:37Z].
- The pre-release review ran three read-only reviewers by area. The docs
  reviewer, told to read only the README, `docs/` and the changelog and
  to write code as an SBOM tool's developer would, found blocker B1: any
  file named `LICENSE*` or `COPYING*` was read as a whole licence text, so
  the grant and "only" readers stayed off. A GPL-3.0 notice saved as
  `LICENSE` answered `AGPL-3.0-only` (v0.10.2's CLI: no answer); GPL and
  LGPL "or later" notices lost their answer. `detect(file_path=...)` had
  done so since v0.10.2; #345 would bring it to every CLI user
  [7f1c72b5 2026-12-17T15:37:30Z]. The scoring reviewer reported the same
  blocker on its own [7f1c72b5 2026-12-17T16:12:23Z, compaction summary].
- The lead reproduced B1 before asking the maintainer
  [7f1c72b5 2026-12-17T15:37:32Z].
- The fix (the name counts only where the text states no grant of its own)
  was reviewed again. That review found a regression: a full GNU text that
  fails the content check (the List's text as Markdown, an edited copy) now
  had its "How to Apply" sample notice read as a grant, so an
  `LGPL-2.1-only` text in `LICENSE.md` answered `-or-later` with
  `VARIANT_STATED=true` [7f1c72b5 2026-12-17T16:21:03Z]. A grant now counts
  only above the first heading of a GNU text (TDR-103:305-315).
- What stayed open went to roadmap item 92: GFDL fragments with every
  heading lost, a JSON file named `LICENSE`, runner-ups of texts with a GPL
  clause.

A wider rule that predated the PR had been out of sight until a change made
it reach more users; it was the downstream-style docs reviewer, not the
code reviewer of the PR, who looked for it.

### Reviewers' claims checked before acting

- **Confirmed.** The 0.10.2 blocker was rerun with three inputs the lead
  wrote [7f1c72b5 2026-12-10T06:50:35Z]; B1 likewise. The docs reviewer's
  claim that `docs/how-it-works.md` promised no answer for a "dual
  licensed" input held: the lead's own rerun of the classic GPL-2.0 notice
  with "This project is dual licensed." above it answered
  `GPL-2.0-or-later` at 0.907 through the text match; the docs were
  reworded to say the notice reader gives no answer
  [7f1c72b5 2026-12-20T00:21:13Z, 00:23:28Z].
- **Rejected on a second look.** A leftover of the #338 and #340 reviews
  said "Dual licensed under the GPL" was wrongly doubted. Rechecked in PR
  #343, it was judged right: "dual" says a second licence (TDR-103:255-257)
  [7f1c72b5 2026-12-17T07:30:07Z].
- **Partly overstated.** The working-docs review of 2026-12-20 said the
  figure "150 right, 3 wrong" in `licence-headers-evidence.md` came from
  the reverted 0.10.2 work, and it was replaced with item 89's 474-block
  figures [7f1c72b5 2026-12-20T03:05:05Z]. PR #338's body gives item 89
  the same 122 / 3 to 150 / 3 on the 304-block set: both figures stand, on
  different sets. And the "five exponential" claim above.
- **The lead's own blocker, withdrawn.** On 2026-12-10 the lead called an
  unmerged fix a release blocker for cairo's dual notice; rechecked against
  that day's `main`, real cairo files were already right, and the fix moved
  one isolated sentence [7f1c72b5 2026-12-10T05:16:47Z, 05:26:55Z].
- **A roadmap finding with the wrong cause.** The tie-nudge bullet of item
  91 blamed the nudge for a lift that was the marker floor; the attempted
  change failed `tests/test_filter_bar.py` (results file).

## Measurement before refusal

"Precision over recall: no answer beats a doubtful guess. Before a refusal,
measure what it loses" (`AGENTS.md`, Project).

- The maintainer asked for the private benchmark before accepting #319:
  "i tend to accept the proposal, but can we run it against the
  sbomminbench?" [7f1c72b5 2026-12-06T03:35:22Z]; then "runt the first
  batch, and we can conclude from that" (03:38:16Z). The lead downloaded
  about 1,760 Cargo, npm and gem archives, kept only top-level licence
  files, and scored them [7f1c72b5 2026-12-06T03:38:29Z].
- For the exception refusal (#327) the maintainer proposed the corpus
  ("We have sbomminbench and sbomminbech-private, can we use that as corpus"
  [7f1c72b5 2026-12-08T05:38:35Z]); the count (12 answers move, none right,
  of 4,539 files) came before the rule (TDR-10:252-255).
- Each choice-reader PR reported "Moved" on six sets, most of them "none"
  (PR #340 body; TDR-103:163-172).
- The decision of 2026-12-20 (keep no answer for a text beside a choice
  notice) names the count still owed: "count the real files first"
  (roadmap item 92) [7f1c72b5 2026-12-20T02:53:17Z].
- The counter-case: #319's measurement covered header blocks only, so the
  refusal it removed was not measured on prose; the 0.10.2 review found
  what that cost (results file).

## Decisions the maintainer made

| When | Decision | Source |
| --- | --- | --- |
| 2026-12-03 | Defer further cognitive-complexity refactors; lower the ratchet only when other work touches a function | [7f1c72b5 2026-12-03T10:45:33Z] |
| 2026-12-06 | Accept #319 after measuring it on sbomminbench | [7f1c72b5 2026-12-06T03:35:22Z] |
| 2026-12-07 | Question item 69's cost ("Looks like it makes pitloom slower with all these custom matching"); the MPL reader was cut to its core | [7f1c72b5 2026-12-07T22:08:18Z] |
| 2026-12-08 | Drop backward compatibility from the options of item 70 | [7f1c72b5 2026-12-08T02:58:29Z] |
| 2026-12-08 | Family members "typed by hand. generation is not accurate"; "generic first" | [7f1c72b5 2026-12-08T15:52:57Z, 15:54:58Z] |
| 2026-12-08 | Record only the final decision, not its history, "to save space and tokens read" | [7f1c72b5 2026-12-08T15:48:50Z] |
| 2026-12-10 | Release 0.10.2 with a lighter pass | [7f1c72b5 2026-12-10T06:08:19Z] |
| 2026-12-10 | Revert #319's score ("A") and "plan to fix properly immediately in 0.10.3" | [7f1c72b5 2026-12-10T06:57:24Z] |
| 2026-12-17 | Fix the tie nudge first, then item 78, then the pre-release review | [7f1c72b5 2026-12-17T14:23:06Z] |
| 2026-12-17 | "Fix the rule in 0.10.3" for the file name, against the lead's recommendation to hold #345 | [7f1c72b5 2026-12-17T15:51:42Z] |
| 2026-12-20 | Keep no answer for a full text beside a choice notice; work on it next release | [7f1c72b5 2026-12-20T02:55:56Z] |

Twice the maintainer chose against the agent's recommendation or past it:
on 2026-12-17 the lead recommended holding #345 and shipping 0.10.3
without it (`AskUserQuestion`, option "Hold #345 (Recommended)"
[7f1c72b5 2026-12-17T15:37:54Z]); the maintainer chose the fix, which
then needed two more review rounds. On 2026-12-06 the lead recommended
shipping #319 ("I'd call it a clear improvement"
[7f1c72b5 2026-12-06T03:34:23Z]); the maintainer asked for one more
measurement first, which passed, and the change was still wrong on prose.

## Mistakes and how they were caught

- **A script cut the changelog.** Adding one link line to `CHANGELOG.md`
  for #325, a script merged the link lists of every release section and
  removed about 1,300 lines; the commit was pushed, then reverted in a new
  commit (no force-push) and the edit made by hand. The lead reported it
  [7f1c72b5 2026-12-08T04:01:17Z].
- **Mutants that survived.** Several new tests did not pin the rule they
  were written for: five rules each survived their mutant because one row
  tripped several rules (2026-12-06T06:10:25Z); floor mutants survived
  because the test database had no Gutmann text, so the rows were inert
  (2026-12-06T09:21:08Z); three more for #320 (2026-12-07T15:27:51Z); six
  survivors in #340's first run (PR #340 body); a mutant dropping
  `grants` from the #345 fix survived until a GFDL row was added
  (2026-12-17T15:56:37Z). Once a surviving mutant showed a guard redundant,
  and the guard was removed (2026-12-09T03:34:19Z). All `[7f1c72b5 ...]`.
- **Size and complexity ratchets.** `detector.py` went one line over its
  ratchet (2026-12-07T09:20:33Z); `database.py` and `detector.py` crossed
  the 707-line ratchet and `TableCache` the method cap in item 70's D2
  (2026-12-08T03:37:25Z); #345 moved per-call state into a new module,
  `matchcontext`, to keep `detector.py` under its limit
  (2026-12-17T14:53:59Z). Code was moved, no ceiling raised.
- **CI failures from outside the change.** #344's pylint failed on a long
  docstring line (2026-12-17T09:06:07Z); #338's type check failed because
  CI's mypy was now 2.5.0 and `main` failed the same check
  (2026-12-16T16:00:57Z); #314 failed a timing test on a busy runner and
  passed on a rerun (2026-12-03T09:34:31Z); on #336, CI's Python 3.14 job
  failed on `ResourceWarning`s from connections earlier tests had left
  open, which became item 90 (TDR-10:714-722).
- **Green but partial CI.** The lead said so each time rather than call a
  PR ready: no `test-all-os` label (#315 [2026-12-03T10:28:05Z], #327
  [2026-12-08T06:34:58Z]); a commit after the full run (#318
  [2026-12-06T05:29:21Z]); a label lost (#340 [2026-12-16T12:07:02Z]); a
  stacked PR whose base was another PR's branch ran only DCO (#326
  [2026-12-08T04:06:43Z], #340 [2026-12-16T16:07:47Z]). Partial CI was
  judged enough, with the reason, for #328 (one cell of a tool, no test or
  database code [2026-12-08T10:30:28Z]).
- **A sweep that missed.** The lead's 232-file sweep for #345 found only
  the intended move; it did not include short GNU notices named `LICENSE`,
  which the docs reviewer built (B1 above).
- **Tool limits.** `tools.cli_matrix` refuses root; for 0.10.2 the
  container could not create a user, and the maintainer's macOS run gave
  532 flags left unexplained [7f1c72b5 2026-12-10T06:39:00Z,
  2026-12-17T07:55:23Z]; for 0.10.3 it ran under a throwaway user, clean
  (1,325 executions [7f1c72b5 2026-12-17T14:53:21Z]). The proxy refused a
  branch delete; the maintainer did it [7f1c72b5 2026-12-10T06:06:24Z].

## Process rules in use

- **DCO on every commit, no AI co-author line.** Commits of an earlier
  branch carried "Claude authorship and trailers"; the lead recommitted
  them under the maintainer's name without those lines
  [7f1c72b5 2026-12-10T05:18:54Z]. PR bodies end with a generated-by
  footer instead (PR #319, #335 bodies).
- **Every PR states What changed / Why / Breaking changes.** #335 was
  opened without a body; the lead added one [7f1c72b5
  2026-12-10T06:21:44Z].
- **Small PRs, one item each,** stacked where one built on another (#326
  on #325, #340 on #338), docs and notes in their own PRs (#313, #316,
  #324, #329, #330, #332, #337, #347).
- **Full CI only with the label, counted only on the last commit**
  (`AGENTS.md`, Git and pull requests).
- **Token budget as a constraint.** "Token budget is short, so I'm keeping
  0.10.2 to the revert and moving the smaller findings to the roadmap"
  [7f1c72b5 2026-12-10T06:59:10Z]; the maintainer on 2026-12-16: "the
  token is reset now. we can do tests that are needed" (07:19:54Z).

## Threats to validity

- One transcript, written by the lead; the reviewers' reports are read as
  the lead received them. Two of the three pre-release reviewers' reports
  are known only from a compaction summary
  [7f1c72b5 2026-12-17T16:12:23Z].
- Review rounds are counted from TDR and the transcript; rounds a PR body
  or TDR does not name may be missing.
- Timings of regexes are the reviewers' runs on one container, not
  repeated by the lead except where cited.
- The decisions are quoted from the maintainer's typed messages; check
  them with the maintainer before publishing.
