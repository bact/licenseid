---
Created: 2026-09-28
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Reading a whole SPDX expression (PR #61)

What shipped is in `CHANGELOG.md`. This file records the decisions, the
paths rejected, and the traps that took several review rounds to find; its
last section, "Rules of the readers", holds the rules of each reader in
full, of which `AGENTS.md` keeps one line. The two items the PR left open are
closed: item 19 (how deep an expression may be) in
[tech-debt-resolved-0-5.md](tech-debt-resolved-0-5.md), item 20 (a value
after a grant; not built as planned) in
[tech-debt-resolved-0-9.md](tech-debt-resolved-0-9.md), "Grant reader
refusals".

## The shape of the answer

One reader, one resolver, one judge:

- **Reader**: `identifiers.leading_expression` walks the tokens of a tag
  value and returns the longest prefix that can still be an expression.
  Only AND, OR and WITH join two parts, so a token none of them bridges
  ends it; a dangling or unbalanced value is no expression at all. It
  replaced a regex that held its own SPDX grammar and read
  `MIT OR (Apache-2.0 AND BSD-3-Clause)` as a certain `MIT`.
- **Resolver**: `MarkerDetector.resolve_license_value` serves every source
  of a license value (tag, JSON, TOML, INI and `license_id`). It tries the
  whole value as a name first (`MIT No Attribution` is MIT-0, not MIT), then
  the expression.
- **Judge**: `identifiers.is_simple_expression` decides what a declaration
  may hold. Both `--id` and `detect(license_id=...)` read it.

## Decisions

- **A declaration is narrow; a file is not.** The PR first widened `--id`
  to any expression a tag accepts, then reversed that: `MIT OR Apache-2.0`
  declares neither license, and `is-osi`/`is-fsf` have no answer for it.
  `--id` takes an ID or `LicenseRef-*`, with an optional `+` and one
  `WITH <exception>`, in brackets or not. Anything else exits 2. A tag
  still holds any expression.
- **A bare CLI argument is a guess.** In PR #61 it was read as an ID only
  when it would pass `--id`, and matched as text otherwise. Since 0.7.2 a
  whole input is read by `resolve()` first (`resolvefirst.as_resolved`), so
  `MIT OR Apache-2.0` as an argument answers; what `resolve()` refuses is
  text: `BSD-3-Clause but modified heavily by us` is not BSD-3-Clause, and
  gets no answer.
- **"or later" is a grant, not the OR operator.** It qualifies the ID
  beside it, the license of a WITH rather than its exception, and it closes
  the brackets it stands in: `(GPL-2.0 or later)` reads as
  `GPL-2.0-or-later`. A value that goes on after a grant is refused
  (`GPL-2.0 or later, ISC`): an answer without the later operands would
  understate the obligations. Only an operator chain may follow
  (`MIT or later AND ISC` is `ISC AND MIT+`, `grantchain`).
- **A tag value ends at its line break or at the next tag**, whichever
  comes first. On a minified line with thousands of tags, running each
  value to the end of the line made the reading quadratic.
- **Brackets around a whole expression never reach the answer.**
  `idnormalize._normalize_expression` drops them before the sort and before
  the 40-operator cap. The sort drops them anyway, but it is skipped for a `+`
  (py-spdx-license issue #1) and past the cap, and the parser gives up
  on thousands of them.

## Traps

- **Each fix added the next quadratic path.** Three review rounds in a row
  found a slowdown that the previous round's fix had introduced. Each time
  it was a loop that re-sliced or rescanned its input once per item
  (`while s.startswith("("): s = s[1:-1]`, one pass over the whole line per
  tag). Write one pass.
- **Measure against `main`, with distinct values.** A dedupe made 4,000
  identical tags take 0.05 s while 4,000 distinct ones took 8.7 s against
  6.9 s on `main`. A CHANGELOG line once claimed a fix for a 36 s slowdown
  that only ever existed on the branch.
- **Time balanced payloads.** Unbalanced deep brackets fail early and prove
  nothing; a balanced 40,000-deep nest found two quadratic loops.
- **Python 3.10 is the slow one on a deep parse.** A deep-bracket test
  that took about 1 s locally took 5.3 s on CI's 3.10 and failed its 5 s
  limit; 3.14 passed. The cost was `py_spdx_license` failing on deep
  nesting. The fix kept deep nesting away from the parser rather than
  raising the limit (`exprparse` now guards the depth itself, item 19).
- **A deprecated name must answer as its ID does.** A name shared with a
  deprecated row whose replacement is an expression
  (`GPL-2.0-with-GCC-exception`) returned the deprecated row until the name
  path was sent through the same normalisation as the ID path.
- **A `;` in an echoed value forges the ACTION** of the error grammar, so
  `errors.invalid_id_error` turns it into `,`.

## Habits that caught these

- Run the new tests against a `git archive` of HEAD's `src/` (through
  `PYTHONPATH`) to prove each one fails without the fix; mutation-check the
  new lines, clearing `__pycache__` between mutants.
- Compare every fixture's top three answers before and after (1,405 files,
  unchanged throughout).
- Re-read the PR description before merging: after the `--id` reversal it
  still described the opposite.

## Rules of the readers

These rules bind as those of `AGENTS.md` do. `AGENTS.md` names the one
reader of each thing and sends a change of a reader, or of a test of one,
here; the rules of the name tier are in [name-rules.md](name-rules.md) and
those of a licence URL in [licence-urls.md](licence-urls.md), "Licence URL".
Moved from `AGENTS.md` on 2026-12-03 and 2026-12-24.

### Tag value

- A tag value is the rest of its line up to the next tag (`[ \t]`, never
  `\s`). `identifiers.leading_expression` decides where the expression ends:
  only AND, OR, WITH join parts, only white space between them; a token none
  of them bridges ends it; a dangling or unbalanced value is none. Never
  write the SPDX grammar as a regex; comment closers need no case of their
  own. A dash or `_` run touching its end, then the end of the value, white
  space, `.`, `,` or `+`, cuts it: no expression
  (`dropguard.cut_by_joiners`).

### "Or later" grant

- "Or later" grant: `classify.OR_LATER_PHRASE` is the one phrase reader
  (imported by `grantsubject`, `identifiers.disambiguate_deprecated_id`,
  `gplheaders`, `looseid`); `classify.grant_end` finds a grant and its end;
  `classify.grant_head` is the one rule for the gap between ID and grant (a dash
  between words, or ONE dash or `_` glued to the ID, is a separator; a glued run
  of two or more is dropped characters), followed by `before_grant` and the
  tag's `dash_gap`. The grant qualifies the licence beside it
  (`identifiers.qualify_trailing_grant`): `MIT OR GPL-2.0 or later` is
  `GPL-2.0-or-later OR MIT`; with WITH it belongs to the licence. A version
  number between ID and phrase (a number the phrase starts with counts too,
  unless it is the ID's own version) means another licence's grant. A grant ends
  the expression: `resolve()` refuses anything after it but an operator chain
  (`MIT or later AND ISC`), which a tag hands to it (`grantchain.chain_read`).
  `grantsubject.grants` is the one reader of whose grant a phrase is (a version
  after a licence's name, `version`, `v` or `the License`; `Python 3.8 or later`
  is a tool's): `ranking.or_later_signal` and `only_signal` ask it per licence;
  a phrase it cannot own (`has_unowned_phrase`) counts as a grant for the
  tie-breaker and leaves `settle_text`'s `-only` alone (`ranking.leave_signal`,
  as does a pure licence text). `looseid.declared_grant_id_text` only finds
  where a grant starts (bare "or later" read as after a number unless
  `classify.is_negated`). Add a phrasing to `classify.OR_LATER_PHRASE` and to
  `PHRASES` in `tests/ordering_helpers.py` (`test_match_ordering` and
  `test_resolver_shapes` hold every reader to it).

### Tag and field

- Tag and `license` field answer only with List operands or `LicenseRef-*` (`MIT
  OR Apache 2.0`: no answer). `MIT or later` is `MIT+`. No licence for: a
  detached "+", a mark `resolve()` drops before "or later" (`MIT; or later`), a
  licence right after a mark (`MIT/Apache-2.0`) or after a grant (`GPL-2.0 or
  later, ISC`; `looseid.lists_another`, `lists_after_grant`, whose item rule
  `_lists_another` shares), an "only" after an operand of a list (`MIT OR
  GPL-2.0 only`: `variants.qualify_trailing_only`). A mark glued to a grant's
  end (`or later-`, `?`) is refused by `looseid.disambiguate_whole`
  (`dropguard.glued_marks`) as by `resolve()`. So is a run of end marks
  (`or later..`, `or later.;`; `dropguard.grant_end_marks`, one reader for
  `resolveleaf._single`, `disambiguate_whole` and a whole field in
  `looseid.drops_words`); a tag still reads it
  (`tests/test_grant_glued_marks.py`). Keywords match in ASCII case only
  (`(?a:...)` or `re.ASCII`; `tests/test_readers_case.py`).

### "+" and Tier 0

- `plusoperator.PLUS_OPERATOR` is the one reader of "+" (`AGENTS.md` has
  the rule). `normalize_text` drops a "+" that is no operator, so
  `detector._try_tier0_short_text` returns None for a value under 30 words
  that `resolve()` refuses with a "+" reason
  (`resolvereason.is_plus_refusal`; add new reasons to its constants).
- Tier 0 asks `resolve()` first for a value under 30 words: what it reads
  is the answer; what it refuses is matched as before, except after a
  dropped mark or an unpaired bracket, or (under 10 words only) a "+" that
  ends or starts a word or stands alone in marks (`MIT++`, `GPL-2.0 (+)`;
  not `C++`): `resolvereason.refuses_text_match`.

### Marks, a cut ID and "/"

- Marks: a lone bracket or slash at an end (`(MIT`, `MIT)`, `/MIT`, `MIT/`)
  is refused, a lone quote read (`tests/test_stray_marks.py`); a reference
  keeps its trailing `-`/`.` in every channel
  (`exprtokens.expression_tokens`).
- Cut ID: a bare major (the last number all digits) whose key has a sibling
  minor on the List names no row (`versionkey.ambiguous_ids`: `loose_id`
  gives None, `resolveleaf._base` raises `_Ambiguous`, reason `version
  ambiguous: <IDs>`, in `resolvereason._NO_TEXT_CONDITIONS`). Where a grant
  was read off the text (`_plus`, `_single`) `_base(granted=True)` exempts
  it. A run of `-`/`_` joined to the end of a loose ID is a dropped
  character (`dropguard.trailing_joiners`; on a head before a grant only a
  run of two or more: `least=2`).
- "/" is OR only in a whole value (`resolveslash.slash_parts`): each piece
  an exact-case List ID (a "+" read by `plusoperator`) or `LicenseRef-*`, at
  least one List ID; never a tag, never inside a `;` part. `MIT/X11` is in
  `REFUSED_PAIRS`. `tests/slash_pins.py` pins 0.8.3's answers: a move
  loosens.

### A declared value and the filters

- A line break inside a declared value is refused with the reason `line
  break: U+000A` (`resolver.line_break`, `exprtokens.LINE_BREAKS`). White
  space is `White_Space`, read as a space (`exprtokens.PLAIN_SPACES`).
- A filter (`exclude`, `only_common`, `only_spdx`) never makes a nearer
  miss the answer: `gramselect.beyond_bar` cuts a text that a removed one
  beats on both shared grams and score, `idoptions.free_text_hits` a name
  hit under the best one excluded; a tie stays.
- The quadratic loops a fix to input reading has added: `s = s[1:-1]` once
  per bracket, and a rescan of a line once per tag ("Traps" above).
