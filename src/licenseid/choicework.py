# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether the subject of a stated choice of licences is the whole work,
past the opening of the input (roadmap item 91, ``licenseid.choicenotice``).

A README describes the work before it states its licence, and names it there
("# Foo", a paragraph, "## License", "Foo is dual-licensed under ..."). A
name past the opening may be a part's too ("Foo is built with jQuery. jQuery
is dual licensed ..."), so it is the work only on evidence of the page: its
title and its headings. A pure reader: standard library only.
"""

import re
from collections.abc import Iterator
from typing import Final, NamedTuple

from licenseid.choicelines import licence_heading

__all__ = ["Page", "is_the_work", "is_the_works_page", "page_of"]

# How far the title is looked for: badges and a logo may come before it.
_TITLE_REACH: Final = 3000
# A heading of one line: "## Foo", "<h2>Foo</h2>".
_RE_HASHES: Final = re.compile(r"(#{1,6})[ \t]*[^\s#]")
_RE_TAG_LEVEL: Final = re.compile(r"[ \t]*<h([1-6])\b", re.IGNORECASE | re.ASCII)
# The line under a heading of two: "Foo" over "=====" or "-----"; any other
# mark is reStructuredText's, whose level only the page's order tells.
_RE_UNDERLINE: Final = re.compile(r"([=\-~^+*\"'`:.#])\1{2,}[ \t\r]*")
_UNDERLINE_LEVELS: Final = {"=": 1, "-": 2}
# A fence of a block of code.
_RE_FENCE: Final = re.compile(r"[ \t]{0,3}(```|~~~)")
# A comment of HTML, over any number of lines.
_RE_COMMENT: Final = re.compile(r"<!--.*?-->", re.DOTALL)
# What a line holds beside its words: a badge or a logo, linked or not, a
# tag, an entity; and a whole line of a directive or a comment.
_RE_DRESS: Final = re.compile(
    r"\[?!\[[^\[\]\n]{0,200}\](?:\([^()\n]{0,500}\)|\[[^\[\]\n]{0,200}\])"
    r"(?:\](?:\([^()\n]{0,500}\)|\[[^\[\]\n]{0,200}\]))?"
    r"|\[!\[[^\n]*|<[^<>\n]{1,500}>|&\w{1,20};|^[ \t]*(?:\.\.|:\w+:|\|)[^\n]*"
)
# Where a title goes on to say what the work is: "Foo: a tool", "Foo - a
# tool", "Foo (a tool)".
_RE_ASIDE: Final = re.compile(r":(?=\s)|\s(?:-{1,3}|\u2013|\u2014)\s|\s\(")
# A word of a name: its case, quotes and marks aside.
_RE_WORD: Final = re.compile(r"[a-z0-9]+(?:[.+_-]+[a-z0-9]+)*\+*", re.ASCII)

# "The library", "This crate", "The `getrandom` library", "This repository".
_RE_THE_WORK: Final = re.compile(
    r"(?:the|this)(?: (?P<name>\S+))? (?:app|application|code|crate|extension"
    r"|framework|gem|library|module|package|plugin|program|project|repo"
    r"|repository|software|tool|toolkit)",
    re.IGNORECASE | re.ASCII,
)
# A subject and its verb in the present, the words up to the phrase after it.
_RE_SUBJECT: Final = re.compile(
    r"(?P<subject>\S+(?: \S+){0,3}?) (?:is|may|can)\b(?P<link>.*)",
    re.IGNORECASE | re.ASCII,
)


class Page(NamedTuple):
    """What a page says of its work, read once per input."""

    title: list[str]  # the words of its title, before any aside
    titled: bool  # whether that title is a heading, not a first line
    own: frozenset[int]  # where each heading of a section of its own starts
    last: int  # where the last heading of the level of the title starts, or -1


class _Heading(NamedTuple):
    start: int
    end: int
    level: int  # 0: not known


def page_of(text: str) -> Page:
    """The :class:`Page` of *text*. Its title is the first line of words, a
    heading or not: badges, tags and blank lines alone come before it."""
    headings = list(_headings(text))
    at = 0
    title: list[str] = []
    head = _RE_COMMENT.sub(_blanked, text[:_TITLE_REACH])
    for line in head.splitlines(keepends=True):
        start, at = at, at + len(line)
        words = _RE_DRESS.sub(" ", line)
        title = _name(_RE_ASIDE.split(words.strip(), maxsplit=1)[0])
        if title:
            break
    else:
        start = at
    first = headings[0] if headings and headings[0].start == start else None
    peers = (each.start for each in headings if first and each.level == first.level)
    return Page(title, first is not None, _own(headings, first), max(peers, default=-1))


def _blanked(match: re.Match[str]) -> str:
    """The text of *match* as white space, its lines and length kept."""
    return re.sub(r"[^\n]", " ", match[0])


def _headings(text: str) -> Iterator[_Heading]:
    """Each heading of *text* outside its blocks of code, in order."""
    at, fence, before = 0, "", ""
    for line in text.splitlines(keepends=True):
        start, at = at, at + len(line)
        under = None if fence else _under(line, before)
        mark = _RE_FENCE.match(line) if under is None else None
        if mark is not None and fence in ("", mark[1]):
            fence, before = "" if fence else mark[1], ""
        elif under is not None:
            yield _Heading(start - len(before), at, under)
            before = ""
        elif not fence:
            if level := _level(line):
                yield _Heading(start, at, level)
            before = "" if level else line


def _under(line: str, before: str) -> int | None:
    """The level of the heading *before* where *line* is its underline, 0 for
    one not known, else None: marks as long as those words where they may
    open a block of code ("~~~~~")."""
    match = _RE_UNDERLINE.fullmatch(line.rstrip("\n"))
    width = len(before.strip())
    if match is None or not width or (match[1] in "~`" and len(line.strip()) < width):
        return None
    return _UNDERLINE_LEVELS.get(match[1], 0)


def _level(line: str) -> int:
    """The level of the heading *line* is, or 0."""
    if (hashes := _RE_HASHES.match(line)) is not None:
        return len(hashes[1])
    tag = _RE_TAG_LEVEL.match(line)
    return 0 if tag is None else int(tag[1])


def _own(headings: list[_Heading], title: _Heading | None) -> frozenset[int]:
    """Where each of *headings* starts that no heading but the *title* holds:
    not "License" below "## jQuery", or below "# jQuery" where that is no
    title. One of an unknown level, 0, holds every heading after it."""
    own: set[int] = set()
    holding: list[_Heading] = []
    for heading in headings:
        while holding and heading.level and holding[-1].level >= heading.level:
            holding.pop()
        if heading.level and all(each == title for each in holding):
            own.add(heading.start)
        holding.append(heading)
    return frozenset(own)


def is_the_work(text: str, start: int, words: str, page: Page) -> re.Match[str] | None:
    """The subject of a statement (group "link": the words after its verb)
    where the sentence of *text* at *start*, whose words before its phrase
    are *words*, speaks of the whole work of *page*: its subject is the title
    or, right below the page's heading of the licence, "the library" too;
    else None."""
    match = _RE_SUBJECT.fullmatch(words)
    if match is None:
        return None
    work = _RE_THE_WORK.fullmatch(match["subject"])
    name = _name((work["name"] or "") if work else match["subject"])
    if name and (name != page.title):
        return None
    if name and page.titled:
        return match
    return match if _below_its_licence(text, start, page) else None


def is_the_works_page(text: str, start: int, words: str, page: Page) -> bool:
    """Whether the statement *words* at *start* names the work of *page*
    (:func:`is_the_work`) right below its heading of the licence, with no
    heading of the title's level after it: not one entry of a list of works,
    each below a heading of its own ("# NumPy", "# MyApp")."""
    return (
        0 <= page.last < start
        and is_the_work(text, start, words, page) is not None
        and _below_its_licence(text, start, page)
    )


def _below_its_licence(text: str, start: int, page: Page) -> bool:
    """Whether the sentence at *start* comes right below the heading of the
    licence of *page*, not one of a section on another work."""
    return licence_heading(text, start) in page.own


def _name(words: str) -> list[str]:
    """The words of a name, folded, its quotes and marks aside."""
    return _RE_WORD.findall(words.lower())
