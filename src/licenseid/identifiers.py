# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where a declared SPDX expression ends in a value, the "or later" grant
after it, whether it names one licence, and the "-only" or "-or-later" of a
bare deprecated ID that prose decides.

The parser and its guard are in :mod:`licenseid.exprparse`; an ID or
expression put in canonical form in :mod:`licenseid.idnormalize`.
"""

import re
from itertools import dropwhile, pairwise

from licenseid import variants
from licenseid.classify import (
    OR_LATER_PHRASE,
    another_version,
    dash_gap,
    grant_at,
    grant_follows,
    grant_spans,
)
from licenseid.deprecatedids import (
    BARE_TO_OR_LATER,
    DEPRECATED_BARE_LICENSE_IDS,
)
from licenseid.dropguard import cut_off, trim_end_mark
from licenseid.exprtokens import (
    OPERAND_START,
    RE_OPERATOR,
    RE_TOKEN,
    closing_brackets_end,
    continues_after,
    continues_word,
    cut_inside_word,
    is_license_ref,
    licence_after,
    token_end,
    token_kind,
)
from licenseid.grantsubject import FAMILIES, grants, grants_licence
from licenseid.listlookup import ListLookup, lookup_case_insensitive
from licenseid.plusoperator import (
    LICENSE_REF_PREFIX,
    plus_after_qualifier,
    plus_apart,
    states_qualifier,
)


def is_qualified_plus(value: str) -> bool:
    """Whether *value*, whole (one end mark after it aside, as ``resolve()``
    reads ``GPL-2.0-only+,``), is shaped as an SPDX expression but for a "+"
    after a stated qualifier ("GPL-2.0-only+", "MIT OR GPL-2.0-or-later+").
    It names no license, so no license may answer in its place: a near name
    ("LGPL-3.0-only") is not what the value says either. Not parsed, so an
    expression too large to parse is one too."""
    value = value.strip()
    value = trim_end_mark(value) or value
    return plus_after_qualifier(value) and leading_expression(value) == value


def qualify_trailing_grant(expression: str, value: str) -> str:
    """*expression* with the ID it ends in qualified "or later", when the
    prose right after it in *value* grants it: a bare deprecated ID by its
    ``-or-later`` form, any other by the "+" operator ("MIT or later" is
    MIT+, as ``resolve()`` reads it). One that takes no grant (``-only``,
    a reference) is left as it is; a tag refused it (leading_expression).

    "or later" is a grant, not the OR operator, and it qualifies the ID
    beside it: "MIT OR GPL-2.0 or later" is "MIT OR GPL-2.0-or-later". The
    grant of a WITH belongs to its license, not to its exception. A version
    number between the ID and the grant means another license stands in
    between, so the grant is that one's (classify.grant_follows). A mark
    between the ID and its grant that ``resolve()`` would drop (``MIT; or
    later``) leaves no expression: ``""``."""
    # Closing brackets stand between the ID and the grant: "(GPL-2.0) or later".
    tokens = [t for t in RE_TOKEN.finditer(expression) if t.group(0) != ")"]
    if not tokens:
        return expression
    target = tokens[-1]
    if len(tokens) >= 3 and tokens[-2].group(0).upper() == "WITH":
        target = tokens[-3]
    licence = target.group(0)
    if token_kind(licence) != "ID" or _takes_no_grant(licence):
        return expression  # a "+" before the grant, or no licence takes one
    # The expression is a prefix of the value up to its last ID; the closing
    # brackets it has come next, and any other one is a mark ("MIT) or").
    rest = value[tokens[-1].end() :]
    closed = closing_brackets_end(rest, 0, expression.count(")", tokens[-1].end()))
    follows = grant_follows(tokens[-1].group(0), rest[closed or 0 :])
    if follows is None:
        return ""  # a mark resolve() would drop: no reading at all
    if not follows:
        return expression
    if closed and _group_joins(expression, tokens[-1].end()):
        return ""  # "(A OR B) or later": whose grant? resolve() has no reading
    or_later = lookup_case_insensitive(BARE_TO_OR_LATER, licence) or f"{licence}+"
    return expression[: target.start()] + or_later + expression[target.end() :]


def _group_joins(expression: str, end: int) -> bool:
    """Whether the bracket group that the last closing bracket after *end* of
    *expression* closes holds an operator (``AND`` or ``OR``). The caller
    knows a closing bracket stands between the last ID and the grant."""
    close = [i for i in range(end, len(expression)) if expression[i] == ")"]
    depth, index = 0, close[-1] if close else -1
    while index >= 0:
        depth += (expression[index] == ")") - (expression[index] == "(")
        if depth == 0:
            break
        index -= 1
    inside = expression[max(index, 0) : end]
    return any(t.group(0).upper() in ("AND", "OR") for t in RE_TOKEN.finditer(inside))


def _takes_no_grant(licence: str) -> bool:
    """Whether *licence* states its qualifier or is a reference."""
    return states_qualifier(licence) or LICENSE_REF_PREFIX.match(licence) is not None


def _ended_by_grant(value: str, ends: tuple[int, int], depth: int, licence: str) -> str:
    """:func:`leading_expression` of *value* that ends at ``ends[0]``, before
    a grant that ends at ``ends[1]``, in *depth* brackets, after *licence*.
    The grant qualifies the ID before it (qualify_trailing_grant), so it
    ends the expression; a value that goes on past it (operands would be
    lost), or a grant after a stated qualifier, is no evidence at all."""
    close_end = closing_brackets_end(value, ends[1], depth)
    if (
        close_end is None
        or continues_after(value, close_end)
        or _takes_no_grant(licence)
    ):
        return ""
    return value[: ends[0]] + ")" * depth


def leading_expression(value: str) -> str:
    """The longest prefix of *value* that can still be an SPDX expression.

    A tag runs to the end of its line, so its value can trail off into prose
    ("CAL-1.0 Licensed under the ..."). Only AND, OR and WITH join two parts,
    so a token none of them bridges ends the expression. A value that ends
    dangling, or with unbalanced brackets, is no expression at all: answering
    with a shorter prefix of one would name a license the value does not.

    An "or later" grant ends the expression, but not the brackets it stands
    in: "(GPL-2.0 or later)" gives "(GPL-2.0)", for qualify_trailing_grant.
    An "or" is read as after a number (``MIT or later`` is a grant, as
    ``resolve()`` reads it, not MIT OR a licence "later"), but after a "+":
    "GPL-2.0-only+ or later" is refused for its "+" (``is_qualified_plus``).
    After an ID that states its qualifier (``GPL-2.0-only or later``) the
    grant states a second: no expression, as ``resolve()`` refuses it. An ID
    cut inside a word (``LicenseRef-café``) is no expression either
    (:func:`licenseid.exprtokens.cut_inside_word`).
    """
    return read_leading(value)[0]


def read_leading(value: str) -> tuple[str, int]:
    """:func:`leading_expression` of *value*, and where its last token ends."""
    reader = _Leading(value)
    for token in RE_TOKEN.finditer(value):
        if not reader.read(token):
            break
    return reader.result()


def cut_by_non_ascii(value: str) -> bool:
    """Whether *value* was refused for an ID cut at a non-ASCII letter."""
    expression, end = read_leading(value)
    return not expression and not value.isascii() and cut_inside_word(value, end)


class _Leading:
    """The state of :func:`read_leading` as it reads the tokens of a value."""

    __slots__ = (
        "answer",
        "before",
        "complete",
        "depth",
        "end",
        "expect_operand",
        "grants",
        "licence",
        "value",
    )

    def __init__(self, value: str) -> None:
        self.value = value
        # "or any later version" is a grant, not the OR operator, and the
        # phrase can start before the "or" ("GPL-2.0 or later" needs the
        # version).
        self.grants = grant_spans(value)
        self.depth = 0
        self.expect_operand = True
        # The end of the longest complete, bracket-balanced prefix.
        self.complete: int | None = None
        self.answer: tuple[str, int] | None = None  # decided before the end
        self.end = 0
        self.licence = ""  # the last licence (no exception)
        self.before = ""  # the last token

    def read(self, token: re.Match[str]) -> bool:
        """Take *token*: True to read on; False where the expression ended
        before it, or where it decides the answer (``answer``)."""
        value = self.value
        kind = token_kind(token.group(0))
        if self.expect_operand != (kind in OPERAND_START):
            return False
        grant_end = (
            grant_at(value, token, self.grants, self.before != "+")
            if kind == "OP"
            else None
        )
        gap = value[self.end : token.start()]
        if gap.strip() and (grant_end is None or not dash_gap(gap)):
            # Only white space separates the parts of an expression; before
            # a grant, a dash between words too.
            return False
        if kind == "+" and plus_apart(value, token.start()):
            # A "+" touches the ID it follows (plusoperator.PLUS_OPERATOR);
            # after a space or a bracket it is none, and may say "and": no
            # expression, as resolve() refuses it, rather than one without it.
            self.answer = ("", 0)
            return False
        if grant_end is not None and not continues_word(value, grant_end):
            ends = (self.end, grant_end)
            self.answer = (_ended_by_grant(value, ends, self.depth, self.licence), 0)
            return False
        self.licence = licence_after(self.licence, self.before, token)
        self.before = token[0]
        self.end = token_end(value, token, kind)
        return self._advance(kind)

    def _advance(self, kind: str) -> bool:
        """Count the brackets and the operand a token of *kind* opens or
        ends; False for a closing bracket that closes nothing."""
        if kind == "(":
            self.depth += 1
        elif kind == ")":
            if not self.depth:
                return False
            self.depth -= 1
        if kind in ("ID", "OP"):
            self.expect_operand = kind == "OP"
        if not self.depth and not self.expect_operand:
            self.complete = self.end
        return True

    def result(self) -> tuple[str, int]:
        """The answer of :func:`read_leading`: the one a token decided, else
        the one the tokens read so far give."""
        if self.answer is not None:
            return self.answer
        complete = self.complete
        if (
            self.expect_operand
            or self.depth
            or complete is None
            or cut_off(self.value, complete)
        ):
            return "", self.end
        twice = _granted_twice(self.value[:complete], self.value, self.licence)
        return ("", 0) if twice else (self.value[:complete], 0)


def _granted_twice(expression: str, value: str, licence: str) -> bool:
    """Whether the prose after *expression*, a prefix of *value* whose last
    licence is *licence*, grants "or later" to a licence that takes none
    (``GPL-2.0-only, or any later version``, ``LicenseRef-a (or later)``)."""
    if not _takes_no_grant(licence):
        return False
    tail = [t for t in RE_TOKEN.finditer(expression) if t.group(0) != ")"][-1]
    return grant_follows(tail[0], value[tail.end() :]) is not False


# An ID, then at most one "+", then at most one WITH an exception.
_SIMPLE_SHAPES = (
    ("ID",),
    ("ID", "+"),
    ("ID", "WITH", "ID"),
    ("ID", "+", "WITH", "ID"),
)


def is_simple_expression(value: str) -> bool:
    """Whether *value* names one license: an ID, optionally with "+" (not
    after ``-only`` or ``-or-later``), or a ``LicenseRef-*``, either ``WITH``
    an exception, in any number of brackets.

    What a declaration may hold. A tag carries whatever its author wrote, but
    "MIT OR Apache-2.0" declares neither license, and a name or an SPDX URL
    is not an ID, so those are a mistake to declare rather than a value to
    resolve.
    """
    value = value.strip()
    if not value or leading_expression(value) != value:
        return False
    if plus_after_qualifier(value):
        return False  # "GPL-2.0-only+": no ID takes both
    tokens = [token.group(0) for token in RE_TOKEN.finditer(value)]
    if any(
        token == "+" and LICENSE_REF_PREFIX.match(before)
        for before, token in pairwise(tokens)
    ):
        return False  # a LicenseRef takes no "+"
    shape = tuple(
        "WITH" if token.upper() == "WITH" else token_kind(token) for token in tokens
    )
    # SPDX allows brackets around any expression: "(MIT)" is MIT. The value
    # is balanced (leading_expression), and a simple shape holds no bracket,
    # so all the leading ones must pair with as many trailing ones.
    pairs = len(shape) - len(tuple(dropwhile(lambda kind: kind == "(", shape)))
    if pairs and shape[len(shape) - pairs :] == (")",) * pairs:
        shape = shape[pairs : len(shape) - pairs]
    return shape in _SIMPLE_SHAPES


# Prose disambiguation of bare deprecated IDs: the or-later phrases are read
# by classify.OR_LATER_PHRASE, shared with the -only / -or-later
# tie-breaker. "only" (variants.ONLY_WORD) is a common English word; it is
# checked in a narrow 50-char window AFTER the ID to avoid false positives
# from unrelated uses. The "only" of an ID ("GPL-2.0-only") is that ID's,
# not a word about the one before it.


def disambiguate_deprecated_id(text: str) -> str | None:
    """
    Scan *text* for a bare deprecated SPDX ID and a surrounding prose phrase
    that resolves the ``-only`` / ``-or-later`` ambiguity.

    Returns the canonical SPDX ID when a phrase is found::

        disambiguate_deprecated_id("GPL-2.0 or later version")
        # → "GPL-2.0-or-later"

        disambiguate_deprecated_id("GPL-2.0 only")
        # → "GPL-2.0-only"

    ``None`` for no bare deprecated ID, or no phrase about it: the caller
    applies the conservative ``DEPRECATED_BARE_LICENSE_IDS`` fallback. Call
    it *before* SPDX expression tokenisation: "or later" is prose, not OR.
    """
    bare = bare_deprecated(text)
    if bare is None:
        return None
    dep_id, m = bare
    # Wide window (±150 chars) for or-later phrases, which can appear
    # several words before or after the ID.
    start = max(0, m.start() - 150)
    end = min(len(text), m.end() + 150)
    others = _others_grants(dep_id, text[start : m.start()])
    window = text[start:end]
    grant = next(
        (g for g in OR_LATER_PHRASE.finditer(window) if g.end() not in others), None
    )
    if grant:  # a phrase after another version is another licence's
        phrase = (start + grant.start(), start + grant.end())
        other = phrase[0] >= m.end() and another_version(dep_id, text, phrase[0])
        if other or _joins_another(text, phrase):
            return None
        return BARE_TO_OR_LATER.get(dep_id)

    # Narrow window (50 chars after the ID) for "only" to reduce false
    # positives from common uses like "only if", "not only", etc.
    only = variants.ONLY_WORD.search(text, m.end(), m.end() + 50)
    if only:
        if _joins_another(text, only.span()):
            return None
        return DEPRECATED_BARE_LICENSE_IDS[dep_id]

    # ID found but no disambiguating phrase — caller applies fallback.
    return None


def _others_grants(dep_id: str, before: str) -> set[int]:
    """Where the "or later" grants of *before*, the text before *dep_id*, end
    that are a tool's or another version's: "Requires Python 3.8 or later.
    Licensed under GPL-2.0". One with no subject is not told from the licence's.
    One of another GNU licence is left to ``looseid.disambiguate_whole``, which
    refuses a value that lists two. One of the ID's own version is the licence's
    after a plain word and "version" ("free software, version 2 or later
    (GPL-2.0)"), not after a name ("GTK version 2", "glibc 2 or later")."""
    return {
        g.end
        for g in grants(before)
        if g.family not in FAMILIES
        and not grants_licence(g, dep_id)
        and not (
            grants_licence(g._replace(family=None), dep_id)
            and re.search(
                rf"\b{g.family}\b.*\b(?i:version)\s+\Z", before[: g.start], re.DOTALL
            )
        )
    }


def bare_deprecated(text: str) -> tuple[str, re.Match[str]] | None:
    """The first bare deprecated ID of *text* (DEPRECATED_BARE_LICENSE_IDS),
    the longest tried first, and where it is."""
    for dep_id in sorted(DEPRECATED_BARE_LICENSE_IDS, key=len, reverse=True):
        m = _bare_id(dep_id).search(text)
        if m:
            return dep_id, m
    return None


def _bare_id(dep_id: str) -> re.Pattern[str]:
    """*dep_id* as a word of its own: no word character or "-" after it, so
    "GPL-2.0" is not found in "GPL-2.0-only", whose suffix would read as the
    phrase; a "." may follow ("GPL-2.0. This version only."), not a "+"."""
    pattern = r"(?<![\w.:-])" + re.escape(dep_id) + r"(?![\w+-])"
    return re.compile(pattern, re.IGNORECASE)


def _joins_another(text: str, phrase: tuple[int, int]) -> bool:
    """Whether an operator outside *phrase* (the span of the qualifier
    read) joins another licence to the ID: then the phrase qualifies one
    operand, and answering it alone would drop the others ("MIT AND GPL-2.0
    only" is not GPL-2.0-only). The "or" of "or later" is the phrase's own."""
    return any(
        not phrase[0] <= op.start() < phrase[1] for op in RE_OPERATOR.finditer(text)
    )


def names_only_listed(expression: str, db: ListLookup) -> bool:
    """Whether each ID of *expression* is a licence or an exception of the
    List, or a reference: a word that is none ("later", the "Apache" of
    "Apache 2.0", a typo) is no operand to answer, as ``resolve()`` refuses
    it, not an unknown licence to keep."""
    return all(
        token_kind(token) != "ID"
        or is_license_ref(token)
        or db.get_license_details(token) is not None
        or db.get_exception_details(token) is not None
        for token in RE_TOKEN.findall(expression)
    )
