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


# A line before a statement that opens its input: a copyright line, or a
# heading of the licence ("## License", "Copyright and licensing").
_RE_HEADING: Final = re.compile(
    r"(?:copyright\b|\(c\) ?\d|\u00a9).*"
    r"|(?:the )?(?:licen[cs](?:e|es|ing)|copying)"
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
_RE_COPYRIGHT: Final = re.compile(
    r"(?:copyright|\(c\)|\u00a9)(?: (?:\(c\)|\u00a9))?"
    r"(?: \d{4}(?: ?- ?\d{4})?,?)+"
    r"(?: [A-Za-z][\w.&'-]*){1,6}(?:,? (?:Inc|LLC|Ltd|GmbH|Corp)\.?)?"
    r"(?: <[^\s<>]+>)?\.?(?:,? all rights reserved\.?)?"
    r"|all rights reserved\.?",
    re.IGNORECASE,
)
# A blank line, or one of comment marks only.
_RE_BLANK: Final = re.compile(r"\n[ \t\r*#/]*\n")
# A copyright "line" of two lines or more: the words after it are no part.
_RE_BREAK: Final = re.compile(r"\n.*\S.*\n.*\S")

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
            and not _RE_BREAK.search(sentence)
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
    return words.endswith(":") and not _RE_HEADING.fullmatch(words[:-1].strip())


def opening(text: str) -> tuple[int, tuple[tuple[int, str], ...]]:
    """Where the opening of *text* ends, within :data:`REACH`: its blank
    lines, copyright lines and headings of the licence; with the one-word
    headings in it and where each starts (the name of the work, where it is
    the subject)."""
    end, names, at = len(text), [], 0
    for line in text[:REACH].splitlines(keepends=True):
        words = MARKS.sub(" ", line).strip()
        if _RE_HEADING.fullmatch(words):
            pass
        elif _RE_ONE_WORD.fullmatch(words):
            names.append((at, words))
        elif words:
            end = at
            break
        at += len(line)
    return min(end, REACH), tuple(names)
