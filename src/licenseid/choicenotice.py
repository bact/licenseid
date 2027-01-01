# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where an input states a choice of licences in prose (roadmap item 91).

Evidence only: this module finds the statements, not the licences they
offer; ``licenseid.choiceanswer`` decides those from the texts the input
holds whole, the GNU grants inside a statement and the licences it names
whole. Each phrasing is a row of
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
from collections.abc import Callable, Iterator
from typing import Final, NamedTuple

from licenseid.choicealias import names_one_licence
from licenseid.choicelines import (
    MARKS,
    REACH,
    SENTENCE_END,
    harmless,
    opening,
    previous_start,
    sentence_end,
    sentence_start,
    terms_before,
)
from licenseid.choicework import Page, is_the_work, is_the_works_page, page_of

__all__ = [
    "CHOICE_PHRASES",
    "MAX_STATEMENTS",
    "SUBJECT",
    "both_apply",
    "choice_statements",
    "doubtful_statements",
    "grants_the_work",
    "negated",
    "of_one_entry",
    "tells_of_a_licence",
]

# A run of white space or comment marks between two words of a phrase; one
# class from the first character, so no run is tried twice.
_GAP: Final = r"[\s*#/]+"

# A word of a list of names: no end of a sentence, no "any later version", no
# word of another clause ("MIT, see LICENSE or ..."), and no mark in front, so
# that no text matches two ways.
_WORD: Final = (
    r"(?!\W?(?:any|later|newer|above|similar|compatible|see|so|can|like|unlike|on"
    r"|no|not|rather|instead|without|which|but|found)\b)"
    r"[^\s*#/](?:\S*[^\s.;!?])?"
)
# What is between two of them: no blank line.
_NEXT: Final = r"(?!\n[ \t\r*#/]*\n)\s(?:(?!\n[ \t\r*#/]*\n)[\s*#/])*"
# The word that tells a name of a licence from any other name.
_FAMILY: Final = (
    r"[(\"'`]*(?-i:MIT|ISC|BSD|0BSD|Apache|[AL]?GPL|MPL|Mozilla|GNU|EPL|Eclipse"
    r"|CC0|Zlib|zlib|Boost|BSL|Unlicense|UNLICENSE|WTFPL|Artistic)"
    r"(?:(?=v\d[\d.]*(?!\w))|(?![A-Za-z]))"
)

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
    # "dual licensed", "dual-licensed", "dually licensed", "dual licence";
    # "Dual-licensed to be compatible with the Rust project."
    "dual licensed": rf"\bdual(?:ly)?(?:-|{_GAP})licen[cs](?:ed|e|ing)\b"
    rf"(?:{_GAP}(?:(?:to{_GAP}be{_GAP}compatible|for{_GAP}compatibility)"
    rf"{_GAP}with|just{_GAP}like)"
    rf"{_GAP}the{_GAP}Rust{_GAP}project\b)?",
    # "a dual BSD/GPLv2 license"
    "dual pair": rf"\bdual{_GAP}[A-Za-z][\w.+-]*/[\w.+-]+{_GAP}licen[cs]e\b",
    # "Licensed under either of" a list of names (Rust's "Licensed under
    # either of * Apache License, Version 2.0 ... * MIT license ... at your
    # option")
    "under either of": rf"\b(?:licen[cs]ed{_GAP})?under{_GAP}either{_GAP}of\b"
    rf"(?!{_GAP}(?:two|the)\b)",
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
    # "available under the MIT license or the ISC license", "Licensed under
    # either A or B": both sides of the "or" name a licence. Last, as a
    # sentence of another row may hold it.
    "under a or b": r"\b(?:licen[cs]ed|available|released|distributed|provided"
    rf"|offered){_GAP}under\b(?=(?:{_NEXT}{_WORD}){{0,6}}?{_NEXT}{_FAMILY}"
    r"(?:\S*[^\s.;!?])?"
    rf"(?:{_NEXT}{_WORD}){{0,10}}?{_NEXT}or(?:{_NEXT}{_WORD}){{0,5}}?"
    rf"{_NEXT}{_FAMILY})",
}

_RE_PHRASES: Final = tuple(
    re.compile(pattern, re.IGNORECASE | re.ASCII) for pattern in CHOICE_PHRASES.values()
)

_WORK_NOUN: Final = (
    r"(?:software|program|file|library|code|package|project|work|product|module"
    r"|source|crate|tool|utility|plugin|application|app|framework|sdk|repository"
    r"|script|header|extension|driver|font|gem|component)"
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

# A name of a product: one word with a capital or a digit after its first
# letter ("JSZip", "NumPy", "D3"); no word of English ("Documentation",
# "Nothing", "The Logo", "Windows Binaries" are none).
_PRODUCT: Final = r"(?-i:[A-Za-z][a-z.+-]*[A-Z0-9][\w.+-]*)"

# A subject that is the whole work: :data:`_THE_WORK`, "You may use it",
# or a product name (:data:`_PRODUCT`) with a verb in the singular ("JSZip
# is"). "It" is none: it may be a part named in the sentence before ("This
# product includes libfoo. It is ...").
_SUBJECT: Final = (
    rf"(?:{_THE_WORK}|you (?:may|can) use (?:it|this {_WORK_NOUN})"
    rf"|{_PRODUCT}(?! are\b))"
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

_RE_LINK: Final = re.compile(_LINK, re.IGNORECASE | re.ASCII)

# A tense in the words between a subject and its phrase: a past ("used to
# be dual licensed") or a plan ("is to be"), no statement of now.
_RE_NOT_NOW: Final = re.compile(
    r"\b(?:used to|(?:is|are) to be)\b", re.IGNORECASE | re.ASCII
)

# A name of one plain capitalised word ("Dulwich"), with a verb in the
# singular: the work or a part, no reader can tell; none of the words that
# name a part ("Examples", "Documentation").
_RE_PLAIN_NAME: Final = re.compile(
    r"(?!(?:examples?|samples?|documentation|docs|templates?|tests?|data|"
    r"images?|fonts?|assets?|artwork|contents?|its|their|these|those|it|"
    r"this|that|they|we|the|you)\b)(?-i:[A-Z][a-z]+)(?! are\b)" + _LINK,
    re.IGNORECASE | re.ASCII,
)

# A plain name taken as the work where it opens the input: with a verb of
# the present ("Dulwich is"; "Previously dual licensed" names nothing), and
# no word of a part or of English.
_RE_NAMED_WORK: Final = re.compile(
    r"(?!(?:back-?end|client|code|contributions?|everything|firmware|"
    r"front-?end|icons?|library|logos?|modifications?|modules?|most|neither|"
    r"none|nothing|parts?|plugins?|portions?|sections?|server|some|"
    r"upstream|vendor)\b)[a-z]+ (?:is|may|can)\b",
    re.IGNORECASE | re.ASCII,
)

# What makes a name a part of another work in the words before its
# statement: a third-party, "Acknowledgements" or "Credits" heading.
_RE_THIRD_PARTY: Final = re.compile(
    r"\b(?:third[- ]party|acknowledge?ments?|credits)\b", re.IGNORECASE | re.ASCII
)

#: The words before a phrase in its sentence that make the whole work its
#: subject: a subject, then the words between it and the phrase; or none
#: (the phrase starts the sentence: "Alternatively, ...").
SUBJECT: Final = re.compile(rf"(?:{_SUBJECT}{_LINK})?", re.IGNORECASE | re.ASCII)

# The rows whose subject is that of the clause before the sentence's first
# ";" (Xen's "This program is free software; you can redistribute it ...;
# or, when distributed separately ...").
_CLAUSE_ROWS: Final = frozenset({"or when separate"})

# The rows whose statement holds the sentence before as well: the licence
# an "Alternatively", or a "may also be", is an alternative to.
_BEFORE_ROWS: Final = frozenset({"alternatively", "may also be"})

# The rows whose choice is offered beside a grant of the work before it.
_AFTER_A_GRANT: Final = _CLAUSE_ROWS | _BEFORE_ROWS

# A negation right before a phrase ("isn't dual-licensed"): the subject
# judges one further back, but not in a clause row.
_RE_NEGATED: Final = re.compile(
    r"(?:\b(?:not|never|no)|n't)[\s*#/]*$", re.IGNORECASE | re.ASCII
)

# How far back a negation is looked for: a few words.
_NEGATIONREACH: Final = 12

# A reader of the words before a phrase: those of a clause row or not.
_Accept = Callable[[str, bool], bool]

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

# A sentence that grants something a licence, whatever its subject ("Foo
# is released under", "This crate is licensed under", "Licensed under").
_RE_ANY_GRANT: Final = re.compile(
    r"(?:(?:[^.;:]|\.(?=\w)){0,80}?\b(?:is|are)(?: (?:also|hereby))? )?"
    r"(?:released|licen[cs]ed|distributed|available|provided|offered)"
    r"(?: to you)? under\b",
    re.IGNORECASE | re.ASCII,
)

# A word: what the rest of a phrase's sentence names, if anything.
_RE_WORD: Final = re.compile(r"[A-Za-z]{2}")


def _statement_end(text: str, end: int) -> int:
    """The end of the sentence of the phrase that ends at *end*, or of the
    sentence after it where the phrase's names nothing after the phrase and
    the next goes on with the choice (:data:`_RE_GOES_ON`: "... a choice of
    one of two licenses. You may choose ... the GNU General Public License
    (GPL) Version 2"). A blank line or a line of comment marks between the
    two is no sentence."""
    stop = min(len(text), end + REACH)
    ends = list(SENTENCE_END.finditer(text, end, stop))
    if not ends:
        return stop
    own = ends[0].end()
    if _RE_WORD.search(text, end, ends[0].start()):
        return own
    words = MARKS.sub(" ", text[own:stop]).lstrip()
    head = _RE_GRANT_CUT.split(words, maxsplit=1)[0]
    if not _RE_GOES_ON.match(words) or _RE_NOT_NOW.search(head):
        return own
    later = (e.end() for e in ends[1:] if _RE_WORD.search(text, own, e.start()))
    return next(later, stop)


# Words anywhere in an input that make two licences apply at once, never a
# choice ("You must comply with both licenses."): no List text holds them.
_RE_BOTH: Final = re.compile(
    r"\b(?:comply with both|both licen[cs]es|both of (?:these|the|them)"
    r" licen[cs]es|both apply|both of them apply)\b",
    re.IGNORECASE | re.ASCII,
)


def both_apply(text: str) -> bool:
    """Whether *text* says that two licences apply at once
    (:data:`_RE_BOTH`)."""
    return _RE_BOTH.search(MARKS.sub(" ", text)) is not None


class _Context(NamedTuple):
    """What an input holds before a statement, found once per input."""

    grant_end: int  # where the first sentence that grants something ends
    party_at: int  # where the first third-party word starts
    opening: int  # where the opening of the input (its headings) ends
    names: tuple[tuple[int, str], ...]  # its one-word headings
    page: Page  # its title and headings


def _context(text: str) -> _Context:
    """The :class:`_Context` of *text*."""
    beyond = len(text) + 1
    grant_end, at = beyond, 0
    while at < len(text):
        after = SENTENCE_END.search(text, at)
        close = after.end() if after else len(text)
        sentence = text[at:close]
        words = MARKS.sub(" ", sentence).strip()
        if grants_the_work(sentence) or _RE_ANY_GRANT.match(words):
            grant_end = close
            break
        at = close
    party = _RE_THIRD_PARTY.search(text)
    return _Context(
        grant_end, party.start() if party else beyond, *opening(text), page_of(text)
    )


def _accepted(
    text: str, row: str, match: "re.Match[str]", how: tuple[_Accept, _Context]
) -> bool:
    """Whether the phrase of row *row* that *match* found states a choice of
    the whole work: its words before are a subject *how* accepts, with no
    negation, no part (:func:`_a_part_named`) and, but beside a grant, no
    grant before it."""
    accept, context = how
    start = sentence_start(text, match.start())
    words = text[start : match.start()]
    plain = MARKS.sub(" ", words).strip()
    if negated(text, match.start()) or (
        row not in _AFTER_A_GRANT and context.grant_end <= start
    ):
        return False
    accepted = (
        accept(words, row in _CLAUSE_ROWS) and not _a_part_named(start, plain, context)
    ) or (context.party_at >= start and _titled(text, start, plain, context.page))
    return accepted and not (
        row == "under a or b" and _of_one_licence(text, match.end())
    )


def _of_one_licence(text: str, at: int) -> bool:
    """Whether the sentence of *text* from *at* on names one licence, by two
    names maybe ("the New BSD or Modified BSD license")."""
    return names_one_licence(
        text[at : sentence_end(text, at, min(len(text), at + REACH))]
    )


def _titled(text: str, start: int, words: str, page: Page) -> bool:
    """Whether the subject of *words*, those of the sentence at *start*
    before a phrase, is the work the page is about (``choicework``), with
    no other verb and no other time after it."""
    match = is_the_work(text, start, words, page)
    return (
        match is not None
        and _RE_LINK.fullmatch(match["link"]) is not None
        and _RE_NOT_NOW.search(words) is None
    )


def _with_terms_after(text: str, end: int, how: tuple[_Accept, _Context]) -> int:
    """The end of the statement that ends at *end*, with every sentence
    after it in its paragraph up to one that states a choice of the work:
    no answer reads past them (``choiceoffer``). A pointer ("See COPYING
    for details.") or a copyright line at the end is left out; a paragraph
    that goes on past :data:`REACH` is joined whole."""
    stop = min(len(text), end + REACH)
    last = end
    at = end
    while at < stop and text[at - 1 : at] != "\n":  # a blank line: no more
        close = sentence_end(text, at, stop)
        if _states_a_choice(text, at, close, how):
            break
        if not harmless(text[at:close]):
            last = close
        at = close
    return stop if stop <= at < len(text) else last


def _states_a_choice(
    text: str, start: int, end: int, how: tuple[_Accept, _Context]
) -> bool:
    """Whether the sentence of *text* from *start* to *end* states a choice
    that :func:`choice_statements` takes as one of the whole work."""
    for row, pattern in zip(CHOICE_PHRASES, _RE_PHRASES):
        match = pattern.search(text, start, end)
        if match is not None and _accepted(text, row, match, how):
            return True
    return False


# Any word of a licence beside a choice ("license", "BSD-licensed", "GPLv3",
# "AGPL-3.0-only", "public domain").
_RE_LICENCE_WORD: Final = re.compile(
    r"(?i:licen[cs]|copyleft|public domain|proprietary)|GPL|\b(?:MIT|BSD|MPL|"
    r"Apache|Mozilla)\b|(?<![\w.-])[A-Z][A-Za-z]+-[0-9]+\.[0-9]",
    re.ASCII,
)

# The sentences beside a choice that speak of the licences offered, whole:
# a heading, underlined or not, and the Apache notice's and the GNU notice's
# closing words, as dulwich's header holds them.
_RE_OF_THE_OFFER: Final = re.compile(
    r"licen[cs](?:es?|ing)(?: [=~^-]{3,})?"
    r"|(?:unless required by applicable law or agreed to in writing, )?software"
    r" distributed under the licen[cs]e is distributed on an \"as is\" basis,"
    r" without warranties or conditions of any kind, either express or implied\."
    r"|see the licen[cs]e for the specific language governing permissions and"
    r" limitations under the licen[cs]e\."
    r"|you should have received a copy of the licen[cs]es; if not, see [<> ]*for a"
    r" copy of the gnu general public licen[cs]e and [<> ]*for a copy of the"
    r" apache licen[cs]e, version 2\.0\.",
    re.IGNORECASE | re.ASCII,
)

# A word that may be an ID ("ISC", "CC-BY-4.0"), a full stop after it aside.
_RE_ID: Final = re.compile(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", re.ASCII)

_RE_ADDRESS: Final = re.compile(r"\bhttps?://[^\s<>()]*", re.IGNORECASE | re.ASCII)

# A Creative Commons licence, as a README names the one of its images.
_RE_COMMONS: Final = re.compile(
    r"\bCC[ -]BY\b|\bcreative commons\b", re.IGNORECASE | re.ASCII
)
# The items of a list, each with the indented lines below it.
_RE_ITEMS: Final = re.compile(
    r"\s*(?:^[ \t]*[*+-][ \t][^\n]*\n?(?:[ \t]+[^\n]*\n)*)+", re.MULTILINE
)
# The end of a statement whose list comes after it ("under either of:").
_RE_LEADS_IN: Final = re.compile(r"(?:\bof|:)\s*$")
# What a README holds after its choice that is no entry of a list: Rust's
# sentence on contributions, and where a link of Markdown points.
_RE_NO_ENTRY: Final = re.compile(
    r"\bunless\s+you\s+explicitly\s+state\s+otherwise,\s+any\s+contribution"
    r"(?:[^.]|\.[0-9]){1,300}?\bdual[\s-]+licen[cs]ed as"
    r"\s+above,\s+without\s+any\s+additional\s+terms\s+or\s+conditions\."
    r"|^[ ]{0,3}\[[^\]\n]+\]:[ \t]*\S+(?:[ \t]+[\"'(][^\n]*)?$",
    re.IGNORECASE | re.ASCII | re.MULTILINE,
)

# A statement whose subject is plainly the whole work, a bundled part of
# another licence or not; "This file" and "This library" may be one of many.
_RE_WHOLE_WORK: Final = re.compile(
    r"(?:this (?:software|program|project|package|work)|you)\b",
    re.IGNORECASE | re.ASCII,
)


def of_one_entry(
    text: str, statements: list[str], listed: Callable[[str], bool]
) -> bool:
    """Whether the *statements* of a choice *text* holds may be of one entry
    of a list ("NumPy is dual licensed ... MyApp: GPLv3"): one has a subject
    other than :data:`_RE_WHOLE_WORK` that the page's title does not show to
    be the work (``choicework``), and *text* says more than the offer
    does (:func:`_says_more`): before the first, a word of a licence or an
    ID of the List (*listed*), as prose stands there too; after it, anything,
    as no list of words holds every name of a licence."""
    if all(_RE_WHOLE_WORK.match(MARKS.sub(" ", s).strip()) for s in statements):
        return False
    first = min(text.find(statement) for statement in statements)
    page = page_of(text)
    if all(_names_the_page(text, statement, page) for statement in statements):
        # Other sections come after it: an entry only by a licence of theirs.
        for statement in statements:
            text = _without_offer(text, statement)
        rest = " ".join(_says_more(_RE_NO_ENTRY.sub("\n\n", text[first:])))
        return _RE_COMMONS.search(rest) is not None or tells_of_a_licence(rest, listed)
    before, after = text[:first], text[first:]
    for statement in statements:
        after = after.replace(statement, "\n\n")
    if tells_of_a_licence(" ".join(_says_more(before)), listed):
        return True
    return any(_RE_WORD.search(words) is not None for words in _says_more(after))


def _without_offer(text: str, statement: str) -> str:
    """*text* without *statement* and the list it leads in ("under either
    of", then "* MIT license")."""
    at = text.find(statement)
    end = at + len(statement)
    if _RE_LEADS_IN.search(statement):
        items = _RE_ITEMS.match(text, end)
        end = items.end() if items else end
    return f"{text[:at]}\n\n{text[end:]}"


def _names_the_page(text: str, statement: str, page: Page) -> bool:
    """Whether the subject of *statement* is the work *page* is about."""
    words = MARKS.sub(" ", statement).strip()
    return is_the_works_page(text, text.find(statement), words, page)


def tells_of_a_licence(words: str, listed: Callable[[str], bool]) -> bool:
    """Whether *words* hold a word of a licence or an ID of the List."""
    return _RE_LICENCE_WORD.search(words) is not None or any(
        map(listed, set(_RE_ID.findall(words)))
    )


def _says_more(text: str) -> Iterator[str]:
    """The words of each sentence of *text* but a pointer
    (:func:`choicelines.harmless`) and those of :data:`_RE_OF_THE_OFFER`."""
    at = 0
    while at < len(text):
        start, at = at, sentence_end(text, at, len(text))
        sentence = text[start:at]
        words = MARKS.sub(" ", sentence).strip()
        plain = MARKS.sub(" ", _RE_ADDRESS.sub("", sentence)).strip()
        if not harmless(sentence) and not _RE_OF_THE_OFFER.fullmatch(plain):
            yield words


def grants_the_work(sentence: str) -> bool:
    """Whether *sentence* grants the whole work (an "Alternatively" offers
    the licence after it beside that one): its words up to "under", or to
    the ";" of "This program is free software;", are a subject of
    :data:`SUBJECT` ("The contents of this file are subject to"). A grant
    of a part ("The bundled getopt.c is licensed under") is none."""
    return _grant_subject(sentence) is not None


def _grant_subject(sentence: str) -> str | None:
    """The subject of *sentence* where it grants the whole work (see
    :func:`grants_the_work`), else None."""
    words = MARKS.sub(" ", sentence)
    cut = _RE_GRANT_CUT.search(words)
    subject = words[: cut.start()].strip(" ,") if cut else ""
    return subject if _is_subject(subject) else None


def _is_subject(words: str) -> bool:
    """Whether *words* are a subject of :data:`SUBJECT` in the present."""
    return (
        bool(words)
        and SUBJECT.fullmatch(words) is not None
        and not _RE_NOT_NOW.search(words)
    )


def _a_part_named(start: int, words: str, context: _Context) -> bool:
    """Whether the subject *words* of the sentence at *start* may be a part
    of another work: after a third-party, "Acknowledgements" or "Credits"
    word anywhere before it; a name or "the" work ("NumPy is", "The library
    is") anywhere but at the opening of the input (:func:`_opens`: "This
    product is built with jQuery. jQuery is dual licensed ..."). "This
    software" is the work itself, but after a third-party word (a notice
    copied for a component speaks of that component)."""
    if context.party_at < start:
        return True
    if re.match(r"this\b|you\b", words, re.IGNORECASE | re.ASCII):
        return False  # "This software": the work itself
    return bool(words) and not _opens(start, words.split()[0], context)


def _opens(start: int, name: str, context: _Context) -> bool:
    """Whether the sentence at *start* opens its input: before it only blank
    lines, copyright lines, headings of the licence ("## License") and the
    *name* of its subject alone ("JSZip"), within :data:`REACH`."""
    return start <= context.opening and all(
        word.lower() == name.lower() for at, word in context.names if at < start
    )


def _start_of(text: str, start: int, row: str, context: _Context) -> int:
    """The start of the statement of row *row* whose sentence starts at
    *start*: with the sentence before for an "Alternatively" or a "may also
    be", and, where that one grants a part ("The library is released under
    ..."), the one before it too (``choiceoffer`` reads none); then every
    sentence before it in its paragraph that may hold terms."""
    if row not in _BEFORE_ROWS:
        return terms_before(text, start)
    granted = previous_start(text, start)
    words = _grant_subject(text[granted:start])
    if words is None:
        return granted  # a condition of a licence text held: no grant
    if _a_part_named(granted, words, context):
        return previous_start(text, granted)
    return terms_before(text, granted)


def _of_the_work(words: str, clause: bool) -> bool:
    """Whether *words*, those before a phrase in its sentence, are all a
    subject of :data:`SUBJECT`; for a *clause* row, those before its first
    ";"."""
    if clause:
        words = words.split(";", 1)[0]
    words = MARKS.sub(" ", words).strip(" ,")
    # A plain name ("Dulwich is") is the work only where it opens the input
    # (:func:`_a_part_named`).
    return (
        not words
        or _is_subject(words)
        or (_of_a_name(words, False) and _RE_NAMED_WORK.match(words) is not None)
    )


def negated(text: str, at: int) -> bool:
    """Whether a negation comes right before *at* in *text* ("is not
    dual-licensed", "isn't"): the phrase there is denied."""
    before = text[max(0, at - _NEGATIONREACH) : at]
    return _RE_NEGATED.search(before) is not None


def choice_statements(text: str, terms: bool = True) -> list[str]:
    """Each statement of a choice of licences in *text*: the sentence of a
    phrase of :data:`CHOICE_PHRASES` whose subject is the whole work, with
    the sentence after it, and where *terms*, a sentence of terms after
    them in their paragraph; none in an input of several ``License:``
    fields or of more than :data:`MAX_STATEMENTS` statements."""
    return _statements(text, _of_the_work, terms)


def doubtful_statements(text: str) -> list[str]:
    """Each statement of a choice in *text* whose subject is a name of one
    plain word ("Dulwich may be used under ..."), wherever it is: past the
    opening it is the work or a part of it, no reader can tell
    (``choiceanswer`` gives no answer where it names a
    text held, as half of a choice is none)."""
    return _statements(text, _of_a_name, True)


def _of_a_name(words: str, clause: bool) -> bool:
    """Whether *words*, those before a phrase, are a name of one plain
    capitalised word and the words between it and the phrase."""
    if clause:
        return False
    words = MARKS.sub(" ", words).strip(" ,")
    return _RE_PLAIN_NAME.fullmatch(words) is not None and not _RE_NOT_NOW.search(words)


def _statements(text: str, accept: _Accept, terms: bool) -> list[str]:
    """The statements of :func:`choice_statements` whose words before the
    phrase *accept* takes."""
    if len(_RE_LICENSE_FIELD.findall(text)) > 1:
        return []
    how = (accept, _context(text))
    found: list[tuple[int, int]] = []
    for row, pattern in zip(CHOICE_PHRASES, _RE_PHRASES):
        others = set(found)  # one sentence may hold the phrases of two rows
        for match in pattern.finditer(text):
            if not _accepted(text, row, match, how):
                continue
            start = _start_of(text, sentence_start(text, match.start()), row, how[1])
            end = _statement_end(text, match.end())
            end = _with_terms_after(text, end, how) if terms else end
            if (start, end) not in others:
                found.append((start, end))
            if len(found) > MAX_STATEMENTS:
                return []
    return [text[start:end] for start, end in found]
