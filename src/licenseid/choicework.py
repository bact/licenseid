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
title. A pure reader: standard library only.
"""

import re
from itertools import takewhile
from typing import Final, NamedTuple

from licenseid.choicelines import licence_heading

__all__ = ["Page", "is_the_work", "is_the_works_page", "page_of"]

# How far the title is looked for: badges and a logo may come before it.
_TITLE_REACH: Final = 3000
# A title in Markdown or reStructuredText: "# Foo", or "Foo" over "=====".
_RE_TITLE: Final = re.compile(
    r"^(?:# *([^\s#][^\n]*)|([^\s=][^\n]*)\n={3,}[ \t]*$)", re.MULTILINE
)
# Where a title's words end: a badge, a logo or a tag after them.
_RE_TITLE_END: Final = re.compile(r"!?\[!?\[|!\[|<|&\w+;")
# A heading in Markdown, by its level.
_RE_LEVEL: Final = re.compile(r"^(#{1,6})[ \t]*[^\s#]", re.MULTILINE)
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
# Words that name a part of a work, or nothing, also where a title holds
# them ("Foo Documentation").
_PARTS: Final = frozenset(
    [
        "all",
        "artwork",
        "assets",
        "assistant",
        "backend",
        "client",
        "code",
        "components",
        "contents",
        "contributions",
        "data",
        "demo",
        "demos",
        "docs",
        "documentation",
        "everything",
        "example",
        "examples",
        "files",
        "firmware",
        "fonts",
        "frontend",
        "icons",
        "images",
        "it",
        "license",
        "logo",
        "logos",
        "modifications",
        "modules",
        "most",
        "none",
        "nothing",
        "parts",
        "plugins",
        "portions",
        "samples",
        "server",
        "some",
        "source",
        "templates",
        "tests",
        "that",
        "these",
        "they",
        "this",
        "those",
    ]
)

# Words after which a title names another work.
_RELATIONS: Final = frozenset(
    [
        "a",
        "an",
        "and",
        "as",
        "at",
        "by",
        "for",
        "from",
        "in",
        "into",
        "of",
        "on",
        "over",
        "to",
        "using",
        "via",
        "with",
    ]
)


class Page(NamedTuple):
    """What a page says of its work, read once per input."""

    title: list[str]  # the words of its title
    title_end: int  # where that line ends
    nested: frozenset[int]  # where each heading under a section's starts
    last_title: int  # where the last heading of the title's level starts, or -1


def page_of(text: str) -> Page:
    """The :class:`Page` of *text*: its title is the first heading of the
    top level, else the first line of words."""
    match = _RE_TITLE.search(text, 0, _TITLE_REACH)
    if match is not None:
        title = _name(_RE_TITLE_END.split(match[1] or match[2])[0])
        last = max(m.start() for m in _RE_TITLE.finditer(text))
        return Page(title, match.end(), _nested(text), last)
    at = 0
    for line in text[:_TITLE_REACH].splitlines(keepends=True):
        at += len(line)
        if title := _name(_RE_TITLE_END.split(line)[0]):
            return Page(title, at, _nested(text), -1)
    return Page([], at, frozenset(), -1)


def _nested(text: str) -> frozenset[int]:
    """Where each Markdown heading of *text* starts that a section holds,
    not the first heading alone ("## jQuery", "### License"; "# jQuery",
    "## License" after "# Foo")."""
    nested, holding = set(), list[re.Match[str]]()
    first: re.Match[str] | None = None
    for match in _RE_LEVEL.finditer(text):
        first = first or match
        while holding and len(holding[-1][1]) >= len(match[1]):
            holding.pop()
        if holding and holding != [first]:
            nested.add(match.start())
        holding.append(match)
    return frozenset(nested)


def is_the_work(text: str, start: int, words: str, page: Page) -> re.Match[str] | None:
    """The subject of a statement (group "link": the words after its verb)
    where the sentence of *text* at *start*, whose words before its phrase
    are *words*, speaks of the whole work: its subject is the title of
    *page*, or it stands right below the page's heading of the licence and
    is named in the title or is "the library"; else None."""
    match = _RE_SUBJECT.fullmatch(words)
    if match is None:
        return None
    subject = match["subject"]
    title = page.title if page.title_end <= start else []
    work = _RE_THE_WORK.fullmatch(subject)
    name = _name((work["name"] or "") if work else subject)
    if work is None and (not name or _PARTS.intersection(name)):
        return None
    if work is None and name == title:
        return match
    if name and not _within(name, _own(title)):
        return None
    at = licence_heading(text, start)
    return match if at is not None and at not in page.nested else None


def is_the_works_page(text: str, start: int, words: str, page: Page) -> bool:
    """Whether *text* is the page of one work, which the statement *words* at
    *start* names (:func:`is_the_work`): its title is a heading, and no other
    of that level comes after the statement, as in a list of works ("# NumPy",
    "# MyApp")."""
    return (
        0 <= page.last_title < start
        and is_the_work(text, start, words, page) is not None
    )


def _name(words: str) -> list[str]:
    """The words of a name, folded, its quotes and marks aside."""
    return _RE_WORD.findall(words.lower())


def _own(title: list[str]) -> list[str]:
    """The words of *title* before what the work is for or made with ("Foo
    for React", "Rust bindings to Foo")."""
    return list(takewhile(lambda word: word not in _RELATIONS, title))


def _within(name: list[str], title: list[str]) -> bool:
    """Whether *title* holds the words of *name* in a row."""
    size = len(name)
    return any(title[i : i + size] == name for i in range(len(title) - size + 1))
