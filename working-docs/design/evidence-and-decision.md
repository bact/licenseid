---
Created: 2026-12-21
Last-Modified: 2026-12-29
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Evidence first, then a decision

Status (2026-12-29): plan, agreed in direction on 2026-12-21; none of its steps
is built. Two parts it can use are (PR #404): the span of each word
(`wordoffsets`) and the optional parts of each text (build 13). `compare()`
uses both, but is no evidence record, and `detect()` does not call it. Roadmap
item 93 ([`tech-debt-roadmap.md`](tech-debt-roadmap.md)).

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

- Each record: its kind, the expression the matched data gives, the identifier
  and version of that data (List 3.29.0, a rule file and its revision), its
  span in the input (characters, by `wordoffsets`, none in HTML; for lines:
  [`line-numbers-for-texts.md`](line-numbers-for-texts.md)), and for `near` its
  measures (similarity, coverage) kept apart from any confidence.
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

The decision gives each answer the evidence it rests on. A call of its own
lists all the evidence ("Step 1, proposed"); a consumer can ignore the decision
and apply its own policy to that list.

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

Decided (2026-12-21): our own rule files in ScanCode's format (metadata
and text, `{{ }}` for necessary words), written from what the notice readers
recognise now and from measured corpora. ScanCode's rules are a reference,
not a source: no rule is copied from them. Each row names its SPDX
expression directly and has a test row.

Not chosen:

- The List's headers only (item 71): 79 forms, too few for exact matches
  (above). They can be rows of the store.
- A subset of ScanCode's rules imported: CC-BY-4.0 attribution in the data
  and the bundle; keys that are not the List's IDs (`LicenseRef-scancode-*`,
  the HP permission notice mapped to `Advanced-Cryptics-Dictionary`); some
  exceptions written with `AND`.

## Migration

Each step keeps the golden set, the CLI matrix and the accuracy tests as
they are, unless a step says otherwise.

1. **Evidence types and output.** A record type for evidence; the present
   readers emit records, listed by a call of its own. No answer moves. The
   proposal: "Step 1, proposed" below.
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

## Step 1, proposed (2026-12-29)

Status: a plan, not urgent; nothing is to be built yet (2026-12-29).

**A call of its own** (decided 2026-12-29), `LicenseDetector.evidence(text)`,
not a key of `detect()`:

- `detect()` stops at the first certain fact, so it has no full list to
  print: a tag ends it before any licence text is searched (only exception
  texts are). A full list on every call would make the quick answers pay for
  the search of whole texts.
- Each result of `detect()` repeats what its call found (`texts`,
  `exceptions`); a list of records should not be repeated for each rank.
- `texts()` and `compare()` are calls of this kind already: facts, no verdict,
  `detect()` unchanged. So no answer can move, by construction.

Measured on 4,000 real headers, notices and licence files with 0.11.1: 306 are
answered by a tag, 8 of them also hold a whole List text, and it agrees with
the tag each time. 922 have no answer, 70 of them hold a whole List text. So
the list is worth most where `detect()` gives nothing, not beside a tag.

**A record**, one for each thing found, in the order of the input:

| Key | Holds |
| --- | --- |
| `kind` | `tag`, `text`, `exception`, `notice` |
| `expression` | what the matched words give; an exception's ID for `exception` |
| `start`, `end` | the characters of the input; `null` where not known (HTML) |
| `value` | the words as written, for a `tag`; else `null` |

The call also gives `lists`, as `resolve()` does. No score, no confidence.

**What the readers know now**:

- `tag`: its place (`MarkerDetector._spdx_tags`).
- `text`, `exception`: a span of words (`wholetexts.TextSpan`), which
  `wordoffsets` turns into characters. The search drops one that overlaps a
  longer one (`wholetexts`, `held_exceptions`): the text of `LGPL-3.0-only`
  gives no `GPL-3.0-only`. To keep both, the search must change.
- `notice`: `HeaderGrant` and `MplNotice` name the licence and hold no place.
  They must return one; that is most of the work. BSD conditions
  (`bsdclauses`), names in prose (`mentions`) and loose `License:` lines are
  notices too, or a kind of their own: to be classed.
- `field`, `reference`, `near`: left out of the first version. A field's
  place is lost by the JSON and TOML parsers, no reader takes "see COPYING" as
  evidence, and whether `near` is evidence is open (below).

**Order of work**, one pull request each: (1) `tag`, `text` and `exception`;
(2) places for the notice readers, then `notice`; (3) a CLI command, once the
record has been used.

**What Pitloom says** (its session, 2026-12-29; no commitment): it would use
the call, but no planned release needs it.

- Notices matter most. It runs `detect()`, `texts()`, then `detect()` again
  with the held texts excluded, to learn which notice stands beside them. Only a
  release that gives `notice` records replaces that, so it would wait for one.
- `exception` records would fill a gap it has: an exception text beside a
  licence text gives it no message.
- It decides nothing by place. Character offsets are enough, if the docs say
  that they count in the string as passed in.

It asks the record for:

- on a `text`, the other IDs of the same text (`same_text`), and on a `text` and
  a `notice`, whether the variant is stated (`variant_stated`);
- a rule for a List text inside another (`GPL-3.0` in `LGPL-3.0`): both, or the
  outer one only;
- an empty list, never None, when nothing is found.

**To decide**, when it is taken up:

1. Whether to wait with the release until it gives `notice` records
   (recommended, as Pitloom would wait too): the first two pull requests of
   "Order of work" are then one release.
2. Whether a text inside another gives a record of its own from the start.
   "Step 1 keeps them all" says so, but the search must change for it.
3. How the call says that the texts were not searched: the input is too short
   or past a limit, where `texts()` gives None. An empty list alone would say
   that nothing is there.
4. Whether each record names the data it rests on (the rule and its revision,
   above) from the start; `lists` names the List only.

## Decisions still to take on the rules (from the review of 2026-10-02)

A roadmap review of 2026-10-02, after PR #68 (item 22), grouped the open
items into areas that each need a rule, a taxonomy or a decision before any
fix: once an area has its rule, its items become test cases for it, not
separate fixes. Three areas are still open and are part of item 93 (item
31, which held them, is closed). They go together, the grammar first, as
certainty and ranking build on it. The other three (flags of expressions,
input and option precedence, exit codes) are decided and built: the rules
are in `AGENTS.md`, the record under item 31 in
[`tech-debt-resolved-0-10-5.md`](../implementation/tech-debt-resolved-0-10-5.md).

### 1. SPDX grammar: one reader

Items 93, 33, 20, 26 (19, 30, 33 and 43 are done; item 20 is not built).

Six places each hold part of the grammar: `leading_expression`,
`is_simple_expression`, the "+" operator regex, `parse_expression`,
`exprflags.expression_flags`, and `qualify_trailing_grant` with the
deprecated-ID tables.

Decide:

- one reader that returns a typed tree, with the other judges derived
  from it;
- what it does with a grant inside an expression (carry it or refuse: item
  20; decided 2026-11-17 not to build it, a tag refuses it), `NONE` and
  `NOASSERTION`, and a "+" in prose (item 30, read by
  `versionkey.version_key`); a non-ASCII letter refuses the value (item 33,
  done);
- one depth cap on every Python version (item 19, done: 150 operators
  and 150 brackets, `exprparse.parse_expression`);
- whether to delegate to `py_spdx_license` once it parses "+" in linear
  time (item 26).

A "/" between List IDs is one more spelling of OR in a whole declared value
(item 43, done: `resolveslash.py`, exact case, a table of refused pairs, no
tag). The grammar itself has no "/" and takes none.

Test with a conformance table written from the grammar (SPDX Annex D), not
from the bugs.

### 2. Certainty: who may answer, and how sure

Items 93 and 28 (item 35 is closed).

Missing taxonomy: the kinds of evidence (declaration, exact ID or name,
look-alike name, phrase, whole text, close text) and the strongest answer
each may give.

Decide:

- whether a short phrase hit is evidence or an answer: `BSD` answered `0BSD`
  at 1 (a single word of a longer name no longer does, PR #168), but a
  phrase of ten words or more that several licences share gives none since
  PR #380;
- what an exact text is: the whole normalised input equal to the licence's
  text, while the SPDX guidelines let replaceable and omittable text differ (a
  filled-in copyright line, a title); `compare()` says which parts differ
  (`omitted`, `filled`), so a rule can be written on its runs; for a declared
  value item 52 settled it (exact where a list defines the reading);
- whether a deprecated row with no text stays a Tier 2 candidate (the case
  of item 35 is closed, PR #212).

### 3. Ranking: certainty apart from closeness

Items 93, 13, and the score cap of item 22.

Each tier ranks on a scale of its own (1.0 to about 1.08); item 22 only
caps what is shown.

Decide:

- rank on two keys, certainty then closeness, so no cap is needed;
- whether family disambiguation (GPL family, item 7; Apache-2.0 and Pixar,
  item 13) is a ranking rule or a step of its own;
- whether the public `score` stays one number.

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
