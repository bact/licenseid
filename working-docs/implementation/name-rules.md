---
Created: 2026-12-03
Last-Modified: 2027-01-01
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Name rules

The name tier reads a licence name held whole in an input as the input's
name. `namehits.settle` drops that hit where the rest of the input names
something else: `namehits` picks among tied names, `namerules` judges the
words that touch the name. These rules bind as those of `AGENTS.md` do:
its section "Expression readers" names the readers and sends a change of
the name tier here. The history, with examples, is item 47 in
[`tech-debt-resolved-0-9.md`](tech-debt-resolved-0-9.md).

## Tied names (`namehits`)

1. A name written whole (its words in order, one word between at most)
   beats one made of scattered words.
2. Of names written whole, the longest of nested names wins.
3. Two licences give no answer.
4. A second licence whose name lacks the `v` of its version, or its grant,
   is another name too (`namehits._without_grant`).

## What drops a hit (`namerules`)

Only the words that touch the name count, never the whole input (but for
**Added clause**).

- **Cut version**: a version that is not the name's own. A grant
  (`grantsubject`) on an `-or-later` or `+` ID exempts one number; a whole
  version counts near the name only.
- **Lesser GPL**: a GPL hit where every "General Public" follows `Lesser`,
  `Library` or `Affero`.
- **Exception**: `with` within three words after the name, then an
  exception of the List of two words or more, or "exception" within five
  words. One word such as `GCC` is no exception.
- **Added clause** (`addedclause`): Commons Clause, which takes away the right
  to sell, named anywhere in the input (no licence of the List has that name),
  whatever is said of it. Tried and dropped: a reader of "no", "without" and
  "does not apply", which took "Commercial use: No / Commons Clause: Yes" and
  "not valid without the Commons Clause" for denials; no real file needs it.
  `detect()` asks it of every free text before any name or text is matched
  (`detector._no_name_nor_text`); here it guards a manifest's value.
- **Fragment**: the name is a fragment of a longer name.
- **Another ID**: another ID written whole, joined to the name by a comma,
  slash, "and" or "or"; an acronym only so.
- **Denied** (`denied`): the words of a grant before a word of the name
  follow a denial or a past (`not licensed under the MIT License`, `no longer
  MIT`, `originally released under`), and no such word stands outside the
  denied clause (`MIT License. The logo is not covered by the MIT License`
  keeps the hit).
- **Glued dash**: a dash glued to a word of the name.
- **GNU licence joined** (`namegnu`, item 88): in the name's sentence, a
  GNU licence (its short name, `GPL`, `LGPLv2.1`, or "GNU" and a word of its
  name; not "GNU make") joined to the name by "or", "and", "&", "/",
  "alternatively" (`LGPL version 2.1 or the Mozilla Public License`) or the
  wording of a choice alone ("at your option", "at the user's own choice",
  "if you prefer": `MIT License, at your option GPL version 2`; not
  "optionally", "if you wish" or "if you like", which list a part). The
  join touches both: only the rest of a name and its version before it,
  only an article after it, and after "or" also the wording of a choice
  ("at your option, under the terms of the"; "MIT License and is GPL
  compatible", "MIT License and terms of the GPL" join nothing; "and/or" is
  one word). "GPL compatible" names no licence of the input, nor "GPL v3
  compatible" or "GNU GPL compatible" (a version, or the "GNU" before the short
  name, may stand before the word). The "or" of an "or later" grant joins
  nothing; a comma does not join ("the GNU GPL, version 2"); ";" ends no
  sentence ("; or, at your option, the MIT License"). A GNU hit is joined to a
  second GNU licence. The GNU short names name no ID of the List, so **Another
  ID** does not see them.

Generic words (`namerules.GENERIC`) are no evidence.

## After a drop

A dropped hit that scored above 1 is final from 10 words on: Tier 1 does
not run. Under 10 words, `resolvefirst.too_short` warns
`too few words for text`. A dropped hit below 1 goes on to Tier 1.

## Adding a rule

Add it to `namerules`, with a made-up row in `tests/test_namehits.py`.
Heuristic code gets one independent adversarial review of the finished
diff.
