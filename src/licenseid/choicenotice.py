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
    "UNREAD",
    "choice_statements",
    "offer_of",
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
    r"(?:distributed|used|licen[cs]ed|redistributed)[\s*#/]+under\b",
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

# The work as a noun: "This software", "The program", "This -- and only
# this -- header file"; the words between say which whole, never which
# part ("The example code", "The bundled jQuery library" are parts).
_THE_WORK: Final = (
    r"(?:(?:this|the)(?: (?:--|and|only|this|entire|whole|complete|header|"
    r"source|accompanying|computer)){0,6} (?:software|program|file|library|"
    r"code|package|project|work|product|module|source)"
    r"|the contents of this file)"
)

# A subject that is the whole work: :data:`_THE_WORK`, "You may use it",
# or a name of one or two capitalised words with a verb in the singular
# ("JSZip is", "Dulwich may"), none a part of a work ("Examples",
# "Documentation", "Plugins are"). "It" is none: it may be a part named
# in the sentence before ("This product includes libfoo. It is ...").
_SUBJECT: Final = (
    rf"(?:{_THE_WORK}|you (?:may|can) use (?:it|this \w+)"
    r"|(?!(?:examples?|samples?|documentation|docs|templates?|tests?|data|"
    r"images?|fonts?|assets?|artwork|contents?|its|their|these|those|it|"
    r"this|that|they|we)\b)"
    r"(?-i:[A-Z][\w.+-]*)(?: (?-i:[A-Z][\w.+-]*))?(?! are\b))"
)

# The words a sentence may hold between its subject and a phrase ("is
# available to you under a", "may be used under the conditions of"): no
# negation, no tense ("is no longer", "was previously"), no other verb
# ("includes code from").
_LINK: Final = (
    r"(?: (?:is|are|may|can|be|also|hereby|available|offered|provided|"
    r"released|licen[cs]ed|distributed|used|made|to|you|under|a|an|the|"
    r"free software|(?:terms|conditions) of))*"
)

# A tense in the words between a subject and its phrase: a past ("used to
# be dual licensed") or a plan ("is to be"), no statement of now.
_RE_NOT_NOW: Final = re.compile(
    r"\b(?:used to|(?:is|are) to be)\b", re.IGNORECASE | re.ASCII
)

# A subject that is a name ("JSZip", "Hyper Rustls"), not the work as a noun.
_RE_NAME_SUBJECT: Final = re.compile(
    r"(?!(?:this|the|you)\b)(?-i:[A-Z][\w.+-]*)(?: (?-i:[A-Z][\w.+-]*))?",
    re.IGNORECASE | re.ASCII,
)

# What makes a name a part of another work in the words before its
# statement: a third-party, "Acknowledgements" or "Credits" heading, or a
# verb that takes it in ("This
# product includes Sizzle", "this crate wraps Ring").
_RE_THIRD_PARTY: Final = re.compile(
    r"\b(?:third[- ]party|acknowledge?ments?|credits)\b", re.IGNORECASE | re.ASCII
)
_RE_PART_OF: Final = (
    r"\b(?:includes?|including|uses?|using|contains?|"
    r"bundles?|bundled|wraps?|embeds?|vendors?|incorporates?|depends on|"
    r"based on|ships?(?: with)?|requires?)\b"
)

# The words between such a verb and the name: no sentence end (a "." in a
# version, "2.1.0", is none).
_PART_GAP: Final = r"(?:[^.;]|\.(?=\S)){0,60}?(?<![\w.+-])"

#: The words before a phrase in its sentence that make the whole work its
#: subject: a subject, then the words between it and the phrase; or none
#: (the phrase starts the sentence: "Alternatively, ...").
SUBJECT: Final = re.compile(rf"(?:{_SUBJECT}{_LINK})?", re.IGNORECASE | re.ASCII)

# The rows whose subject is that of the clause before the sentence's first
# ";" (Xen's "This program is free software; you can redistribute it ...;
# or, when distributed separately ...").
_CLAUSE_ROWS: Final = frozenset({"or when separate"})

# The rows whose statement holds the sentence before as well: the licence
# an "Alternatively" is an alternative to.
_BEFORE_ROWS: Final = frozenset({"alternatively"})

# A negation right before a phrase ("isn't dual-licensed"): the subject
# judges one further back, but not in a clause row.
_RE_NEGATED: Final = re.compile(
    r"(?:\b(?:not|never|no)|n't)[\s*#/]*$", re.IGNORECASE | re.ASCII
)

# How far back a negation is looked for: a few words.
_NEGATION_REACH: Final = 12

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

# The start of a sentence after a phrase's that goes on with its choice:
# "You may choose ...", "At your choice you may use it ...", "Licensed
# under ...", "This software may be ...";
# not one of a part ("The bundled readline is licensed under ...").
_RE_GOES_ON: Final = re.compile(
    rf"(?:at your (?:choice|option),? )?(?:you|it|licen[cs]ed|either|{_THE_WORK})\b",
    re.IGNORECASE | re.ASCII,
)

# Where the subject of a grant ends: "under" or "subject to" its licence,
# or the ";" after "This program is free software".
_RE_GRANT_CUT: Final = re.compile(
    r"\b(?:under|subject to)\b|;", re.IGNORECASE | re.ASCII
)

# A word: what the rest of a phrase's sentence names, if anything.
_RE_WORD: Final = re.compile(r"[A-Za-z]{2}")

# Comment marks and white space, read as one space in a subject.
_RE_MARKS: Final = re.compile(r"[\s*#/]+")


def _sentence_start(text: str, at: int) -> int:
    """Where the sentence that holds *at* starts (at most :data:`_REACH`
    characters back)."""
    start = max(0, at - _REACH)
    ends = list(_RE_SENTENCE_END.finditer(text, start, at))
    return ends[-1].end() if ends else start


def _statement_end(text: str, end: int) -> int:
    """The end of the sentence of the phrase that ends at *end*, or of the
    sentence after it where the phrase's names nothing after the phrase and
    the next goes on with the choice (:data:`_RE_GOES_ON`: "... a choice of
    one of two licenses. You may choose ... the GNU General Public License
    (GPL) Version 2"). A blank line or a line of comment marks between the
    two is no sentence."""
    stop = min(len(text), end + _REACH)
    ends = list(_RE_SENTENCE_END.finditer(text, end, stop))
    if not ends:
        return stop
    own = ends[0].end()
    if _RE_WORD.search(text, end, ends[0].start()):
        return own
    words = _RE_MARKS.sub(" ", text[own:stop]).lstrip()
    head = _RE_GRANT_CUT.split(words, maxsplit=1)[0]
    if not _RE_GOES_ON.match(words) or _RE_NOT_NOW.search(head):
        return own
    later = (e.end() for e in ends[1:] if _RE_WORD.search(text, own, e.start()))
    return next(later, stop)


def _grants_the_work(sentence: str) -> bool:
    """Whether *sentence* grants the whole work (an "Alternatively" offers
    the licence after it beside that one): its words up to "under", or to
    the ";" of "This program is free software;", are a subject of
    :data:`SUBJECT` ("The contents of this file are subject to"). A grant
    of a part ("The bundled getopt.c is licensed under") is none."""
    words = _RE_MARKS.sub(" ", sentence)
    cut = _RE_GRANT_CUT.search(words)
    return _is_subject(words[: cut.start()].strip(" ,") if cut else "")


def _is_subject(words: str) -> bool:
    """Whether *words* are a subject of :data:`SUBJECT` in the present."""
    return (
        bool(words)
        and SUBJECT.fullmatch(words) is not None
        and not _RE_NOT_NOW.search(words)
    )


def _a_part_named(text: str, start: int, words: str) -> bool:
    """Whether the subject *words* of the sentence at *start* may be a part
    of another work, by the words before it: a third-party heading; a name
    a verb before takes in ("This product includes Sizzle. Sizzle is dual
    licensed ..."); "the" work after such a verb ("This product includes
    libfoo. The library is ..."). "This software" is the work itself."""
    if re.match(r"this\b|you\b", words, re.IGNORECASE | re.ASCII):
        return False  # "This software": the work itself
    before = _RE_MARKS.sub(" ", text[max(0, start - _REACH) : start])
    if _RE_THIRD_PARTY.search(before):
        return True
    if re.match(r"the\b", words, re.IGNORECASE | re.ASCII):
        return re.search(_RE_PART_OF, before, re.IGNORECASE | re.ASCII) is not None
    name = _RE_NAME_SUBJECT.match(words)
    if name is None:
        return False
    pattern = rf"{_RE_PART_OF}{_PART_GAP}{re.escape(name.group())}(?![\w+-])"
    return re.search(pattern, before, re.IGNORECASE | re.ASCII) is not None


def _previous_start(text: str, start: int) -> int:
    """Where the sentence before the one that starts at *start* starts: the
    licence an "Alternatively" is an alternative to, granted there or not
    (:func:`offer_of` judges it)."""
    head = text[:start].rstrip(" \t\r\n*#/")
    return _sentence_start(text, max(0, len(head) - 1)) if head else start


def _of_the_work(words: str, clause: bool) -> bool:
    """Whether *words*, those before a phrase in its sentence, are all a
    subject of :data:`SUBJECT`; for a *clause* row, those before its first
    ";"."""
    if clause:
        words = words.split(";", 1)[0]
    words = _RE_MARKS.sub(" ", words).strip(" ,")
    return not words or _is_subject(words)


def _negated(text: str, at: int) -> bool:
    before = text[max(0, at - _NEGATION_REACH) : at]
    return _RE_NEGATED.search(before) is not None


# Where the clause that offers a choice ends: ", except", ", like" and the
# like start words of another subject ("..., except the BSD-licensed
# parser"). ", and" does not: "..., and the MIT license" goes on with the
# offer, and "..., and it links against zlib" leaves words no list holds.
_RE_OFFER_CUT: Final = re.compile(
    r",?\s(?:except|excluding)\b|,\s*(?:but|like|which|while|whereas|"
    r"unless|including|includes)\b",
    re.IGNORECASE | re.ASCII,
)

# A clause after ";" that goes on with the offer beside it ("; or, when
# distributed separately ...", "; or, at your option, the ISC license").
_RE_OR_CLAUSE: Final = re.compile(r"[\s*#/]*or\b", re.IGNORECASE | re.ASCII)

# A clause after ";" that says which versions of the licence before it are
# granted ("; either version 2 of the License, or (at your option) any
# later version"): a part of that clause.
_RE_EITHER_CLAUSE: Final = re.compile(r"[\s*#/]*either\b", re.IGNORECASE | re.ASCII)

# A clause that grants: "under" or "subject to" a licence.
_RE_UNDER: Final = re.compile(
    r"\b(?:under|subject[\s*#/]+to)\b", re.IGNORECASE | re.ASCII
)


#: What :func:`offer_of` gives, before the words of the sentence before an
#: "Alternatively" that grants no licence of the whole work, for the licence
#: the "Alternatively" is an alternative to: a text held may be that one
#: where those words name no other (``choiceanswer``), else the choice is
#: not read whole.
UNREAD: Final = "(a licence not read)"

_RE_ALTERNATIVELY: Final = re.compile(
    CHOICE_PHRASES["alternatively"], re.IGNORECASE | re.ASCII
)


def _listed(clause: str, start: int) -> str:
    """The list of licences *clause* offers from *start* (its phrase, or
    its start), up to the first :data:`_RE_OFFER_CUT`: every word of it,
    those before "under" too ("dual licensed for non-commercial use
    under ..." leaves words no list knows)."""
    cut = _RE_OFFER_CUT.search(clause, start)
    return clause[start : cut.start() if cut else len(clause)]


def _with_after(clauses: list[str], at: int, kept: list[str]) -> list[str]:
    """*kept* with the clauses after the one at *at* that go on with it:
    "; either version 2 ..." as a part of the last list, "; or, ..." as a
    list of its own."""
    for after in clauses[at + 1 :]:
        if _RE_EITHER_CLAUSE.match(after):
            kept[-1] += ";" + _listed(after, 0)
        elif _RE_OR_CLAUSE.match(after):
            kept.append(_listed(after, 0))
        else:
            break
    return kept


def _offered(sentence: str) -> list[str]:
    """The lists of licences *sentence* offers: that of the clause of its
    phrase, with those of the clauses beside it that go on with "or" (Xen's
    "...; or, when distributed separately") or "either"; else that of its
    first clause that grants ("under")."""
    clauses = sentence.split(";")
    for i, clause in enumerate(clauses):
        found = [m for m in (p.search(clause) for p in _RE_PHRASES) if m]
        if not found:
            continue
        kept = [_listed(clause, min(m.start() for m in found))]
        if i and _RE_OR_CLAUSE.match(clause):
            kept.insert(0, _listed(clauses[i - 1], 0))
        return _with_after(clauses, i, kept)
    granting = [i for i, c in enumerate(clauses) if _RE_UNDER.search(c)]
    if not granting:
        return []
    return _with_after(clauses, granting[0], [_listed(clauses[granting[0]], 0)])


def offer_of(statement: str) -> list[str]:
    """The lists of licences *statement* (of :func:`choice_statements`)
    offers: in each sentence, that of the clause of its phrase, or of the
    clause that grants, up to where another subject starts. An
    "Alternatively" offers its licence beside the one the sentence before
    grants the work; where that sentence grants none (a condition of a
    licence text, the MPL's "The contents of this file are subject to"),
    or there is none, :data:`UNREAD` and its words stand for that one."""
    starts = [0, *(m.end() for m in _RE_SENTENCE_END.finditer(statement))]
    ends = [*starts[1:], len(statement)]
    sentences = [
        sentence
        for sentence in (statement[start:end] for start, end in zip(starts, ends))
        if _RE_WORD.search(sentence)
    ] or [statement]
    head: list[str] = []
    if _RE_ALTERNATIVELY.search(sentences[0]):
        head = [UNREAD]
    elif (
        len(sentences) > 1
        and _RE_ALTERNATIVELY.search(sentences[1])
        and not _grants_the_work(sentences[0])
    ):
        head = [f"{UNREAD} {sentences[0]}"]
        sentences = sentences[1:]
    return head + [clause for sentence in sentences for clause in _offered(sentence)]


def choice_statements(text: str) -> list[str]:
    """Each statement of a choice of licences in *text*: the sentence of a
    phrase of :data:`CHOICE_PHRASES` whose subject is the whole work, with
    the sentence after it; none in an input of several ``License:``
    fields or of more than :data:`MAX_STATEMENTS` statements."""
    if len(_RE_LICENSE_FIELD.findall(text)) > 1:
        return []
    found: list[str] = []
    for name, pattern in zip(CHOICE_PHRASES, _RE_PHRASES):
        for match in pattern.finditer(text):
            start = _sentence_start(text, match.start())
            words = text[start : match.start()]
            if (
                _negated(text, match.start())
                or not _of_the_work(words, name in _CLAUSE_ROWS)
                or _a_part_named(text, start, _RE_MARKS.sub(" ", words).strip())
            ):
                continue
            if name in _BEFORE_ROWS:
                start = _previous_start(text, start)
            found.append(text[start : _statement_end(text, match.end())])
            if len(found) > MAX_STATEMENTS:
                return []
    return found
