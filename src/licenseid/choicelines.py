# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The sentences and lines around a stated choice of licences (roadmap
item 91, ``licenseid.choicenotice``): where a sentence or a paragraph
starts and ends, and which lines say nothing of a choice's terms (a
copyright line, a pointer to the licence files, a heading of the licence);
and a text without its inner "Alternatively" paragraph (Linux's dual
BSD/GPL headers). A pure reader: standard library only.
"""

import re
from typing import Final

__all__ = [
    "MARKS",
    "REACH",
    "SENTENCE_END",
    "WORK_NOUN",
    "copyright_line",
    "foreword",
    "harmless",
    "licence_heading",
    "opening",
    "previous_start",
    "sentence_end",
    "sentence_start",
    "terms_before",
    "without_alternative",
]

#: Where a sentence ends: a full stop, "!" or "?" before white space, or a
#: blank line.
SENTENCE_END: Final = re.compile(r"[.!?](?=\s)|\n[ \t\r*#/]*\n")

#: How far a sentence is read back from a phrase, and on after it.
REACH: Final = 400

#: The work in "You may use this ...": any word but one of a part or of what
#: is no work of code ("this logo").
WORK_NOUN: Final = (
    r"(?!(?:art|article|artwork|asset|brand|class|dataset|document|documentation"
    r"|example|font|function|guide|icon|image|logo|macro|manual|mark|method|name"
    r"|paper|part|photo|picture|post|sample|section|snippet|text|trademark"
    r"|tutorial|video)s?\b)\w+"
)

#: Comment marks and white space, read as one space in a subject.
MARKS: Final = re.compile(r"[\s*#/]+")


# A heading of the licence ("## License", "Copyright and licensing").
_RE_HEADING: Final = re.compile(
    r"(?:the )?(?:licen[cs](?:e|es|ing)|copying|copyright|legal)"
    r"(?: (?:and|&) (?:licen[cs](?:e|es|ing)|copyright|warranty))?"
    r"(?: (?:information|agreement|terms))?",
    re.IGNORECASE | re.ASCII,
)
# A heading of one word: the name of the work where it is the subject.
_RE_ONE_WORD: Final = re.compile(r"[A-Za-z][\w.+-]*", re.ASCII)
# The first line of a source file's header, a title: its file name alone
# or with what it is ("repo.py -- For dealing with git repositories."), or
# the name of the work and what the file is ("dulwich - Simple command-line
# interface to Dulwich"; that name is a one-word heading, group 1).
_RE_FILE_TITLE: Final = re.compile(
    r"[\w+-]+\.[a-z]{1,4}(?: -{1,2} .*)?|([A-Za-z][\w+-]*) -{1,2} .*", re.ASCII
)

# A sentence after a statement that says nothing of its terms: a pointer
# to where the texts are, in one shape ("See COPYING for details.", "See
# LICENSE-MIT and LICENSE-APACHE.", "See the LICENSE file in the root of this
# repository for complete details."), or a copyright line of one line.
_FILE: Final = (
    r"(?:https?://[^\s()<>]+|[\w.-]*/[\w./-]*|[\w-]+\.[\w.-]*\w"
    r"|(?-i:(?:LICENSE|LICENCE|COPYING|COPYRIGHT|NOTICE)[\w.-]*))"
)
_RE_POINTER: Final = re.compile(
    # No file of more terms ("LICENSE-THIRD-PARTY", "exceptions.txt").
    r"(?!.*[ ](?!https?:)[^ ]*(?:exception|third|commercial|vendor|enterprise"
    r"|additional))"
    rf"see (?:the (?:files? )?|accompanying file )?{_FILE}(?:(?:,| and| or) {_FILE})*"
    r"(?: files?)?(?: in the (?:(?:project )?root|root(?: directory)? of"
    r" (?:the|this) (?:project|repository|source tree)))?"
    r"(?: for (?:(?:more|complete|full) )?(?:details|(?:licen[cs](?:e|ing)"
    r" )?information))?\.?",
    re.IGNORECASE | re.ASCII,
)
# A copyright line: years, then its holder (:func:`_holder`), an e-mail
# address and "All rights reserved"; or that alone.
_RE_COPYRIGHT: Final = re.compile(
    r"(?:(?ai:copyright|\(c\))|\u00a9)(?: (?:(?ai:\(c\))|\u00a9))?"
    r"(?: [0-9]{4}(?: ?- ?(?:[0-9]{4}|(?ai:present)))?,?)+"
    r" (?P<holder>[^<>]{1,120}?)"
    r"(?: <[^\s<>]+>)?\.?(?:,? (?ai:all rights reserved)\.?)?"
    r"|(?ai:all rights reserved)\.?"
)
# The words of a holder's name: capitalised words in any script ("José
# García"), an initial ("J."), a domain, a company's suffix, and a few
# words that join them ("the Foo authors"). Never a word of terms, a
# lower-case one ("icons are CC-BY-4.0") or a full stop ending a sentence.
_RE_NAME_WORD: Final = re.compile(r"[^\W\d_](?:[\w&'-]|\.(?=\w))*")
_RE_INITIAL: Final = re.compile(r"[A-Z]\.")
_RE_DOMAIN: Final = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.ASCII)
_RE_NAMES_TERMS: Final = re.compile(
    r"(?:licen|[al]?gpl)\w*\b"
    r"|(?:appl(?:y|ies|ied)|except(?:ing|ions?)?|gnu|under|only|but|terms?|use"
    r"|for|not|no|bsd|mit|apache|mpl|mozilla|isc|zlib|ofl|unlicense|artistic"
    r"|public|domain|commercial|proprietary|wtfpl|boost|cddl|epl)\b"
    r"|cc-",
    re.IGNORECASE | re.ASCII,
)
# The organisations whose names hold a licence's word.
_RE_FOUNDATION: Final = re.compile(
    r"\b(?:Apache Software|Mozilla) (?:Foundation|Corporation)\b"
)
_JOINERS: Final = frozenset(
    {"&", "and", "of", "the", "authors", "contributors", "developers", "others"}
)
# A rule, or the underline of a heading above it.
_RE_RULE: Final = re.compile(r"[-=_~*#]{3,}")
# A line of who wrote the work: a copyright line in any shape with no
# sentence in it, or an author's.
_RE_BYLINE: Final = re.compile(
    r"(?:copyright\b|\(c\)|\u00a9)(?![^.!?]*[.!?] [A-Za-z])"
    r"|(?:authors?|maintainers?|written by|contact)\b",
    re.IGNORECASE | re.ASCII,
)
# A web address with no path, or an e-mail address, alone on its line: no
# name of a part (a vendor's; an address with a path names a project).
_RE_ADDRESS: Final = re.compile(
    r"(?:https?://(?:www\.)?|www\.)[\w-]+(?:\.[\w-]+)+/?"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}",
    re.ASCII,
)
# A sentence that points at a notice after it: of a part ("The files in
# vendor/ are covered by the following notice.", "Its notice follows.").
_RE_FORWARD: Final = re.compile(
    r"\b(?:follows|below|following (?:notice|licen[cs]e|terms))\b"
    r"|\bapplies only\b",
    re.IGNORECASE | re.ASCII,
)
_SUFFIXES: Final = frozenset({"inc", "llc", "ltd", "gmbh", "corp", "co"})
_HOLDER_WORDS: Final = 6
# A blank line, or one of comment marks only.
_RE_BLANK: Final = re.compile(r"\n[ \t\r*#/]*\n")
# A paragraph that offers an alternative, after the comment marks of its
# first line.
_RE_ALTERNATIVE: Final = re.compile(
    r"[\s*#/]*alternatively\b", re.IGNORECASE | re.ASCII
)
# White space, and the comment marks that open a line: never a "/" of a
# path or URL.
_RE_LINE_MARKS: Final = re.compile(r"[ \t]*\r?\n[ \t*#/]*|[ \t]+")


def sentence_start(text: str, at: int) -> int:
    """Where the sentence that holds *at* starts (at most :data:`REACH`
    characters back), below the copyright lines right above it."""
    start = max(0, at - REACH)
    ends = list(SENTENCE_END.finditer(text, start, at))
    start = ends[-1].end() if ends else start
    while (end := text.find("\n", start, at)) != -1:
        # The whole line: the initial in "Copyright 2020 J. Smith" cut it.
        reach = max(0, start - REACH)
        line = text[max(reach, text.rfind("\n", reach, start) + 1) : end]
        if (words := _words(line)) and not copyright_line(words):
            break
        start = end + 1
    return start


# Where a copyright line starts, the comment marks before it aside.
_RE_COPYRIGHT_MARK: Final = re.compile(r"[ \t*#/]*(?:(?ai:copyright|\(c\))|\u00a9)")
# An initial and its full stop, after white space.
_RE_AN_INITIAL: Final = re.compile(r"\s[A-Z]\.")


def sentence_end(text: str, at: int, stop: int) -> int:
    """Where the sentence that starts at *at* ends in *text*, or *stop*. The
    initial of the holder of a copyright line ends none ("Copyright 2020 J.
    Smith"); elsewhere a letter may ("written in C. This software is")."""
    line = read = at
    for match in SENTENCE_END.finditer(text, at, stop):
        if not _RE_AN_INITIAL.match(text, max(at, match.start() - 2)):
            return match.end()
        line = max(line, text.rfind("\n", read, match.start()) + 1)
        if not _RE_COPYRIGHT_MARK.match(text, line):
            return match.end()
        read = match.start()
    return stop


def previous_start(text: str, start: int) -> int:
    """Where the sentence before the one that starts at *start* starts: the
    licence an "Alternatively" is an alternative to, granted there or not
    (``choiceoffer.offer_of`` judges it)."""
    head = text[:start].rstrip(" \t\r\n*#/")
    return sentence_start(text, max(0, len(head) - 1)) if head else start


def copyright_line(words: str) -> bool:
    """Whether *words* are a copyright line and nothing more."""
    match = _RE_COPYRIGHT.fullmatch(words)
    if match is None:
        return False
    holder = match["holder"]
    if holder is None:
        return True
    return _holder(_RE_FOUNDATION.sub("Org", holder).replace(",", " ").split())


def _holder(words: list[str]) -> bool:
    """Whether *words* are the name of a copyright holder alone."""
    return 0 < len(words) <= _HOLDER_WORDS and all(
        word.lower() in _JOINERS
        or word.lower().rstrip(".") in _SUFFIXES
        or _RE_INITIAL.fullmatch(word) is not None
        or _RE_DOMAIN.fullmatch(word) is not None
        or (
            word[0].isupper()
            and not any(char.isdigit() for char in word)
            and _RE_NAME_WORD.fullmatch(word) is not None
            and _RE_NAMES_TERMS.match(word) is None
        )
        for word in words
    )


# The start of a paragraph that goes on with the sentence before it.
_RE_JOINS_ON: Final = re.compile(
    r"[a-z(]|(?:And|AND|But|Except|Excluding|For|Or|OR|Unless|With)\b"
)


def goes_on_below(text: str, start: int, end: int) -> bool:
    """Whether the statement *text* holds from *start* to *end*, cut at a
    blank line, goes on in the paragraph after it: it ends in a comma, or
    in no end mark where that one starts in lower case, with a bracket or
    with a joining word ("... MIT and Apache-2.0", "for non-commercial use")."""
    line = text[start:end].rstrip(" \t\r\n*#/")
    after = text[end : end + REACH].lstrip(" \t\r\n*#/")
    return bool(after) and (
        line.endswith(",")
        or (line[-1:] not in ".!?:;" and _RE_JOINS_ON.match(after) is not None)
    )


def harmless(sentence: str) -> bool:
    """Whether *sentence*, after a statement, says nothing of its terms."""
    bare = sentence.strip(" \t\r\n*#/")
    lines = [words for line in bare.splitlines() if (words := _words(line))]
    return (
        not lines
        or _RE_POINTER.fullmatch(_RE_LINE_MARKS.sub(" ", bare)) is not None
        or all(map(copyright_line, lines))
    )


def terms_before(text: str, start: int) -> int:
    """The start of the statement that starts at *start*, with every
    sentence before it in its paragraph that is not a heading, a copyright
    line or a pointer: no answer reads past them (``choiceoffer``). A
    paragraph that starts past :data:`REACH` is joined that far, and so is
    a line that leads into it ("In src/vendor/libfoo:", or "libbar" alone
    past the opening), but a heading of the licence ("License:")."""
    first = max(0, start - REACH)
    blanks = list(_RE_BLANK.finditer(text, first, start))
    at = blanks[-1].end() if blanks else first
    if not blanks and first > 0:
        return first
    if blanks and _leads_in(text[: blanks[-1].start() + 1], text):
        return first
    paragraph = at
    while at < start:
        close = sentence_end(text, at, start)
        if not harmless(text[at:close]):
            return paragraph
        at = close
    return start


def _leads_in(head: str, text: str) -> bool:
    """Whether the last line of *head*, the start of *text*, leads into what
    follows: it ends in ":", or it is no sentence ("libbar 1.2.3") past the
    opening of *text*; and it is no heading of the licence. A rule, a
    copyright or author line and an address under it in its paragraph
    are passed over ("libfoo 1.2" over its copyright line, "License" over
    "======="), but an address alone in its paragraph names a part. A
    sentence leads in where it points at a notice after it ("Its notice
    follows."). The first line of the input is its title ("QLogic qedr NIC
    Driver", "foo.c - Driver for Foo"), never a part's name."""
    lines = head.rstrip()[-REACH:].splitlines()
    while lines:
        popped = []
        while len(lines) > 1 and _passed_over(lines[-1]):
            popped.append(lines.pop())
        if _words(lines[-1]) or not popped:
            break
        if all(_RE_ADDRESS.fullmatch(_address(line)) for line in popped):
            return True  # an address alone in its paragraph: a part's
        # A paragraph passed over whole ("Copyright (c) 2005 Foo Inc."): the
        # one above it is judged ("In src/vendor/libfoo:").
        while len(lines) > 1 and not _words(lines[-1]):
            lines.pop()
    words = _words(lines[-1]) if lines else ""
    if not words:
        return False
    if words.endswith(":"):
        return not _heading(words[:-1].strip())
    title = len(head.rstrip()) <= REACH and not any(map(_words, lines[:-1]))
    if words[-1] in ".!?":
        return _RE_FORWARD.search(_paragraph(lines)) is not None
    return (
        not title
        and not _passed_over(lines[-1])
        and not _heading(words)
        and len(head) > opening(text)[0]
    )


def _words(line: str) -> str:
    """The words of *line*: its comment marks and white space one space."""
    return MARKS.sub(" ", line).strip()


#: How many characters before an "Alternatively" are read for its foreword:
#: more than the longest List text, so a long input costs no more.
FOREWORD_REACH: Final = 100_000


def foreword(text: str, at: int) -> str:
    """The words before *at* in *text* that may say whose the text before
    *at* is ("This product includes code from libfoo:", "MyApp is licensed
    under ..."): each line but blank lines, headings of the licence and a
    first line that is a title (:func:`_title`) and lines that sign the
    text (:func:`_signed`), one a line."""
    lines = [
        line
        for line in text[max(0, at - FOREWORD_REACH) : at].splitlines()
        if _words(line)
    ]
    if lines and _title(_words(lines[0]), len(lines) > 1 and _signed(lines[1])):
        lines = lines[1:]
    return "\n".join(
        words
        for line in lines
        if not _signed(line) and not _heading(words := _words(line))
    )


# An e-mail address anywhere in a line (its start no piece of a longer
# word, so a long word costs one try).
_RE_EMAIL: Final = re.compile(
    r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}", re.ASCII
)
# Words of a line that says more than who wrote a text ("Contact Foo for
# other licensing options.", "Parts of this file are from libbar."): no
# line that signs it.
_RE_MORE: Final = re.compile(
    r"\b(?:licen[cs]\w*|commercial|terms|parts?|portions?|under|derived|based)\b",
    re.IGNORECASE | re.ASCII,
)
# How many words a line with an e-mail address may hold and still name a
# person only ("John Smith <js@example.com>").
_SIGNED_WORDS: Final = 6


def _signed(line: str) -> bool:
    """Whether *line* names who wrote a text, not whose it is: a line
    passed over (:func:`_passed_over`: a rule, a copyright, author or
    contact line, an address) or a name with an e-mail address; and no
    word that says more (:data:`_RE_MORE`)."""
    words = _words(line)
    if _RE_MORE.search(words):
        return False
    return _passed_over(line) or (
        "@" in line
        and len(words.split()) <= _SIGNED_WORDS
        and _RE_EMAIL.search(line) is not None
    )


# Words of a line that says whose a text is ("MyApp is licensed under",
# "derived from libfoo"): no title.
_RE_WHOSE: Final = re.compile(
    r"\b(?:licen[cs]\w*|under|from|derived|includes|bundles?|terms)\b",
    re.IGNORECASE | re.ASCII,
)
# Words that make a longer first line a lead-in, not a title: a part ("Parts
# of this file are based on work by Foo Inc") or terms ("GPLv2 only", "NOT
# covered by this notice").
_RE_LEAD_WORDS: Final = re.compile(
    r"\b(?:parts?|portions?|based on|gpl\w*|bsd|mit|copying|covered|notice"
    r"|only|except\w*)\b",
    re.IGNORECASE | re.ASCII,
)
_TITLE: Final = 8
_LONG_TITLE: Final = 12
_ARTICLES: Final = frozenset({"a", "an", "the", "A", "An", "The"})
# A word of a title: never a mark ("[ controller @ offset 0x400000 ]").
_RE_TITLE_WORD: Final = re.compile(r"\w+")


def _title(words: str, signed: bool) -> bool:
    """Whether *words*, the first line of an input, are its title ("QLogic
    qedr NIC Driver", "foo.c - Driver for Foo"): no sentence, at most
    :data:`_TITLE` words, none that says whose a text is. Right above the
    line that *signs* it a title may run to :data:`_LONG_TITLE` words with
    no article ("QorIQ FMan v3 1g port 0 device tree stub [ controller @
    offset 0x400000 ]"; marks are no words), never a sentence's ("The Acme
    toolkit ships a copy of a compression library") nor one with words of
    a part or of terms (:data:`_RE_LEAD_WORDS`)."""
    found = _RE_TITLE_WORD.findall(words)
    longer = (
        signed
        and len(found) <= _LONG_TITLE
        and not _ARTICLES.intersection(found)
        and _RE_LEAD_WORDS.search(words) is None
    )
    return (
        words[-1] not in ".!?:"
        and (len(words.split()) <= _TITLE or longer)
        and _RE_WHOSE.search(words) is None
    )


def _passed_over(line: str) -> bool:
    """Whether *line* names no part: a rule, a copyright or author line, or
    a web or e-mail address (read before its slashes become spaces)."""
    words = _words(line)
    return bool(
        _RE_RULE.fullmatch(words)
        or _RE_BYLINE.match(words)
        or _RE_ADDRESS.fullmatch(_address(line))
    )


def without_alternative(text: str) -> str | None:
    """*text* without its one paragraph that starts "Alternatively" inside
    the text it is an alternative to (a kernel BSD text with the GPL offered
    between its conditions and its disclaimer), else None: no such
    paragraph, more than one, or one with no paragraph of words after it
    (an "Alternatively" after its text is read as it stands)."""
    # Each paragraph once, where its word starts: blank lines in a row
    # give it several starts.
    found: dict[int, int] = {}
    for at in [0, *(blank.end() for blank in _RE_BLANK.finditer(text))]:
        if (match := _RE_ALTERNATIVE.match(text, at, at + REACH)) is not None:
            found.setdefault(match.end(), at)
    if len(found) != 1 or 0 in found.values():
        return None
    word, at = next(iter(found.items()))
    blank = _RE_BLANK.search(text, word)
    if blank is None or not _words(text[blank.end() :]):
        return None
    return text[:at] + text[blank.end() :]


def _paragraph(lines: list[str]) -> str:
    """The words of the paragraph that *lines* end, its wrapped lines joined
    ("covered by the following\nnotice.")."""
    para: list[str] = []
    for line in reversed(lines):
        words = _words(line)
        if not words:
            break
        para.insert(0, words)
    return " ".join(para)


def _address(line: str) -> str:
    """*line* without its comment marks and angle brackets: an address as
    written, its slashes kept."""
    return line.strip().lstrip("*#/ \t").strip("<>")


def _heading(words: str) -> bool:
    """Whether the words of a line are a heading of the licence or a
    copyright line: never a line that says more ("Copyright 2020 Foo. This
    product bundles jQuery.")."""
    return _RE_HEADING.fullmatch(words) is not None or copyright_line(words)


def licence_heading(text: str, start: int) -> int | None:
    """Where the line of the heading of the licence starts that comes right
    before *start* in *text* ("## License"), nothing but blank lines, its
    underline and copyright lines between, within :data:`REACH`; else None."""
    end = start
    first = max(0, start - 2 * REACH)  # no heading is on a longer line
    while end > max(0, start - REACH):
        at = text.rfind("\n", first, end - 1) + 1
        if not at and first:
            return None
        words = _words(text[at:end])
        if words and copyright_line(words):
            pass
        elif _RE_HEADING.fullmatch(words):
            return at
        elif words and not _RE_RULE.fullmatch(words):
            return None
        end = at
    return None


def opening(text: str) -> tuple[int, tuple[tuple[int, str], ...]]:
    """Where the opening of *text* ends, within :data:`REACH`: its blank
    lines, a source file's title (:data:`_RE_FILE_TITLE`), copyright lines
    and headings of the licence; with the one-word headings in it and where
    each starts (the name of the work, where it is the subject)."""
    end, names, at, first = len(text), [], 0, True
    for line in text[:REACH].splitlines(keepends=True):
        words = MARKS.sub(" ", line).strip()
        title = _RE_FILE_TITLE.fullmatch(words) if first else None
        first = first and not words
        if title is not None:
            names.extend([(at, title[1])] if title[1] else [])
        elif _heading(words):
            pass
        elif _RE_ONE_WORD.fullmatch(words):
            names.append((at, words))
        elif words:
            end = at
            break
        at += len(line)
    return min(end, REACH), tuple(names)
