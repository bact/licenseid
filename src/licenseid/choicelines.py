# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The sentences and lines around a stated choice of licences (roadmap
item 91, ``licenseid.choicenotice``): where a sentence or a paragraph
starts and ends, and which lines say nothing of a choice's terms (a
copyright line, a pointer to the licence files, a heading of the licence).
A pure reader: standard library only.
"""

import re
from typing import Final

__all__ = [
    "MARKS",
    "REACH",
    "SENTENCE_END",
    "harmless",
    "opening",
    "previous_start",
    "sentence_start",
    "terms_before",
]

#: Where a sentence ends: a full stop, "!" or "?" before white space, or a
#: blank line.
SENTENCE_END: Final = re.compile(r"[.!?](?=\s)|\n[ \t\r*#/]*\n")

#: How far a sentence is read back from a phrase, and on after it.
REACH: Final = 400

#: Comment marks and white space, read as one space in a subject.
MARKS: Final = re.compile(r"[\s*#/]+")


# A heading of the licence ("## License", "Copyright and licensing").
_RE_HEADING: Final = re.compile(
    r"(?:the )?(?:licen[cs](?:e|es|ing)|copying|copyright)"
    r"(?: (?:and|&) (?:licen[cs](?:e|es|ing)|copyright))?(?: information)?",
    re.IGNORECASE | re.ASCII,
)
# A heading of one word: the name of the work where it is the subject.
_RE_ONE_WORD: Final = re.compile(r"[A-Za-z][\w.+-]*", re.ASCII)

# A sentence after a statement that says nothing of its terms: a pointer
# to where the texts are, in one shape ("See COPYING for details.", "See
# LICENSE-MIT and LICENSE-APACHE."), or a copyright line of one line.
_FILE: Final = (
    r"(?:https?://[^\s()<>]+|[\w.-]*/[\w./-]*|[\w-]+\.[\w.-]*\w"
    r"|(?-i:(?:LICENSE|LICENCE|COPYING|COPYRIGHT|NOTICE)[\w.-]*))"
)
_RE_POINTER: Final = re.compile(
    rf"see (?:the files? )?{_FILE}(?:(?:,| and| or) {_FILE})*"
    r"(?: for (?:more )?details)?\.?",
    re.IGNORECASE | re.ASCII,
)
# A word that says something of terms: never one of a holder's name.
_TERMS_WORD: Final = (
    r"(?:licen\w*|under|only|except\w*|but|appl\w*|terms?|use|for|not|no"
    r"|gnu|[al]?gpl\w*|bsd|mit|apache|mpl|mozilla)\b"
)
# A copyright line: years, then a holder of a few words, each with a full
# stop only inside it ("example.com"), never one that ends a sentence.
_RE_COPYRIGHT: Final = re.compile(
    r"(?:copyright|\(c\)|\u00a9)(?: (?:\(c\)|\u00a9))?"
    r"(?: \d{4}(?: ?- ?(?:\d{4}|present))?,?)+"
    rf"(?: (?!{_TERMS_WORD})[A-Za-z][\w&'-]*(?:\.\w[\w&'-]*)*){{1,6}}"
    r"(?:,? (?:Inc|LLC|Ltd|GmbH|Corp)\.?)?"
    r"(?: <[^\s<>]+>)?\.?(?:,? all rights reserved\.?)?"
    r"|all rights reserved\.?",
    re.IGNORECASE | re.ASCII,
)
# A blank line, or one of comment marks only.
_RE_BLANK: Final = re.compile(r"\n[ \t\r*#/]*\n")
# A copyright "line" of two lines or more, read without the marks round
# it: the words after its first line are no part of it.
_RE_BREAK: Final = re.compile(r"\n.*\S")

# White space, and the comment marks that open a line: never a "/" of a
# path or URL.
_RE_LINE_MARKS: Final = re.compile(r"[ \t]*\r?\n[ \t*#/]*|[ \t]+")


def sentence_start(text: str, at: int) -> int:
    """Where the sentence that holds *at* starts (at most :data:`REACH`
    characters back)."""
    start = max(0, at - REACH)
    ends = list(SENTENCE_END.finditer(text, start, at))
    return ends[-1].end() if ends else start


def previous_start(text: str, start: int) -> int:
    """Where the sentence before the one that starts at *start* starts: the
    licence an "Alternatively" is an alternative to, granted there or not
    (``choiceoffer.offer_of`` judges it)."""
    head = text[:start].rstrip(" \t\r\n*#/")
    return sentence_start(text, max(0, len(head) - 1)) if head else start


def harmless(sentence: str) -> bool:
    """Whether *sentence*, after a statement, says nothing of its terms."""
    words = _RE_LINE_MARKS.sub(" ", sentence.strip(" \t\r\n*#/"))
    return (
        not words
        or _RE_POINTER.fullmatch(words) is not None
        or (
            _RE_COPYRIGHT.fullmatch(words) is not None
            and not _RE_BREAK.search(sentence.strip(" \t\r\n*#/"))
        )
    )


def terms_before(text: str, start: int) -> int:
    """The start of the statement that starts at *start*, with every
    sentence before it in its paragraph that is not a heading, a copyright
    line or a pointer: no answer reads past them (``choiceoffer``). A
    paragraph that starts past :data:`REACH` is joined that far, and so is
    a line that leads into it ("In src/vendor/libfoo:"), but a heading of
    the licence ("License:")."""
    first = max(0, start - REACH)
    blanks = list(_RE_BLANK.finditer(text, first, start))
    at = blanks[-1].end() if blanks else first
    if not blanks and first > 0:
        return first
    if blanks and _leads_in(text[: blanks[-1].start() + 1]):
        return first
    paragraph = at
    while at < start:
        after = SENTENCE_END.search(text, at, start)
        close = after.end() if after else start
        if not harmless(text[at:close]):
            return paragraph
        at = close
    return start


def _leads_in(head: str) -> bool:
    """Whether the last line of *head* leads into what follows: it ends in
    ":" and is no heading of the licence."""
    lines = head.rstrip().splitlines()
    words = MARKS.sub(" ", lines[-1]).strip() if lines else ""
    return words.endswith(":") and not _heading(words[:-1].strip())


def _heading(words: str) -> bool:
    """Whether the words of a line are a heading of the licence or a
    copyright line: never a line that says more ("Copyright 2020 Foo. This
    product bundles jQuery.")."""
    return bool(_RE_HEADING.fullmatch(words) or _RE_COPYRIGHT.fullmatch(words))


def opening(text: str) -> tuple[int, tuple[tuple[int, str], ...]]:
    """Where the opening of *text* ends, within :data:`REACH`: its blank
    lines, copyright lines and headings of the licence; with the one-word
    headings in it and where each starts (the name of the work, where it is
    the subject)."""
    end, names, at = len(text), [], 0
    for line in text[:REACH].splitlines(keepends=True):
        words = MARKS.sub(" ", line).strip()
        if _heading(words):
            pass
        elif _RE_ONE_WORD.fullmatch(words):
            names.append((at, words))
        elif words:
            end = at
            break
        at += len(line)
    return min(end, REACH), tuple(names)
