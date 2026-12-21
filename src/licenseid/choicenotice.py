# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where an input states a choice of licences in prose (roadmap item 91).

Evidence only: this module finds the statements, not the licences they
offer; ``licenseid.choiceanswer`` decides those from the texts the input
holds whole and the GNU grants inside a statement. Each phrasing is a row of
:data:`CHOICE_PHRASES`, the form a notice rule of roadmap item 93 takes:
one phrasing, one row, one test row (``tests/test_choice_notice.py``).

A statement is the sentence of a phrase and the sentence after it ("This
software is available to you under a choice of one of two licenses. You may
choose ... the GNU General Public License (GPL) Version 2"). It counts only
where the sentence speaks of the whole work: its words before the phrase are
a subject of :data:`SUBJECT` ("This software", "This -- and only this --
header file", "JSZip is"), not a part of it ("examples, recipes, and other
code in the documentation are dual licensed", "Pandoc's templates are").
A phrase that a negation comes right before ("is not dual-licensed") is no
statement; nor is any in an input of several ``License:`` fields (a
Debian copyright file: each choice is that of its own files). A phrase the
GNU licences use of their own versions ("at your option, any later
version") is no row: it chooses a version, not a licence.
"""

import re
from typing import Final

__all__ = [
    "CHOICE_PHRASES",
    "MAX_STATEMENTS",
    "SUBJECT",
    "choice_statements",
    "states_a_choice",
]

# A run of white space or comment marks between two words of a phrase; one
# class from the first character, so no run is tried twice.
_GAP: Final = r"[\s*#/]+"

# Each phrasing that offers a choice of licences, as found in real files
# (working-docs/paper-notes/results-scancode-rules.md: the kernel's dual
# notices; dulwich, jszip). Keywords match in ASCII case only.
CHOICE_PHRASES: Final[dict[str, str]] = {
    # "a choice of one of two licenses", "a choice of two licences"
    "choice of two": rf"\bchoice{_GAP}of{_GAP}(?:one{_GAP}of{_GAP})?two"
    rf"{_GAP}licen[cs]es\b",
    # "either of two licenses", "either of the following licences"
    "either of": rf"\beither{_GAP}of{_GAP}(?:two|the{_GAP}(?:two|following))"
    rf"{_GAP}licen[cs]es\b",
    # "dual licensed", "dual-licensed", "dually licensed", "dual licence"
    "dual licensed": r"\bdual(?:ly)?[- ]licen[cs](?:ed|e|ing)\b",
    # "a dual BSD/GPLv2 license"
    "dual pair": rf"\bdual{_GAP}[A-Za-z][\w.+-]*/[\w.+-]+{_GAP}licen[cs]e\b",
    # "under either license", "under either licence"
    "either licence": rf"\bunder{_GAP}either{_GAP}licen[cs]e\b",
    # "Alternatively, this software may be distributed under the terms of",
    # "Alternatively, provided that this notice is retained in full, this
    # software may be distributed": up to 80 characters of its sentence
    "alternatively": r"\balternatively\b[^.;]{0,80}?\bmay[\s*#/]+be[\s*#/]+"
    r"(?:distributed|used|licen[cs]ed|redistributed)\b",
    # "You may choose to be licensed under the terms of"
    "choose to be licensed": rf"\byou{_GAP}may{_GAP}choose{_GAP}to{_GAP}be"
    rf"{_GAP}licen[cs]ed\b",
    # "...; or, when distributed separately from the Linux kernel"
    "or when separate": rf"\bor,?{_GAP}when{_GAP}distributed{_GAP}separately\b",
    # "This header file may also be distributed under the terms of"
    "may also be": rf"\bmay{_GAP}also{_GAP}be{_GAP}(?:distributed|used|"
    rf"licen[cs]ed|redistributed){_GAP}under\b",
}

_RE_PHRASES: Final = tuple(
    re.compile(pattern, re.IGNORECASE | re.ASCII) for pattern in CHOICE_PHRASES.values()
)

# A negation right before a phrase ("is not dual-licensed", "isn't").
_RE_NEGATED: Final = re.compile(
    r"(?:\b(?:not|never|no)|n't)[\s*#/]*$", re.IGNORECASE | re.ASCII
)

# How far back a negation is looked for: a few words.
_NEGATION_REACH: Final = 12

# The words before a phrase in its sentence that make the whole work its
# subject: "This software", "This -- and only this -- header file", a name
# of one or two words before its verb ("JSZip is", "Dulwich may"), "It", or
# nothing (the phrase starts the sentence: "Alternatively, ..."). A part of
# the work ("The examples in this package") is none: no "in" or "of" before
# the noun.
SUBJECT: Final = re.compile(
    r"(?:(?:this|the)\b(?:(?!\b(?:in|of)\b)[^.;:]){0,40}?\b(?:software|program|"
    r"file|library|code|"
    r"package|project|work|product|module|source)\b"
    r"|[A-Z][\w.+-]*(?: [A-Z][\w.+-]*)? (?:is|are|may|can)\b|it\b)"
    r"|$",
    re.IGNORECASE | re.ASCII,
)

# Where a sentence ends: a full stop, "!" or "?" before white space, or a
# blank line.
_RE_SENTENCE_END: Final = re.compile(r"[.!?](?=\s)|\n[ \t*#/]*\n")

# How far a sentence is read back from a phrase, and on after it.
_REACH: Final = 400

#: The most statements an input states a choice in: past it, none (a real
#: licence file or header gives one or two; an input of many is no notice,
#: and reading each would cost time for nothing).
MAX_STATEMENTS: Final = 8

# A field of a machine-readable copyright file ("License: GPL-2+").
_RE_LICENSE_FIELD: Final = re.compile(
    r"^[ \t]*licen[cs]e[ \t]*:", re.IGNORECASE | re.ASCII | re.MULTILINE
)

# Comment marks and white space, read as one space in a subject.
_RE_MARKS: Final = re.compile(r"[\s*#/]+")


def _sentence_start(text: str, at: int) -> int:
    """Where the sentence that holds *at* starts (at most :data:`_REACH`
    characters back)."""
    start = max(0, at - _REACH)
    ends = list(_RE_SENTENCE_END.finditer(text, start, at))
    return ends[-1].end() if ends else start


def _statement_end(text: str, at: int) -> int:
    """The end of the sentence after the one that holds *at*."""
    stop = min(len(text), at + _REACH)
    ends = list(_RE_SENTENCE_END.finditer(text, at, stop))
    return ends[1].end() if len(ends) > 1 else stop


def _of_the_work(text: str, start: int, at: int) -> bool:
    """Whether the words of *text* from *start* to the phrase at *at* are a
    subject of :data:`SUBJECT`."""
    words = _RE_MARKS.sub(" ", text[start:at]).strip()
    return SUBJECT.match(words) is not None


def _negated(text: str, at: int) -> bool:
    before = text[max(0, at - _NEGATION_REACH) : at]
    return _RE_NEGATED.search(before) is not None


def choice_statements(text: str) -> list[str]:
    """Each statement of a choice of licences in *text*: the sentence of a
    phrase of :data:`CHOICE_PHRASES` whose subject is the whole work, with
    the sentence after it; none in an input of several ``License:``
    fields or of more than :data:`MAX_STATEMENTS` statements."""
    if len(_RE_LICENSE_FIELD.findall(text)) > 1:
        return []
    found: list[str] = []
    for pattern in _RE_PHRASES:
        for match in pattern.finditer(text):
            start = _sentence_start(text, match.start())
            if _negated(text, match.start()) or not _of_the_work(
                text, start, match.start()
            ):
                continue
            found.append(text[start : _statement_end(text, match.start())])
            if len(found) > MAX_STATEMENTS:
                return []
    return found


def states_a_choice(text: str) -> bool:
    """Whether *text* states a choice of licences (:func:`choice_statements`)."""
    return bool(choice_statements(text))
