# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The ``trust`` of a compound is the weakest of its operands' (Pitloom's
finding 7, roadmap item 80), and that of one value the weakest of its
category's and its steps' (roadmap item 85), not that of its category alone:
``deprecated_ambiguous`` is ``list_data`` and comes after the rules in the
category order."""

# pylint: disable=missing-function-docstring

import pytest
from packaged_list import fixture_bundle
from release_fakes import ship

from licenseid import resolve
from licenseid.resolvecompound import trust_of
from licenseid.resolvefound import Found
from licenseid.resolvertypes import (
    CATEGORY_ORDER,
    TRUST,
    TRUST_ORDER,
    Category,
    Trust,
    step,
    weakest_trust,
)


@pytest.fixture(autouse=True)
def packaged(monkeypatch: pytest.MonkeyPatch) -> None:
    ship(monkeypatch, fixture_bundle())


@pytest.mark.parametrize(
    ("value", "category", "trust", "operands"),
    [
        # A rule read one operand, the List kept the other: the rule's.
        (
            "Apache2 AND GPL-2.0-with-classpath-exception",
            "deprecated_ambiguous",
            "resolver_rule",
            ["resolver_rule", "list_data"],
        ),
        (
            "wxWindows OR (MIT AND Apache2)",
            "deprecated_ambiguous",
            "resolver_rule",
            ["list_data", "identity", "resolver_rule"],
        ),
        (
            "GPL-2.0 or later AND wxWindows",
            "deprecated_ambiguous",
            "author_words",
            ["author_words", "list_data"],
        ),
        # An operand a rule read into a kept deprecated ID: the rule's.
        (
            "eCos2 OR MIT",
            "deprecated_ambiguous",
            "resolver_rule",
            ["resolver_rule", "identity"],
        ),
        # Nothing weaker than the category's own: as before.
        ("MIT AND wxWindows", "deprecated_ambiguous", "list_data", None),
        ("MIT OR Apache2", "version_spelling", "resolver_rule", None),
        ("MIT OR GPL-3.0", "assumed_only", "none", None),
        ("Apache2 AND GPL-3.0", "assumed_only", "none", None),
        ("MIT AND ISC", "lexical", "identity", None),
        ("wxWindows", "deprecated_ambiguous", "list_data", ["list_data"]),
    ],
)
def test_a_compound_is_trusted_as_its_weakest_operand(
    value: str, category: str, trust: str, operands: list[str] | None
) -> None:
    result = resolve(value, source="packaged")
    assert (result["category"], result["trust"]) == (category, trust)
    found = [operand["trust"] for operand in result["operands"]]
    if operands is not None:
        assert found == operands
    assert all(
        TRUST_ORDER.index(one) <= TRUST_ORDER.index(result["trust"]) for one in found
    )


@pytest.mark.parametrize(
    ("value", "expression", "category", "trust"),
    [
        # A rule read a kept deprecated ID: the rule's trust.
        ("eCos2", "eCos-2.0", "deprecated_ambiguous", "resolver_rule"),
        (
            "GPLv2-with-classpath-exception",
            "GPL-2.0-with-classpath-exception",
            "deprecated_ambiguous",
            "resolver_rule",
        ),
        ("MIT AND eCos2", "eCos-2.0 AND MIT", "deprecated_ambiguous", "resolver_rule"),
        # A step on the whole value: a lone quote mark, "/" read as OR.
        ("'eCos-2.0", "eCos-2.0", "deprecated_ambiguous", "resolver_rule"),
        ("wxWindows/MIT", "MIT OR wxWindows", "deprecated_ambiguous", "resolver_rule"),
        # The List read it, or only its form changed: as before.
        ("eCos-2.0", "eCos-2.0", "deprecated_ambiguous", "list_data"),
        ("ecos-2.0", "eCos-2.0", "deprecated_ambiguous", "list_data"),
        ("Nunit", "Nunit", "deprecated_ambiguous", "list_data"),
        (
            "BSD 2-Clause FreeBSD License",
            "BSD-2-Clause-FreeBSD",
            "deprecated_ambiguous",
            "list_data",
        ),
        ("Apache2", "Apache-2.0", "version_spelling", "resolver_rule"),
        # No reading of the form: nothing, whatever read the ID.
        ("GPL-2.0", "GPL-2.0", "assumed_only", "none"),
        ("GPLv2", "GPL-2.0", "assumed_only", "none"),
    ],
)
def test_one_value_is_trusted_as_its_weakest_step(
    value: str, expression: str, category: str, trust: str
) -> None:
    result = resolve(value, source="packaged")
    got = (result["expression"], result["category"], result["trust"])
    assert got == (expression, category, trust)
    assert TRUST_ORDER.index(result["trust"]) >= max(
        TRUST_ORDER.index(op["trust"]) for op in result["operands"]
    )


@pytest.mark.parametrize(
    ("kinds", "floor", "category", "expected"),
    [
        ([], None, "deprecated_ambiguous", "list_data"),
        (["id_case", "trim"], None, "deprecated_ambiguous", "list_data"),
        (["listed_name"], None, "deprecated_ambiguous", "list_data"),
        (["separator"], None, "deprecated_ambiguous", "resolver_rule"),
        ([], "separator", "deprecated_ambiguous", "resolver_rule"),
        (["drop"], None, "deprecated_ambiguous", "list_data"),
        (["version_spelling"], None, "assumed_only", "none"),
        (["stated_qualifier"], None, None, "author_words"),
    ],
)
def test_the_trust_of_a_reading(
    kinds: list[str], floor: Category | None, category: Category | None, expected: Trust
) -> None:
    """Each step by the category its kind counts as (a lexical kind as
    ``lexical``, a kind that is no category as nothing), the floor too."""
    steps = [step(kind, True, "a", "b") for kind in kinds]
    found = Found(steps=steps, category=category, floor=floor)
    assert trust_of(found) == expected


@pytest.mark.parametrize("value", ["MIT AND AND ISC", "MIT AND No-Such-ID"])
def test_a_refused_compound_is_trusted_as_nothing(value: str) -> None:
    """Whatever its operands are: one read (``MIT``) lends it nothing. A
    guard: the old code passes it too."""
    result = resolve(value, source="packaged")
    assert (result["expression"], result["trust"]) == (None, "none")


def test_only_a_kept_deprecated_id_is_trusted_above_a_weaker_category() -> None:
    """The one category out of step, which is why the category alone does
    not say a compound's trust."""
    ranks = [TRUST_ORDER.index(TRUST[category]) for category in CATEGORY_ORDER]
    out_of_step = [
        category
        for category, rank, before in zip(CATEGORY_ORDER[1:], ranks[1:], ranks)
        if rank < before
    ]
    assert out_of_step == ["deprecated_ambiguous"]


@pytest.mark.parametrize(
    ("operands", "expected"),
    [
        ([], "list_data"),
        (["identity", "list_data"], "list_data"),
        (["list_data", "author_words"], "author_words"),
        (["author_words", "resolver_rule", "identity"], "resolver_rule"),
        (["resolver_rule", "none"], "none"),
    ],
)
def test_the_weakest_trust(operands: list[Trust], expected: Trust) -> None:
    assert weakest_trust("deprecated_ambiguous", operands) == expected
    assert weakest_trust("unresolved", operands) == "none"
