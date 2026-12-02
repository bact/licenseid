# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The guarded call of the ``py_spdx_license`` parser: what an expression
may cost it, in characters, operators and depth of brackets, before it is
given the parser at all."""

import re
from typing import TYPE_CHECKING

from licenseid.exprtokens import OPERATORS, RE_OPERATOR
from licenseid.plusoperator import plus_after_qualifier, strip_plus_operator

if TYPE_CHECKING:
    import py_spdx_license

# The most an expression may cost the parser, as the sum of its tokens'
# squared lengths. py_spdx_license's tokenizer is quadratic in a token's
# length (7 s at 1,000,000 characters); at this budget it takes about 8 ms
# (one token of 31,622 characters). SPDX sets no length on a LicenseRef-*,
# so a budget on the cost, not a cap on a token, keeps every real one. A
# workaround: drop it once the parser reads in linear time (tech-debt
# roadmap, item 26).
_MAX_PARSE_COST = 10**9
# A token as the parser sees it: a run between space, tab, line feed,
# carriage return and brackets. Not \s: the parser does not break at other
# white space (no-break space, vertical tab), so a run joined by it is one
# token there. "+" breaks there too; counting it in only refuses more.
_RE_PARSER_TOKEN = re.compile(r"[^ \t\n\r()]+")
# The largest expression read, in operators and in depth of brackets. The
# parser walks its tree by recursion, with no guard, so where it gives up
# depended on the interpreter: Python 3.10 at 335 operators in a row or 250
# brackets with an operator in each, Python 3.14 at 500 and 335. Under both,
# every supported version answers alike (tech-debt roadmap, item 19). Real
# expressions hold a few dozen operators at most.
MAX_PARSE_OPERATORS = 150
MAX_PARSE_DEPTH = 150
_RE_PARSER_PART = re.compile(r"[()]|[^ \t\n\r()]+")


def normalize_operator_casing(expression: str) -> str:
    """Normalize the casing of SPDX operators (AND, OR, WITH) to uppercase,
    avoiding matching them inside license identifiers (like LGPL-2.0-or-later).
    """
    return RE_OPERATOR.sub(lambda m: m.group(0).upper(), expression)


def parse_expression(expression: str) -> "py_spdx_license.Node | None":
    """Parse an SPDX license expression into a ``py_spdx_license`` tree, with
    any operator casing and any (unknown) IDs allowed; None if it is not a
    well-formed expression, or would cost the parser more than
    _MAX_PARSE_COST.

    Catches broadly, not just ``ParseError``: the parser is a plain recursive
    tree walk with no depth guard. An expression over MAX_PARSE_OPERATORS
    or MAX_PARSE_DEPTH is refused before it, so the answer does not depend
    on where the interpreter's recursion limit falls.
    """
    cost = sum(
        (token.end() - token.start()) ** 2
        for token in _RE_PARSER_TOKEN.finditer(expression)
    )
    if cost > _MAX_PARSE_COST or _too_large_to_parse(expression):
        return None
    import py_spdx_license  # pylint: disable=import-outside-toplevel  # start-up

    try:
        return py_spdx_license.parse(
            normalize_operator_casing(expression), allow_unknown=True
        )
    except Exception:  # pylint: disable=broad-exception-caught
        return None


def parse_declared(value: str) -> "py_spdx_license.Node | None":
    """Parse a declared *value*, its "+" operators read as the "or later" of
    the ID before them; None as parse_expression gives it, and for a "+"
    after a stated qualifier ("GPL-2.0-only+"), which no ID takes."""
    if plus_after_qualifier(value):
        return None
    return parse_expression(strip_plus_operator(value))


def _too_large_to_parse(expression: str) -> bool:
    """Whether *expression* holds more operators or deeper brackets than the
    parser is given (MAX_PARSE_OPERATORS, MAX_PARSE_DEPTH). One pass, which
    stops at the first part over either."""
    operators = depth = 0
    for part in _RE_PARSER_PART.finditer(expression):
        word = part.group(0)
        if word == "(":
            depth += 1
        elif word == ")":
            depth -= 1
        elif word.upper() in OPERATORS:
            operators += 1
        if operators > MAX_PARSE_OPERATORS or depth > MAX_PARSE_DEPTH:
            return True
    return False
