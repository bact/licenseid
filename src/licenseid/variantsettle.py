# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The variant of a text or a name match (:func:`settle_text`): which form the
results of ``detect()`` give where the input does not say.

A text match never answers a deprecated ID but under ``as-written`` (see
``variants``, which holds the option, its warnings and what a result states).
"""

import re
from collections.abc import Callable, MutableSequence, Sequence
from typing import Any, Final, cast

from licenseid.grantsubject import GrantSignal, Signals
from licenseid.idoptions import excluded_ids
from licenseid.listlookup import fold_case
from licenseid.plusoperator import grant_stem
from licenseid.ranking import (
    TIE_WINDOW,
    leave_signal,
    only_signal,
    or_later_signal,
    ranking_key,
)
from licenseid.types import (
    DetectOptions,
    Evidence,
    InternalMatch,
    RawMatch,
    Variant,
)
from licenseid.variants import (
    ANSWER_SCORE,
    DEFAULT,
    ONLY,
    ONLY_OF,
    OR_LATER,
    OR_LATER_OF,
    REPLACED_BY,
    decide,
    guessed_of,
    warn_guess,
)
from licenseid.variantstated import times_written

_OR_LATER_TWIN: Final = {fold_case(only): OR_LATER_OF[k] for k, only in ONLY_OF.items()}
_TEXT_METHODS: Final = ("name", "text")


def _head(license_id: str) -> str:
    """*license_id* without its exception: ``GPL-2.0-only`` for
    ``GPL-2.0-only WITH Classpath-exception-2.0``."""
    return re.split(r"\s+WITH\s+", license_id, maxsplit=1, flags=re.IGNORECASE)[0]


def _is_variant_id(license_id: str) -> bool:
    return _head(license_id).lower().endswith((ONLY, OR_LATER))


_Order = Callable[[RawMatch | InternalMatch], Any]


def _order() -> _Order:
    """The one ordering of ranked results (``ranking.ranking_key``): a
    result it changed sorts as the detector sorted it."""
    return cast(_Order, ranking_key())


def settle_free_text(
    results: Sequence[RawMatch | InternalMatch],
    text: str,
    is_pure: bool,
    options: DetectOptions,
) -> list[RawMatch | InternalMatch]:
    """:func:`settle_text` of the *results* for *text*, the input, as it
    grants later versions or states "only" (:func:`licenseid.ranking.
    or_later_signal`, :func:`licenseid.ranking.only_signal`), read as the
    ``variant`` of *options* says."""
    written = {id(r): r["license_id"] for r in results}
    out = settle_text(
        list(results),
        Signals(
            or_later_signal(text, is_pure),
            only_signal(text, is_pure),
            leave_signal(text, is_pure),
        ),
        options.get("variant", DEFAULT),
        written=text,
    )
    # A form the option chose comes after ``exclude`` ran: it may not be an
    # excluded one. A bare ID it decided is dropped, an ``-only`` it moved to
    # ``-or-later`` stays.
    excluded = excluded_ids(options.get("exclude") or [])
    kept = []
    for r in out:
        before = written.get(id(r), r["license_id"])
        if before != r["license_id"] and fold_case(r["license_id"]) in excluded:
            if not _is_variant_id(before):
                continue
            r["license_id"] = before
            if r["score"] >= ANSWER_SCORE:  # the guess now is the ``-only``
                warn_guess(grant_stem(_head(before)), before)
        kept.append(r)
    return kept


def settle_text(
    results: MutableSequence[RawMatch | InternalMatch],
    signals: Signals,
    variant: Variant,
    *,
    written: str = "",
) -> list[RawMatch | InternalMatch]:
    """The results of a text or name match, settled for *variant*:
    never a deprecated ID unless ``as-written``; a ``-only``/``-or-later``
    result carries the evidence of its variant: *signals*, the input's grant of
    the licence's later versions, chose ``-or-later``, the input states
    *only* of it, or *written* (the input) holds the ID itself (a marker found
    it); an ``-or-later`` answer no grant of the input chose, none written, is
    settled to its ``-only`` twin (not for ``or-later``); the ``or-later``
    option puts that form first where nothing is stated; the answer that is a
    guess is said once, if it is an answer (:data:`ANSWER_SCORE`). A
    result whose score changed is sorted again by ``ranking.ranking_key``."""
    signal, only, leave = signals
    order = _order()
    out = _replaced(list(results), variant, written, order)
    if variant == "as-written":  # a licence with nothing stated: the bare ID
        out = _collapsed(out, lambda lid: signal(lid) or only(lid), order)
    if variant != "or-later":
        _ungranted_to_only(out, signal, written, leave)
    scores = {fold_case(r["license_id"]): r["score"] for r in out}
    for r in out:
        if r["method"] in _TEXT_METHODS:
            lid = r["license_id"]
            r["evidence"] = Evidence(
                value=written,
                later=_chosen_by(r, scores) and signal(lid),
                only=_is_only(r) and not signal(lid) and only(lid),
            )
    if variant == "or-later" and out:
        first = out[0]["license_id"]
        if not (signal(first) or only(first)):
            _prefer_or_later(out)  # nothing stated of the licence
    top = out[0] if out else None
    if (
        top
        and _is_variant_id(top["license_id"])
        and guessed_of(top["license_id"], top.get("evidence"))
        and top["score"] >= ANSWER_SCORE
    ):
        warn_guess(grant_stem(_head(top["license_id"])), top["license_id"])
    return out


def _ungranted_to_only(
    results: list[RawMatch | InternalMatch],
    signal: GrantSignal,
    written: str,
    leave: Callable[[], bool],
) -> None:
    """Settle an ``-or-later`` top of a text or name match to its ``-only``
    twin where the input grants none of that licence and the ID is not written
    in it: the match took "or later" from words that are not the licence's
    (``Requires Python 3.8 or later``). Left alone where *leave* says so: a
    later-version phrase with no subject (``or any version later``), or a pure
    licence text."""
    top = results[0] if results else None
    if top is None or top["method"] not in _TEXT_METHODS:
        return
    lid = top["license_id"]
    head = _head(lid)
    if (
        not head.lower().endswith(OR_LATER)
        or signal(lid)
        or times_written(head, written)
        or leave()
    ):
        return
    twin = f"{grant_stem(head)}{ONLY}{lid[len(head) :]}"
    for j, other in enumerate(results[1:], 1):
        if fold_case(other["license_id"]) == fold_case(twin):
            top["score"], other["score"] = other["score"], top["score"]
            results[0], results[j] = other, top
            return
    top["license_id"] = twin


def _is_only(r: RawMatch | InternalMatch) -> bool:
    return _head(r["license_id"]).lower().endswith(ONLY)


def _chosen_by(r: RawMatch | InternalMatch, scores: dict[str, float]) -> bool:
    """Whether the grant of the input chose *r*: an ``-or-later`` result
    that does not rank below its ``-only`` peer (within the tie window the
    tie-breaker moved apart), or has none. One the text matches worse than
    its peer is the text's doing, not the grant's."""
    lid = r["license_id"]
    head = _head(lid)
    if not head.lower().endswith(OR_LATER):
        return False
    peer = scores.get(fold_case(f"{grant_stem(head)}{ONLY}{lid[len(head) :]}"))
    return peer is None or r["score"] + 2 * TIE_WINDOW > peer


def _replaced(
    results: list[RawMatch | InternalMatch],
    variant: Variant,
    written: str,
    order: _Order,
) -> list[RawMatch | InternalMatch]:
    """*results* without the deprecated IDs that a replacement is among
    (except for ``as-written``): the replacement takes the better score,
    so a deprecated ID a marker found does not lose its answer. A deprecated
    ID the option decides becomes its form, or merges with the result of
    that form."""
    if variant == "as-written":
        return list(results)
    by_id = {fold_case(r["license_id"]): r for r in results}
    out = [r for r in results if _stays(r, by_id, variant, written)]
    out.sort(key=order)
    return out


def _stays(
    r: RawMatch | InternalMatch,
    by_id: dict[str, RawMatch | InternalMatch],
    variant: Variant,
    written: str,
) -> bool:
    """Whether *r* stays a result of its own (:func:`_replaced`, in order).
    One that goes gives its score to the result that replaces it, or goes
    with its dropped replacement."""
    if r["method"] not in _TEXT_METHODS:
        return True
    twin = REPLACED_BY.get(fold_case(r["license_id"]))
    kept = by_id.get(fold_case(twin)) if twin else None
    if times_written(r["license_id"], written):
        # A marker found the ID (the input holds it): a declared one, which
        # the option decides alone, whatever a retrieved twin scored.
        kept = None
    elif twin and kept is None:
        # Its replacement was dropped (``exclude``, or a name rule):
        # the deprecated ID goes with it, never answered in its place.
        return False
    if kept is not None:
        kept["score"] = max(kept["score"], r["score"])
        return False
    # No replacement beside it (a marker found the ID): the option
    # decides it, as for a declared value.
    return _decided_stays(r, by_id, variant)


def _decided_stays(
    r: RawMatch | InternalMatch,
    by_id: dict[str, RawMatch | InternalMatch],
    variant: Variant,
) -> bool:
    """Whether *r* stays once *variant* decides its ID: renamed to the form
    decided, or merged into a result of that form, which takes the better
    score."""
    decided_id = decide(r["license_id"], variant)
    if not decided_id:
        return True
    same = by_id.get(fold_case(decided_id))
    if same is not None and same is not r:
        same["score"] = max(same["score"], r["score"])
        return False
    r["license_id"] = decided_id
    by_id[fold_case(decided_id)] = r
    return True


def _collapsed(
    results: list[RawMatch | InternalMatch], stated: GrantSignal, order: _Order
) -> list[RawMatch | InternalMatch]:
    """*results*, the two twins of a licence beside its bare ID (a tie, as
    they share one text) left as the bare ID, which says no more than the
    input does; a licence the input states a variant of (*stated*) keeps them."""
    ids = {fold_case(r["license_id"]): r for r in results}
    drop: set[str] = set()
    for key, bare in ONLY_OF.items():
        row = ids.get(key)
        twins = (ids.get(fold_case(bare)), ids.get(fold_case(OR_LATER_OF[key])))
        if (
            row is None
            or None in twins
            or row["method"] not in _TEXT_METHODS
            or stated(row["license_id"])
        ):
            continue
        first = next(t for t in twins if t)
        row["score"] = max(row["score"], *(t["score"] for t in twins if t))
        row["exact"] = row["exact"] or any(t["exact"] for t in twins if t)
        cast(Any, row).update(
            similarity=first["similarity"], coverage=first["coverage"]
        )
        drop |= {fold_case(t["license_id"]) for t in twins if t}
    out = [r for r in results if fold_case(r["license_id"]) not in drop]
    out.sort(key=order)
    return out


def _prefer_or_later(results: list[RawMatch | InternalMatch]) -> None:
    """Move an ``-only`` top the option chose (the input does not state it)
    to its ``-or-later`` form."""
    if results and guessed_of(results[0]["license_id"], results[0].get("evidence")):
        _move_to_later(results)


def _move_to_later(results: list[RawMatch | InternalMatch]) -> None:
    """Put the ``-or-later`` form first where the top is an ``-only``, the two
    scores swapped so the list stays in score order; where none was retrieved
    (a heading names the ``-only`` form alone), the form the List pairs with
    it."""
    lid = results[0]["license_id"]
    head = _head(lid)
    if not head.lower().endswith(ONLY):
        return
    peer = f"{grant_stem(head)}{OR_LATER}{lid[len(head) :]}".lower()
    for j, other in enumerate(results[1:], 1):
        if other["license_id"].lower() == peer:
            top = results[0]
            top["score"], other["score"] = other["score"], top["score"]
            results[0], results[j] = other, top
            return
    later = _OR_LATER_TWIN.get(fold_case(head))
    if later:
        results[0]["license_id"] = f"{later}{lid[len(head) :]}"
