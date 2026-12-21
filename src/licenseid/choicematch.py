# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The result of ``detect()`` for a choice of licences an input states
(roadmap item 91): ``choiceanswer`` decides it on the database's texts, and
this module makes the result, as ``resolve()`` writes its expression
(``ruleread.detect_read``)."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from licenseid.choiceanswer import Held, choice_of
from licenseid.database import list_flags
from licenseid.gramselect import passes
from licenseid.listlookup import fold_case
from licenseid.normalize import normalize_text
from licenseid.plusoperator import grant_stem
from licenseid.resolvefirst import match_of
from licenseid.retrieval import filters_of
from licenseid.ruleread import detect_read
from licenseid.variants import DEFAULT, warn_guess

if TYPE_CHECKING:
    from licenseid.database import LicenseDatabase
    from licenseid.matchcontext import MatchContext
    from licenseid.types import InternalMatch, LicenseFlags, RawMatch, Variant

__all__ = ["choice_result", "list_name", "listed_ids"]


def list_name(db: "LicenseDatabase", license_id: str) -> str:
    """The List name of *license_id* in *db*, or ``""``: what a statement
    may name a licence by (``choiceanswer.Held.name``)."""
    details = db.get_license_details(license_id)
    return details["name"] if details else ""


def listed_ids(db: "LicenseDatabase") -> frozenset[str]:
    """The IDs of the List in *db*, case folded: a word of an offer that is
    one names a licence (``choiceanswer.Held.listed``)."""
    return frozenset(fold_case(lic_id) for lic_id in list_flags(db))


def choice_result(
    db: "LicenseDatabase",
    flags: Callable[[str], "LicenseFlags"],
    ctx: "MatchContext",
    held: Callable[["Variant"], list[str] | None],
) -> "list[RawMatch | InternalMatch] | None":
    """The result of the choice of licences ``ctx.target_text`` states: its
    two parties as one expression with the texts the input holds (*held*
    under the ``variant`` option, asked only where it states a choice),
    ``[]`` for half a choice (also where ``exclude``, ``only_spdx`` or
    ``only_common`` takes a party out), None where it states none or the
    tiers' answer stands. *flags* gives the SPDX, OSI and FSF flags of the
    expression."""
    kept: list[str] = []
    variant = ctx.request.get("variant", DEFAULT)

    def texts_held() -> list[str] | None:
        found = held(variant)
        kept.extend(found or [])
        return found

    def quoted(statement: str, ids: list[str]) -> bool:
        # A statement of a held text ("Alternatively" in the MPL's Exhibit A)
        norm = normalize_text(statement)
        return any(norm in db.get_search_text(lic_id) for lic_id in ids)

    ids: list[frozenset[str]] = []  # read once, at the first word asked

    def listed(word: str) -> bool:
        if not ids:
            ids.append(listed_ids(db))
        return fold_case(word) in ids[0]

    names = Held(texts_held, quoted, lambda lic_id: list_name(db, lic_id), listed)
    choice = choice_of(ctx.target_text, names, variant)
    if choice is None:
        return None
    read = choice.expression and detect_read(db, choice.expression)
    expression = read["expression"] if read else None
    if expression is None:
        return []
    rows, filters = list_flags(db), filters_of(ctx.request)
    if not all(passes(i, rows.get(i), filters) for i in expression.split(" OR ")):
        return []  # a filter takes a party out: the rest is half a choice
    match = match_of(expression, flags(expression))
    match["method"] = "text"
    match["exact"] = False
    match["score"] = choice.score
    match["evidence"] = choice.evidence
    if kept:
        match["texts"] = kept
    if choice.guessed:
        warn_guess(grant_stem(choice.guessed), choice.guessed)
    return [match]
