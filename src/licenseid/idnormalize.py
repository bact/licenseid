# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A declared ID or expression of a tag or field in its canonical form:
each ID by the List and the deprecated tables, operators upper case, equal
operands merged and sorted by ``py_spdx_license``.

``resolve()`` canonicalises by :mod:`licenseid.exprcanon` instead; the two
orders can differ (``docs/expression-canonicalisation.md``).
"""

from typing import cast

from licenseid import variants
from licenseid.deprecatedids import DEPRECATED_SPDX_LICENSE_IDS, DEPRECATED_WITH_IDS
from licenseid.exprparse import parse_expression
from licenseid.exprtokens import (
    OPERATORS,
    RE_TOKEN,
    canonical_ref,
    expression_tokens,
    is_license_ref,
)
from licenseid.identifiers import disambiguate_deprecated_id
from licenseid.listlookup import ListLookup, lookup_case_insensitive
from licenseid.versionkey import named_row

# Defensive cap on the number of AND/OR/WITH operators an expression may
# have before we attempt py_spdx_license's structural sort()/dedup pass.
# sort() has been observed to blow up well past polynomially — seconds of
# CPU time past roughly 150 unique AND/OR operands in an otherwise flat
# chain — for large expressions; this is not an SPDX grammar limit. Real
# SPDX expressions are virtually never this large, so expressions past the
# cap just skip canonicalization rather than risking a slow/blocking call
# on a pathological or adversarial one.
_MAX_CANONICALIZE_OPERATORS = 40

# The tokens a "+" after them does not join: brackets and operators, as
# written (case-sensitive, as the "+" pass has always read them).
_NO_PLUS_BEFORE = ("(", ")", "AND", "OR", "WITH")


def normalize_identifier(identifier: str, db: ListLookup | None = None) -> str:
    """
    Normalises a single SPDX License ID or a full License Expression.
    """
    if not identifier:
        return identifier

    # Pre-check: bare deprecated ID + prose disambiguation context.
    # e.g. "GPL-2.0 or later version" → "GPL-2.0-or-later"
    # Must run before the AND/OR/WITH check because "or" in "or later" is
    # prose, not an SPDX OR operator.
    disambiguated = disambiguate_deprecated_id(identifier)
    if disambiguated:
        return disambiguated

    # 1. Handle full expression parsing if AND/OR/WITH/+/( are present as
    # genuine operators/parens, not merely as a substring of a single ID's
    # own name (e.g. the "or" in "GPL-2.0-or-later", or "and"/"or"/"with"
    # occurring inside a LicenseRef- name).
    if _is_expression(identifier):
        return _normalize_expression(identifier, db)

    # 2. Handle single ID normalization
    return _normalize_single_id(identifier, db)


def _normalize_single_id(
    lic_id: str,
    db: ListLookup | None = None,
) -> str:
    """Normalises a single license or exception ID. A reference names
    itself, its prefixes in SPDX's case (``licenseref-x`` is
    ``LicenseRef-x``), as ``resolve()`` reads it."""
    if is_license_ref(lic_id):
        return canonical_ref(lic_id)
    # 1. List lookup (most accurate/up-to-date)
    if db is not None:
        normalized = lookup_case_insensitive(db.get_deprecated_mappings(), lic_id)
        if normalized:
            return normalized

    # 2. Hardcoded fallback (fast path and legacy "+" conventions)
    normalized = lookup_case_insensitive(DEPRECATED_SPDX_LICENSE_IDS, lic_id)

    if not normalized:
        # Last resort, by the variant in force: a bare or "-with-" deprecated
        # ID is kept as written (the default), or decided "-only" or
        # "-or-later" (licenseid.variants).
        normalized = variants.fallback(lic_id)

    if normalized:
        return normalized

    # 3. Canonical-case lookup: the DB uses COLLATE NOCASE, so we can retrieve
    # the correctly-cased ID for any known (non-deprecated) license.
    if db is not None:
        details = db.get_license_details(lic_id)
        if details:
            return details["license_id"]

    # 4. '+'-suffixed ID not handled by any mapping (e.g. "CDDL-1.0+",
    # "Apache-2+", "GPL-2+"): see _plus_id.
    if lic_id.endswith("+") and db is not None:
        return _plus_id(lic_id, db) or lic_id

    return lic_id


def _plus_id(lic_id: str, db: ListLookup) -> str | None:
    """*lic_id*, an ID and a "+", with its base read by ID or as a loosely
    written ID ("Apache-2", "GPL-2"), as resolve() reads it; never by a bare
    prefix, which made "MI+" MIT+. The "+" becomes the base's -or-later ID
    where the List has one in use ("GPL-2+" is GPL-2.0-or-later), and stays
    otherwise ("Apache-2+" is Apache-2.0+), after the rename of a deprecated
    base, as resolve() follows it ("StandardML-NJ+" is SMLNJ+). None for no
    base, or one that states its qualifier already ("GPL-2.0-only+"): no
    valid ID takes it. A deprecated ID with an exception in it gives the "+"
    to its licence ("GPL-2.0-with-classpath-exception+" is GPL-2.0-or-later
    WITH Classpath-exception-2.0), a reading resolve() does not make
    (``looseid.read_inexactly``)."""
    base = lic_id[:-1]
    redirect = lookup_case_insensitive(DEPRECATED_WITH_IDS, base)
    if redirect is not None:
        licence, exception = redirect.split(" WITH ")
        granted = _plus_id(licence.removesuffix("-only") + "+", db)
        return None if granted is None else f"{granted} WITH {exception}"
    details = db.get_license_details(base)
    if details is None:
        row = named_row(db, base)
        if row is None:
            return None
        found = row["license_id"]
    else:
        found = details["license_id"]
    if found.endswith(("-only", "-or-later", "+")):
        return None
    or_later = db.get_license_details(f"{found}-or-later")
    if or_later is not None:
        return or_later["license_id"]
    renamed = lookup_case_insensitive(db.get_deprecated_mappings(), found)
    return f"{renamed or found}+"


def _normalize_exception_id(exc_id: str, db: ListLookup | None = None) -> str:
    """Normalises a single SPDX License Exception ID (the right-hand side of
    a ``WITH`` operator).

    Unlike license IDs, exceptions have their own DB table
    (``get_exception_details`` / the exception half of
    ``get_deprecated_mappings``); looking them up via the license-oriented
    ``_normalize_single_id`` would never find a match and silently return the
    ID unchanged, including its casing.
    """
    if db is None:
        return exc_id

    normalized = lookup_case_insensitive(db.get_deprecated_mappings(), exc_id)
    if normalized:
        return normalized

    details = db.get_exception_details(exc_id)
    if details:
        return details["exception_id"]

    return exc_id


def _is_expression(identifier: str) -> bool:
    """True if *identifier* is a real SPDX expression — contains AND/OR/WITH
    as a genuine operator, ``+``, or parentheses — rather than a single
    plain ID or unrecognised garbage. Tokens, not substrings: "or" inside
    ``GPL-2.0-or-later`` or ``LicenseRef-BRANDing-1.0`` is no operator. Any
    reserved token, not "more than one token": multi-word input with no
    operator (``"n M z"``) passes through as a single ID, rather than being
    reformatted (or reduced to "") by ``_normalize_expression``."""
    return any(
        token in ("(", ")", "+") or token.upper() in OPERATORS
        for token in RE_TOKEN.findall(identifier)
    )


def _normalize_expression(expression: str, db: ListLookup | None = None) -> str:
    """Parses and normalises an SPDX License Expression."""
    # An ID is taken whole, "or" in GPL-2.0-or-later or LicenseRef-* is no operator.
    parts = _normalized_parts(_with_plus_attached(expression_tokens(expression)), db)
    # Brackets around the whole go first, whatever happens next: the sort
    # would drop them, but it is skipped past the cap or for a "+", and the
    # parser gives up on thousands of them.
    expr = without_outer_brackets(_spaced(parts))
    operator_count = sum(1 for part in parts if part in OPERATORS)
    if operator_count > _MAX_CANONICALIZE_OPERATORS:
        return expr
    return _canonicalize_expression(expr)


def _with_plus_attached(tokens: list[str]) -> list[str]:
    """*tokens* with each "+" joined to the token before it ("GPL-2.0" "+"
    is "GPL-2.0+"), but to no bracket or operator, before normalization."""
    combined = []
    i = 0
    while i < len(tokens):
        joins = i + 1 < len(tokens) and tokens[i + 1] == "+"
        if joins and tokens[i] not in _NO_PLUS_BEFORE:
            combined.append(tokens[i] + "+")
            i += 2
            continue
        combined.append(tokens[i])
        i += 1
    return combined


def _normalized_parts(tokens: list[str], db: ListLookup | None) -> list[str]:
    """Each of *tokens* normalized: an operator upper case, a bracket as it
    is, the right-hand side of WITH as an exception, any other as an ID
    (possibly with "+" attached)."""
    parts = []
    before = ""
    for token in tokens:
        upper = token.upper()
        if upper in OPERATORS:
            parts.append(upper)
        elif token in ("(", ")"):
            parts.append(token)
        elif before == "WITH":
            # An exception ID has its own DB table and casing: not run
            # through the license-oriented normalizer.
            parts.append(_normalize_exception_id(token, db))
        else:
            parts.append(_normalize_single_id(token, db))
        before = upper
    return parts


def _spaced(parts: list[str]) -> str:
    """*parts* joined by one space, none inside a bracket."""
    expr = ""
    for i, part in enumerate(parts):
        if i == 0:
            expr = part
        elif part == ")" or parts[i - 1] == "(":
            expr += part
        else:
            expr += " " + part
    return expr


def _canonicalize_expression(expr: str) -> str:
    """Best-effort structural canonicalization via ``py_spdx_license``: its
    ``sort()`` de-duplicates identical AND/OR operands and orders them
    (``MIT AND MIT`` -> ``MIT``). Any failure keeps the string as it is:
    the parser cannot read the legacy ``license-id"+"`` form (``CDDL-1.0+``;
    https://github.com/JPEWdev/py-spdx-license/issues/1), and its bundled
    list can lag behind the database."""
    ast = parse_expression(expr)
    if ast is None:
        return expr
    try:
        return cast(str, ast.sort().to_string())
    except Exception:  # pylint: disable=broad-exception-caught
        return expr


def without_outer_brackets(expr: str) -> str:
    """*expr* without brackets around the whole of it, as the sort in
    _canonicalize_expression drops them: "(Apache-2.0+)" is "Apache-2.0+"
    (and as looseid.loose_with reads a bracketed expression).

    One pass, as a tag can nest thousands deep: an outer pair holds the whole
    only while no bracket between the leading and trailing runs closes it, so
    the shallowest depth there is how many pairs go ("(A) OR (B)": none).
    """
    lead = len(expr) - len(expr.lstrip("("))
    trail = len(expr) - len(expr.rstrip(")"))
    depth = shallowest = lead
    for char in expr[lead : len(expr) - trail]:
        depth += {"(": 1, ")": -1}.get(char, 0)
        shallowest = min(shallowest, depth)
    pairs = min(shallowest, trail)
    return expr[pairs : len(expr) - pairs]
