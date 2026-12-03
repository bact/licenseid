# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The readers of names and prose (trove name and path, a name and its short
form, a text's title, another name, a prose form) see each white space
character as U+0020 (roadmap item 85, Pitloom's finding 10): ``Apache
License,\\u00a0Version 2.0`` reads as ``Apache License, Version 2.0`` does,
with a ``whitespace`` step first. A line break inside a value stays refused,
U+001C to U+001F stay control characters, and a URL stays as written."""

# pylint: disable=missing-function-docstring

import warnings

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import

from licenseid import LicenseDatabase, LicenseIdWarning, resolve
from licenseid.detector import LicenseDetector
from licenseid.resolvefirst import is_exact
from licenseid.resolvertypes import Resolution

#: White space that is no U+0020 and no line break.
SPACES = ["\u00a0", "\t", "\u2003", "\u3000", "\u202f", "\u1680"]

#: A value of each reader that U+0020 spaces read, and what it answers.
VALUES = [
    ("Apache License, Version 2.0", "Apache-2.0", "prose_form"),
    ("Apache Software License 2.0", "Apache-2.0", "prose_form"),
    ("The MIT License (MIT)", "MIT", "prose_form"),
    ("ISC License (ISCL)", "ISC", "trove_name"),
    ("License :: OSI Approved :: MIT License", "MIT", "listed_name"),
    (
        "GNU Lesser General Public License v3 or later (LGPLv3+)",
        "LGPL-3.0-or-later",
        "trove_name",
    ),
    ("CC0 1.0 Universal (CC0 1.0) Public Domain Dedication", "CC0-1.0", "trove_name"),
    ("CC0 1.0 Universal", "CC0-1.0", "text_title"),
    ("New BSD", "BSD-3-Clause", "alias_name"),
    # The other readers: a List name, an ID re-spelt, a grant, WITH, a
    # compound, IDs joined by a slash (every reader gives the one step).
    ("MIT License", "MIT", "listed_name"),
    ("The Unlicense", "Unlicense", "listed_name"),
    ("GNU General Public License v2.0 or later", "GPL-2.0-or-later", "listed_name"),
    ("GPLv2 only", "GPL-2.0-only", "version_spelling"),
    ("GPL-2.0 or later", "GPL-2.0-or-later", "stated_qualifier"),
    ("Apache-2.0 WITH LLVM-exception", "Apache-2.0 WITH LLVM-exception", "exact"),
    ("MIT OR ISC", "ISC OR MIT", "lexical"),
    ("MIT / ISC", "ISC OR MIT", "separator"),
]


def _kinds(got: Resolution) -> list[str]:
    return [s["kind"] for s in got["steps"]]


@pytest.mark.parametrize("space", SPACES)
@pytest.mark.parametrize(("value", "expression", "category"), VALUES)
def test_a_name_reads_with_any_white_space(
    corpus_db: LicenseDatabase, space: str, value: str, expression: str, category: str
) -> None:
    """One ``whitespace`` step first; the trust and ``exact`` of the value
    with spaces. The category too, but a value written as listed
    (``exact``) is ``lexical`` once a character was spaced."""
    plain = resolve(value, corpus_db)
    assert (plain["expression"], plain["category"]) == (expression, category)
    assert "whitespace" not in _kinds(plain)
    spaced = value.replace(" ", space)
    got = resolve(spaced, corpus_db)
    assert (got["expression"], got["category"], got["trust"], is_exact(got)) == (
        expression,
        "lexical" if category == "exact" else category,
        plain["trust"],
        is_exact(plain),
    )
    assert _kinds(got) == ["whitespace", *_kinds(plain)]
    first = got["steps"][0]
    assert (first["from"], first["to"]) == (spaced, value)
    # The value carries the step, not its operands.
    assert all(
        "whitespace" not in [s["kind"] for s in op["steps"]] for op in got["operands"]
    )
    assert [op["text"] for op in got["operands"]] == [
        spaced[op["span"][0] : op["span"][1]] for op in got["operands"]
    ]


#: Runs of white space with a character that is no U+0020.
RUNS = [" \u00a0", "\u00a0\u00a0", "\t\t", "\u00a0\t", "\u3000 "]


@pytest.mark.parametrize("run", RUNS, ids=repr)
@pytest.mark.parametrize("value", [value for value, _, _ in VALUES])
def test_a_run_gives_one_step(corpus_db: LicenseDatabase, value: str, run: str) -> None:
    """The step of a run a reader sees (around an operator, ``WITH``) is the
    one step, not a second (roadmap item 85)."""
    spaced = resolve(value.replace(" ", " " * len(run)), corpus_db)
    got = resolve(value.replace(" ", run), corpus_db)
    if got["expression"] is None:
        assert spaced["expression"] is None
        return
    assert _kinds(got).count("whitespace") == 1
    assert [k for k in _kinds(got) if k != "whitespace"] == [
        k for k in _kinds(spaced) if k != "whitespace"
    ]
    assert (got["expression"], got["trust"], is_exact(got)) == (
        spaced["expression"],
        spaced["trust"],
        is_exact(spaced),
    )


@pytest.mark.parametrize(
    "value",
    ["MIT\u00a0\u00a0OR ISC", "MIT\u00a0\tOR\u3000 ISC", "MIT \u00a0OR ISC"],
    ids=repr,
)
def test_the_step_of_a_run_ends_where_the_next_step_starts(
    corpus_db: LicenseDatabase, value: str
) -> None:
    """The one step ends at the value a run of U+0020 ends at, which the
    next step starts from: ``MIT  OR ISC`` was its end, a gap in the steps."""
    steps = resolve(value, corpus_db)["steps"]
    assert [(s["kind"], s["from"], s["to"]) for s in steps] == [
        ("whitespace", value, "MIT OR ISC"),
        ("reorder", "MIT OR ISC", "ISC OR MIT"),
    ]


def test_the_step_of_runs_in_a_leaf_and_a_compound_ends_at_both_read(
    corpus_db: LicenseDatabase,
) -> None:
    """A run around ``WITH`` and one around ``AND``: the one step ends where
    the leaf's and the compound's steps ended."""
    run = "\u00a0\u00a0"
    value = run.join(["MIT", "AND", "GPL-2.0-only", "WITH", "GCC-exception-2.0"])
    steps = resolve(value, corpus_db)["steps"]
    assert [(s["kind"], s["from"], s["to"]) for s in steps] == [
        ("whitespace", value, "MIT AND GPL-2.0-only WITH GCC-exception-2.0")
    ]


def test_the_step_of_runs_is_never_half_read(corpus_db: LicenseDatabase) -> None:
    """One leaf's run is read after its ``with`` is rewritten, the other's
    is not: the step ends at the value with its runs, not with one of two
    read, a value no reader saw."""
    first = "LGPL-2.0-only\u00a0\u00a0with\u00a0\u00a0GCC-exception-2.0"
    value = first + " OR GPL-2.0-only  WITH  GCC-exception-2.0"
    steps = resolve(value, corpus_db)["steps"]
    plain = value.replace("\u00a0", " ")
    assert (steps[0]["kind"], steps[0]["to"]) == ("whitespace", plain)


def test_the_step_of_one_character_ends_at_the_value_with_a_space(
    corpus_db: LicenseDatabase,
) -> None:
    """No run: the step ends at the value with a U+0020 in that place."""
    steps = resolve("The\u00a0Unlicense", corpus_db)["steps"]
    assert (steps[0]["kind"], steps[0]["to"]) == ("whitespace", "The Unlicense")


@pytest.mark.parametrize("value", [value for value, _, _ in VALUES])
def test_a_run_reads_as_a_run_of_spaces(corpus_db: LicenseDatabase, value: str) -> None:
    """A run is not made one space: what two U+0020 read, it reads."""
    doubled = resolve(value.replace(" ", "  "), corpus_db)
    got = resolve(value.replace(" ", " \u00a0"), corpus_db)
    assert (got["expression"], got["category"]) == (
        doubled["expression"],
        doubled["category"],
    )


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        # A line break inside a value: refused before any reader.
        ("Apache License,\nVersion 2.0", "line break: U+000A"),
        ("Apache License,\u2028Version 2.0", "line break: U+2028"),
        ("Apache License,\x85Version 2.0", "line break: U+0085"),
        # An information separator is a control character, not a space.
        ("Apache License,\x1fVersion 2.0", "control or format character: U+001F"),
        ("Apache License,\x1cVersion 2.0", "control or format character: U+001C"),
        # A URL holds no white space: refused, as with U+0020.
        ("https://spdx.org/licenses/MIT\u00a0License", None),
        ("spdx.org/licenses/MIT\u00a0License", None),
        ("https://opensource.org/licenses/MIT\u00a0x", None),
        # Words that name nothing with U+0020 name nothing.
        ("Apache\u00a0Licence\u00a0Foo", None),
    ],
)
def test_what_stays_refused(
    corpus_db: LicenseDatabase, value: str, reason: str | None
) -> None:
    got = resolve(value, corpus_db)
    assert got["expression"] is None
    assert got["reason"] == reason or (reason is None and got["reason"])
    assert resolve(value.replace("\u00a0", " "), corpus_db)["expression"] is None


def test_the_two_line_title_takes_no_whitespace_step(
    corpus_db: LicenseDatabase,
) -> None:
    """The one value of two lines ``resolve()`` reads: a line break is not
    read as a space (``exprtokens.PLAIN_SPACES``); the title reader reads
    the lines of a text."""
    got = resolve("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007", corpus_db)
    assert (got["expression"], _kinds(got)) == ("GPL-3.0", ["text_title"])


@pytest.mark.parametrize("space", ["\u00a0", "\t", "\u3000"])
@pytest.mark.parametrize(
    ("value", "exact"),
    [
        ("Apache License, Version 2.0", False),  # a rule read it
        ("MIT License", True),  # a List name: white space cuts nothing
        ("Apache Software License v2", False),
        ("CC0 1.0 Universal (CC0 1.0) Public Domain Dedication", True),
    ],
)
def test_detect_answers_as_with_spaces(
    corpus_db: LicenseDatabase, space: str, value: str, exact: bool
) -> None:
    detector = LicenseDetector(corpus_db.location)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", LicenseIdWarning)
        (plain, *_) = detector.detect(text=value)
        (got, *_) = detector.detect(text=value.replace(" ", space))
    assert (plain["method"], plain["exact"]) == ("name", exact)
    assert (got["expression"], got["method"], got["exact"]) == (
        plain["expression"],
        "name",
        exact,
    )
