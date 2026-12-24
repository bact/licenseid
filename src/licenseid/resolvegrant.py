# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
A declared value of one licence that the "+" reader (``resolveleaf._plus``) did
not read (:func:`read_single`): the "or later" grant it states, or the ID alone.
"""

import re

from licenseid.dropguard import grant_end_marks, trim_end_mark
from licenseid.exprtokens import is_license_ref
from licenseid.listlookup import ListLookup, ids_named
from licenseid.looseid import (
    before_grant,
    declared_grant_id_text,
    granted_id_text,
    loose_id,
    undashed_grant,
)
from licenseid.resolvefound import Dropped, Found
from licenseid.resolveid import (
    apply_deprecation,
    canonical_id,
    in_use,
    listed_id,
    reference_id,
)
from licenseid.resolvereason import on_reference, stated_twice
from licenseid.resolvertypes import Step, step

# Characters that end a value after its last "+": white space and "+" itself.
# Runs only after read_leaf's MAX_KEY_INPUT gate, so its run is bounded.
RE_TRAILING = re.compile(r"[\s+]+\Z")


def read_single(db: ListLookup, text: str, found: Found) -> bool:
    """A value that names one licence: a stated qualifier ("GPLv2 or later"),
    or an ID, a name or a loose ID, then its deprecation."""
    named = _before_grant_words(db, text)
    if named is not None:
        head = before_grant(named)  # "GPL-3.0 (or later)": the "(" is the grant's
        starts = len(found.steps)
        undashed = undashed_grant(text, head)  # "GPL-2.0 - or later"
        if undashed is not None:
            found.steps.append(step("separator", True, text, undashed))
        named = head
        if _qualified(db, named):
            found.category, found.reason = "malformed", stated_twice(text)
            return True
        base = listed_id(
            db, named.strip(), granted=True, head=True
        ) or _reference_before_mark(named.strip())
        if base is not None:
            read = _grant(db, text, base, found)
            # "MIT or later..": no more than one end mark may follow a grant
            marks = grant_end_marks(text) if found.expression is not None else ""
            if marks:
                raise Dropped(text, marks, base[0])
            if found.expression is not None:
                found.steps[starts:starts] = _grant_form(text)
            return read
    base = listed_id(db, text)
    if base is None:
        return False
    found.steps.extend(base[1])
    apply_deprecation(db, base[0], found)
    return True


def _grant(
    db: ListLookup, text: str, base: tuple[str, list[Step]], found: Found
) -> bool:
    """An ID followed by an "or later" grant. The grant is applied where the
    List has the ``-or-later`` ID; a qualifier already stated (``X-only or
    later``) is malformed. An ID with no ``-or-later`` form takes the grant
    as the SPDX "+" operator (``Apache 2.0 or later`` is ``Apache-2.0+``),
    after its deprecation, as ``X+`` is read, whether or not its ID has a
    version (``MIT or later`` is ``MIT+``, decided by the maintainer on
    2026-10-29). A ``LicenseRef-*`` takes no "+" (invalid
    SPDX) and is malformed, as ``LicenseRef-x+`` is, not read without the
    grant."""
    license_id, steps = base
    granted = loose_id(db, text, granted=True)
    # A reference first: it takes no grant, whatever it ends in
    # (``LicenseRef-x-only or later``), as ``LicenseRef-x-only+`` reads.
    if granted is None and is_license_ref(license_id):
        found.category, found.reason = "malformed", on_reference(text)
        return True
    # "+" last: `_qualified` makes `X+ or later` malformed before this, so
    # it only guards a list that has an ID ending in "+" (`Foo+`, no `Foo`)
    if license_id.endswith(("-only", "-or-later", "+")):
        found.category, found.reason = "malformed", stated_twice(text)
        return True
    found.steps.extend(steps)
    or_later = f"{license_id}-or-later"
    if granted is not None:
        expression = granted[1]
    elif in_use(db, or_later):
        # The ID came by its name, which no loose ID reads: the grant is
        # applied as it is to the ID (``GFDL-1.3 or later``).
        expression = canonical_id(db, or_later)
    else:
        apply_deprecation(db, license_id, found)
        expression = f"{found.expression}+"
    found.expansions.append(
        step("stated_qualifier", True, text, expression, "or later stated")
    )
    found.expression = expression
    return True


def _grant_form(text: str) -> list[Step]:
    """The step that says what the reading of *text*, a licence and its "or
    later" grant, changed of its form: a ``separator`` step for one end mark
    (``MIT or later.``: an ending, as ``MIT;`` is). A grant is read as an
    expansion, with no step of its own to hold the value as written. White
    space that is no U+0020 was read as a space before
    (``resolver._read``, one ``whitespace`` step)."""
    ended = trim_end_mark(text)
    return [step("separator", True, text, ended, "end mark")] if ended else []


def _before_grant_words(db: ListLookup, text: str) -> str | None:
    """*text* up to the "or later" grant it states, or None: it states none,
    or *text* whole is a name of the List. ``GNU Free Documentation License
    v1.3 or later`` is the name of ``GFDL-1.3-or-later``: not the name of the
    deprecated ``GFDL-1.3`` with a grant after it, which its first words
    are."""
    named = granted_id_text(text) or declared_grant_id_text(text)
    # Asked only of a value with a grant: an ID alone reads no name
    # (dbcache: a lookup by ID never reads every row).
    if named is not None and len(ids_named(db, text)) == 1:
        return None
    return named


def _reference_before_mark(text: str) -> tuple[str, list[Step]] | None:
    """*text*, a ``LicenseRef-*`` and one end mark (``LicenseRef-a,`` before
    "or any later version"), as :func:`listed_id` reads the reference, or None:
    the mark is an ending, so the grant is the reference's and refused for
    it, not "not found" for the mark."""
    ref = trim_end_mark(text)
    if ref is None or not is_license_ref(ref):
        return None
    steps = [step("separator", True, text, ref, "end mark")]
    return reference_id(ref, steps), steps


def _qualified(db: ListLookup, named: str) -> bool:
    """Whether *named*, a licence before an "or later" grant, states a
    qualifier already: a grant ("X or later or later") or a "+" ("GPLv3+ or
    later"). A stated "-only" or "-or-later" is _grant's to refuse."""
    twice = declared_grant_id_text(named) or granted_id_text(named)
    if twice is not None:
        return listed_id(db, before_grant(twice), granted=True, head=True) is not None
    core = RE_TRAILING.sub("", named)
    return core != named and listed_id(db, core, granted=True, head=True) is not None


def grant_to_licence(licence: str, exception: str) -> tuple[str, str]:
    """The licence and the exception of a WITH, an "or later" grant after
    the exception moved to the licence: it qualifies the licence, not the
    exception ("GPL-2.0 WITH Classpath-exception-2.0 or later" grants GPL-2.0
    or later), as an SPDX tag reads it (identifiers.qualify_trailing_grant)."""
    named = granted_id_text(exception) or declared_grant_id_text(exception)
    if named is None:
        return licence, exception
    core = before_grant(named)
    return f"{licence} {exception[len(core) :].strip()}", core
