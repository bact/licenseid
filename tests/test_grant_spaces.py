# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A white space character that is no U+0020, in a value with an "or later"
grant, is named by a ``whitespace`` step (Pitloom's finding 10, roadmap item
80): the grant is read as an expansion, so no step said the character was
changed, where ``MIT\\u00a0OR ISC`` had one. Since roadmap item 85 the
value carries one such step, whichever reader read it."""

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


def test_a_compound_has_one_step_for_the_value() -> None:
    """One ``whitespace`` step for the whole value, whichever reader read
    each character (roadmap item 85); an operand carries none."""
    value = "GPL-2.0\u00a0or later\u00a0OR MIT"
    result = resolve(value, source="packaged")
    assert result["expression"] == "GPL-2.0-or-later OR MIT"
    assert [(s["kind"], s["from"], s["to"]) for s in result["steps"]] == [
        ("whitespace", value, "GPL-2.0 or later OR MIT"),
    ]
    assert [op["steps"] for op in result["operands"]] == [[], []]
    assert [op["text"] for op in result["operands"]] == ["GPL-2.0\u00a0or later", "MIT"]


@pytest.mark.parametrize(
    "value", ["MIT\u00a0License", "Apache\u00a02.0", "GPL-2.0\u00a0only"]
)
def test_every_reader_gets_the_one_step(value: str) -> None:
    """A reader with a step of its own (``listed_name``, ``separator``) gets
    the step too, first, and its own starts from the spaced value."""
    steps = _steps(value)
    plain = value.replace("\u00a0", " ")
    assert steps[0] == ("whitespace", value, plain)
    assert [kind for kind, _, _ in steps].count("whitespace") == 1
    assert steps[1][1] == plain


@pytest.mark.parametrize(
    ("value", "spaced"),
    [
        # The grant after the exception is the licence's.
        ("GPL-2.0 WITH Classpath-exception-2.0\u00a0or later", True),
        ("GPL-2.0 WITH Classpath-exception-2.0 or\u00a0later", True),
        ("GPL-2.0\u00a0or later WITH Classpath-exception-2.0", True),
        ("GPL-2.0\u00a0or later\u00a0WITH Classpath-exception-2.0", True),
        # As written with spaces: no step, and the reading of before.
        ("GPL-2.0 WITH Classpath-exception-2.0 or later", False),
        ("GPL-2.0 WITH Classpath-exception-2.0  or later", False),
    ],
)
def test_a_grant_beside_an_exception_has_one_step(value: str, spaced: bool) -> None:
    result = resolve(value, source="packaged")
    assert result["expression"] == "GPL-2.0-or-later WITH Classpath-exception-2.0"
    plain = value.replace("\u00a0", " ")
    assert _steps(value) == ([("whitespace", value, plain)] if spaced else [])
