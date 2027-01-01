---
Created: 2026-10-05
Last-Modified: 2027-01-01
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Paper notes — index

Raw material for an academic write-up of licenseid: the system, its
evaluation, its supply-chain work, and how one developer built it with AI
coding agents. These are notes, not a draft. Every claim cites a source
(repository file and line, pull request, commit, or session transcript and
timestamp) so that it can be checked before it is cited.

Covers 2026-04-27 (first commit) to 2026-11-18 (0.9.0 prepared; its release PR
is #228 and it holds PRs #201 to #227), then releases 0.10.0, 0.10.1, 0.10.2
(2026-12-10), 0.10.3 (2026-12-20), 0.10.4 (2026-12-23), 0.10.5 and 0.10.6
(2026-12-24), 0.11.0 (2026-12-29), 0.11.3 (2027-01-01), and two comparisons with
other tools (the Hayaku scanner, ScanCode's rules; 2026-12-20 and 2026-12-21). Coverage is
uneven: the older files stop at 2026-10-07 (v0.4.3), `ai-sessions-0-5-0.md` at
2026-10-22 (v0.5.0), the 0.7.0 work (PRs #106 to #139, v0.6.0 PRs #96 to #101)
at 2026-11-03, the start of 0.8 (PRs #160 to #164) at 2026-11-06, and the
0.9.0 gates and session (`results-0-9.md`, `ai-sessions-0-9.md`) cover
2026-11-17 and 2026-11-18. The sessions between 2026-11-06 and 2026-11-16
(0.8.0 to 0.8.4, PRs #165 to #200) have no session file; their findings are in
`results-and-findings.md` 3.8 and 3.9 and in the PR records of
`working-docs/implementation/`.

## Files

| File | Content |
| --- | --- |
| [system-design.md](system-design.md) | Tiers, scoring, normalisation order, database gate, caches; rejected paths |
| [results-and-findings.md](results-and-findings.md) | Datasets, accuracy, speed, technical findings (RapidFuzz, SQLite, SPDX, streams); what real PyPI values look like and what the 0.7.0 rules read (3.5 to 3.7); one answer for a whole input, and where text matching stops, CJK included (3.8); the unstated variant of a bare ID and `EXACT` by list (3.9); token set scoring and duplicate versions (3.10); stray marks, hidden characters and escapes around a declared value (3.11); whose "or later" a version phrase in a README is (3.12) |
| [process-and-validity.md](process-and-validity.md) | Process lessons in the repo; threats to validity; open questions; future work |
| [history.md](history.md) | Timeline, releases, metrics, complexity ratchets, SBOM chronology |
| [ai-sessions-early.md](ai-sessions-early.md) | Human–AI sessions, July to mid-September: decisions, mistakes, patterns |
| [ai-sessions-recent.md](ai-sessions-recent.md) | Human–AI session, 19 September to 5 October: decisions, mistakes, patterns |
| [ai-sessions-0-5-0.md](ai-sessions-0-5-0.md) | Human–AI session, release 0.5.0 (20 to 22 October): sources, reviews, mistakes |
| [ai-sessions-0-6-0.md](ai-sessions-0-6-0.md) | Human–AI session, release 0.6.0 (24 to 28 October): loose IDs, `resolve()`, review yield |
| [ai-sessions-0-7-plan.md](ai-sessions-0-7-plan.md) | Human–AI session, Pitloom 0.21.0 and the 0.7.0 resolver plan (27 to 28 October): evidence, review yield, mistakes |
| [ai-sessions-0-7-0.md](ai-sessions-0-7-0.md) | Human–AI work, 0.7.0 resolver (28 to 29 October): lead, authors and reviewers, review yield with numbers, maintainer decisions, incidents |
| [ai-sessions-0-7-0-release.md](ai-sessions-0-7-0-release.md) | Human–AI work, 0.7.0 release run-up (29 to 30 October): rename, CLI output for people and agents, a circular dependency, Windows bug class, whole-release review and API freeze; state and plan |
| [ai-sessions-0-8-start.md](ai-sessions-0-8-start.md) | Human–AI work, start of 0.8 (5 to 6 November): `detect()` asks `resolve()` first, the sampler, side sessions, review yield, a failure recorded as an absence, a lost push |
| [results-0-9.md](results-0-9.md) | Release 0.9.0 gates: accuracy against v0.8.4 (no right answer turned wrong), speed with an A/A twin (slower overall, accepted), review yield |
| [results-0-9-3.md](results-0-9-3.md) | Release 0.9.3 gates against v0.9.2 (real files, speed, packaged bundle); files of several licence texts: options measured, SPDX semantics, decision (item 59); template variables in a whole-text fit (item 64) |
| [results-0-10.md](results-0-10.md) | Release 0.10.0 (new detection engine) against v0.9.4: speed by kind, one call, memory, database size; labels, fixtures, standard headers; negative results (a rule that failed an independent review, a tie rule deferred, a byte-code cache that skewed the timing); threats; after the merge: a fact that depends on the SQLite version, a defect that moved out of a harness's sight, how often a slash between two IDs is ambiguous; how often a licence file repeats (item 76); look-alikes beside a text found whole (PR #256: what stays, what two harnesses could not see, aged reproducers, the effect on the consumer); a length ratio that read as a measure (`coverage` capped at 1, PR #257) |
| [results-hayaku-speed.md](results-hayaku-speed.md) | Speed and accuracy of licenseid against the Hayaku scanner on licence texts and package files; Hayaku's setup problems; threats |
| [results-scancode-rules.md](results-scancode-rules.md) | Exact matches of ScanCode's licence rules, ScanCode itself and the List's header templates against licenseid on real licence notices: right, wrong, several; how many rules; what still needs a decision; threats |
| [ai-sessions-0-9.md](ai-sessions-0-9.md) | Human–AI work, release 0.9.0 (17 to 18 November): layers, decisions, mistakes |
| [ai-sessions-0-10.md](ai-sessions-0-10.md) | Human–AI work, release 0.10.0 (27 to 28 November): prototype, plan, layers, a mix of agents; what only the full CI run and the release gates found; mistakes; a side session from plan to merged pull request (PR #256) |
| [ai-sessions-0-10-1.md](ai-sessions-0-10-1.md) | Human–AI work and findings, release 0.10.1 (2 to 3 December): one rule for declared values, measured before a refusal; a small fix reviewed anyway; gates as a difference; user docs audited line by line (examples passed, rules were stale); mistakes |
| [ai-sessions-0-10-4.md](ai-sessions-0-10-4.md) | Human–AI work for 0.10.4 (2026-12-20 to 23): evidence first and a closed list of shapes, decisions delegated with a revert path, a second model consulted, what reviews caught, mistakes, a speed claim kept to licenseid |
| [results-0-10-4.md](results-0-10-4.md) | Release 0.10.4 (2026-12-23): a choice of licences in prose beside its texts, the kernel's dual BSD/GPL text, "version 3 or greater"; sets and numbers; negative results (shapes counted and left); gates |
| [results-0-10-5-6.md](results-0-10-5-6.md) | Releases 0.10.5 and 0.10.6 (2026-12-24): no answer where two licences fit, RapidFuzz 4, kept answers, 20,000 real files; choices that are only named or written as links; a word inside a word; a denied licence, and what a sample of real texts cannot show; limits; threats |
| [results-0-11-0.md](results-0-11-0.md) | Release 0.11.0 (2026-12-29): every difference between a text and one licence's List text; what an optional part of a template can hide; sets, numbers, limits, threats |
| [results-0-11-3.md](results-0-11-3.md) | Release 0.11.3 (2027-01-01) against 0.11.2 on 19,390 real texts; a template whose words are not those of its own text; a tag deep in a file; limits |
| [ai-sessions-0-10-5-6.md](ai-sessions-0-10-5-6.md) | Human–AI work, 0.10.5 and 0.10.6 (23 to 24 December): merges delegated under conditions, one report become a class of defects, three review rounds of one rule, a check that hid its own failure, mistakes |
| [results-0-10-2-3.md](results-0-10-2-3.md) | Releases 0.10.2 and 0.10.3 (untagged on 2026-12-20): GNU and MPL notices, exception texts, families, a grant sentence, no half of a choice, the file name in the CLI; sets and numbers; negative results (the "-only" score reverted before 0.10.2, the tie nudge kept, a fix dropped); gates; threats |
| [ai-sessions-0-10-2-3.md](ai-sessions-0-10-2-3.md) | Human–AI work, 0.10.2 and 0.10.3 (3 to 20 December): review yield per PR, super-linear regexes found only by review, a blocker found by a downstream-style docs reviewer, reviewers' claims checked, measurement before refusal, maintainer decisions, mistakes |
| [dataset-licence-values.md](dataset-licence-values.md) | A dataset of declared licence values (PyPI top 10,000, parity corpus): content, uses, what publication needs; plan for a question, answer and reason corpus across package managers (MSR 2027 Data and Tool Showcase) |
| [licence-aliases.md](licence-aliases.md) | The other names of licences `resolve()` reads, from its three tables: BSD aliases (#170), titles of a licence text, trove classifier names; the source of each, the PyPI projects that declare it (by name), what is refused and why; references |
| [licence-urls.md](licence-urls.md) | How real package metadata writes a licence as a URL (Maven, NuGet, npm, PyPI, crates.io), what the List's `seeAlso` reads of it, the unread keys, ScanCode key collisions, and the alias candidates with evidence and decisions (#14) |
| [collection-criteria.md](collection-criteria.md) | Which packages of six channels the corpus samples, from where and why; frames, pinned versions, what is recorded; open choices |
| [resolver-flow-and-canonicalisation.md](resolver-flow-and-canonicalisation.md) | Pointer to `docs/resolve-flow.md` and `docs/expression-canonicalisation.md`: reader order, canonical form, differences from SPDX Annex D, two canonical orders |

## Method

Compiled on 2026-10-05 by four read-only agents, then merged and edited:

- the repository's `working-docs/`, `AGENTS.md`, `README.md`,
  `benchmarks/summary.md` and `tests/fixtures/README.md`;
- `git log` (287 commits), 62 merged pull requests, releases and
  `CHANGELOG.md`;
- four Claude Code session transcripts (2f8ddbaf, 1e8f3cea, 60627469,
  b30f2d8e), reduced to user-typed messages, assistant text and compaction
  summaries (no tool output), plus the agents' persistent memory files.

Session citations read `[session-prefix timestamp]` (UTC). The transcripts
stay outside the repository; the extracts were made in a scratch
directory and are not kept. Counts of review rounds per PR are
approximate. Remarks marked **[observation]** are a compiling agent's
inference, not a claim made in the repository.

## Project at a glance

- SPDX licence identification from text, IDs, names, tags and manifest
  fields. Tiers: 0.5 markers (tags, `license` fields), 0 short text (IDs,
  names), 1 SQLite FTS5 trigram recall, 2 RapidFuzz ranking. A Java tier
  (SPDX `tools-java`) was removed on 2026-09-19.
- Python ≥3.10, Apache-2.0, 25 modules and 6,845 lines in `src/`; 14,738
  lines of tests, 2,514 collected test cases (2026-10-05).
- On 2026-11-18 (0.9.0 candidate): 82 modules and about 20,900 lines in
  `src/licenseid/`, about 64,700 lines of tests, 17,277 collected test cases,
  29 release tags (to v0.8.4).
- By 2026-10-05: 15 releases in 161 days; 35 of the 62 merged pull requests
  landed in the last 19 days, mostly hardening and testing: between v0.3.7 and
  v0.4.0 test code grew 8.8x and source 1.6x.
- One developer, who makes every commit, push and merge; AI agents work
  locally. Explicit AI attribution in git is sparse (10 commits).
- licenseid is the licence engine of the Pitloom SBOM generator, by the same
  maintainer, and Pitloom builds licenseid's own SBOM.

## Candidate angles for a paper

1. **Hybrid licence identification.** Recall by FTS5 trigrams, precision by
   RapidFuzz, a cheap probe gate before the costly alignment, and markers
   for declared licences. Evaluated on 59,738 queries over 695 licences;
   mixed-content Recall@1 +55.2 pp from marker detection.
2. **The SPDX matching guidelines in practice.** The order of
   normalisation steps matters (idempotence). Guideline 9 (remove copyright
   notices) cost 0.72% recall, because the copyright boilerplate was
   accidental signal between near-duplicate licences. Identical bodies
   (`-only`/`-or-later`, GFDL) can only be told apart by the grant.
3. **Performance traps in fuzzy matching.** RapidFuzz cost follows
   characters, not words; a per-word limit tuned to clear every fixture lost
   Japanese text. Each fix to input reading added the next quadratic path.
   A `score_cutoff` that is provably identical for the winner cut
   Recall@30 by 7.93 pp, and only the full benchmark showed it.
4. **AI-assisted engineering by one developer.** Review loops with a
   different strategy per round, characterisation tests before refactors,
   mutation checks, differential tests, a real-shell CLI matrix that found
   what pytest could not, exact complexity ratchets, and a taxonomy of agent
   mistakes by who caught them (the agent's own reviews, tests, CI, the
   matrix, the user). The human kept the design decisions, the git writes
   and the accuracy-versus-speed trade-offs.
5. **SBOM correctness.** Re-embedding an SBOM into a finished wheel left
   stale `RECORD` and self hashes while a schema validator still passed;
   the fix was to ship the build hook's SBOM, check the hashes, and sign
   it. The findings went upstream into Pitloom 0.20.0.
6. **A dataset of declared licence values.** 462 distinct strings that
   the 10,000 most downloaded PyPI projects declare, and 140 parity values
   with two tools' answers (PR #110). Needs a gold standard, a datasheet and
   clear rights before release; see `dataset-licence-values.md`.

## Headline findings (details in the files above)

- Probe gate: about 93% of match time was RapidFuzz; benchmark wall time
  4,925 s → 1,394 s (secondary source: agent memory, see below).
- CLI cold start 125 ms → 31 ms (lazy imports). 4,000 distinct tags
  9.0 s → 1.85 s → 0.52 s (one connection per call, then a table cache).
- A 2,000-character token 5.0 s → 0.04 s once guards counted characters.
- The real-shell CLI matrix (about 1,200 cells, five shells): every flag it
  raised was a defect the test suite could not reach, including a locale
  crash in a dependency (`py-spdx-license` under eucJP); the fix was merged
  upstream on 2026-11-10 and is not in a release (2026-11-18).
- Characterisation tests found pre-existing bugs in 3 of 5 refactors.
- Agent incidents worth reporting honestly: a CLI-matrix cell with `HOME`
  unset deleted the developer's real licence database (2026-09-19); in July
  an agent ran `update --force` against the real cache unnoticed; an agent
  committed and force-pushed unasked (2026-09-17), which led to the
  "user does all git writes" rule.
- The agent pushed back with data when the user's premise was wrong (the
  Action's SBOM "looked richer" but had stale hashes and lost fields).

## Paths that moved on 2026-12-24

The notes cite files of `working-docs/` by the path, section and line they
had when a note was written; those citations are left as written. Where a
path is no longer in the tree, read the file as it was with `git show
v0.10.4:working-docs/<path as cited>`, or go to where its content is now:

| Cited as | Now |
| --- | --- |
| `design/exception-texts.md`, `design/exception-texts-evidence.md` | `implementation/exception-texts.md` (the evidence is its section "The count before D3") |
| `design/first-text-answer-plan.md`, `design/texts-ranking-evidence-plan.md`, `design/speed-0-10-plan.md`, `design/speed-0-10-evidence.md`, `design/resolver-0-7-evidence.md` | the same names in `implementation/` |
| `design/resolver-0-7-review.md` | `implementation/resolver-0-7-decisions.md` |
| `design/resolver-0-7-plan.md` | removed; its findings, D1 and Q1 to Q9 are in `implementation/resolver-0-7-decisions.md` |
| `design/matching-rules-redesign.md` | removed; its open areas 1 to 3 are in `design/evidence-and-decision.md` |
| `design/new-matcher.md`, `design/optimization-recommendation.md` | removed |
| `design/probe-anchored-windowing-plan.md` | removed; what is kept is section 2 of `implementation/matching-before-0-10-speed.md` |
| `implementation/performance-optimization.md`, `implementation/speed-optimizations.md` | `implementation/matching-before-0-10.md`, sections 1 and 3 |
| `implementation/speed-optimizations-round-2.md` | `implementation/matching-before-0-10-speed.md`, section 1 |
| `implementation/threshold-optimizations.md` | `implementation/accuracy-optimizations.md`, section 7 |
| `implementation/accuracy-optimizations.md`, sections 2, 8, 9 and 13 | `implementation/matching-before-0-10.md`, section 2 |
| `implementation/whole-texts.md`, section 10 | `implementation/template-variables.md` |
| `implementation/whole-text-first.md`, section 11 | `implementation/first-text-floor.md` |
| `implementation/tech-debt-resolved-0-9.md`, entries from 2026-11-18 | `implementation/tech-debt-resolved-0-9-1.md` (the entries of 2026-11-17, items 47, 50, 51 and 54 among them, stay) |
| `implementation/tech-debt-resolved-0-10-3.md` (`TDR-103`), entries of 2026-12-24 | `implementation/tech-debt-resolved-0-10-5.md` (no line cited as `TDR-103` moved) |
| "Rules of the readers" (`spdx-expression-reading.md`), "Detail moved from AGENTS.md" sections | `implementation/agent-rules.md` |

## Before citing anything

- **Run a fresh full benchmark** (`bench_compare.py`, about 2 h). The
  latest recorded run is from 2026-07-20, before PRs #53 to #76.
- `benchmarks/summary.md` (removed in 0.9.0; `git show
  v0.8.4:benchmarks/summary.md`) labels both columns `main` while its tier tables
  say `license-marker`; its "precision 1.85%" is not defined anywhere; it
  still shows `id_casing` 80% and `id_deprecated` 0% after the case-fold
  fix landed. Fix or explain these.
- The 4,925 s → 1,394 s figure is only in agent memory; confirm it from a
  benchmark output or re-measure.
- Fixtures come from the same SPDX texts the system indexes (closed world),
  and the mixed-content templates were generated with LLM help from
  proportions with no stated method.
- Check quoted user messages and session details with the developer before
  publishing them.
- Review yield for 0.6.0 (`ai-sessions-0-6-0.md`): an outside review after
  the agent's last round found a medium bug on the full database that a
  four-row test database could not show. Use it as a case, not a rate.
