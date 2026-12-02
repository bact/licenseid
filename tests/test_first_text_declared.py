# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The floor of the first text (``firsttext.with_floor``, roadmap item 82)
beside what the input declares.

Two defects of the first build, found by the review of 0.10.1. The floor set
every licence of the text to one score, so the member a ``License:`` line
declared lost its lead and its twin answered by ID order (``License:
GPL-3.0-or-later``, the GPL text and more: ``GPL-3.0-only``). And "the input
names another licence" read the candidates of the markers only, which a
``License:`` line gives for one List ID or name alone: ``License: Apache
2.0``, the MIT text and more answered ``MIT`` at 1.0.

The texts are those of the long-text database, as in
``test_first_text_floor``; the bare deprecated ID is tried on the made-up
search, since that database has no deprecated row."""
# pylint: disable=missing-function-docstring,redefined-outer-name

from collections.abc import Generator
from typing import Any

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from long_text_db import DB_PATH, long_text_detector
from template_texts import long_text
from test_first_text_floor import GPL_AND_MORE, SECOND
from texts_db import texts_database

from licenseid import LicenseDatabase, firsttext, textcandidates
from licenseid.cli import cli
from licenseid.detector import LicenseDetector
from licenseid.firsttext import _declares
from licenseid.resolver import resolve_with
from licenseid.retrieval import text_candidates
from licenseid.wholetexts import Found


@pytest.fixture
def db_path() -> Generator[str, None, None]:
    yield from texts_database("test_first_text_declared")


def _row(license_id: str, score: float, **changes: Any) -> Any:
    row = {"license_id": license_id, "method": "text", "exact": False}
    return {**row, "score": score, "similarity": 0.5, "coverage": 2.0, **changes}


def _lifted(
    monkeypatch: pytest.MonkeyPatch,
    db_path: str,
    ranked: list[Any],
    fit: float,
    text: str = "",
) -> list[tuple[str, float]]:
    """The IDs and scores ``with_floor`` gives *ranked* when the search
    finds the GPL text first, fitting at *fit*, in an input written
    *text*."""
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", fit)
    monkeypatch.setattr(textcandidates, "found_texts", lambda *_: found)
    detector = LicenseDetector(db_path)
    stated = firsttext.Stated((), text)
    with detector.db.reading():
        texts = text_candidates(detector.db, GPL_AND_MORE, GPL_AND_MORE)
        out = firsttext.with_floor(ranked, texts, detector.markers, False, stated)
    return [(m["license_id"], round(m["score"], 4)) for m in out]


# -- One lift for the licences of the text ---------------------------------------


def test_the_declared_member_of_a_group_stays_first(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """The marker's floor put ``-or-later`` first (0.9419): the lift keeps
    it there. Setting each row to the fit made a tie that the ID settled."""
    ranked = [
        _row("GPL-3.0-or-later", 0.9419),
        _row("GPL-3.0-only", 0.86),
        _row("A-1.0", 0.8),
    ]
    assert _lifted(monkeypatch, db_path, ranked, 1.0) == [
        ("GPL-3.0-or-later", 1.0),
        ("GPL-3.0-only", 0.9181),
        ("A-1.0", 0.8),
    ]


def test_a_bare_deprecated_id_declared_stays_first(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """``License: GPL-3.0``, the text and more: 0.10.0 kept the value as
    written, and so does the floor."""
    ranked = [
        _row("GPL-3.0", 0.9025, is_deprecated=True),
        _row("GPL-3.0-only", 0.6),
        _row("GPL-3.0-or-later", 0.58),
    ]
    assert _lifted(monkeypatch, db_path, ranked, 1.0) == [
        ("GPL-3.0", 1.0),
        ("GPL-3.0-only", 0.6975),
        ("GPL-3.0-or-later", 0.6775),
    ]


def test_equal_scores_stay_equal(monkeypatch: pytest.MonkeyPatch, db_path: str) -> None:
    """Twins nothing tells apart are lifted alike, exactly: the tie-breaker
    still sees its tie."""
    ranked = [_row("GPL-3.0-only", 0.6730), _row("GPL-3.0-or-later", 0.6730)]
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 0.97)
    monkeypatch.setattr(textcandidates, "found_texts", lambda *_: found)
    detector = LicenseDetector(db_path)
    with detector.db.reading():
        texts = text_candidates(detector.db, GPL_AND_MORE, GPL_AND_MORE)
        out = firsttext.with_floor(ranked, texts, detector.markers, False)
    assert [m["score"] for m in out] == [0.97, 0.97]


def test_no_row_is_lifted_above_the_fit(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """A deprecated ID ranks under its twin by its penalty, so it can score
    above the top (0.605 over 0.6) and under the fit: it gets the fit, not
    more."""
    ranked = [
        _row("GPL-3.0-only", 0.6),
        _row("GPL-3.0", 0.605, is_deprecated=True),
    ]
    assert _lifted(monkeypatch, db_path, ranked, 0.96) == [
        ("GPL-3.0-only", 0.96),
        ("GPL-3.0", 0.96),
    ]


@pytest.mark.parametrize(
    ("twin", "field", "lifted"),
    [
        (0.6630, "Licence: GPL-3.0-or-later", True),
        (0.6631, "Licence: GPL-3.0-or-later", False),
        (0.6730, "Licence: GPL-3.0-or-later", False),
        (0.6730, "Licence: GPL-3.0-only", False),
        (0.6730, "", True),
        (0.6630, "Licence: GPL-3.0-only", False),
        (0.6630, "Licence: A-1.0", False),
    ],
    ids=["ahead", "inside", "tied", "tied-twin", "no-field", "twin", "other"],
)
def test_a_field_of_a_licence_that_ties_with_its_twin_gets_no_floor(
    monkeypatch: pytest.MonkeyPatch, db_path: str, twin: float, field: str, lifted: bool
) -> None:
    """Twins closer than 0.01 are settled after the floor (the tie-breaker
    of ``ranking``, the variant), so neither is known to answer: a field
    that names one may be replaced by the other, and gets no floor. From
    a lead of 0.01 the top is the answer, and only a field of it passes."""
    ranked = [_row("GPL-3.0-or-later", 0.6730), _row("GPL-3.0-only", twin)]
    rows = _lifted(monkeypatch, db_path, ranked, 1.0, f"{field}\n{GPL_AND_MORE}")
    assert (rows[0][1] == 1.0) is lifted
    assert lifted or {score for _, score in rows} == {0.6730, twin}


def test_a_tie_with_a_licence_of_another_text_does_not_count(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """Only licences of the first text are settled among themselves."""
    ranked = [_row("GPL-3.0-only", 0.6730), _row("A-1.0", 0.6725)]
    text = f"Licence: GPL-3.0-only\n{GPL_AND_MORE}"
    assert _lifted(monkeypatch, db_path, ranked, 1.0, text) == [
        ("GPL-3.0-only", 1.0),
        ("A-1.0", 0.6725),
    ]


def _answer(lead: str, license_id: str, more: int) -> tuple[Any, ...]:
    text = f"{lead}\n\n{long_text(license_id)}\n\n{SECOND * more}"
    top = long_text_detector().detect(text)[0]
    return top["expression"], top["score"], top["variant_stated"]


@pytest.mark.parametrize(
    ("lead", "license_id", "more", "expected"),
    [
        ("License: GPL-3.0-or-later", "GPL-3.0-only", 12, "GPL-3.0-or-later"),
        ('license = "GPL-3.0-or-later"', "GPL-3.0-only", 12, "GPL-3.0-or-later"),
        ("License: GPL-2.0-or-later", "GPL-2.0-only", 12, "GPL-2.0-or-later"),
        ("License: GFDL-1.3-or-later", "GFDL-1.3-only", 12, "GFDL-1.3-or-later"),
        ("License: GPL-3.0-only", "GPL-3.0-only", 12, "GPL-3.0-only"),
    ],
    ids=["gpl-3", "toml", "gpl-2", "gfdl", "only"],
)
def test_a_declared_member_answers_with_the_floor(
    lead: str, license_id: str, more: int, expected: str, given: GivenWarnings
) -> None:
    """The member the line declares, stated, at the fit, and no warning of
    a guess: before, ``GPL-3.0-only`` and ``GFDL-1.3-invariants-only`` at
    1.0 with ``variant not stated``."""
    assert _answer(lead, license_id, more) == (expected, 1.0, True)
    assert not given.take()


@pytest.mark.parametrize(
    ("lead", "floor"),
    [("Licence: GPL-3.0-only", True), ("Licence: GPL-3.0-or-later", False)],
    ids=["the-top", "its-twin"],
)
def test_a_field_of_a_twin_the_markers_do_not_read_gets_no_floor(
    lead: str, floor: bool
) -> None:
    """The markers read no ``Licence:`` (British), so the declared twin is
    not ranked first: the floor would answer ``GPL-3.0-only`` beside a
    declared ``GPL-3.0-or-later``. No floor then, as 0.10.0 gave no answer;
    a field that declares the top itself keeps it."""
    text = f"{lead}\n\n{long_text('GPL-3.0-only')}\n\n{SECOND * 12}"
    top = long_text_detector().detect(text, variant="as-written")[0]
    assert top["expression"] == "GPL-3.0-only"
    assert (top["score"] >= 0.99) is floor and (floor or top["score"] < 0.85)


def test_a_declared_member_of_a_group_without_variants_answers() -> None:
    """``OFL-1.1``, ``OFL-1.1-RFN`` and ``OFL-1.1-no-RFN`` share one text."""
    assert _answer("License: OFL-1.1-RFN", "OFL-1.1", 6)[:2] == ("OFL-1.1-RFN", 1.0)


# -- The licence fields of the input ---------------------------------------------


@pytest.mark.parametrize(
    ("text", "fields"),
    [
        ("License: MIT\n", [("License: MIT", "MIT")]),
        ("Licence : Apache 2.0  \nmore", [("Licence : Apache 2.0  ", "Apache 2.0")]),
        ("license = 'MIT'", [("license = 'MIT'", "'MIT'")]),
        ('"license": "MIT",', [('license": "MIT",', '"MIT",')]),
        (
            "License-Expression: MIT OR ISC\r\nx",
            [("License-Expression: MIT OR ISC", "MIT OR ISC")],
        ),
        (
            "license: MIT, licence: ISC\n",
            [("license: MIT, ", "MIT,"), ("licence: ISC", "ISC")],
        ),
        ("License:\nMIT", [("License:", "")]),
        ("@license MIT\nlicensed: MIT\nLicenses: MIT\nLICENSE.txt: MIT", []),
        ("sublicense: yes\nmy_license = MIT\nLicense:\nMIT\n", [("License:", "")]),
        ("License ======= This project\nLicence\n=======\nLicense == MIT", []),
        ("Lıcense: MIT\nLicenſe: MIT", []),
    ],
    ids=[
        "plain",
        "british",
        "equals",
        "json",
        "expression",
        "two-on-a-line",
        "empty",
        "no-key",
        "a-word",
        "rule",
        "ascii-only",
    ],
)
def test_the_fields_of_a_text(text: str, fields: list[tuple[str, str]]) -> None:
    markers = long_text_detector().markers
    assert list(markers.field_values(text)) == fields


def test_at_most_256_distinct_field_values_are_read() -> None:
    markers = long_text_detector().markers
    text = "\n".join(f"License: X-{i}" for i in range(300)) + "\n" + "License: X-0\n"
    values = [value for _, value in markers.field_values(text * 2)]
    assert len(values) == 256 and values[255] == "X-255"
    assert [v for _, v in markers.field_values("License: MIT\n" * 3)] == ["MIT"]


def _score(text: str) -> float:
    top = long_text_detector().detect(text)[0]
    assert (top["expression"], top["texts"]) == ("MIT", ["MIT"])
    return float(top["score"])


OTHER = [
    "License: Apache 2.0",
    "License: BSD 3-Clause License",
    "License: MIT AND GPL-3.0-only",
    "License: MIT OR Apache-2.0",
    "License: https://www.apache.org/licenses/LICENSE-2.0",
    "License: https://opensource.org/licenses/BSD-3-Clause",
    "Licence: Apache-2.0",
    "License-Expression: Apache-2.0",
    '"license": "Apache-2.0",',
    "License: LicenseRef-Proprietary",
    "License: MIT WITH LLVM-exception",
    "License: Commercial",
    "LICENSE: PROPRIETARY",
    "License :: OSI Approved :: Apache Software License",
    "License: see the file COPYING",
]
SAME = [
    "License: MIT",
    "Licence: MIT",
    "License: MIT License",
    "License-Expression: MIT",
    '"license": "MIT",',
    "License:",
    "License: ------",
]


@pytest.mark.parametrize("lead", OTHER)
@pytest.mark.parametrize("after", [False, True], ids=["before", "after"])
def test_a_field_of_another_licence_gets_no_floor(lead: str, after: bool) -> None:
    """Each line declares something else than the MIT text, or nothing
    ``resolve()`` reads: the text does not answer for the file, wherever the
    line stands. 0.10.0 gave no answer either (about 0.6 here)."""
    mit = long_text("MIT")
    text = f"{mit}\n\n{SECOND}\n\n{lead}\n" if after else f"{lead}\n\n{mit}\n\n{SECOND}"
    assert _score(text) < 0.65


@pytest.mark.parametrize("lead", SAME)
def test_a_field_of_the_same_licence_keeps_the_floor(lead: str) -> None:
    """The text's own licence, or a field with nothing to read."""
    assert _score(f"{lead}\n\n{long_text('MIT')}\n\n{SECOND}") >= 0.99
    assert _score(f"{long_text('MIT')}\n\n{SECOND}\n\n{lead}\n") == 1.0


@pytest.mark.parametrize("lead", ["License:", "License: ------", "LICENSE\n======="])
def test_a_field_with_nothing_to_read_declares_nothing(lead: str) -> None:
    """A heading with a colon or a rule, above a text that has no word
    "license" of its own (the BSD-2-Clause text) to hold such a line."""
    bsd = long_text("BSD-2-Clause")
    assert "licen" not in bsd.lower()
    top = long_text_detector().detect(f"{lead}\n\n{bsd}\n\n{SECOND}")[0]
    assert (top["expression"], top["score"]) == ("BSD-2-Clause", 1.0)


@pytest.mark.parametrize(
    ("operands", "floor"),
    [
        ([], False),
        (["ISC WITH LLVM-exception"], False),
        (["ISC", "MIT"], False),
        (["ISC", None], False),
        (["ISC"], True),
        (["ISC", "isc"], True),
    ],
    ids=["no-operand", "with", "another", "unread", "same", "twice"],
)
def test_each_operand_read_must_be_the_texts_licence_alone(
    monkeypatch: pytest.MonkeyPatch, operands: list[str | None], floor: bool
) -> None:
    """What ``resolve()`` gives, made up: the long-text database has no
    exception to read. Fail closed: no operand, one that was not read, one
    ``WITH`` an exception or one of another text gets no floor."""
    read = {"expression": "x", "operands": [{"expression": o} for o in operands]}
    monkeypatch.setattr(firsttext, "detect_read", lambda *_: read)
    text = f"Licence: something\n\n{long_text('ISC')}\n\n{SECOND}"
    top = long_text_detector().detect(text)[0]
    assert top["expression"] == "ISC"
    assert (top["score"] >= 0.99) is floor and (floor or top["score"] < 0.85)


def test_the_list_name_of_a_deprecated_id_declares_no_licence(
    bundle_db: LicenseDatabase,
) -> None:
    """``resolve()`` reads that name as the deprecated ID (0.10.1); to
    ``detect()`` it is no declared value, in a field beside a text too: no
    floor rests on it, also where the answer is the bare ID
    (``as-written``)."""
    name = "GNU Free Documentation License v1.3"
    assert resolve_with(bundle_db, name)["expression"] == "GFDL-1.3"
    assert not _declares(name, "GFDL-1.3", bundle_db)
    assert _declares("GFDL-1.3", "GFDL-1.3", bundle_db)


def test_a_value_of_30_words_is_text_and_no_declared_value() -> None:
    """As for Tier 0: under 30 words a value is read, and one that names
    nothing gets no floor; from 30 on it is prose after a colon."""
    words = [f"word{i}" for i in range(30)]
    rest = f"{long_text('MIT')}\n\n{SECOND}"
    assert _score(f"License: {' '.join(words[:29])}\n\n{rest}") < 0.65
    assert _score(f"License: {' '.join(words)}\n\n{rest}") == 1.0


@pytest.mark.parametrize("license_id", ["EUPL-1.1", "CC-BY-SA-2.0", "xinetd"])
def test_a_field_the_text_holds_itself_is_no_declaration(license_id: str) -> None:
    """28 List texts have a line that reads as a field (the EUPL's
    ``Licence: this Licence.``): theirs, not the input's. The same text
    under a field of the input gets no floor."""
    text = long_text(license_id)
    fields = list(long_text_detector().markers.field_values(text))
    assert fields and all(value for _, value in fields)
    detector = long_text_detector()
    top = detector.detect(f"{text}\n\n{SECOND * 8}")[0]
    assert (top["expression"], top["score"]) == (license_id, 1.0)
    top = detector.detect(f"License: Commercial\n\n{text}\n\n{SECOND * 8}")[0]
    assert top["expression"] == license_id and top["score"] < 0.85


def test_a_field_of_a_later_text_is_no_declaration() -> None:
    """The xinetd text after the Apache-2.0 text and more: its ``License:
    This software is`` line is its own, and the first text keeps the floor
    (0.9242 without it)."""
    text = f"{long_text('Apache-2.0')}\n\n{SECOND}\n\n{long_text('xinetd')}"
    top = long_text_detector().detect(text)[0]
    assert (top["expression"], top["score"]) == ("Apache-2.0", 1.0)
    assert top["texts"] == ["Apache-2.0", "xinetd"]


def test_the_cli_gives_no_answer_beside_a_field_of_another_licence() -> None:
    """Exit 1 and ``below threshold``, as 0.10.0 gave; ``TEXTS`` still
    names the text."""
    long_text_detector()  # the shared database, built
    text = f"License: Apache 2.0\n\n{long_text('MIT')}\n\n{SECOND}"
    result = CliRunner().invoke(cli, ["--db", DB_PATH, "detect", "--text", text])
    assert result.exit_code == 1
    fields = dict(f.split("=", 1) for f in result.stdout.rstrip("\n").split("\t"))
    assert (fields["EXPRESSION"], fields["REASON"]) == ("", "below threshold")
    assert fields["TEXTS"] == "MIT"
