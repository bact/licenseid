# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A white space character that is no U+0020, in a value with an "or later"
grant, is named by a ``whitespace`` step (Pitloom's finding 10, roadmap item
80): the grant is read as an expansion, so no step said the character was
changed, where ``MIT\\u00a0OR ISC`` had one."""

# pylint: disable=missing-function-docstring

import pytest
from packaged_list import fixture_bundle
from release_fakes import ship

from licenseid import resolve


@pytest.fixture(autouse=True)
def packaged(monkeypatch: pytest.MonkeyPatch) -> None:
    ship(monkeypatch, fixture_bundle())


def _steps(value: str) -> list[tuple[str, str, str]]:
    result = resolve(value, source="packaged")
    return [(s["kind"], s["from"], s["to"]) for s in result["steps"]]


@pytest.mark.parametrize(
    "space", ["\u00a0", "\t", "\t\t", "\u2003", "\u3000", " \u00a0"]
)
@pytest.mark.parametrize(
    ("before", "after", "expression"),
    [
        ("GPL-2.0", "or later", "GPL-2.0-or-later"),
        ("GPL-2.0", "or any later version", "GPL-2.0-or-later"),
        ("MIT", "or later", "MIT+"),
        ("Apache License 2.0", "or later", "Apache-2.0+"),
    ],
)
def test_another_space_before_a_grant_is_a_step(
    space: str, before: str, after: str, expression: str
) -> None:
    value = f"{before}{space}{after}"
    plain = f"{before}{' ' * len(space)}{after}"
    result = resolve(value, source="packaged")
    written = resolve(plain, source="packaged")
    assert result["expression"] == written["expression"] == expression
    assert result["steps"][0] == {
        "kind": "whitespace",
        "applied": True,
        "from": value,
        "to": plain,
        "detail": None,
        "list": None,
    }
    # Nothing else moves: the reading is that of the value with a space.
    assert result["steps"][1:] == written["steps"]
    assert result["category"] == written["category"]
    assert result["trust"] == written["trust"]
    assert result["candidates"] == written["candidates"]
    assert [s["kind"] for s in result["expansions"]] == [
        s["kind"] for s in written["expansions"]
    ]


@pytest.mark.parametrize(
    "value",
    [
        "GPL-2.0 or later",
        "GPL-2.0  or later",  # a run of U+0020: no character is replaced
        "GPL-2.0 or later.",
        "GPL-2.0+",
    ],
)
def test_plain_spaces_get_no_step(value: str) -> None:
    assert "whitespace" not in [kind for kind, _, _ in _steps(value)]


def test_the_step_comes_before_the_ending() -> None:
    """Each step starts from what the one before it gave."""
    assert _steps("GPL-2.0\u00a0or later;") == [
        ("whitespace", "GPL-2.0\u00a0or later;", "GPL-2.0 or later;"),
        ("separator", "GPL-2.0 or later;", "GPL-2.0 or later"),
    ]


@pytest.mark.parametrize(
    "value",
    [
        "GPL-2.0\u00a0or later?",  # a mark dropped
        "GPL-2.0-only\u00a0or later",  # a qualifier stated twice
        "LicenseRef-x\u00a0or later",  # a reference takes no grant
    ],
)
def test_a_refused_grant_gets_no_step(value: str) -> None:
    result = resolve(value, source="packaged")
    assert result["expression"] is None
    assert "whitespace" not in [s["kind"] for s in result["steps"]]


def test_each_operand_with_a_grant_has_its_step() -> None:
    """The compound's own ``whitespace`` step (around the operator) follows
    the operands' steps."""
    result = resolve("GPL-2.0\u00a0or later\u00a0OR MIT", source="packaged")
    assert result["expression"] == "GPL-2.0-or-later OR MIT"
    assert [(s["kind"], s["from"]) for s in result["steps"]] == [
        ("whitespace", "GPL-2.0\u00a0or later"),
        ("whitespace", "GPL-2.0-or-later\u00a0OR MIT"),
    ]
    assert [s["kind"] for s in result["operands"][0]["steps"]] == ["whitespace"]
    assert result["operands"][1]["steps"] == []


@pytest.mark.parametrize(
    "value", ["MIT\u00a0License", "Apache\u00a02.0", "GPL-2.0\u00a0only"]
)
def test_a_reader_with_a_step_of_its_own_gets_no_second_one(value: str) -> None:
    """Its step holds the value as written (``from``), the character too."""
    steps = _steps(value)
    assert "whitespace" not in [kind for kind, _, _ in steps]
    assert steps[0][1] == value


@pytest.mark.parametrize(
    ("value", "steps"),
    [
        # The grant after the exception is the licence's: its step too.
        (
            "GPL-2.0 WITH Classpath-exception-2.0\u00a0or later",
            [("whitespace", "GPL-2.0\u00a0or later", "GPL-2.0 or later")],
        ),
        (
            "GPL-2.0 WITH Classpath-exception-2.0 or\u00a0later",
            [("whitespace", "GPL-2.0 or\u00a0later", "GPL-2.0 or later")],
        ),
        (
            "GPL-2.0\u00a0or later WITH Classpath-exception-2.0",
            [("whitespace", "GPL-2.0\u00a0or later", "GPL-2.0 or later")],
        ),
        # As written with spaces: no step, and the reading of before.
        ("GPL-2.0 WITH Classpath-exception-2.0 or later", []),
        ("GPL-2.0 WITH Classpath-exception-2.0  or later", []),
    ],
)
def test_a_grant_beside_an_exception_has_its_step(
    value: str, steps: list[tuple[str, str, str]]
) -> None:
    result = resolve(value, source="packaged")
    assert result["expression"] == "GPL-2.0-or-later WITH Classpath-exception-2.0"
    assert _steps(value) == steps


def test_the_step_of_with_and_the_step_of_the_grant_are_two() -> None:
    """Each reader says what it changed: ``WITH`` its own spacing (the whole
    value), the grant the licence it reads."""
    value = "GPL-2.0\u00a0or later\u00a0WITH Classpath-exception-2.0"
    assert _steps(value) == [
        (
            "whitespace",
            value,
            "GPL-2.0\u00a0or later WITH Classpath-exception-2.0",
        ),
        ("whitespace", "GPL-2.0\u00a0or later", "GPL-2.0 or later"),
    ]
