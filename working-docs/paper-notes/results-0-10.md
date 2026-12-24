---
Created: 2026-11-28
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Results for 0.10.0, the new detection engine

Measured on 2026-11-28 on one developer machine (macOS, Python 3.10, SPDX
License List 3.29.0), comparing the tree built for 0.10.0 (not released)
with release 0.9.4. Source of every figure unless another is named: the
compare report `L27-vs-0.9.4-final.txt` of the final gate run (kept outside
the repository, in the maintainer's `.claude/speed-0-10/reports/`), made
by the harness `benchmarks/speedgate` and the plan
`working-docs/design/speed-0-10-plan.md` (section 6 holds the sets and the
gates). The report names a real file only by a key such as
`real:f3b34c66:LICENSE`.

## What changed in the method

- Candidates for Tier 1 come from word 3-grams of the List texts, stored in
  SQLite as one blob of text numbers per gram, instead of an FTS5 trigram
  query (`working-docs/implementation/gram-postings.md`,
  `gram-candidates.md`).
- A text the input holds whole is looked for first, on one candidate set;
  when one is found, Tier 2 scores its group and three runner-ups only
  (`working-docs/implementation/whole-text-first.md`).
- Tier 2 aligns, by characters, the region of a text that the input's word
  codes locate, not the whole text
  (`working-docs/implementation/word-region.md`).

## Speed

CPU seconds, base over candidate, summed over each set; an A/A twin of the
base took 0.994 of the base, the widest kind differed by 1.01 times.

| Set (inputs) | 0.9.4 s | 0.10.0 s | Times |
| --- | ---: | ---: | ---: |
| Core (868) | 340.5 | 19.5 | 17.5 |
| Real licence files (300) | 140.46 | 5.81 | 24.2 |
| Long fixtures, clean (68) | 23.87 | 1.51 | 15.8 |
| Long fixtures, 20 % of characters distorted (68) | 14.31 | 2.05 | 7.0 |
| Short fixtures (160) | 15.47 | 0.72 | 21.4 |
| Many-text files, clean (55) | 71.87 | 31.20 | 2.3 |
| Many-text files, cores only (12) | 3.69 | 0.69 | 5.4 |
| CJK (24) | 3.34 | 0.39 | 8.6 |
| Options (36) | 9.53 | 0.77 | 12.4 |
| Stress, 300 KB of kana prose (1) | 0.26 | 0.27 | 0.9 |
| Stress, one MIT text on one line (1) | 0.30 | 0.01 | 35.9 |

- Real file median 329 ms to 8.7 ms. Prose (473 inputs) 11 to 16 times;
  standard headers 18 to 23 times.
- One call in a fresh process (minimum of 11, byte-code cached): a real MIT
  file 770 to 93 ms, BSD-3-Clause 1,348 to 110 ms, Apache-2.0 273 to 109 ms,
  the GPL-3.0 text 577 to 178 ms; `resolve` of an ID 88 to 63 ms; `detect`
  of an ID value 91 to 79 ms.
- Peak memory 97 MB (0.9.4: 107 MB). Database file 17.9 MB (24.7 MB;
  `working-docs/implementation/plain-text-table.md` section 2).
- Four threads over 150 items: 0 answers differ from one thread.
- Not measured by the harness: the 462 PyPI values (1.39 s to 0.84 s,
  measured earlier in the work, `working-docs/design/speed-0-10-plan.md`
  Outcome), the accuracy test and the golden (both pass in the test suite;
  no golden answer moved).

## Answers

- Labels of 225 real files with one declared ID, at 0.85: agree 182 to 193,
  other 19 to 14, none 24 to 18.
- Fixtures at 0.85: right 419 to 418, wrong 46 to 46; at 0.7 right 457 to
  460, wrong 65 to 61. The one right answer lost is the last 300 characters
  of `HPND-sell-variant-MIT-disclaimer-rev`, now `HPND-sell-variant` 0.9681
  (`working-docs/implementation/whole-text-first.md`, section 5).
- `TEXTS`: 0 of the inputs moved. Damaged stored data: 29 kinds equal their
  reference build.
- The 79 standard licence headers of the List, right / wrong / none at 0.85:
  as given 56 / 11 / 12 to 54 / 10 / 15; with placeholder lines cut 52 / 13
  / 14 to 49 / 15 / 15. The `-or-later` GFDL-1.2 header and the cut GFDL-1.3
  headers now answer `GFDL-1.1-invariants-only`: their wording equals the
  notice in the GFDL-1.1 text, so the two score almost the same, and which
  wins moves with the window Tier 2 aligns (roadmap item 71,
  `working-docs/design/tech-debt-roadmap.md`).

## Negative results worth reporting

1. A rule that passed its author and failed a reviewer. For thirteen pairs of
   List texts in which one holds the other whole, a fix (Tier 2 also scores
   the text that shares the most grams; a runner-up that holds the text found
   is kept) was measured on its author's 3,000 inputs and the project's
   harness with no loss. An independent adversarial review then found 17
   right answers turned wrong and 7 wrong answers where there was none
   before, at 0.85, for 8 gained, and up to 24 times the cost of a call.
   The rule was taken out (roadmap item 77). A rule measured on its
   author's inputs only has not been measured.
2. The tie rule for fragments that several texts hold, deferred. On 12,136
   slices of List texts (8 to 120 words), 2,557 are held by several
   licences; 0.9.4 names one holder in 1,953 and another licence in 30, the
   0.10.0 engine 1,989 and 3. A rule of no answer on a tie removes 1,963 of
   the 1,989 and moves no real file of 300, but it refuses the standard
   `GPL-3.0-or-later` header, the `BitTorrent-1.0` header and the Apache-2.0
   header without its copyright line, so it waits for item 71 (roadmap item
   72).
3. A measuring mistake. The session's environment set
   `PYTHONDONTWRITEBYTECODE=1`; the harness children inherited it and
   compiled every module again, so the one-call timing of a real MIT file
   read 152 ms where the same code with a byte-code cache, as an installed
   package has, took 93 ms. The harness now gives each child its own cache.

## Threats to validity

- One machine; the 1-minute load was about 2 during the runs, and the
  report flags the core, headers, many-text, memory, one-call, prose and
  roadmap sets as busy at its limit of 2.0, so times are read as ratios
  against the A/A twin.
- The fixtures are made from the List's own texts (a closed world), and the
  rules were chosen on the core set; the hold-out set of plan section 6.1
  (real files of another ecosystem) is not part of this run.
- 225 labelled real files, with known label errors (a declared licence is
  not the licence of every file in a package).
- Windows was not run, nor `tools.cli_matrix`, in this measurement. Both
  ran before the release: see "After the merge" below.
- Three gates failed and were accepted or deferred: fixtures right 419 to
  418 (the plan's stated exception), the real file `real:f3b34c66:LICENSE`
  at 211 ms against a limit of 200 ms (2,059 ms in 0.9.4; roadmap item 78),
  and the headers above (item 71).

## After the merge: what the release checks added

Sources: PR #249 and PR #250, their CI runs, the session of 2026-11-28
([ai-sessions-0-10.md](ai-sessions-0-10.md)).

- **A database fact that depends on the SQLite version.** An FTS5 table
  whose `data` shadow table is missing can be dropped by SQLite 3.50.4,
  3.51.0 and 3.54.1 and not by 3.46.0 (`vtable constructor failed`);
  without `config` none drops it. Measured with one script on four
  interpreters of one machine. A test of damaged files written on one
  SQLite states that SQLite's behaviour, not the package's.
- **A defect that moved out of the harness's sight.** Loading the
  expression parser at first use removed nine flags of the CLI matrix (a
  crash of the parser under `ja_JP.eucJP`, roadmap item 2) and cured
  nothing: an `AND` or `OR` value still crashes. One cell per locale now
  resolves such a value; 2,934 executions, one known flag.
- **How often a slash between two IDs is ambiguous.** Over all 547,600
  ordered pairs of the 740 List IDs of the test corpus, the value `A/B`
  reads as `A OR B` except for two pairs that the table refuses by name
  and two that are also one List ID with a dash (`HPND-doc`,
  `HPND-Intel`). The second two fail a benchmark that had failed since it
  was written, in 0.8.4 (roadmap item 63, which names one of them; the
  count over all pairs is new).
- **Published artefacts.** Wheel 1,764,211 bytes, sdist 1,763,419 bytes,
  both with List 3.29.0; a clean install builds a database of 17,879,040
  bytes with no network, and one `detect` of an MIT file takes 0.08 s of
  wall time there.
- **Hold-out set, still open.** The engine's numbers were chosen on real
  files of Python packages and on fixtures cut from the List. A separate
  benchmark project holds declared values of other ecosystems today, not
  licence files; its planned licence-text part is the hold-out set.
- **A consumer's sweep (reported, not run here).** Pitloom ran
  `detect --json --top 1` on the 223 licence files of one Python 3.10
  environment with 0.9.4 and with 0.10.0 (its handoff of 2026-11-28):
  no answer lost, three real changes (two files now answer `MIT`, one
  reason changed), 14 files that are no licence move from `below
  threshold` to `no match`, and the sweep takes 6 s where it took
  minutes. Run here on 0.10.0, with its numbers: eight of its files
  that hold a whole text and get no answer, four because the file
  holds more than the text (score 0.16 to 0.76), four because several
  texts are found (roadmap item 82).

## After 0.10.0: look-alikes beside a text found whole

Source: `working-docs/design/texts-ranking-evidence-plan.md` (section 3),
measured 2026-11-28 on release 0.10.0 with a prototype; 1,704 inputs of the
speed gate sets and the 1,099 texts of the golden.

- **Rows a consumer reads as doubt.** A verbatim Apache 2.0 file answered
  `Apache-2.0` 1.0 with `Pixar` 0.9947 and `ImageMagick` 0.9871 beside it,
  and a consumer that treats a row within 0.01 as a tie left the file
  undecided. Leaving out the look-alikes that nothing in the input names
  changes the first result in no field on no input, removes 1,684 rows of
  587 inputs (gate) and 881 of 311 (golden), and clears a row within 0.01
  of the answer on 138 and 38 inputs (the built tree against 0.10.0).
- **Negative result: two forms that read as one rule.** Dropping the
  look-alikes after scoring and not scoring them differ on 15 of 2,803
  inputs, and one first row moves: a look-alike that a marker in the text
  also names comes back by the marker's path, where nothing leaves it out.
- **Negative result: a rule that passed two harnesses and failed a
  review, again.** "Leave out every look-alike scored beside the text
  found" moved no first row on those 2,803 inputs nor in the golden. An
  independent review with made-up inputs (a declared ID above a List text,
  the four values of `variant`; about 143,000 runs) found the first
  result's similarity and coverage set to 0, a declared licence's row lost
  and warnings lost: later steps read the rows removed. The rule built
  keeps a look-alike that the input or the caller names as 0.10.0 did.
- **Negative result: the wider rule.** Dropping every row that `TEXTS` does
  not name moves no first row either, but removes the row of the labelled
  licence in three more real files (a licence the file names in prose).

- **What still stands beside the answer.** A licence the input names is
  kept, look-alike or not: on 32 of the 1,704 gate inputs such a row
  scores 0.85 or more beside a text found whole (`AGPL-3.0-only` 0.986
  beside the `GPL-3.0` text, which names it in its section 13), and on two
  inputs it prints the answer's public score of 1.0. The rule clears the
  doubt a look-alike makes, not the doubt the file itself states.
- **What the two harnesses could not see.** The review's main sweep (826
  List texts, 12 shapes, 8 to 15 option sets; 127,665 runs) also found no
  first result changed. Every defect needed a licence declared by ID above
  another licence's text: 11 hits in 640 runs of one such shape, 21 lost
  warnings in 4,608 runs of another, 71 changed lower rows. Neither the
  real files nor the fixtures hold that shape. After the fix, 10,080 runs
  of those shapes over 125 List texts differ from 0.10.0 only in rows
  removed (the sweep was stopped at 125 of 276 texts).
- **Inert tests, counted.** Of the tests written for the first build,
  three pass on the code of 0.10.0 too (a guard, a case with no narrowing,
  one assertion of two); the review named them. 14 mutants of the built
  rule are killed.
- **Measured, not built.** Naming the three look-alikes without scoring
  them gave the same rows as the first build on all 2,803 inputs and took
  the core set from 19.7 s to 17.7 s of CPU (one process, a busy machine).
  It was not measured again on the rule as built.
- **Reproducers age.** Of the two real files the roadmap item named, both
  answered right on 0.10.0 before any change (`MIT` 0.9197 and 0.9641);
  one still had a look-alike 0.0004 under the answer. Of the item's 25
  files, 17 answered the text found, 4 named it under 0.85, 2 answered a
  licence a marker names and 2 had no result. The item was written
  against 0.9.3; the work it asked for was mostly done by the engine of
  0.10.0, and the count is what showed it.
- **Effect on the consumer.** Pitloom lets a stated licence win a tie
  within 0.01 of the top. With the look-alike gone, a stated `JSON` over a
  verbatim MIT text is no tie any more: the text answers. That is the
  decision's intent, and a change of behaviour in the consumer that no
  test of this project sees.

## After 0.10.0: how often a declared value repeats (item 76)

Measured 2026-11-30 on `main` at `008c4c4` (0.10.0 and two PRs), List
3.29.0, a database `update` built, Python 3.10, best of 30 calls (10 for a
text) with the detector kept loaded. Source of the counts:
`tests/fixtures/pypi_values_2026-10.tsv` (the top 10,000 PyPI projects of
October 2026; 9,353 state a value, 462 distinct values, with the projects
of each).

| Measure | Value |
| --- | --- |
| Calls that repeat a value seen before, in one pass over the 9,353 | 8,892 (95.1 %) |
| Share of the projects the top 1, 3, 10, 50 values cover | 33.8 %, 61.5 %, 81.9 %, 91.7 % |
| Top values | `MIT` 3,164; `Apache-2.0` 1,543; `MIT License` 1,047; `BSD-3-Clause` 409 |
| `resolve("MIT")`, `resolve("Apache Software License")` | 0.23 ms, 0.28 ms |
| `detect(license_id="MIT")`, `detect(text="MIT")` | 0.59 ms, 0.56 ms |
| `detect()` on the Apache-2.0 text, on the GPL-3.0 text | 35 ms, 133 ms |

A declared value repeats almost always, but a repeated call costs under
0.6 ms: a cache of answers would save at most about 5 s over 10,000
packages, against the four conditions item 76 sets for it (warnings again,
a copy of the result, a key with every option and the database stamp, a
bound under threads). A licence text costs 60 to 230 times more; how often
the same file repeats among real packages was not measured: the repository
holds no sample of licence files by package, so that share is the one open
number. Method: the repeat share counts, in the fixture's `projects`
column, every call after the first of each value; the times are
`time.perf_counter()` around one call, after a first call that loads the
detector and the texts.

## After 0.10.4: how often a licence file repeats (item 76)

Measured 2026-12-23 on `main` at `dcc9e15` (0.10.4), List 3.29.0, a
database `update` built, Python 3.10 on Linux, one detector kept loaded,
one call per distinct file. Frame: the top 5,000 PyPI projects of the
`top-pypi-packages` list (hugovk; downloads; its `last_update` read the same
day as 2026-12-01); for each, the latest release on PyPI that day and its
smallest `none-any` wheel if any, else its smallest wheel, yanked ones left
out. Its licence files are the members, in any case, `licenses/**` of the
root `*.dist-info/` and `LICEN[CS]E*`, `COPYING*`, `NOTICE*`, `COPYRIGHT*`
and `UNLICEN[CS]E*` there, read from the wheel by HTTP range requests; a
file is its bytes (SHA-256).

| Measure | Value |
| --- | --- |
| Projects with a licence file; no wheel; a wheel without one; failed | 4,275; 171; 553; 1 |
| Licence files, distinct | 5,165; 3,549 |
| Calls that repeat a file seen before, in one pass | 1,616 (31.3 %) |
| The same, white space folded | 1,798 (34.8 %) |
| The same, lines with `copyright`, `(c)` or `©` dropped and white space folded | 3,708 (71.8 %) |
| Repeats, a file counted once per family of names (`types-*`, `mypy-boto3-*` and `boto3-stubs*` one family, else the first word of the name) | 794 of 4,343 (18.3 %) |
| Distinct files seen once; of them, the same as another without copyright lines | 3,183 (89.7 %); 1,970 |
| Most repeated | two Apache-2.0 texts (11,357 and 11,358 bytes) 217 and 196 times; MIT of `boto3-stubs` 91, of Azure 89; typeshed's Apache-2.0 (mypy, `types-*`) 59 |
| `detect(text=...)` per distinct file | median 19 ms, 90th percentile 65 ms; the most repeated Apache-2.0 texts 42 to 99 ms |
| All 5,163 calls (two binary files left out); saved by an answer kept by bytes | 260 s (50 ms a call); 110 s (42.4 %) |
| The same, a file counted once per family | 198 s; 49 s (24.6 %) |

A licence file repeats far less often than a declared value (31 % of calls
against 95 %), but a repeated file is mostly a long one, so a cache keyed by
the bytes would save 42 % of the time of `detect()` over the files of these
packages: about 21 ms a file on average, 68 ms for each repeated one. About
half the share is a few publishers' many packages (boto3 stubs, typeshed's
`types-*`, Azure, Google, Airflow providers): counted once per family of
names it is 18 %, and the saving 25 %. Folding white space adds 3.5 points;
the copyright lines are what keeps most files apart (dropped, 72 % of calls
repeat), and a key that drops them would no longer be the input. One CLI call
gains nothing.
Method: the share counts every file after the first of its SHA-256; the
saving sums, for each distinct file, its time times its repeats; the time is
`time.perf_counter()` round one `detect(text=...)` of the text
`textinput.decode_input` reads, after a first call loads the detector; a
file with a NUL is binary and left out. The files are other people's, so the
sample is not in the repository; the tool that takes and counts one is
`tools/pypi_licence_files`. Written after this count, it gave the same
numbers on 2026-12-24, with the same list of projects, but for the file
counted once per family: 796 of 4,345. Decided on these numbers: an opt-in cache
(`LicenseDetector(keep_answers=N)`, PR #381).

## After 0.10.0: a whole text found and no answer (item 82)

Source: `working-docs/design/first-text-answer-plan.md` (sections 1, 3 and
6), measured 2026-11-28 on `main` at `998de9d` (0.10.0 with PR #256 and
PR #257) by a side session with a prototype; counts not rerun by the lead.
500 licence files of Python packages on one machine (the 300 of the speed
gate among them), labels weak (the package's declared licence, twelve by
hand), and 1,368 gate inputs.

- **How often.** Of 500 files, 441 answer at 0.85. In 38 a List text is
  found whole and there is no answer: 12 score under the threshold
  (similarity is taken over the whole file, and the text found is 6 % to
  57 % of its characters) and 26 hold several texts. In 21 no text is
  found.
- **The first text is almost always the package's licence.** Under the
  threshold: the first ID of `TEXTS` is the first row's licence in 12 of
  12 and the package's in 11; the other is the licence file of a project
  vendored in a subfolder, right for the file and wrong for the package.
  Several texts: the package's in 23 of 26.
- **Negative result: the three misses cannot be told from the file.** A
  vendored `MIT` text placed before the project's own `Apache-2.0`, a
  `NOTICE` file, and a file named `LICENSES.third-party`. Two are told by
  the file's name and one by the licence the package states; the library
  sees neither, the caller both. In the 26 files the stated licence names
  exactly one ID of `TEXTS` in 24.
- **A rule that is safe only where it is not needed.** "Answer the first
  text found", applied where there is no answer today, changes none of the
  441 answers nor any of 1,368 gate inputs; applied to every file it turns
  one right answer wrong (a marker's `LGPL-2.1-or-later` against a first
  text of another licence).
- **Outcome.** The plan recommends documentation only for 0.10.1: a
  consumer reads `texts` in file order beside the stated licence and the
  file's name. An answer by a floor on the score waits for a count on
  files from outside this machine. Decision open on 2026-11-29; taken on
  2026-12-02 (next point).
- **Built after all, as a floor (PR #282, 2026-12-02).** Source:
  `working-docs/implementation/whole-text-first.md`, section 11. Where
  the top result is the first whole text found, its score is at least the
  fit of the part that holds it; similarity and coverage keep their
  meaning. On 372 licence files of the same machine, base against branch:
  8 answers gained, all right (5 by label, 3 by hand), none lost or
  changed.
- **Counted on files from outside the machine.** The root licence files
  of the 150 most downloaded npm packages (`npm-high-impact` 1.13.0) and
  the 150 most downloaded crates (crates.io), 430 files of 298 packages,
  labelled by the manifest's licence field read by `resolve()`. Answers
  at 0.85: 422 to 425; the label holds the three gained; none lost or
  changed. Top packages carry plain licence files: the floor moves 0.7 %
  of them, against 2.2 % (8 of 372) of the files installed on the
  developer's machine.
- **An independent review found what the counts did not.** No real file
  gave a wrong answer; an adversarial review of the diff built two that
  did (a `License:` line of another licence before the text; a part that
  fits two look-alike texts before it). Both became conditions of the
  floor.
- **Negative result: no position or share rule pays.** For the 11 real
  gains and the made-up sets (31 right, 2 wrong), every rule value that
  removes a wrong made-up answer takes at least 2 of the 11 real right
  ones: a real first text starts as late as 46 % into its file and is as
  small as 6 % of it. No rule was built.
- **A property lost, and accepted.** With the index of a damaged database
  built again in memory, the floor scores one text lower (0.9633 against
  0.9977, the same answer): that corpus has no variable parts to leave
  out. To be checked again after 0.10.1.
- **Threat.** The 500 files are those the rules of 0.10.0 were tuned on,
  plus files of the consumer that reported the cases. The outside files
  are the most downloaded packages of two registries: well kept, and
  mostly `MIT` or `Apache-2.0 OR MIT`.

## After 0.10.0: a length ratio that read as a measure (PR #257)

Sources: `working-docs/design/texts-ranking-evidence-plan.md` (section 7
and question 8; counts by a side session's prototype on release 0.10.0,
not rerun), PR #257, and
`working-docs/implementation/tech-debt-resolved-0-10.md` (item 80, finding
3; the probes of 2026-11-28 on the long-text fixture database).

- **What the value was.** `coverage` is the words of the input over the
  words of the licence text compared. It had no upper limit, and the
  documentation said that "well above 1" the input holds more than the
  text. Of 264 real licence files that answer, 184 had a coverage above 1
  and 52 above 1.05 (highest 3.68); on the gate sets 541 of 1,226 first
  rows (highest 263.8, a README).
- **It grew with prose, not with licence text.** A file twice the MIT
  text read 2.1059; Apache's header after 300 sentences of made-up prose
  read 2.311, with no licence text in the file. The consumer that
  reported it clamped the value and still read "above 1" as "more than
  one text".
- **Decision.** The public value is capped at 1, as the score is; the
  ranking keeps the raw value (a bonus up to 1.05, the limit of a
  marker's floor above 1.05). No answer, score, rank or reason moved on
  the golden (1,099 texts and 118 CLI records).
- **Negative result: the cap makes two cases read alike.** A whole text
  that the search of whole texts could not confirm, and a notice in a
  longer file, both read 1 with an empty `TEXTS`; before, 2.311 was
  plainly not "about 1". An independent review found it by a probe, not
  the tests: both rows the author wrote (two whole texts, a notice alone)
  passed. The answer was documentation: a coverage of 1 alone is no whole
  text, `TEXTS` and `EXACT` say what a file holds.
- **A number is cheap to print and costly to withdraw.** The ratio was
  one of the nine keys of every result since PR #68 (2026-10-02), with no
  stated range, and one consumer built a rule on its range.
  **[observation]** A value that a reader can mistake for a measure of fit
  needs its range stated when it is first printed.
- **Threat.** The 264 files and the gate sets are those of section "After
  0.10.0: look-alikes beside a text found whole"; the counts come from a
  prototype outside the repository.
