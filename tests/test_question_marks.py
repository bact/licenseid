# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A question mark after a licence says that its author is not sure
(``MIT?``): no channel answers, as ``resolve()`` gives no expression. A mark
with no such meaning after a tag (``MIT...``) does not take its answer."""

# pylint: disable=missing-function-docstring

import json
import time

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from timing import slack

from licenseid import LicenseDatabase, resolve
from licenseid.detector import LicenseDetector
from licenseid.questions import before_questions, questioned, without_questions
from licenseid.ruleread import asks, doubted
from licenseid.shorttext import asks_about, match_name_tier

PROSE = (
    "A tool that reads files and prints them. It has many options for use, and"
    " it can be run from the shell on any system that you may have at hand.\n"
)
CHANNELS = {
    "whole": "{}",
    "tag": "// SPDX-License-Identifier: {}\n",
    "comment": "/* SPDX-License-Identifier: {} */\n",
    "tag in text": "SPDX-License-Identifier: {}\n\n" + PROSE,
    "json": '{{"name": "x", "license": {}}}',
    "toml": '[project]\nname = "x"\nlicense = "{}"\n',
    "field": "License: {}\n",
    "field in text": "License: {}\n\n" + PROSE,
    "short text": "License: {}\n\nA tool that reads files and prints them, and more.\n",
    "heading": "# Foo\n\n" + PROSE + "\n## License\n\n{}\n",
    "sentence": PROSE + "\nLicensed under the {}\n",
}
VALUES = [
    "MIT",
    "(MIT)",
    "MIT License",
    "MIT No Attribution",
    "GPL-2.0",
    "GPL-2.0+",
    "GPL-2.0 or later",
    "(GPL-2.0 or later)",
    "GPL-2.0 only",
    "MIT OR ISC",
    "GPL-2.0-only WITH Classpath-exception-2.0",
    "LicenseRef-foo",
]
MARKS = ["?", " ?", " (?)", "(?)", " [?]", "\uff1f", "??", "?!", " !?"]


def _answer(db: LicenseDatabase, channel: str, value: str) -> str | None:
    shown = json.dumps(value) if channel == "json" else value
    text = CHANNELS[channel].format(shown)
    found = LicenseDetector(db.location).detect(text=text)
    return found[0]["expression"] if found and found[0]["score"] >= 0.85 else None


# A short input that no reader answers says why: "too few words for text".
@pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")
@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("value", VALUES)
def test_a_questioned_licence_is_no_answer(
    bundle_db: LicenseDatabase, channel: str, value: str
) -> None:
    for mark in MARKS:
        assert resolve(value + mark, db=bundle_db)["expression"] is None
        assert _answer(bundle_db, channel, value + mark) is None, mark


@pytest.mark.parametrize("channel", ["tag", "comment", "tag in text"])
@pytest.mark.parametrize(
    "end",
    ["", "...", "*", " -", " !", " -->", " ?>", "?>", " ??>", " # why not BSD?"],
)
def test_another_mark_keeps_the_answer_of_a_tag(
    bundle_db: LicenseDatabase, channel: str, end: str
) -> None:
    assert _answer(bundle_db, channel, "MIT" + end) == "MIT"


@pytest.mark.parametrize(
    "text",
    [
        "<?php\n// License: MIT\n",
        "<? // License: MIT\n",
        "<?xml version='1.0'?>\n<!-- License: MIT -->\n",
        "License: MIT\nhttps://example.org/?id=1\n",
    ],
)
def test_a_question_mark_of_code_asks_nothing(
    bundle_db: LicenseDatabase, text: str
) -> None:
    found = LicenseDetector(bundle_db.location).detect(text=text)
    assert [match["expression"] for match in found[:1]] == ["MIT"]


def test_a_second_tag_still_answers(bundle_db: LicenseDatabase) -> None:
    text = "SPDX-License-Identifier: MIT?\nSPDX-License-Identifier: ISC\n"
    found = LicenseDetector(bundle_db.location).detect(text=text)
    assert [match["expression"] for match in found] == ["ISC"]


@pytest.mark.parametrize(
    ("text", "asked"),
    [
        ("MIT?", True),
        ("MIT (?)", True),
        ("MIT\uff1f", True),
        ("MIT ?!", True),
        ("MIT", False),
        ("MIT ?>", False),
        ("MIT ??>", False),
        ("<?php MIT", False),
        ("MIT /?id=1", False),
    ],
)
def test_which_marks_ask(text: str, asked: bool) -> None:
    assert any(before_questions(text)) is asked


@pytest.mark.parametrize(
    ("after", "asked"),
    [
        ("?", True),
        (' ") ?', True),
        (" only?", True),
        (" only license?", True),
        (" License (?)", True),
        (" (MIT)?", True),
        (" ? */", True),
        (" ? 2020", False),
        ("?>", False),
        (" onlys?", False),
        (", why?", False),
        ("\n?", False),
    ],
)
def test_questioned_reads_right_after_the_licence(after: str, asked: bool) -> None:
    assert questioned("x MIT" + after, 5) is asked


@pytest.mark.parametrize(
    ("value", "asked"),
    [
        ("(MIT) (?)", True),
        ("MIT? OR ISC", True),
        ("GNU General Public License v2.0 or later?", True),
        ("MIT # need zlib?", False),
        ("? MIT", False),
        ("https://opensource.org/licenses/MIT?", False),
    ],
)
def test_a_tag_asks_about_its_own_licence(
    bundle_db: LicenseDatabase, value: str, asked: bool
) -> None:
    assert asks(bundle_db, value) is asked


@pytest.mark.parametrize(
    ("text", "about"),
    [
        ("Is it GPL-2.0 or later?", {"GPL-2.0"}),
        ("a b GNU General Public License v2.0 or later?", {"GPL-2.0"}),
        ("License\n=======\n\nMIT License (?)", {"MIT"}),
        ("MIT License. Any questions?", set()),
        ("MIT License\n?", set()),
        ("MIT or zlib?", {"MIT", "Zlib"}),
    ],
)
def test_a_short_value_doubts_what_its_question_names(
    bundle_db: LicenseDatabase, text: str, about: set[str]
) -> None:
    assert doubted(bundle_db, text) == about


def test_another_licence_stated_leaves_the_doubt(bundle_db: LicenseDatabase) -> None:
    text = "MIT License? It is under the ISC License."
    (mit, *_) = match_name_tier(bundle_db, "mit license").found
    (isc, *_) = match_name_tier(bundle_db, "isc license").found
    assert asks_about(bundle_db, text, [mit])
    assert not asks_about(bundle_db, text, [isc])
    assert asks_about(bundle_db, "MIT License? MTI License.", [mit])  # near, no name
    assert not asks_about(bundle_db, text, [])


@pytest.mark.parametrize(
    ("text", "left"),
    [
        ("Is it MIT? Yes. MIT.", "Yes.\nMIT."),
        ("**MIT?** ISC\nMIT (?) 2020", "ISC\n2020"),
        ("A ?> b!\r\nMIT (?)", "A ?> b!"),
        ("MIT?", ""),
    ],
)
def test_the_sentences_that_ask_nothing(text: str, left: str) -> None:
    assert without_questions(text) == left


@pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")
@pytest.mark.parametrize(
    "text",
    [
        "MIT License? See https://example.org/MIT for more.",
        "The MIT License? The BSD license?",
        "Is it the MIT License? It is not the MIT License.",
        "Licence : MIT ?\nAuthor: Mit Shah",
    ],
)
def test_a_doubted_licence_that_no_sentence_states(
    bundle_db: LicenseDatabase, text: str
) -> None:
    found = LicenseDetector(bundle_db.location).detect(text=text)
    assert [match["expression"] for match in found[:1]] == []


@pytest.mark.parametrize(
    "name",
    [
        "Creative Commons Attribution Non Commercial Share Alike 3.0 Unported",
        "Creative Commons Attribution Share Alike 2.0 Generic",
    ],
)
def test_a_doubted_name_gives_no_guess_at_another_licence(
    bundle_db: LicenseDatabase, name: str
) -> None:
    detector = LicenseDetector(bundle_db.location)
    assert detector.detect(f"Is it {name}!")
    assert detector.detect(f"Is it {name}?") == []


@pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")
@pytest.mark.parametrize(
    "text",
    [
        "License? MIT",
        "What license? MIT License",
        "MIT License. Questions?",
        "License: MIT # why not BSD?",
        "MIT License\nCopyright ? 2020 Foo",
        "MIT License\n? 2020 Foo",
        "MIT License ? 2020 Foo",
        "License: MIT ? see LICENSE file",
        "SPDX-License-Identifier: MIT ? 2020 Foo",
        "MIT License. Why not GPL-3.0?",
        "MIT License. Need zlib?",
        "A small tool that reads files. Released under the MIT License. Need zlib?",
        "// SPDX-License-Identifier: MIT - Need zlib?",
        '{"license": "https://opensource.org/licenses/MIT?"}',
        "MIT License\nCopyright (c) 20?? Foo",
        "License: MIT\nWhat?",
        "MIT License (https://x.org/?)",
        # Its own licence too, where another sentence states it.
        "## Why MIT?\n\nBecause it is short. Licensed under the MIT License.",
        "It is licensed under the MIT License. Why MIT? It is simple.",
        "**Is it MIT?** Yes, it is licensed under the MIT License.",
        "License: MIT\n\nWhy MIT? It is simple.",
    ],
)
def test_a_question_about_something_else_keeps_the_answer(
    bundle_db: LicenseDatabase, text: str
) -> None:
    """No real text of 19,533 asks about its licence; some ask beside it."""
    found = LicenseDetector(bundle_db.location).detect(text=text)
    assert [match["expression"] for match in found[:1]] == ["MIT"]


@pytest.mark.parametrize(
    ("kind", "answers"), [("MIT?", []), ("The MIT License. Questions?", ["MIT"])]
)
def test_an_npm_type_with_a_question_mark_hides_its_url(
    bundle_db: LicenseDatabase, kind: str, answers: list[str]
) -> None:
    licence = {"type": kind, "url": "https://opensource.org/licenses/MIT"}
    text = json.dumps({"name": "x", "license": licence})
    found = LicenseDetector(bundle_db.location).detect(text=text)
    assert [match["expression"] for match in found[:1]] == answers


def test_a_long_run_of_marks_is_read_once(bundle_db: LicenseDatabase) -> None:
    start = time.monotonic()
    assert not doubted(bundle_db, "a b c d e f g h " + "?." * 20_000)
    assert asks(bundle_db, "MIT" + " ?" * 50_000 + " x")
    assert not any(before_questions("MIT" + "?" * 200_000 + ">"))
    assert not questioned("MIT" + " (" * 200_000, 3)
    assert not without_questions("?)" * 100_000 + "?" * 100_000)
    assert time.monotonic() - start < slack(1.0)
