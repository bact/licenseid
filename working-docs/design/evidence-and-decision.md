---
Created: 2026-12-21
Last-Modified: 2026-12-21
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Evidence first, then a decision

Status: plan, agreed in direction on 2026-12-21; nothing built. Roadmap item
93 ([`tech-debt-roadmap.md`](tech-debt-roadmap.md)).

## Problem

`detect()` finds evidence and decides in the same code. The notice readers,
the name rules, the variant rules and the vetoes each read the input their
own way and settle the answer on the spot. On `main` after 0.10.3:

- 116 modules, about 30,300 lines, 173 compiled regular expressions.
- The text matcher (`gramselect`, `gramstore`, `textgrams`, `wordregion`,
  `regionalign`, `similarity`, `textlocate`, `textcorpus`) is 2,359 lines.
- The rules that interpret prose are 5,516 lines and 85 regular
  expressions in 15 modules: `gplheaders` (555 lines, 18), `markers` (704,
  11), `markerfloor`, `mplheaders`, `noticegrants`, `otherterms`,
  `classify` (377, 11), `grantsubject`, `namerules`, `namegnu`, `namehits`,
  `variants` (659), `variantstated`, `looseid` (573), `dropguard` (485).
- Each new phrasing has been a new regular expression and a new rule.
  Several review findings of 0.10.2 and 0.10.3 were in these rules: regular
  expressions that backtracked, a heading cut, two readers disagreeing on
  whose grant a phrase is.

A consumer cannot see what was found, only the answer, and so cannot apply a
policy of its own (a reviewer's, a company's, Pitloom's).

## The split

`detect() = decide(collect(input))`.

### Step 1: evidence

What the input holds, found exactly and reported in full:

| Kind | Found by | Exact |
| --- | --- | --- |
| `tag` | an `SPDX-License-Identifier` line | yes |
| `field` | a manifest's licence field | yes |
| `text` | a whole List text, through its template | yes |
| `exception` | a whole List exception text | yes |
| `notice` | a known notice phrasing, as data | yes |
| `reference` | "see the file COPYING", a URL, a name in prose | yes, as words |
| `near` | a text or notice above a measured similarity | no: a score |

- Each record: its kind, the expression the matched data gives, the
  identifier and version of that data (List 3.29.0, a rule file and its
  revision), its span in the input (lines, exact or none:
  [`line-numbers-for-texts.md`](line-numbers-for-texts.md)), and for `near`
  its measures (similarity, coverage) kept apart from any confidence.
- Evidence depends on the input's content alone. The file name and the
  manifest a value came from are facts of context, passed to step 2, not
  read in step 1 (`matchcontext._is_pure` reads the file name today). So
  the evidence of a content can be cached by its hash and decided again
  under another policy.
- A `reference` is recorded, not followed. "This file is under the GPL; see
  COPYING" is a notice without a version and a reference to `COPYING`;
  whether `COPYING` is GPL-2.0 is for a caller that has the directory.
- Several records may overlap. Step 1 keeps them all.

### Step 2: decision

One policy module reads the evidence and the context and gives the answer
with its reasons. The default policy reproduces today's answers; the
golden set holds it to that. It owns what is now spread across modules:

- containment: a match inside the span of a longer one is set aside (a name
  inside a whole text, a short notice inside a longer one);
- the vetoes and the answer bar (0.85), the marker floor, the tie nudge;
- the variant settling (`-only`, `-or-later`, `variant not stated`);
- what is no licence (a warranty disclaimer), and which of a versioned and
  an unversioned notice says more;
- the choice of several texts (`REASON=several texts`) and of a choice
  notice (item 91);
- the name rules (`namerules`, `namegnu`) and the ranking key.

The decision gives each answer the evidence it rests on. `detect --json`
can print both; a consumer can ignore the decision and apply its own policy
to the evidence.

## What the Hayaku scanner shows

Hayaku (<https://github.com/hayaku-labs/hayaku>, commit of 2026-11-29)
builds YARA-X rules from ScanCode Toolkit's licence rules and scans file
trees ([`results-hayaku-speed.md`](../paper-notes/results-hayaku-speed.md)).

- **Rules as data.** ScanCode keeps each known phrasing as a file: YAML metadata
  (licence expression, kind, `referenced_filenames`, `is_false_positive`) and
  the text, its necessary words marked `{{ }}`. Hayaku turns about 36,000 of
  them into rules with a generator of 470 lines; its scanner holds no
  licence-specific logic.
- **A strict match is evidence.** All of a rule must be present. There is
  no score, so nothing to tune.
- **One general overlap rule.** The longest match first; a smaller match
  inside a span already taken is dropped.
- **Judgement deferred.** Every match is reported with its rule, the rule's
  URL, the ScanCode revision and its lines. A reference to another file is
  reported, not followed, because file names belong to a context and
  following them would stop results being reused. Results are cached by the
  file's hash; its README suggests choosing between sources by policy
  (manual review over ScanCode over a quick scan).
- **What not to copy.** Hayaku has no step to choose between its matches: it
  reports a licence in 397 of 471 package files, and the reader decides which
  applies. Within a rule YARA-X ignores word order ("you are not allowed" can
  match a rule saying "you are allowed"). Its line numbers are found by
  searching a shortened string, so they may be wrong; ours are exact or none.

## Measured: ScanCode's rules on real notices

[`results-scancode-rules.md`](../paper-notes/results-scancode-rules.md),
2026-12-21, on the 3,019 comment blocks of
[`licence-headers-evidence.md`](licence-headers-evidence.md), 474 of them
tagged:

| On the 474 tagged blocks | Right | Not right | Several | None |
| --- | --- | --- | --- | --- |
| licenseid 0.10.3 | 261 | 38 | 0 | 175 |
| Strict ScanCode rules, texts and notices | 331 | 11 | 14 | 118 |
| ScanCode 33.0.0 | 353 | 14 | 0 | 107 |

- Exact rule matches are right on 70 more blocks than licenseid, with
  fewer not right. Most of licenseid's not-right answers are halves of a
  kernel choice notice; one rule holds that whole notice. The grade sets
  `WITH` parts aside, so exceptions are not scored.
- As exact evidence, read through their templates, the List's standard
  headers hold 41 of 1,203 GNU notices. As the only notice data for an
  exact match they are too few. Item 71's idea, a header as a text in the
  fuzzy tiers, was not measured here.
- Strict matches still need a decision: 400 of the GNU blocks give several
  expressions (a GCC notice and a warranty disclaimer; a notice without a
  version beside one with a version).
- 214 rules give all the text and notice matches on the 3,019 blocks; 46
  give 90 per cent of them, counted per distinct block.

## Where notice data comes from

Options, for the developer to decide (a dependency of this size is asked
first):

1. **The List's headers only** (item 71): 79 forms, no new source; too few
   for exact matches (above).
2. **ScanCode's rules, a measured subset.** Their format (metadata and text,
   `{{ }}` for necessary words), the rules that real corpora use, converted
   to SPDX by each licence's `spdx_license_key`. Costs: CC-BY-4.0
   attribution in the data and the bundle; ScanCode's keys (a key with no
   SPDX ID becomes `LicenseRef-scancode-*`, which licenseid would refuse to
   answer); its mapping is not the List's (it maps the HP permission notice
   to `Advanced-Cryptics-Dictionary`); its expressions write some
   exceptions with `AND`. Each imported rule passes our own checks.
3. **Our own rule files in that format**, written from what the notice
   readers recognise now and from measured corpora; ScanCode's rules as a
   reference, not a source.

Recommended: 3, with the format of 2 and a measured subset of 2 where a
licence permits it, so that a phrasing is a data change with a test row,
not code.

## Migration

Each step keeps the golden set, the CLI matrix and the accuracy tests as
they are, unless a step says otherwise.

1. **Evidence types and output.** A record type for evidence; the present
   readers emit records; `detect --json` gains an `evidence` list. No answer
   moves.
2. **Notices as data.** A rule store and one exact matcher (token sequence,
   contiguous, `{{ }}` for necessary words, template variables). Seed it
   from what `gplheaders` and `markers` recognise; retire each regular
   expression whose rows the store answers alike, measured on the header
   corpus, base against branch. Whether item 71's headers go in as rows or
   as texts is decided here.
3. **Decisions into the policy module.** Move the vetoes, floors, variant
   settling, name rules and containment out of the readers, one at a time,
   each move answer-neutral.
4. **Measure apart from confidence.** Split the score: similarity and
   coverage stay measures; the answer's confidence comes from the policy.
5. **A rule budget.** A ratchet on hand-written readers (lines, regular
   expressions), as the complexity ceilings are: a new phrasing is data.

## Open

- The input format of a caller's own policy (a callable, or a declarative
  table).
- Whether `TEXTS` and `EXCEPTIONS` become views of the evidence list.
- Whether a `near` record is evidence at all, or the decision's own
  measure.
- The cost of the matcher on long inputs, under the performance rules
  (bounded by counts, timed against `main`).
- A corpus beyond one container: the tagged blocks are nearly all the
  kernel's and the C library's, close to ScanCode's own sources.
