# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""What ``resolve()`` reads of a value for ``detect()``
(:func:`detect_read`), and whether it read it by a rewrite rule, for
the ``EXACT`` of a tag or a field (roadmap item 52)."""

import re
import unicodedata
from collections.abc import Iterator
from itertools import takewhile
from typing import Final

from licenseid.exprtokens import LINE_BREAKS
from licenseid.hiddenchars import cuts_hidden
from licenseid.listlookup import ListLookup, NamesInUse
from licenseid.plusoperator import grant_stem
from licenseid.questions import before_questions
from licenseid.resolvefirst import MIN_TEXT_WORDS, is_exact, was_cut
from licenseid.resolver import as_read, line_break, resolve_with
from licenseid.resolvereason import CHARACTER_CONDITIONS
from licenseid.resolvertypes import Resolution
from licenseid.types import CandidateMatch, RawMatch

_RE_ID: Final = re.compile(r"[\w.+-]+")


def detect_read(db: ListLookup, value: str) -> Resolution:
    """*value* as ``resolve()`` reads it, but for the List name of a
    deprecated ID (``GNU Affero General Public License v3.0``), which is no
    declared value to ``detect()``: a name never answers a deprecated ID
    there (``AGPL-3.0-only`` with ``variant not stated``), so the value is
    read on the list without those names
    (:class:`licenseid.listlookup.NamesInUse`)."""
    return resolve_with(NamesInUse(db), value)


def asks(db: ListLookup, value: str) -> bool:
    """Whether *value*, a tag's or a manifest field's, is a licence with a
    question mark (``MIT (?)``, ``GPL-2.0 or later?``): its author is not
    sure, and ``resolve()`` refuses it. Not a web address, which ``resolve()``
    reads with its "?", nor a question behind the licence (``MIT # need
    zlib?``)."""
    words = next(before_questions(value), None)
    if words is None or detect_read(db, " ".join(words))["expression"] is None:
        return False
    return detect_read(db, value)["expression"] is None


def doubted(db: ListLookup, text: str) -> set[str]:
    """The licences, each without its grant, that a question mark of *text*, a
    short value, is about (``Is it MIT?``). One of them is no answer; another
    licence is (``MIT License. Need zlib?``)."""
    found: set[str] = set()
    for words in before_questions(text):
        last = words[-MIN_TEXT_WORDS:]
        for at in range(len(last)):
            read = detect_read(db, " ".join(last[at:]))["expression"] or ""
            found.update(map(grant_stem, _RE_ID.findall(read)))
    return found - {"AND", "OR", "WITH"}


def asks_about(db: ListLookup, text: str, found: list[RawMatch]) -> bool:
    """Whether a question mark of *text* is about the first of *found*, its
    name hits. No text match may answer then: it would be a guess at another
    licence."""
    return bool(found) and grant_stem(found[0]["license_id"]) in doubted(db, text)


def as_declared(db: ListLookup, value: str, found: list[RawMatch]) -> list[RawMatch]:
    """*found*, the results of *value*, a declared ID (``license_id``,
    ``--id``), held to ``resolve()``'s rules for characters as every declared
    value is (roadmap item 85): none where it refuses the value for them (a
    line break inside it, :func:`broken_field`; a control or format
    character, :data:`licenseid.resolvereason.CHARACTER_CONDITIONS`), none
    exact where it took characters off (``MIT\\x1f``: ``invisible
    characters``). ``resolve()`` is asked only for a value with such a
    character: an ID without one is read once."""
    if not any(_judged(char) for char in value):
        return found
    resolution = detect_read(db, value)
    reason = resolution["reason"] or ""
    if reason.partition(":")[0] in CHARACTER_CONDITIONS or broken_field(db, value):
        return []
    if was_cut(resolution):
        for match in found:
            match["exact"] = False
    return found


def _judged(char: str) -> bool:
    """Whether ``resolve()`` may refuse or cut a value for *char*: a line
    break, a control, format or surrogate character."""
    return char in LINE_BREAKS or unicodedata.category(char) in ("Cc", "Cf", "Cs")


def broken_field(db: ListLookup, value: str) -> bool:
    """Whether *value*, the string of a manifest field, holds a line break
    inside it, trimmed as ``resolve()`` trims it
    (:func:`licenseid.resolver.line_break`: a licence text's title on two
    lines is none), whatever its length. A field holds one declared value,
    so ``MIT\\nOR ISC`` there is two lines, not one expression, whatever the
    format folded (roadmap item 85). A licence text in the field is no
    declared value either; the manifest is still matched as text."""
    return line_break(db, as_read(value)) is not None


def declared_values(db: ListLookup, groups: list[list[str]]) -> list[str]:
    """The values of *groups*, the license fields of a manifest, in order:
    none at all if one of them is of two lines (:func:`broken_field`), so a
    manifest with a broken licence field gives no field answer, not even
    from another field (a ``[tool.poetry]`` licence beside ``[project]``'s)."""
    values = [value for group in groups for value in unasked(db, group)]
    return [] if any(broken_field(db, value) for value in values) else values


def unasked(db: ListLookup, values: list[str]) -> Iterator[str]:
    """The *values* of one manifest up to one that puts a question mark on its
    licence: in ``{"type": "MIT?", "url": ...}`` the page is no surer."""
    return takewhile(lambda value: not asks(db, value), values)


def rule_read(db: ListLookup, value: str) -> bool:
    """Whether ``resolve()`` reads *value* by a rewrite rule, so that a tag or
    a field of it is not exact, as the argument is not (``resolvefirst``)."""
    resolution = detect_read(db, value)
    return resolution["expression"] is not None and not is_exact(resolution)


def tag_inexact(
    db: ListLookup,
    granted: str,
    expression: str,
    *,
    resolved: bool = False,
    raw: str | None = None,
) -> bool:
    """Whether a tag is not exact. A tag is judged by the expression it
    answers, *granted* (the leading expression with the grant after it
    applied: ``LGPLv2+`` for ``LGPLv2 or later``), not by the words after it
    on its line (a comment closer, another tag, prose): "only" before an
    operator (*expression* differs from *granted*) drops a licence, else a
    rule read the expression (``GPL2+``, ``GPLv2 or later``). The grant is
    judged with its ID: a cut version is read only as granted
    (``resolve()``: ``version_spelling``), so a value written ``LGPLv2 or
    later`` is no ``LGPL-2.0-or-later`` as written. With *resolved*, the value
    is an expression ``resolve()`` gave, which no rule reads
    (``tests/test_resolve_first_once.py``): it is not read again. A field is
    given as *raw*, its whole value: it is not exact either when ``resolve()``
    cut it (``MIT or later.`` leaves its end mark off, as ``MIT.`` does), on
    the whole List: the List name of a deprecated ID (``wxWindows Library
    License.``) is cut too (roadmap item 83)."""
    if expression != granted:
        return True
    if resolved:
        return False
    return rule_read(db, granted) or (
        raw is not None and was_cut(resolve_with(db, raw))
    )


def decided_if(cut: bool, found: list[CandidateMatch]) -> list[CandidateMatch]:
    """*found*, none exact if *cut*: the reader left characters off the value
    (an end mark of ``MIT License.`` in a field), as ``resolve()`` judges
    the argument (``separator``, roadmap item 83)."""
    if cut:
        for match in found:
            match["decided"] = True
    return found


def hidden_cut(value: str, found: list[CandidateMatch]) -> list[CandidateMatch]:
    """*found*, the candidates of a tag or field *value*, none exact if the
    reader left off a hidden character of *value* that is not zero-width, as
    ``resolve()`` judges the argument (``invisible characters``)."""
    return decided_if(cuts_hidden(value), found)
