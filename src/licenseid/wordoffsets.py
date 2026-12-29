# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where each word of a normalised text stands in the text as given.

``normalize_text`` keeps no positions: it rewrites the whole text step by
step. This module runs the same steps (``licenseid.normalize.rewrites``, the
one list of them) and carries, for each character, the span of the given
text it comes from. A character a step wrote stands for all the step
replaced: both words of "copyright owner" for "copyright holder", the sign
for the "c" of a "©".

Standard library only.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from licenseid.htmltags import is_html, words_kept
from licenseid.normalize import normalize_text, rewrites
from licenseid.textgrams import TOKEN

Span = tuple[int, int]


@dataclass(frozen=True)
class PlacedText:
    """A normalised *text*, its *words* (as ``textgrams.split_words``) and
    the span of the given text each comes from, or no *spans* for HTML: its
    plain text is made by a parser that keeps no positions."""

    text: str
    words: list[str]
    spans: list[Span] | None


class _Tracked:
    """A text under rewriting: each character's start and end in the text
    as given."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.starts = list(range(len(text)))
        self.ends = list(range(1, len(text) + 1))

    def sub(
        self, pattern: re.Pattern[str], repl: str | Callable[[re.Match[str]], str]
    ) -> None:
        """``pattern.sub(repl, text)``, positions kept."""
        parts: list[str] = []
        starts: list[int] = []
        ends: list[int] = []
        at = 0
        for found in pattern.finditer(self.text):
            low, high = found.span()
            new = repl if isinstance(repl, str) else repl(found)
            # Nothing changes (one space for one space): copied with the rest.
            if low == high or found.group() == new:
                continue
            parts += (self.text[at:low], new)
            starts += self.starts[at:low]
            ends += self.ends[at:low]
            starts += [self.starts[low]] * len(new)
            ends += [self.ends[high - 1]] * len(new)
            at = high
        if at:
            parts.append(self.text[at:])
            self.text = "".join(parts)
            self.starts = starts + self.starts[at:]
            self.ends = ends + self.ends[at:]

    def lower(self) -> None:
        """``text.lower()``, positions kept: one character may give two."""
        lowered = self.text.lower()
        if len(lowered) != len(self.text):
            sizes = [len(char.lower()) for char in self.text]
            self.starts = [s for s, n in zip(self.starts, sizes) for _ in range(n)]
            self.ends = [e for e, n in zip(self.ends, sizes) for _ in range(n)]
        self.text = lowered


def placed_text(text: str) -> PlacedText:
    """*text* normalised as ``normalize_text`` does, with its positions. In
    HTML, the words of a ``<...>`` that is no tag are kept."""
    if is_html(text):
        plain = normalize_text(words_kept(text))
        return PlacedText(plain, TOKEN.findall(plain), None)
    tracked = _Tracked(text)
    for pattern, replacement in rewrites():
        if pattern is None:
            tracked.lower()
        else:
            tracked.sub(pattern, replacement)
    words: list[str] = []
    spans: list[Span] = []
    for found in TOKEN.finditer(tracked.text):
        words.append(found.group())
        spans.append((tracked.starts[found.start()], tracked.ends[found.end() - 1]))
    return PlacedText(tracked.text.strip(), words, spans)
