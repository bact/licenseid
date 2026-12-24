# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The ``variant`` option of ``detect()`` (roadmap item 52): what to do where a
licence has a ``-only`` and an ``-or-later`` form and the input does not say
which (``GPL-2.0``, the text of the GPL).

``auto`` (the default) keeps a declared value as written (a bare ``GPL-2.0``
stays ``GPL-2.0``, as ``resolve()`` gives it) and never answers a deprecated
ID for a text: ``-or-later`` where the input grants it, else ``-only`` first
and ``-or-later`` second, with a warning. ``as-written`` never decides.
``only`` and ``or-later`` always decide, declared values too. The option is
a preference, never a fact: words that state the variant win, with a
warning.

:func:`stated_of` reads the ``variant_stated`` field of a result.
"""

import contextvars
import itertools
import re
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import Final, TypeVar

from licenseid.deprecatedids import (
    BARE_TO_OR_LATER,
    DEPRECATED_BARE_LICENSE_IDS,
    DEPRECATED_SPDX_LICENSE_IDS,
    DEPRECATED_WITH_IDS,
)
from licenseid.exprtokens import RE_TOKEN
from licenseid.listlookup import fold_case
from licenseid.plusoperator import grant_stem
from licenseid.ranking import (
    only_signal,
)
from licenseid.types import (
    CandidateMatch,
    Evidence,
    InternalMatch,
    LicenseDetails,
    RawMatch,
    Variant,
)
from licenseid.variantstated import supports
from licenseid.warning import warn

_Match = TypeVar("_Match", RawMatch, CandidateMatch)

VARIANTS: Final[tuple[Variant, ...]] = ("auto", "as-written", "only", "or-later")
DEFAULT: Final[Variant] = "auto"

#: Outside ``detect()`` (the library functions, the tests of a reader) a bare
#: ID is read as ``-only``.
_CURRENT: contextvars.ContextVar[Variant] = contextvars.ContextVar(
    "licenseid_variant", default="only"
)

#: The warnings of a ``detect()`` call, held until its first output result is
#: known (None outside a call: a warning is given at once), and the bar a
#: result must pass to be output (the CLI's ``--threshold``, ``--exact`` and
#: ``--top``).
_PENDING: contextvars.ContextVar[list[tuple[str, str]] | None] = contextvars.ContextVar(
    "licenseid_variant_pending", default=None
)
_OUTPUT: contextvars.ContextVar[tuple[float, bool, int]] = contextvars.ContextVar(
    "licenseid_variant_output", default=(0.85, False, 1_000_000)
)

ONLY_OF: Final = {fold_case(k): v for k, v in DEPRECATED_BARE_LICENSE_IDS.items()}
_WITH: Final = {fold_case(k): v for k, v in DEPRECATED_WITH_IDS.items()}
OR_LATER_OF: Final = {fold_case(k): v for k, v in BARE_TO_OR_LATER.items()}
_BARE_OF_ONLY: Final = {
    fold_case(only): bare for bare, only in DEPRECATED_BARE_LICENSE_IDS.items()
}
_PLUS: Final = {fold_case(k): v for k, v in DEPRECATED_SPDX_LICENSE_IDS.items()}
#: A deprecated ID a text match never answers, and the ID that replaces it
#: (a ``-with-`` ID has no ID twin: it is an expression, decided alone).
REPLACED_BY: Final = {
    **ONLY_OF,
    **_PLUS,
}
#: The word "only", as a word of its own ("GPL-2.0 only", not "only if" in an
#: ID): the one reader of a stated ``-only``.
ONLY_WORD: Final = re.compile(r"(?<![\w-])only\b", re.IGNORECASE)
#: The score from which a guessed variant is worth saying: the 0.85 of
#: ``is_*()`` and the default ``--threshold``. Junk input scores 0.5 to 0.67
#: (a lorem ipsum, licence words shuffled) and answers nothing, and a guess
#: behind such an answer is no news.
ANSWER_SCORE: Final = 0.85
ONLY: Final = "-only"
OR_LATER: Final = "-or-later"


@contextmanager
def reading(variant: Variant) -> Iterator[None]:
    """Read every value in the block as *variant* says."""
    token = _CURRENT.set(variant)
    try:
        yield
    finally:
        _CURRENT.reset(token)


@contextmanager
def output_bar(threshold: float, exact_only: bool, top: int) -> Iterator[None]:
    """Within the block, a warning of ``detect()`` is for a result that
    ``--threshold``, ``--exact`` and ``--top`` let through: one that is
    printed."""
    token = _OUTPUT.set((threshold, exact_only, top))
    try:
        yield
    finally:
        _OUTPUT.reset(token)


def output_in_force() -> tuple[float, bool, int]:
    """The bar of :func:`output_bar` a result must pass here."""
    return _OUTPUT.get()


def _output(
    found: Sequence[RawMatch | InternalMatch],
) -> list[RawMatch | InternalMatch]:
    """The results of *found* that the output bar lets through."""
    threshold, exact_only, top = output_in_force()
    return [
        r
        for r in found
        if round(min(r["score"], 1.0), 4) >= threshold
        and (
            not exact_only
            or (r["exact"] and not guessed_of(r["license_id"], r.get("evidence")))
        )
    ][:top]


def read_as(
    variant: Variant, produce: Callable[[], Sequence[RawMatch | InternalMatch]]
) -> Sequence[RawMatch | InternalMatch]:
    """What *produce* gives, read as *variant* says; the option is a
    preference, so the input that states a variant wins, and is said."""
    pending: list[tuple[str, str]] = []
    token = _PENDING.set(pending)
    try:
        with reading(variant):
            found = produce()
    finally:
        _PENDING.reset(token)
    shown = _output(found)  # a warning is for what is printed
    printed = [
        fold_case(t)
        for r in shown
        if guessed_of(r["license_id"], r.get("evidence"))
        for t in (*RE_TOKEN.findall(r["license_id"]), "|")  # "|" ends a result
    ]
    for family, answer in dict.fromkeys(pending):
        if _within([fold_case(t) for t in RE_TOKEN.findall(answer)], printed):
            warn("input", "variant not stated", family, f"using {answer}")
    for r in shown:
        warn_overridden(variant, r["license_id"], r.get("evidence"))
    return found


def fallback(lic_id: str) -> str | None:
    """What the bare or ``-with-`` deprecated ID *lic_id* is decided as, or
    None to keep it as written (``auto``, ``as-written``)."""
    return decide(lic_id, _CURRENT.get())


def decide(lic_id: str, variant: Variant) -> str | None:
    """:func:`fallback` for *variant*."""
    if variant in ("auto", "as-written"):
        return None
    key = fold_case(lic_id)
    with_id = _WITH.get(key)
    if with_id is not None:
        if variant == "only":
            return with_id
        return with_id.replace(ONLY + " WITH ", OR_LATER + " WITH ", 1)
    bare = ONLY_OF.get(key)
    if bare is None:
        return None
    return bare if variant == "only" else OR_LATER_OF.get(key)


def notice_id(only_id: str, text: str) -> str:
    """The ID a GNU notice in *text* that grants *only_id* answers: under
    ``as-written`` the bare deprecated ID where *text* states no "only" of
    that licence (:func:`licenseid.ranking.only_signal`), as it says no more
    than that; else *only_id*."""
    if _CURRENT.get() != "as-written" or only_signal(text, False)(only_id):
        return only_id
    return _BARE_OF_ONLY.get(fold_case(only_id), only_id)


def replacement_of(deprecated_id: str) -> str | None:
    """The ID that replaces the bare or "+" deprecated *deprecated_id*
    (``GPL-3.0``: ``GPL-3.0-only``), whose row a text match reads; None for
    any other ID."""
    return REPLACED_BY.get(fold_case(deprecated_id))


def decided(row_id: str, resolved: str) -> bool:
    """Whether *resolved* is the variant licenseid chose for *row_id*, a bare
    or ``-with-`` deprecated ID: it was changed, which only :func:`fallback`
    does to such an ID."""
    key = fold_case(row_id)
    return (key in ONLY_OF or key in _WITH) and fold_case(resolved) != key


def only_by_name(row: LicenseDetails, normalized: str) -> tuple[str, bool]:
    """What the List name of the deprecated ID of *row* answers (*normalized*
    is the ID as read outside ``detect()``), and whether that is a guess. A
    name that says "only" ("GNU General Public License v2.0 only") states
    ``-only``. Any other is a declaration of the ID: ``auto`` and ``as-written``
    keep it, ``only`` and ``or-later`` decide it, a guess."""
    lic_id = row["license_id"]
    only = ONLY_OF.get(fold_case(lic_id))
    if only and ONLY_WORD.search(row["name"]):
        return only, False
    decided_id = decide(lic_id, _CURRENT.get())  # None for auto, as-written
    return (decided_id, True) if decided_id else (normalized, False)


def warned_licence(resolved: str, written: str = "") -> str:
    """The licence of the first ``-only`` or ``-or-later`` ID of *resolved*
    that *written*, the value as it was, does not state (``LGPL-2.1`` of
    ``GPL-2.0-only OR LGPL-2.1-only`` read from ``GPL-2.0-only OR LGPL-2.1``),
    for a warning; that of its first such ID when *written* states each (it
    merged ``GPL-2.0-only OR GPL-2.0``); *resolved* when it has none."""
    written_tokens = RE_TOKEN.findall(written)
    stated = {fold_case(t) for t in written_tokens}
    # "GPL-2.0+" states GPL-2.0-or-later
    stated |= {
        fold_case(t + OR_LATER)
        for t, after in itertools.pairwise(written_tokens)
        if after == "+"
    }
    forms = [
        t for t in RE_TOKEN.findall(resolved) if t.lower().endswith((ONLY, OR_LATER))
    ]
    unstated = [t for t in forms if fold_case(t) not in stated]
    return grant_stem((unstated or forms)[0]) if forms else resolved


def read_from(found: list[_Match], value: str) -> list[_Match]:
    """*found*, the results of the declared *value* (an ID, a tag, a field),
    each with that value as the evidence of its variant."""
    for match in found:
        evidence = Evidence(value=value)
        marked = match.get("evidence", {}).get("decided")
        if marked is not None:  # the readers marked what they chose
            evidence["decided"] = marked
        match["evidence"] = evidence
    return found


def _within(part: list[str], whole: list[str]) -> bool:
    """Whether the tokens *part* stand together in the tokens *whole*."""
    n = len(part)
    return n > 0 and any(whole[i : i + n] == part for i in range(len(whole) - n + 1))


def _has_variant(token: str) -> bool:
    """Whether *token* is a List ID that names a variant (not a reference
    such as ``LicenseRef-acme-only``)."""
    key = token.lower()
    return key.endswith((ONLY, OR_LATER)) and "licenseref-" not in key


def _states(expression: str, evidence: Evidence | None) -> list[tuple[str, bool]]:
    """``(kind, stated)`` of each licence of *expression* that has a variant:
    ``bare`` (kept as written: never stated), ``only`` and ``later`` (an
    ``-only`` or ``-or-later`` ID, or an ID with a "+": stated if the
    *evidence* says so). A WITH target, a reference and ``MIT+`` have none."""
    tokens = RE_TOKEN.findall(expression)
    found: list[tuple[str, str, str]] = []  # (kind, family, form)
    for i, token in enumerate(tokens):
        key = fold_case(token)
        if i and tokens[i - 1].upper() == "WITH":
            continue  # an exception
        if i + 1 < len(tokens) and tokens[i + 1] == "+":
            if key in ONLY_OF or key in _WITH or key in OR_LATER_OF:
                found.append(("later", token, token + "+"))
        elif key in ONLY_OF or key in _WITH:
            found.append(("bare", token, token))
        elif _has_variant(key):
            kind = "later" if key.endswith(OR_LATER) else "only"
            found.append((kind, grant_stem(token), token))
    many = len({fold_case(f) for _, f, _ in found}) > 1
    return [
        (
            kind,
            kind != "bare" and supports((kind, family, form), evidence, many),
        )
        for kind, family, form in found
    ]


def stated_of(expression: str, evidence: Evidence | None) -> bool | None:
    """Whether the variant of *expression* is stated, as ``variant_stated``
    says it: None when no licence of it has a variant to judge (``MIT``);
    False when one is kept bare (``GPL-2.0``, ``GPL-2.0-with-x``) or, with no
    word of the *evidence* for it, decided by licenseid; else True."""
    states = _states(expression, evidence)
    return all(stated for _, stated in states) if states else None


def guessed_of(expression: str, evidence: Evidence | None) -> bool:
    """Whether *expression* has an ``-only`` or ``-or-later`` licence that
    the *evidence* does not state: a guess, so not exact."""
    return any(
        kind != "bare" and not stated for kind, stated in _states(expression, evidence)
    )


def _conflicts(variant: Variant, expression: str, evidence: Evidence | None) -> bool:
    """Whether *expression* states (by its *evidence*) a variant that
    *variant* does not ask."""
    wrong = {"only": "later", "or-later": "only"}.get(variant)
    return any(
        kind == wrong and stated for kind, stated in _states(expression, evidence)
    )


def warn_overridden(
    variant: Variant, expression: str, evidence: Evidence | None
) -> None:
    """Say that the input states a variant that the option *variant* asks
    otherwise for, once the answer *expression* is known: it wins."""
    if _conflicts(variant, expression, evidence):
        warn(
            "option",
            "overridden by input",
            f"--variant {variant}",
            f"using {expression}",
        )


def warn_guess(family: str, used: str) -> None:
    """Say that *family* was answered as *used*, its variant not stated: at
    once, or (within ``detect()``) if *used* is in its first output result."""
    held = _PENDING.get()
    if held is not None:
        held.append((family, used))
        return
    warn("input", "variant not stated", family, f"using {used}")


_ONLY_NEXT = re.compile(r"\s+only\b(?!\s+if\b)", re.IGNORECASE | re.ASCII)
_ONLY_THEN_OPERATOR = re.compile(
    r"\s+only\s+(?:and|or|with)\b", re.IGNORECASE | re.ASCII
)


def qualify_trailing_only(expression: str, value: str) -> str:
    """*expression* with the bare deprecated ID it ends in read ``-only``,
    when the word right after it in *value* says so ("GPL-2.0 only"): the
    variant is stated, so it is no guess and ``variant`` leaves it. ``""``, no
    reading, for what it would drop: an operator after the "only", or an AND
    or OR before the ID (the "only" would say it of one operand)."""
    tokens = RE_TOKEN.findall(expression)
    only = ONLY_OF.get(fold_case(tokens[-1])) if tokens else None
    rest = value[len(expression) :] if value.startswith(expression) else ""
    if only and expression.endswith(tokens[-1]) and _ONLY_NEXT.match(rest):
        listed = any(token.upper() in ("AND", "OR") for token in tokens)
        if listed or _ONLY_THEN_OPERATOR.match(rest):
            return ""
        return expression[: -len(tokens[-1])] + only
    return expression
