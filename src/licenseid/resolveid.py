# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
The listed ID a text names (:func:`listed_id`), and what its deprecation
makes of it (:func:`apply_deprecation`).

The bottom of the single-value reading (``resolveleaf``): no "+", no "or
later" grant and no exception is read here.
"""

import re

from licenseid.dropguard import dropped, dropped_words, trailing_joiners
from licenseid.exprtokens import canonical_ref, is_license_ref
from licenseid.listlookup import ListLookup, ids_named
from licenseid.looseid import loose_id
from licenseid.resolvefound import Ambiguous, Dropped, Found
from licenseid.resolvereason import wrapped_name
from licenseid.resolvertypes import Step, step
from licenseid.versionkey import ambiguous_ids

_RE_NUMBERS = re.compile(r"\d+(?:\.\d+)*")
_RE_VERSION = re.compile(r"[vV]?\d+(?:\.\d+)*")
# Brackets other than around the whole value: "[MIT]", "MIT)" are no ID.
_RE_BRACKET = re.compile(r"[()\[\]{}]")
# Characters that end a value after its last "+": white space and "+" itself.
# Runs only after read_leaf's MAX_KEY_INPUT gate, so its run is bounded.
RE_TRAILING = re.compile(r"[\s+]+\Z")


def listed_id(
    db: ListLookup, text: str, *, granted: bool = False, head: bool = False
) -> tuple[str, list[Step]] | None:
    """The listed ID *text* names, and the steps from *text* to it: its own
    ID in other case, a listed name, or a loosely written ID. A
    ``LicenseRef-*`` names itself, its prefix in SPDX's case. Raises
    :class:`Dropped` where the loose reading would drop a character that
    says something, and :class:`Ambiguous` for a cut ID that the List gives
    several rows, unless *granted*: the caller has read an "or later" grant
    off the text, which covers every later minor (``LGPLv2+``). *head*: *text*
    is the head before a word grant, whose dash gap ``classify.grant_head``
    judges (``GPL-2.0-or later``), so a joiner at its end is refused only in a
    run of two or more (``GPL-2.0- or later`` stays, ``GPL-2.0-- or later``)."""
    if is_license_ref(text):
        steps: list[Step] = []
        return reference_id(text, steps), steps
    details = db.get_license_details(text)
    if details is not None:
        license_id = details["license_id"]
        same = license_id == text
        return license_id, [] if same else [step("id_case", True, text, license_id)]
    names = ids_named(db, text)
    if len(names) == 1:
        return names[0], [step("listed_name", True, text, names[0])]
    _refuse_wrapped_name(db, text)
    if "+" in text or _RE_BRACKET.search(text):
        return None  # "+" and brackets are read by the caller, not folded away
    loose = loose_id(db, text, granted=granted)
    if loose is None:
        ids = ambiguous_ids(db, text)  # none when *granted*: the row was found
        if ids:
            raise Ambiguous(ids)
        return None
    license_id = loose[0]["license_id"]
    lost = dropped(text) or trailing_joiners(text, least=2 if head else 1)
    if lost:
        raise Dropped(text, lost, license_id)
    lost = dropped_words(text)
    if lost:
        raise Dropped(text, lost, license_id, words=True)
    return license_id, _spelling(text, license_id)


def _refuse_wrapped_name(db: ListLookup, text: str) -> None:
    """Raise :class:`Dropped` where *text* is a name in marks, as it is for
    ``*MIT License*``, whose name a loose ID reads; the refusal names the
    marks, not characters of the name."""
    found = wrapped_name(db, text)
    if found is not None:
        raise Dropped(text, found[1], found[0])


def reference_id(text: str, steps: list[Step]) -> str:
    """*text*, a whole ``LicenseRef-*`` or ``AdditionRef-*``, with its prefixes
    in SPDX's case (:func:`licenseid.exprtokens.canonical_ref`), an
    ``id_case`` step in *steps* if that changed it: a change of case, as for
    an ID of the List. Its idstring is kept as written."""
    canonical = canonical_ref(text)
    if canonical != text:
        steps.append(step("id_case", True, text, canonical))
    return canonical


def _spelling(text: str, license_id: str) -> list[Step]:
    """The steps from a loose *text* to the *license_id* it names: its form
    (``separator``), its number (``version_spelling``), or both. What was
    applied is read back from the two strings; it does not decide the match."""
    steps = []
    skeleton = _RE_VERSION.sub("#", text).casefold()
    if skeleton != _RE_VERSION.sub("#", license_id).casefold():
        steps.append(step("separator", True, text, license_id))
    if _RE_NUMBERS.findall(text) != _RE_NUMBERS.findall(license_id):
        steps.append(step("version_spelling", True, text, license_id))
    return steps or [step("separator", True, text, license_id)]


def apply_deprecation(db: ListLookup, license_id: str, found: Found) -> None:
    """Set the expression for the listed *license_id*, following a rename and
    declining to decide a split ID."""
    details = db.get_license_details(license_id)
    if details is None or not details.get("is_deprecated"):
        found.expression = license_id
        return
    successor = details.get("superseded_by")
    if successor:
        found.steps.append(
            step("deprecated_equal_successor", True, license_id, successor)
        )
        found.expression = canonical_id(db, successor)
        return
    found.expression = license_id
    found.candidates = sorted(
        c for c in (f"{license_id}-only", f"{license_id}-or-later") if in_use(db, c)
    )
    kind = "assumed_only" if found.candidates else "deprecated_ambiguous"
    found.expansions.append(step(kind, False, license_id, license_id))


def in_use(db: ListLookup, license_id: str) -> bool:
    """Whether *license_id* is a licence of the List that is not deprecated."""
    details = db.get_license_details(license_id)
    return details is not None and not details.get("is_deprecated")


def canonical_id(db: ListLookup, license_id: str) -> str:
    """The List's spelling of *license_id*; the argument if it is not listed."""
    details = db.get_license_details(license_id)
    return details["license_id"] if details else license_id
