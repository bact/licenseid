# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Resolve a declared licence value to an SPDX expression and say how.

``detect`` answers "which licence is this text"; ``resolve`` answers "which
SPDX expression does this *declared value* stand for, and what did the
resolver do to get there". A caller that records the result needs the second
part: a changed case is no decision, a re-spelt ID is, and a qualifier
(``-only``) the author never wrote is a guess that must not be applied.

A value that names one licence, with its exception if it has one, is read
by ``licenseid.resolveleaf``; an expression of several (``MIT OR Apache2``)
by ``licenseid.resolvecompound``, each operand as it would be read alone,
and written in canonical order (``licenseid.exprcanon``); a trove classifier
(``License :: OSI Approved :: MIT License``) or a name with its short form
(``MIT License (MIT)``) by ``licenseid.resolvetrove``; the prose form of one
ID (``BSD 3-Clause License``, ``Apache License, Version 2.0``) by
``licenseid.resolveprose``; IDs joined by ``/`` as ``OR``
(``licenseid.resolveslash``); licences joined by ``;``, which states no
operator, are listed as operands and no expression
(``licenseid.resolvesemicolon``). A step that rests on a list cites it.

No database is needed: with none, ``resolve`` reads the SPDX License List
shipped in the wheel, in memory, and gives the answer a database built from
that list would give (``licenseid.listsource`` chooses, ``licenseid.listindex``
reads). ``lists[*].source`` says which was read.
"""

import re
import unicodedata
from typing import Final

from licenseid.dropguard import marks_at_end, trim_end_mark
from licenseid.exprcanon import unbracketed
from licenseid.exprtokens import (
    LINE_BREAKS,
    PLAIN_SPACES,
    RE_OPERATOR,
    WHITE_SPACE,
    is_white_space,
)
from licenseid.hiddenchars import (
    left_off,
    only_zero_width,
    space_out_hidden,
    spaced_out,
    strip_hidden,
    strip_plain_format,
)
from licenseid.listlookup import ListLookup
from licenseid.listsource import GivenDatabase, choose_list
from licenseid.quotes import ended_quote, unquote
from licenseid.resolvecompound import (
    absorb,
    not_an_operator,
    operand_of,
    read_compound,
    trust_of,
)
from licenseid.resolvefound import Found, category_of, refuse_dropped
from licenseid.resolveleaf import read_leaf
from licenseid.resolveprose import read_by_name
from licenseid.resolvereason import EMPTY, no_reading, too_long
from licenseid.resolverinfo import (
    list_info,
    parser_info,
    resolver_info,
    trove_list_info,
)
from licenseid.resolvertypes import (
    SCHEMA,
    TROVE_LIST,
    ListInfo,
    ListSource,
    Operand,
    Resolution,
    Source,
    Step,
    step,
    weakest_trust,
)
from licenseid.resolvesemicolon import read_semicolon_list, semicolon_parts
from licenseid.resolveslash import read_slash_list
from licenseid.resolvetitle import read_title
from licenseid.textinput import has_lone_surrogate

#: The longest value read, once trimmed and unquoted; one licence is
#: MAX_KEY_INPUT or less (versionkey). ``licenseid resolve`` refuses a longer
#: argument (``cliresolve``).
MAX_EXPRESSION_CHARS: Final = 2000
# A surrogate code point: alone, no UTF-8 encoder takes it.
_RE_SURROGATE = re.compile("[\ud800-\udfff]")
# One end mark: an ending, which a value is not refused for (dropguard).
_END_MARKS = frozenset(".,;:")


def resolve(
    value: str, db: GivenDatabase | None = None, *, source: Source = "auto"
) -> Resolution:
    """Resolve the declared licence *value*.

    Never raises on content: a value that names nothing is category
    ``unresolved``. A *value* that is no :class:`str` (``None``,
    :class:`bytes`, a number) is no content but a mistake of the caller:
    :class:`TypeError`, naming the type, before anything is read.

    *db* is a :class:`licenseid.database.LicenseDatabase` or the path of
    one (:class:`str` or :class:`os.PathLike`), opened read-only: a missing
    file is :class:`licenseid.errors.DatabaseNotReadyError` (``not found``),
    never created; any other *db* is :class:`TypeError`. Every database is
    checked ready before it is read.

    The list read is *db*, else the one *source* names: ``auto`` (the
    default) reads the database at the default path or the bundle shipped
    in the wheel, whichever holds the newer List; with no database file, the
    bundle; ``database`` the database at the default path; ``packaged`` the
    bundle (:mod:`licenseid.listsource`). ``lists[*].source`` says which.
    :class:`licenseid.errors.DatabaseNotReadyError` is raised when the list
    cannot be read: with ``auto``, only when there is neither.

    A deprecated ID that the List split into ``-only`` and ``-or-later`` is
    never narrowed: ``GPL-3.0`` comes back as written, category
    ``assumed_only``, with both candidates.
    """
    _require_text(value)
    lookup, where = choose_list(db, source)
    return resolve_with(lookup, value, where, one_line=True)


def resolve_with(
    lookup: ListLookup,
    value: str,
    where: ListSource = "database",
    *,
    one_line: bool = False,
) -> Resolution:
    """:func:`resolve` on a list the caller holds: any
    :class:`licenseid.listlookup.ListLookup`, read as it is; *where* is what
    ``lists[0].source`` says. Raises :class:`TypeError` for a *value* that is
    no :class:`str`, as :func:`resolve` does.

    With *one_line*, as :func:`resolve` reads a declared value, a line break
    inside the value is refused (:func:`line_break`). Without it a line
    break reads as a space: ``detect()`` reads an input, a file's text or a
    part of it, whose lines are its layout."""
    _require_text(value)
    with lookup.reading():
        found, operands, parsed = _read(lookup, value, one_line=one_line)
        _explain(lookup, value, found, operands)
        lists = [list_info(lookup, where)]
    resolution = _resolution(value, (found, operands, parsed), lists)
    if TROVE_LIST in _cited(resolution):
        resolution["lists"].append(trove_list_info())  # a name rests on it too
    return resolution


def _cited(resolution: Resolution) -> set[str | None]:
    """The lists the steps of *resolution* rest on: those of the value and
    those of each operand, which a refused list of licences (``MIT; ISC
    License (ISCL)``) does not repeat at the top."""
    readings = [resolution, *resolution["operands"]]
    return {
        entry["list"]
        for reading in readings
        for entry in [*reading["steps"], *reading["expansions"]]
    }


def _explain(
    lookup: ListLookup, value: str, found: Found, operands: list[Operand]
) -> None:
    """Give a reason to the refusal of *value* and to each refused operand
    that no reader gave one (:func:`licenseid.resolvereason.no_reading`), so
    an answer with no expression always says why. The steps of such a
    refusal are not kept: no step led anywhere."""

    def names(text: str) -> bool:
        return read_leaf(lookup, text, leaf := Found()) and leaf.expression is not None

    if found.expression is None and found.reason is None:
        found.steps, found.expansions = [], []
        text = _prepared(value, Found())[0]
        if not _marks_refusal(lookup, text, found):
            found.reason = no_reading(lookup, text, names)
    for index, operand in enumerate(operands):
        if operand["expression"] is None and operand["reason"] is None:
            text, refused = operand["text"], Found()
            if _marks_refusal(lookup, text.strip(), refused):
                operands[index] = operand_of(text, operand["span"][0], refused)
            else:
                operand["reason"] = no_reading(lookup, text.strip(), names)


def _marks_refusal(lookup: ListLookup, text: str, found: Found) -> bool:
    """Make *found* the refusal of *text*, a value no reader read, that names
    a licence once the marks at its end are left off, inside closing
    brackets and quote marks too (``(MIT)-``, ``"(MIT;)".``): a ``drop`` and
    ``character dropped: U+...``, as for a mark after an ID. Where
    what is left is malformed (``LicenseRef-a+-``), its reason is the
    value's. One end mark alone (``(MIT).``) is an ending, not a dropped
    mark: no reason here. False when nothing is made."""
    ended = marks_at_end(text)
    if ended is None:
        return False
    core, marks = ended
    again = _read(lookup, core, lists=False)[0]
    if again.expression is None:
        if again.category != "malformed":
            return False
        found.category, found.reason = again.category, again.reason
        return True
    if len(marks) == 1 and marks in _END_MARKS:
        return False
    refuse_dropped(found, text, "".join(dict.fromkeys(marks)), again.expression)
    return True


def _require_text(value: object) -> None:
    """Raise :class:`TypeError` unless *value* is a :class:`str`: a
    call that cannot be a declared value is not an unresolved one."""
    if not isinstance(value, str):
        raise TypeError(f"value must be str, not {type(value).__name__}")


def read_length(value: str) -> int:
    """The length of *value* as :data:`MAX_EXPRESSION_CHARS` counts it
    (:func:`as_read`)."""
    return len(as_read(value))


def as_read(value: str) -> str:
    """*value* as the readers see it: trimmed, without the hidden characters
    at its ends and without the quotes and brackets around the whole of it
    (one pass over it)."""
    return _prepared(strip_hidden(value)[0], Found())[0]


def _read(
    db: ListLookup, value: str, *, lists: bool = True, one_line: bool = False
) -> tuple[Found, list[Operand], bool]:
    """Read one declared *value*: what was found for the whole, its operands,
    and whether the expression parser ran. With *lists* false a ``;`` between
    licences is not split: a part is not read as a list again. With
    *one_line* a line break inside the value is refused."""
    found = Found()
    shown, lead = strip_hidden(value)
    if shown is not value:
        _trim_hidden(found, value, shown, left_off(value, shown, lead))
    spaced = space_out_hidden(shown)
    if spaced != shown:
        _trim_hidden(found, shown, spaced, spaced_out(shown, spaced))
        shown = spaced
    text, start = _prepared(shown, found)
    text, start, judged = _trimmed_inside(shown, text, start, found)
    start += lead
    if not text or len(text) > MAX_EXPRESSION_CHARS:
        found.category, found.steps = "unresolved", []  # nothing was read
        found.reason = too_long(len(text)) if text else EMPTY
        return found, [], False
    # Before any reader drops a character, or reads a line break as a space.
    found.reason = _refusal(judged) or (line_break(db, text) if one_line else None)
    if found.reason is not None:
        found.category, found.steps = "unresolved", []  # no step was taken
        return found, [], False
    # Every reader sees each white space character as U+0020, one for one.
    plain, at = text.translate(PLAIN_SPACES), len(found.steps)
    ending = Found(steps=list(found.steps), floor=found.floor)
    read = _read_text(db, plain, start, found, lists)
    if read[0].expression is None and read[0].reason is None:
        read = _ended(db, plain, start, ending, lists) or read
    return _as_written(read, text, plain, (start, at))


def _as_written(
    read: tuple[Found, list[Operand], bool], text: str, plain: str, at: tuple[int, int]
) -> tuple[Found, list[Operand], bool]:
    """*read*, a reading of *plain* (*text*, which starts at code point
    ``at[0]`` of the value, with each white space character a U+0020), with
    each operand's text as written and, for an answer where a character
    changed, one ``whitespace`` step from *text* to *plain* after the steps
    that prepared the value (index ``at[1]``): whichever reader answered, the
    value says so once (roadmap item 85). It stands for the step a reader
    gave a run it saw (around an operator or ``WITH``), and ends where that
    one ended: one value, one step. A URL holds no white space: a URL
    reader refuses one as it refuses U+0020."""
    found, operands, _ = read
    for operand in operands:
        begin, end = (index - at[0] for index in operand["span"])
        operand["text"] = text[begin:end]
    if plain != text and found.expression is not None:
        later = found.steps[at[1] :]
        found.steps[at[1] :] = _no_spacing(later)
        target = _after_runs(plain, later)
        found.steps.insert(at[1], step("whitespace", True, text, target))
        for operand in operands:
            operand["steps"] = _no_spacing(operand["steps"])
    return read


def _after_runs(plain: str, steps: list[Step]) -> str:
    """*plain* as the ``whitespace`` steps of *steps* left it: a leaf's, then
    the value's, each read in what the last one left. *plain* itself where one
    of them started from a value another step had rewritten (``and``,
    ``GPL-3.0+``): all of them or none, never a value no reader saw."""
    end = plain
    for run in steps:
        if run["kind"] == "whitespace":
            if run["from"] not in end:
                return plain
            end = end.replace(run["from"], run["to"], 1)
    return end


def _no_spacing(steps: list[Step]) -> list[Step]:
    """*steps* without their ``whitespace`` steps."""
    return [s for s in steps if s["kind"] != "whitespace"]


def _trimmed_inside(
    shown: str, text: str, start: int, found: Found
) -> tuple[str, int, str]:
    """*text*, which starts at *start* in *shown* and was unquoted, without
    the plain format characters at its ends (``"MIT\\u200b"``), as a ``trim``
    step after the ``unquote`` step, and where it starts; and *shown* as
    :func:`_refusal` is to judge it, without them. The closing mark stands
    beyond such a character, as the end of the value does beyond one outside
    the marks, so it hides nothing; a bidi control or a control character
    there stays refused. All three are given back as they were when no
    quote marks were taken off or no character is left off."""
    if not any(s["kind"] == "unquote" for s in found.steps):
        return text, start, shown
    inner, offset = strip_plain_format(text)
    if inner == text or (
        any(s["kind"] == "separator" for s in found.steps)
        and marks_at_end(inner) is not None
    ):  # an end mark after the quotes and one inside: two marks, refused
        return text, start, shown
    _trim_hidden(found, text, inner, left_off(text, inner, offset))
    judged = shown[:start] + inner + shown[start + len(text) :]
    return inner, start + offset, judged


def _trim_hidden(found: Found, before: str, after: str, removed: str) -> None:
    """Record in *found* the ``trim`` step from *before* to *after*, which
    left off the hidden characters *removed*. Zero-width ones are white space
    (``hiddenchars.ZERO_WIDTH``); any other is a cut, a rule of the resolver
    (``separator``) and not exact (``resolvefirst``)."""
    if only_zero_width(removed):
        found.steps.append(step("trim", True, before, after, "zero-width characters"))
        return
    found.steps.append(step("trim", True, before, after, "invisible characters"))
    found.floor = "separator"


def _read_text(
    db: ListLookup, text: str, start: int, found: Found, lists: bool
) -> tuple[Found, list[Operand], bool]:
    """:func:`_read` on *text*, which starts at code point *start* and has
    the steps of its preparation in *found*."""
    leaf = Found()
    if read_leaf(db, text, leaf):  # one licence first
        absorb(found, leaf)
        return found, [operand_of(text, start, leaf)], False
    prepared = Found(steps=list(found.steps), floor=found.floor)
    compound = read_compound(db, text, start, found)
    if compound.claimed and found.expression is not None:
        return found, compound.operands, compound.parsed
    named = Found()
    # A trove name or path, a name and its short form, then the prose form of
    # one ID (the prose rules P1 to P3). A name that reads is read before a list
    # (``MIT; (MIT)`` is the name and its short form).
    by_name = not compound.claimed and read_by_name(db, text, named)
    resolved = by_name and named.expression is not None
    listed = _read_joined(db, text, start, prepared) if lists and not resolved else None
    if listed is not None:  # IDs joined by "/" (item 43), or no operator stated
        return prepared, listed[0], listed[1]
    if compound.claimed:
        return found, compound.operands, compound.parsed
    if by_name:
        absorb(found, named)
        return found, [operand_of(text, start, named)], False
    # One leaf that names nothing, or prose in compound form, with its first
    # refused operand's reason.
    found.category, found.reason = "unresolved", not_an_operator(text)
    if compound.fallback is not None:
        found.reason, found.steps = compound.fallback.reason, compound.fallback.steps
    nothing = Found(category="unresolved", reason=found.reason)
    return found, [operand_of(text, start, nothing)], False  # no parse used


def _ended(
    db: ListLookup, text: str, start: int, found: Found, lists: bool
) -> tuple[Found, list[Operand], bool] | None:
    """*text*, which no reader read and none gave a reason, read without the
    one end mark that ends it, as an ending ``separator`` step after the
    steps in *found* (``(MIT).``, ``The Unlicense.``): the readers that take
    one off themselves read an ID or a prose form, not brackets or a name.
    Read once: what is left is not read for an ending again. None when that
    names nothing, or when a mark is left at the end inside the brackets or
    quote marks (``(MIT.).``: two marks, refused for them)."""
    trimmed = trim_end_mark(text)
    if trimmed is None or marks_at_end(trimmed) is not None:
        return None
    found.steps.append(step("separator", True, text, trimmed, "end mark"))
    inner, offset = _prepared(trimmed, found)
    read = _read_text(db, inner, start + offset, found, lists)
    return read if read[0].expression is not None else None


def _read_joined(
    db: ListLookup, text: str, start: int, found: Found
) -> tuple[list[Operand], bool] | None:
    """*text* as IDs joined by ``/``, read as ``OR``
    (:mod:`licenseid.resolveslash`), else as licences joined by ``;``
    (:mod:`licenseid.resolvesemicolon`, made the refusal): its operands and
    whether the parser ran, with *found* made the reading; None for any other
    value."""
    slashed = read_slash_list(db, text, start, found)
    if slashed is not None:
        return slashed
    parts = semicolon_parts(text)
    if parts is None:
        return None

    def read(part: str) -> tuple[Found, bool]:
        read_found, _, parsed = _read(db, part, lists=False)
        return read_found, parsed

    return read_semicolon_list(parts, start, read, found)


def _prepared(value: str, found: Found) -> tuple[str, int]:
    """*value* trimmed, and without the quotes and brackets around the whole
    of it (``"MIT"``, ``(MIT)``, ``("MIT")``), each as a step, and where that
    text starts in *value* (a code point). The quotes are taken off the
    whole value, once (:mod:`licenseid.quotes`)."""
    text = value.strip(WHITE_SPACE)
    start = len(value) - len(value.lstrip(WHITE_SPACE))
    if text != value:
        found.steps.append(step("trim", True, value, text))
    text, start = _unquoted(text, start, found)
    inner, inner_start = _unbracketed(text, start, found)
    if inner == text:
        return text, start
    return _unquoted(inner, inner_start, found)


def _unquoted(text: str, start: int, found: Found) -> tuple[str, int]:
    """*text* without quote marks around the whole of it, as an ``unquote``
    step whose detail says whether they were balanced, and where it starts
    (*text* starts at *start*). One end mark after the closing marks
    (``"MIT".``) comes off first, as a ``separator`` step. Marks around an
    operator alone (``"" OR ""``) are the operands' quotes, not the value's:
    they pair as layers, but no value is an operator."""
    ended = ended_quote(text)
    if ended is not None:
        found.steps.append(step("separator", True, text, ended, "end mark"))
        text = ended
    unquoted = unquote(text)
    if unquoted is None or RE_OPERATOR.fullmatch(unquoted.text):
        return text, start
    found.steps.append(step("unquote", True, text, unquoted.text, unquoted.detail))
    if not unquoted.balanced:
        found.floor = "separator"  # the value may be cut: a rule of the resolver
    return unquoted.text, start + unquoted.start


def _unbracketed(text: str, start: int, found: Found) -> tuple[str, int]:
    """*text* without brackets around the whole of it, as a ``brackets``
    step, and where it starts (*text* starts at *start*)."""
    inner = unbracketed(text)
    if inner == text:
        return text, start
    found.steps.append(step("brackets", True, text, inner))
    inside = inner.lstrip(WHITE_SPACE)
    lead = (len(text) - len(inner)) // 2 + len(inner) - len(inside)
    return inside.rstrip(WHITE_SPACE), start + lead


def _refusal(text: str) -> str | None:
    """Why *text* is no licence value, or None. A control or format
    character other than white space (a NUL, a zero-width space, a bidi
    override, the information separators U+001C to U+001F, which
    ``str.isspace()`` takes for white space) must not be dropped as a
    separator, since that would resolve text that shows other than it
    reads; a lone surrogate
    (:func:`licenseid.textinput.has_lone_surrogate`) SQLite cannot bind."""
    if has_lone_surrogate(text):
        return "lone surrogate"
    for char in text:
        if unicodedata.category(char) in ("Cc", "Cf") and not is_white_space(char):
            return f"control or format character: U+{ord(char):04X}"
    return None


def line_break(db: ListLookup, text: str) -> str | None:
    """Why *text*, a value without the white space at its ends, is no licence
    value of one line, or None: a line break inside it. Two lines are a
    folded value or two statements, and only the caller knows which (its
    format's folding rule): read as a space, ``MIT`` and ``OR ISC`` on the
    next line would be one expression whatever the file meant (decided by the
    maintainer on 2026-12-02; Pitloom's finding 2). Other white space (a tab,
    a no-break space) reads as a space. The one value of several lines is
    the title a licence's text gives itself, which the text writes on two
    or more (``GNU GENERAL PUBLIC LICENSE`` and ``Version 3, 29 June 2007``): lines
    of a text, not a folded expression."""
    broken = next((char for char in text if char in LINE_BREAKS), None)
    if broken is None or read_title(db, text, Found()):
        return None
    return f"line break: U+{ord(broken):04X}"


def _encodable(text: str) -> str:
    """*text* with each surrogate code point made U+FFFD, one code point for
    one, so a span still indexes it: the result is written as UTF-8 (RFC
    8785), which no surrogate is. Only a value :func:`_refusal` refused
    holds one."""
    return _RE_SURROGATE.sub("\ufffd", text)


def _resolution(
    value: str, reading: tuple[Found, list[Operand], bool], lists: list[ListInfo]
) -> Resolution:
    found, operands, parsed = reading
    category = category_of(found)
    return {
        "schema": SCHEMA,
        "input": _encodable(value),
        "expression": found.expression,
        "category": category,
        "trust": weakest_trust(
            category, (trust_of(found), *(op["trust"] for op in operands))
        ),
        "steps": found.steps,
        "expansions": found.expansions,
        "candidates": found.candidates,
        "operands": operands,
        "resolver": resolver_info(),
        "components": [parser_info()] if parsed else [],
        "lists": lists,
        "reason": found.reason,
    }
