---
Created: 2026-12-21
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Line numbers for the texts `detect` finds

Status (2026-12-24): idea with a prototype (`tools/line_span_prototype.py`),
open, not planned for a release and in no roadmap item; the evidence records
of item 93 ([`evidence-and-decision.md`](evidence-and-decision.md)) would
carry its spans. Recorded on 2026-12-21 after the speed comparison with the
Hayaku scanner
(`working-docs/paper-notes/results-hayaku-speed.md`), which reports the lines
of each licence match where `TEXTS` gives only IDs.

## Goal

When an input holds several licence texts (`REASON=several texts`), say where
each sits: the first and last line of each text in the original input.

## What exists

- `licenseid.wholetexts.found_texts` returns `Found.spans`: tokens
  `[start, end)` of the normalised input, with the row of each text.
- `normalize_text` is lossy (14 order-sensitive steps), so a token index does
  not lead back to a position in the original. Nothing keeps that map.

## Prototype

`tools/line_span_prototype.py` normalises the input line by line, joins the
tokens, and compares them with the tokens of normalising the whole input.
Equal: the token-to-line map is exact. Different: no map, no line numbers
(refuse). It splits on `\n` only (see Review, point 1).

Measured on 2026-12-21 (List fixtures from `tests/fixtures/license-text-long`
and `mixed-content*`):

| Input | Result |
| --- | --- |
| 555 List texts, plain and with a comment prefix (`#`, `*`, `//`) before each line | exact map for 553 of 555, each |
| 30 inputs of 3 texts joined, random comment prefix | 90 of 90 spans give the true first and last line |
| 209 files of `mixed-content*` | exact map for 194 |
| the 3 of those files that hold a whole text | all 3 spans fit their text at 0.95 or more when re-normalised |

- The 2 text failures (BSD-3-Clause-Open-MPI, BSD-3-Clause-acpica) are the
  varietal spelling rule (step 12) matching a phrase split over a line break
  ("copyright holder" to "owner").
- The 15 file failures are HTML: step 1 keeps no line structure.
- Few fixtures hold a whole text, so the span check rests on 3 files. A real
  evaluation needs a sample of source files with embedded texts.

## Review

An independent review (Opus, read only, 2026-12-21) of this sketch:

1. **A bug in the first prototype, fixed.** It split with
   `str.splitlines()`, which also breaks on form feed, vertical tab,
   `\x1c` to `\x1e`, NEL, U+2028 and U+2029. The `^` of the rules in
   `normalize.py` (multi-line mode) matches only after `\n`. The check passed
   while the lines were wrong: `"alpha beta\n\f\ngamma delta\n"` gave
   "gamma" line 4 (true 3). Every form feed of an old GPL `COPYING` would
   shift the lines after it. Split on `\n` only; both cases were rerun and
   are right.
2. **Why the check is sound after that fix, outside HTML.** Steps 2 to 10 do
   not delete or create a `\n` (their whitespace classes are `[ \t]`, or
   they act within one line), so the per-line and the whole reading differ
   only through step 11 or 12 (whitespace, varietal phrases) and step 1. A
   varietal difference changes the content or the count of tokens, so the
   check fails; it cannot cancel out.
3. **HTML.** One stray `</p>` sends the whole input through BeautifulSoup,
   which drops tags such as `<year>` and decodes entities on every line.
   A false pass is possible in principle; refuse up front whenever the
   input matches `_RE_HTML_TAG` (done in the prototype).
4. **Cost.** Per-line normalising costs about 3.4 times one pass on 400,000
   characters with 200,000 one-word lines (0.285 s against 0.084 s), and
   about 1.3 times on ordinary lines (0.049 s against 0.039 s). Linear.
   Compute the map only when `found_texts` returns spans.
5. **CR.** The file and standard input readers turn CRLF and lone CR into
   LF (`textinput.normalize_newlines`); `--text` and `detect(text=)` do not.
   Apply `normalize_newlines` before counting, and document that CR is a line
   break, so the CLI and the API agree.

## Proposed design

1. Split `normalize_text` into line steps (1 to 10) and word steps (11 to
   14). Steps 2 to 10 keep every `\n`, so line `k` after step 10 is line `k`
   of the input.
2. Rerun steps 11 to 14 over an array that holds the line of each character:
   a collapsed white-space run takes the line of the character after it, a
   varietal match the line where it starts, steps 13 and 14 act per
   character. This is linear, has one pipeline (no second normaliser to
   drift), and also reads the two varietal failures above.
3. Keep a final check that the tracked output equals `normalize_text(text)`;
   refuse on any difference. Do not use `difflib` as a fallback: its cost is
   not bounded by counts, which the performance rules require.
4. Refuse HTML up front. Pass the exact text that produced `norm_input` to
   the map (a tag-stripped text exists in `detector.py` below
   `SHORT_TEXT_WORDS`, probably never under the 40-token floor of `TEXTS`).
5. Output, least disruptive:
   - Text record: a field `TEXT_LINES` just before `TEXTS` (until the first
     stable release a field may be inserted; `TEXTS` stays last):
     `TEXT_LINES=MIT:1-21 Apache-2.0:23-224`, in span order, empty when there
     is no map. List IDs have no `:`.
   - JSON: `text_lines` as `[{"id": ..., "first": ..., "last": ...}]`, or
     `null`.
   - Not a list parallel to `TEXTS`: `Found.rows` drops repeats, while
     `spans` may name one text twice.
   - Build it from `Found.spans` where `texts` is named
     (`textcandidates.py`), carrying the spans through the renaming of rows
     to the printed IDs (variant settling).
   - Touches `result.py` (text line, JSON, public form), `docs/` (the
     record's field table), `test_output_pattern`, `test_docs_vocabulary`,
     the option matrix. Exception spans (`exceptiontexts`) could take the
     same field later.

## Limits, chosen

- Only for `TEXTS`, the whole texts of a several-text input. No lines for a
  single answer, for a declared value, or for a short reference such as a
  one-line notice (Hayaku reports those).
- Past a limit of `textlocate`, no list and so no lines (same as `TEXTS`).
- Precision over recall: no map, no numbers, never an approximate line.

## Risks

- A line number wrong where the check passes: the form-feed case above was
  one; a test must cover each break character and CR.
- Drift between `normalize_text` and a second normaliser: avoided by
  splitting the steps, plus the equality check.
- Mapping against a string other than the searched one.

## Before building

- Measure `detect()` end to end against `main` (performance rules); the map
  is lazy, so the miss path should not change.
- Evaluate on real source files with several embedded texts, against the
  lines Hayaku reports (`benchmarks/compare_hayaku.py` setup).
- Mutation-check the new tests; run `tools.golden` and `tools.cli_matrix`.
