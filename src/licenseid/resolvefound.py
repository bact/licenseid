# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
What the reading of one declared value decided (:class:`Found`), and the
refusals that take the place of an answer.
"""

from dataclasses import dataclass, field

from licenseid.dropguard import code_points
from licenseid.errors import reason_detail
from licenseid.resolvereason import VERSION_AMBIGUOUS
from licenseid.resolvertypes import Category, Step, step, step_categories


@dataclass
class Found:
    """What the lookup decided, before it is put in the public shape."""

    expression: str | None = None
    steps: list[Step] = field(default_factory=list)
    expansions: list[Step] = field(default_factory=list)
    candidates: list[str] = field(default_factory=list)
    category: Category | None = None  # set where the lookup knows better
    reason: str | None = None  # why nothing was resolved, where the lookup knows
    # The weakest category a step before the leaf allows (a stray quote mark
    # makes any answer at most ``separator``), whatever its step kind is.
    floor: Category | None = None


def category_of(found: Found) -> Category:
    """The category of a reading: the one the lookup set, else the weakest
    kind among its steps, its expansions and its floor (``exact`` for none)."""
    if found.category is not None:
        return found.category
    ranked = step_categories(found.steps, found.expansions, found.floor)
    return ranked[-1] if ranked else "exact"


class Dropped(Exception):
    """A loose reading would drop a character that says something (see
    :mod:`licenseid.dropguard`): the whole value is refused, not read."""

    def __init__(
        self, text: str, lost: str, license_id: str, *, words: bool = False
    ) -> None:
        super().__init__(text)
        self.text = text
        self.lost = lost
        self.license_id = license_id
        self.words = words  # *lost* is words, else characters

    def record(self, found: Found) -> None:
        """Make *found* the refusal: ``unresolved``, a ``drop`` step that did
        not apply (the reading it stopped), and the reason."""
        # Reset what a half-read value may have put in *found* before the
        # exception: a refusal answers no expression, no candidate, and no
        # step but its own.
        found.expression = None
        found.category = "unresolved"
        detail = reason_detail(self.lost) if self.words else code_points(self.lost)
        found.reason = f"{'word' if self.words else 'character'} dropped: {detail}"
        found.steps = [step("drop", False, self.text, self.license_id, detail)]
        found.expansions = []
        found.candidates = []


class Ambiguous(Exception):
    """A cut ID that the List gives more than one row (``Apache-1``, see
    :func:`licenseid.versionkey.ambiguous_ids`): the whole value is refused,
    naming the IDs it may mean."""

    def __init__(self, ids: list[str]) -> None:
        super().__init__(ids)
        self.ids = ids

    def record(self, found: Found) -> None:
        """Make *found* the refusal: ``unresolved`` and the reason."""
        refuse(found, "unresolved", f"{VERSION_AMBIGUOUS}: {_listed(self.ids)}")


def _listed(ids: list[str]) -> str:
    """*ids*, as the detail of a reason (one line, cut)."""
    return reason_detail(", ".join(ids))


def refuse(found: Found, category: Category, reason: str) -> None:
    """Make *found* a value that names nothing, for *reason*: no expression,
    step, expansion or candidate."""
    found.expression, found.category, found.reason = None, category, reason
    found.steps, found.expansions, found.candidates = [], [], []


def refuse_dropped(found: Found, text: str, lost: str, license_id: str) -> None:
    """Make *found* the refusal of *text*, which a reading as *license_id*
    would leave the characters *lost* off: ``unresolved`` with a ``drop``
    step and the reason ``character dropped: U+...``."""
    Dropped(text, lost, license_id).record(found)
