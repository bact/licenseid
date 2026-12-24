# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The single-value reading of the resolver: one declared value, one licence.

:func:`read_leaf` reads a value that names one licence (an ID, a listed
name, a loosely written ID, a ``+`` or an "or later" grant, with its
exception if it has one) and records in a :class:`Found` the expression, the
steps taken, the expansions it declined to apply and the candidates.
``resolver.resolve`` calls it once for the whole declared value; the
compound reader calls it once for each operand. It refuses a licence or an
exception longer than ``MAX_KEY_INPUT`` (no ID is longer), but not a control
character or an over-long value: the caller refuses those first, as
``resolve`` does. The length gate covers each half of a WITH, so a long
licence name with an exception (``Creative Commons Attribution Non
Commercial No Derivatives 2.5 Generic WITH RRDtool-FLOSS-exception-2.0``) is
read. It reads the list through :class:`licenseid.listlookup.ListLookup`
alone and knows nothing of the database, of brackets around the whole value,
or of an expression of several licences.
"""

import re

from licenseid.dropguard import dropped, ends_in_ref, joined_marks, trim_end_mark
from licenseid.exprtokens import is_addition_ref, is_license_ref
from licenseid.idnormalize import without_outer_brackets
from licenseid.listlookup import ListLookup
from licenseid.looseid import WITH_OPERATOR
from licenseid.plusoperator import plus_apart
from licenseid.resolvefound import Ambiguous, Dropped, Found, refuse_dropped
from licenseid.resolvegrant import grant_to_licence, read_single
from licenseid.resolveid import (
    RE_TRAILING,
    apply_deprecation,
    canonical_id,
    in_use,
    listed_id,
    reference_id,
)
from licenseid.resolvereason import (
    after_bracket,
    after_exception,
    after_space,
    on_reference,
    stated_twice,
)
from licenseid.resolvertypes import Step, step
from licenseid.versionkey import MAX_KEY_INPUT


def read_leaf(db: ListLookup, text: str, found: Found) -> bool:
    """Read *text* as one licence (with its exception, if any) into *found*.
    False if it names none, or if the licence or the exception is longer
    than any ID (:func:`over_key_cap`). True with ``unresolved`` and a
    ``reason`` if a loose reading would drop a character that says something
    (``Apache 2.0?``).

    One ``;`` or ``:`` at the end (``MIT;``) is an ending, not a mark that
    says something: when the value is refused for it, it is read again
    without it, with a ``separator`` step. So is any one end mark
    after a ``+``, an exception or a ``LicenseRef-*``, where no loose
    reading ran to refuse it, and any other mark there is refused as after
    an ID."""
    if over_key_cap(text):
        return False
    read = _read(db, text, found)
    if not read:
        return _after_core(db, text, found)
    if found.expression is None and found.reason is not None:
        _read_without_end(db, text, trim_end_mark(text, ";:"), found)
    return read


def _read_without_end(
    db: ListLookup, text: str, trimmed: str | None, found: Found
) -> bool:
    """Read *text* again as *trimmed*, which is *text* without its one end
    mark (None for no such mark), if that names a licence: *found* is then
    the reading, after an ending ``separator`` step."""
    again = Found()
    if trimmed is None or not _read(db, trimmed, again) or not again.expression:
        return False
    found.expression, found.category = again.expression, again.category
    found.steps = [step("separator", True, text, trimmed, "end mark")]
    found.steps += again.steps
    found.expansions, found.candidates = again.expansions, again.candidates
    found.reason = None
    return True


def _after_core(db: ListLookup, text: str, found: Found) -> bool:
    """A value no reader read, that ends in marks after a ``+``, an exception
    or a ``LicenseRef-*``: those readers return before the drop guard.
    One end mark is an ending, read without it; marks that say something
    (``GPL-2.0+?``, ``MIT+;;``) refuse the value, as they do after an ID,
    and a malformed core is the value's reason, after one end mark too
    (``LicenseRef-a+.``, ``MIT++-``). False when the value is not of that
    shape or its core names nothing and is not malformed."""
    body = text.rstrip()
    ended = trim_end_mark(body)
    if ended is not None and _is_core(ended):
        again = Found()
        return _read_without_end(db, text, ended, found) or (
            _read(db, ended, again) and _malformed(again, found)
        )
    lost = (set(dropped(body)) | set(joined_marks(body))) - set("+()[]{}")
    core = body
    # A ``-``, ``.`` or ``_`` that ends a ``LicenseRef-*`` belongs to the ID
    while core and core[-1] in lost and not (core[-1] in ".-" and ends_in_ref(core)):
        core = core[:-1].rstrip()
    again = Found()
    if core == body or not _is_core(core) or not _read(db, core, again):
        return False
    if again.expression is None:  # a malformed core is the value's reason
        return _malformed(again, found)
    marks = "".join(dict.fromkeys(c for c in body[len(core) :] if c in lost))
    refuse_dropped(found, text, marks, again.expression)
    return True


def _malformed(core: Found, found: Found) -> bool:
    """Make *found* the refusal of its *core* when that is malformed
    (``LicenseRef-a+-`` is ``qualifier on a reference: LicenseRef-a+``): the
    same reason for the value alone and for it as an operand. False when the
    core is not malformed."""
    if core.category != "malformed":
        return False
    found.category, found.reason = core.category, core.reason
    return True


def _is_core(core: str) -> bool:
    """Whether *core* is of the shape :func:`_after_core` handles."""
    return bool(core) and (
        core.endswith("+")
        or WITH_OPERATOR.search(core) is not None
        or is_license_ref(core)
    )


def _read(db: ListLookup, text: str, found: Found) -> bool:
    """:func:`read_leaf` without the cap and the ending of the value."""
    try:
        return _with(db, text, found) or _one(db, text, found)
    except (Dropped, Ambiguous) as refusal:
        refusal.record(found)
        return True


def over_key_cap(text: str) -> bool:
    """Whether the licence or the exception of *text* (each half of a WITH,
    else the whole) is longer than MAX_KEY_INPUT, so names no ID. A
    ``LicenseRef-*`` or ``AdditionRef-*`` is exempt: SPDX sets no
    length on one, and it is read as written, never through a key."""
    halves = WITH_OPERATOR.split(text)
    return any(
        len(half) > MAX_KEY_INPUT
        and not is_license_ref(half.strip())
        and not is_addition_ref(half.strip())
        for half in (halves if len(halves) == 2 else [text])
    )


def _one(db: ListLookup, text: str, found: Found) -> bool:
    """*text* as one licence: with a "+", else as an ID, a name or a grant."""
    return (text.endswith("+") and _plus(db, text, found)) or read_single(
        db, text, found
    )


def _with(db: ListLookup, text: str, found: Found) -> bool:
    """``X WITH exception``: X read as a value of its own (a "+", a grant, a
    loose ID), the exception by its ID. False unless the exception is listed
    and X names a licence; a malformed or unresolved X makes the whole so."""
    operator = WITH_OPERATOR.search(text)
    parts = WITH_OPERATOR.split(text)
    if operator is None or len(parts) != 2:
        return False
    licence_text, exception_text = grant_to_licence(parts[0], parts[1])
    licence, tail = Found(), Found()
    exception = _exception(db, exception_text, tail)
    plus = exception is None and _plus_on_exception(db, exception_text)
    if exception is None and not plus:
        return False
    if not _licence_of_with(db, licence_text, licence, text if plus else None):
        return False
    if plus and licence.expression is not None:
        found.category, found.reason = "malformed", after_exception(text)
        return True
    if licence.expression is None:
        found.category, found.reason = licence.category, licence.reason
        return True
    found.steps.extend(_with_form(text, operator) + licence.steps + tail.steps)
    found.expansions.extend(licence.expansions + tail.expansions)
    found.expression = f"{licence.expression} WITH {exception}"
    found.candidates = [f"{c} WITH {exception}" for c in licence.candidates]
    return True


def _licence_of_with(
    db: ListLookup, text: str, licence: Found, plus_value: str | None
) -> bool:
    """:func:`_one` for the licence of a WITH. A cut version (``LGPL-2``) is
    refused as ``version ambiguous`` only when it is the value's only fault:
    with a "+" on the exception (*plus_value*, the whole value, else None) the
    value is ``malformed`` for that, which comes first."""
    try:
        return _one(db, text, licence)
    except Ambiguous:
        if plus_value is None:
            raise
        licence.category, licence.reason = "malformed", after_exception(plus_value)
        return True


def _plus_on_exception(db: ListLookup, text: str) -> bool:
    """Whether *text* is a listed exception and one or more "+" (``X+``,
    ``X +``, ``X++``): the operator qualifies a licence ID, not an
    exception, so the WITH is malformed rather than its exception not
    found."""
    stem = RE_TRAILING.sub("", text)
    if stem == text.rstrip():
        return False
    return _exception(db, stem.strip(), Found()) is not None


def _with_form(text: str, operator: re.Match[str]) -> list[Step]:
    """The steps that give the WITH of *text* its form: an ``operator_case``
    step for ``with`` in other case, a ``whitespace`` step for other spacing
    around it (two spaces), so that ``exact`` means the input is the
    expression."""
    steps = []
    before, after = text[: operator.start()], text[operator.end() :]
    cased = before + operator.group(0).upper() + after
    if cased != text:
        steps.append(step("operator_case", True, text, cased))
    spaced = f"{before} WITH {after}"
    if spaced != cased:
        steps.append(step("whitespace", True, cased, spaced))
    return steps


def _exception(db: ListLookup, text: str, found: Found) -> str | None:
    """The listed exception *text* names, its case and its deprecation read
    as for a licence (apply_deprecation), or None. An ``AdditionRef-*`` names
    itself, as written and unchecked, as a ``LicenseRef-*`` does, its
    prefix in SPDX's case (an ``id_case`` step)."""
    if is_addition_ref(text):
        return reference_id(text, found.steps)
    details = db.get_exception_details(text)
    if details is None:
        return None
    exception_id = details["exception_id"]
    if exception_id != text:
        found.steps.append(step("id_case", True, text, exception_id))
    if not details["is_deprecated"]:
        return exception_id
    successor = details.get("superseded_by")
    if successor:
        found.steps.append(
            step("deprecated_equal_successor", True, exception_id, successor)
        )
        return successor
    found.expansions.append(
        step("deprecated_ambiguous", False, exception_id, exception_id)
    )
    return exception_id


def _plus(db: ListLookup, text: str, found: Found) -> bool:
    """``X+`` as ``X-or-later`` where the List has that ID. Otherwise ``X+`` as
    written, after the deprecation of ``X`` (a rename is followed, an ID with
    no known successor is offered, not changed). A qualifier already stated
    (``X-only+``, ``X++``, ``X + +``) is malformed, and so is a "+" after a
    space (``X +``): the operator touches its ID (plusoperator.PLUS_OPERATOR)
    and a "+" apart may say "and". Nothing is recorded in *found* unless the
    value names a licence."""
    core = RE_TRAILING.sub("", text)
    stripped = text[:-1].rstrip()
    apart = plus_apart(text, len(text) - 1)
    if apart == "bracket":  # a "+" follows a license ID, not a bracket
        inner = without_outer_brackets(stripped).strip()
        return _malformed_if_named(db, inner, found, after_bracket(text))
    if apart and text[len(core) :].count("+") == 1:  # after a space
        return _malformed_if_named(db, stripped, found, after_space(text))
    base = listed_id(db, stripped, granted=True)
    if base is None:
        doubled = text[len(core) :].count("+") > 1
        return doubled and _malformed_if_named(db, core, found, stated_twice(text))
    license_id, steps = base
    if license_id.endswith(("-only", "-or-later", "+")) or is_license_ref(license_id):
        # The qualifier is stated, and "+" adds a second; a LicenseRef takes none.
        found.category = "malformed"
        found.reason = (on_reference if is_license_ref(license_id) else stated_twice)(
            text
        )
        return True
    found.steps.extend(steps)
    or_later = f"{license_id}-or-later"
    if in_use(db, or_later):
        found.expansions.append(step("plus_to_or_later", True, text, or_later))
        found.expression = canonical_id(db, or_later)
        return True
    apply_deprecation(db, license_id, found)
    found.expression = f"{found.expression}+"
    return True


def _malformed_if_named(db: ListLookup, text: str, found: Found, reason: str) -> bool:
    """Mark *found* malformed, for *reason*, if *text* names a licence, whose
    qualifier the caller found broken; False if it names none."""
    if listed_id(db, text, granted=True, head=True) is None:
        return False
    found.category, found.reason = "malformed", reason
    return True
