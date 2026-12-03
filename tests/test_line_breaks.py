# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A declared value is one line (Pitloom's finding 2, roadmap item 80,
decided 2026-12-02): white space is Unicode's ``White_Space``, a line break
at an end is left off, and one inside is refused, whatever the lines would
read as with a space. The one value of several lines is the title a licence
text gives itself. ``detect()`` reads an input, whose lines are its layout:
its reader (``resolve_with``) keeps reading a line break as a space; a
manifest's field is one declared value, refused as ``resolve()`` refuses it
(``tests/test_manifest_field_one_line.py``)."""

# pylint: disable=missing-function-docstring

import unicodedata

import pytest
from packaged_list import fixture_bundle
from release_fakes import ship

from licenseid import LicenseDatabase, resolve
from licenseid.detector import LicenseDetector
from licenseid.exprtokens import LINE_BREAKS, WHITE_SPACE
from licenseid.listindex import packaged_index
from licenseid.resolver import resolve_with

# Written out, not read from the code: LF, VT, FF, CR, NEL, LS, PS.
BREAKS = ["\n", "\x0b", "\x0c", "\r", "\x85", "\u2028", "\u2029"]
# Some of the others: a tab, a no-break space, an em space, an ideographic one.
SPACES = ["\t", "\u00a0", "\u2003", "\u3000"]


@pytest.fixture(autouse=True)
def packaged(monkeypatch: pytest.MonkeyPatch) -> None:
    ship(monkeypatch, fixture_bundle())


def test_white_space_is_the_property_of_unicode() -> None:
    """The 25 code points of ``White_Space`` (PropList.txt): the separators
    (Zs, Zl, Zp) and the six controls TAB to CR and NEL. Not U+001C to
    U+001F, which ``str.isspace()`` takes too, nor a zero-width space."""
    separators = {
        chr(code)
        for code in range(0x110000)
        if unicodedata.category(chr(code)) in ("Zs", "Zl", "Zp")
    }
    assert set(WHITE_SPACE) == separators | set("\t\n\x0b\x0c\r\x85")
    assert len(WHITE_SPACE) == 25
    assert not set("\x1c\x1d\x1e\x1f\u200b") & set(WHITE_SPACE)


def test_the_line_breaks_are_seven_of_them() -> None:
    assert sorted(LINE_BREAKS) == sorted(BREAKS)
    assert set(LINE_BREAKS) < set(WHITE_SPACE)


@pytest.mark.parametrize("char", BREAKS)
@pytest.mark.parametrize(
    "form",
    [
        "MIT{}OR ISC",
        "MIT OR{}ISC",
        "GPL-2.0{}or later",
        "MIT{}License",
        "Apache{}2.0",
        "MIT{}WITH LLVM-exception",
        "MIT;{}ISC",
        "MIT{}ISC",
        "MIT {} OR ISC",
    ],
)
def test_a_line_break_inside_is_refused(char: str, form: str) -> None:
    value = form.format(char)
    assert resolve(form.format(" "), source="packaged")["category"] != "malformed"
    result = resolve(value, source="packaged")
    assert (result["expression"], result["category"]) == (None, "unresolved")
    assert result["reason"] == f"line break: U+{ord(char):04X}"
    assert (result["steps"], result["operands"], result["candidates"]) == ([], [], [])


def test_the_first_line_break_is_named() -> None:
    result = resolve("MIT\r\nOR\nISC", source="packaged")
    assert result["reason"] == "line break: U+000D"


@pytest.mark.parametrize("char", BREAKS)
@pytest.mark.parametrize("form", ["MIT{}", "{}MIT", "{}MIT OR ISC{}{}"])
def test_a_line_break_at_an_end_is_left_off(char: str, form: str) -> None:
    value = form.format(*[char] * form.count("{}"))
    plain = resolve(form.replace("{}", ""), source="packaged")
    result = resolve(value, source="packaged")
    assert plain["expression"] is not None
    assert result["expression"] == plain["expression"]
    assert result["steps"][0]["kind"] == "trim"


@pytest.mark.parametrize("value", ['"MIT\n"', "(MIT\n)", "(\nMIT OR ISC\n)"])
def test_a_line_break_at_an_end_inside_marks_is_left_off(value: str) -> None:
    """Quote marks and brackets round the whole value: its ends are inside."""
    assert resolve(value, source="packaged")["expression"] is not None


@pytest.mark.parametrize("char", SPACES)
@pytest.mark.parametrize(
    ("form", "expression"),
    [
        ("MIT{}OR ISC", "ISC OR MIT"),
        ("GPL-2.0{}or later", "GPL-2.0-or-later"),
        ("MIT{}License", "MIT"),
    ],
)
def test_other_white_space_inside_reads_as_a_space(
    char: str, form: str, expression: str
) -> None:
    assert resolve(form.format(char), source="packaged")["expression"] == expression


@pytest.mark.parametrize(
    "value",
    [
        "GNU GENERAL PUBLIC LICENSE\n   Version 3, 29 June 2007",
        "GNU GENERAL PUBLIC LICENSE\r\nVersion 3, 29 June 2007",
    ],
)
def test_the_title_of_a_text_may_be_on_two_lines(value: str) -> None:
    result = resolve(value, source="packaged")
    assert (result["expression"], result["category"]) == ("GPL-3.0", "assumed_only")
    assert "text_title" in [s["kind"] for s in result["steps"]]


def test_a_title_is_no_way_past_the_rule() -> None:
    """Only the whole value as a title: a title and more is refused."""
    value = "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\nOR MIT"
    assert resolve(value, source="packaged")["reason"] == "line break: U+000A"


@pytest.mark.parametrize("char", BREAKS)
def test_the_reader_of_detect_reads_a_line_break_as_a_space(char: str) -> None:
    index = packaged_index()
    assert index is not None
    value = f"MIT{char}OR ISC"
    assert resolve_with(index, value)["expression"] == "ISC OR MIT"
    assert resolve_with(index, value, one_line=True)["expression"] is None


@pytest.mark.parametrize("text", ["MIT\nOR ISC", "GPL-2.0\nor later"])
def test_detect_reads_an_input_of_two_lines_as_before(
    bundle_db: LicenseDatabase, text: str
) -> None:
    answered = LicenseDetector(str(bundle_db.db_path)).detect(text=text)
    one_line = resolve(text.replace("\n", " "), db=bundle_db)
    assert answered[0]["expression"] == one_line["expression"]
    # With the fixture's database: never the default one of this machine.
    assert resolve(text, db=bundle_db)["expression"] is None
