# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A fragment that the texts of several licences hold word for word gives
no answer (``licenseid.textties``, roadmap items 7 and 72)."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import itertools
import json
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from long_text_db import DB_PATH, long_text_detector

from licenseid.cli import cli
from licenseid.database import text_parts
from licenseid.dbcache import ListTexts
from licenseid.detector import LicenseDetector
from licenseid.textties import noted, tied_with_another

LONG = Path(__file__).parent / "fixtures" / "license-text-long"


def _text(license_id: str) -> str:
    raw = (LONG / f"{license_id}.json").read_text(encoding="utf-8")
    return str(json.loads(raw)["license_text"])


@pytest.fixture(scope="module")
def detector() -> LicenseDetector:
    return long_text_detector()  # every List text: the near neighbours too


def _answers(detector: LicenseDetector, text: str) -> list[str]:
    found = detector.detect(text=text)
    return [r["expression"] for r in found if r["score"] >= 0.85]


@pytest.mark.parametrize(
    ("license_id", "length"),
    [
        ("LGPL-2.1-only", 300),  # the "Yoyodyne" sample LGPL-2.0 shares
        ("AGPL-1.0-only", 400),  # the warranty paragraph of the GPLs
    ],
)
def test_a_tail_another_licence_holds_gives_no_answer(
    detector: LicenseDetector, license_id: str, length: int, given: GivenWarnings
) -> None:
    assert _answers(detector, _text(license_id)[-length:]) == []
    assert given.lines() == ""


def test_a_fragment_of_a_text_another_holds_names_it(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    """The LGPL-3.0 text ends with the whole GPL-3.0 text: its tail is the
    GPL's, which is no tie (``textties._holds``)."""
    assert _answers(detector, _text("LGPL-3.0-only")[-400:])[:1] == ["GPL-3.0-only"]
    assert "variant not stated" in given.lines()


def test_a_tail_only_twins_hold_answers(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    """The ``-only`` and ``-or-later`` forms are one licence: no tie."""
    assert _answers(detector, _text("GPL-2.0-only")[-400:])[:1] == ["GPL-2.0-only"]
    assert "variant not stated" in given.lines()


def test_a_whole_text_with_a_word_changed_answers(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    """LGPL-3.0 holds the GPL's text, yet fits its own text better."""
    words = _text("LGPL-3.0-only").split(" ")
    half = len(words) // 2
    text = " ".join([*words[:half], "widget", *words[half + 1 :]])
    assert _answers(detector, text)[:1] == ["LGPL-3.0-only"]
    assert "variant not stated" in given.lines()


# The header of the Apache-2.0 appendix, without a copyright line: the
# FSL-1.1-ALv2 text holds it word for word.
APACHE_HEADER = """Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License."""
BITTORRENT_HEADER = """The contents of this file are subject to the BitTorrent
Open Source License Version 1.0 (the "License"). You may not copy or use this
file, in either source code or executable form, except in compliance with the
License. You may obtain a copy of the License at
http://www.bittorrent.com/license/. Software distributed under the License is
distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY KIND, either express
or implied. See the License for the specific language governing rights and
limitations under the License."""


@pytest.mark.parametrize("prefix", ["", "# ", "// ", " * "])
def test_a_header_that_names_its_licence_answers(
    detector: LicenseDetector, prefix: str
) -> None:
    for header, license_id, other in (
        (APACHE_HEADER, "Apache-2.0", "FSL-1.1-ALv2"),
        (BITTORRENT_HEADER, "BitTorrent-1.0", "BitTorrent-1.1"),
    ):
        text = "\n".join(prefix + line for line in header.splitlines())
        assert _answers(detector, text)[:2] == [license_id, other]


def test_a_stated_licence_answers_its_part(detector: LicenseDetector) -> None:
    part = _text("OLDAP-2.5")
    part = part[len(part) // 2 :]
    assert _answers(detector, part) == []
    assert _answers(detector, f"License: OLDAP-2.5\n\n{part}")[:1] == ["OLDAP-2.5"]


def _match(license_id: str, **kwargs: Any) -> dict[str, Any]:
    match = {"license_id": license_id, "method": "text", "exact": False}
    return {**match, "score": 1.0, "similarity": 1.0, **kwargs}


@pytest.mark.parametrize(
    ("top", "other", "tied"),
    [
        (_match("GPL-2.0-only"), _match("AGPL-1.0-only"), True),
        # 1e-4 apart is the same fit; more is a nearer one
        (_match("GPL-2.0-only"), _match("AGPL-1.0-only", similarity=0.99995), True),
        (_match("GPL-2.0-only"), _match("AGPL-1.0-only", similarity=0.9998), False),
        (_match("GPL-2.0-only", exact=True), _match("AGPL-1.0-only"), False),
        (_match("GPL-2.0-only", method="name"), _match("AGPL-1.0-only"), False),
        (_match("GPL-2.0-only"), _match("AGPL-1.0-only", method="name"), False),
        # a short input scores under its fit: no answer to refuse
        (_match("GPL-2.0-only", score=0.98), _match("AGPL-1.0-only"), False),
        # the other text holds the top's whole: the fragment is the top's
        (_match("GPL-3.0-only"), _match("LGPL-3.0-only"), False),
        (_match("MPL-1.1"), _match("NPL-1.1"), False),
        # the top's text holds the other's: a tie as any
        (_match("LGPL-3.0-only"), _match("GPL-3.0-only"), True),
        # under the bar of a fit: 0.99
        (
            _match("GPL-2.0-only", similarity=0.989),
            _match("AGPL-1.0-only", similarity=0.989),
            False,
        ),
        (
            _match("GPL-2.0-only", similarity=0.99),
            _match("AGPL-1.0-only", similarity=0.99),
            True,
        ),
        (_match("GPL-2.0-only", similarity=None), _match("AGPL-1.0-only"), False),
        # one licence: its twin, its deprecated ID, a same-text twin
        (_match("GPL-3.0-only"), _match("GPL-3.0-or-later"), False),
        (_match("GPL-3.0-only"), _match("GPL-3.0"), False),
        (_match("GPL-3.0-only"), _match("GPL-3.0+"), False),
        (_match("BSD-2-Clause"), _match("BSD-2-Clause-FreeBSD"), True),
    ],
)
def test_the_tie_rule(
    detector: LicenseDetector, top: dict[str, Any], other: dict[str, Any], tied: bool
) -> None:
    got = tied_with_another([top, other], detector.db)  # type: ignore[list-item]
    assert got is tied


@pytest.mark.parametrize(
    ("marks", "words", "tied"),
    [
        ([], "", True),
        (["BitTorrent-1.0"], "", False),
        (["BitTorrent-1.1"], "", True),  # another is named
        (["BitTorrent-1.0", "BitTorrent-1.1"], "", True),
        (["MIT"], "", True),  # no word of either
        ([], "the bittorrent open source license version 1 0 the", False),
        ([], "the bittorrent open source license v1 0", False),
        ([], "the bittorrent open source license 1 0", False),
        ([], "the bittorrent open source license version 1 01", True),
        ([], "the bittorrent open source license version 1 1 the", True),
        ([], "bittorrent open source license 1 0 or its version 1 1", False),
        (
            [],
            "bittorrent open source license 1 0 bittorrent open source license 1 1",
            True,
        ),
    ],
)
def test_the_input_may_name_the_top(
    detector: LicenseDetector, marks: list[str], words: str, tied: bool
) -> None:
    pair = [_match("BitTorrent-1.0"), _match("BitTorrent-1.1")]
    named = [{"license_id": mark} for mark in marks]
    got = tied_with_another(pair, detector.db, named, words)  # type: ignore[arg-type]
    assert got is tied


def test_a_twin_the_input_names_is_the_licence(detector: LicenseDetector) -> None:
    pair = [_match("GPL-2.0-only"), _match("AGPL-1.0-only")]
    named = [{"license_id": "GPL-2.0-or-later"}]
    assert not tied_with_another(pair, detector.db, named)  # type: ignore[arg-type]


def test_a_same_text_group_is_one_licence(detector: LicenseDetector) -> None:
    """Two IDs of one normalised text never tie (``TextParts.same_text``)."""
    groups = [p.same_text for p in text_parts(detector.db).values() if p.same_text]
    first, second = groups[0][0], groups[0][1]
    pair = [_match(first), _match(second)]
    assert not tied_with_another(pair, detector.db)  # type: ignore[arg-type]


def test_nothing_to_judge(detector: LicenseDetector) -> None:
    assert not tied_with_another([], detector.db)
    alone = [_match("MIT")]
    assert not tied_with_another(alone, detector.db)  # type: ignore[arg-type]


def _record(*args: str) -> tuple[int, dict[str, Any]]:
    result = CliRunner().invoke(cli, ["--db", DB_PATH, "detect", "--json", *args])
    return result.exit_code, json.loads(result.stdout)


def test_the_record_says_several_licences_fit(detector: LicenseDetector) -> None:
    """Not ``no match``: texts were found, but no one of them is it."""
    tail = " ".join(_text("LGPL-2.1-only")[-300:].split())
    assert _answers(detector, tail) == []
    code, record = _record("--text", tail)
    assert (code, record["expression"]) == (1, None)
    assert record["reason"] == "several licenses fit"


def test_a_tie_of_a_dropped_run_is_not_said(detector: LicenseDetector) -> None:
    """An ``update`` landed during the first run: the second one's reason."""
    tail = " ".join(_text("LGPL-2.1-only")[-300:].split())
    stamps = itertools.count()
    runs: list[int] = []
    real = LicenseDetector._match_target  # pylint: disable=protected-access

    def match(self: LicenseDetector, text: str, *rest: Any) -> Any:
        runs.append(1)
        return real(self, text if len(runs) == 1 else "", *rest)

    with (
        mock.patch.object(ListTexts, "stamp", lambda _: str(next(stamps))),
        mock.patch.object(LicenseDetector, "_match_target", match),
        noted() as ties,
    ):
        assert _answers(detector, tail) == []
    assert (len(runs), ties) == (2, [])


def test_a_tie_of_one_call_is_not_said_of_the_next(detector: LicenseDetector) -> None:
    tail = " ".join(_text("LGPL-2.1-only")[-300:].split())
    with noted() as ties:
        assert _answers(detector, tail) == []
        assert len(ties) == 1
    assert _answers(detector, tail) == []  # outside the block: noted nowhere
    assert len(ties) == 1
    with noted() as ties:
        assert _answers(detector, _text("MIT")) != []
    assert not ties
    gibberish = " ".join(f"zqx{n}vk" for n in range(15))
    assert _record("--text", gibberish)[1]["reason"] == "no match"
