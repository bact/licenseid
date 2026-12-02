# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A manifest's ``license`` field holds one declared value, so it is one
line, as ``resolve()`` reads a value (roadmap item 85): a line break inside
it (a JSON or TOML ``\\n``, a ``setup.cfg`` value continued on the next line)
names no licence in ``detect()``, by neither reader of a field. Breaks at its
ends are left off, a licence text's title on two lines is read, a whole
input of two lines keeps its answer, and a licence text in the field is
still matched as text."""

# pylint: disable=missing-function-docstring

import json
import warnings
from pathlib import Path

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import

from licenseid import LicenseDatabase, LicenseIdWarning
from licenseid.detector import LicenseDetector
from licenseid.ruleread import broken_field, declared_values
from licenseid.types import Detection

TWO_LINES = ["MIT\nOR ISC", "MIT\r\nOR ISC", "MIT \n OR ISC", "MIT\u2028OR ISC"]
TITLE = "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007"


def _manifest(kind: str, value: str) -> tuple[str, str]:
    """The file name and text of a manifest of *kind* whose field is *value*
    (a JSON string is a TOML basic string too)."""
    quoted = json.dumps(value)
    if kind == "package-json":
        return "package.json", json.dumps({"name": "x", "license": value})
    if kind == "setup-cfg":
        lines = value.split("\n")
        return "setup.cfg", "[metadata]\nname = x\nlicense = " + "\n    ".join(lines)
    table = {"cargo": "package", "pyproject": "project", "poetry": "tool.poetry"}
    name = "Cargo.toml" if kind == "cargo" else "pyproject.toml"
    return name, f'[{table[kind]}]\nname = "x"\nlicense = {quoted}\n'


KINDS = ["package-json", "cargo", "pyproject", "poetry", "setup-cfg"]


def _detect(
    db: LicenseDatabase, text: str | None = None, file_path: str | None = None
) -> list[Detection]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", LicenseIdWarning)
        return LicenseDetector(db.location).detect(text, file_path=file_path)


def _top(found: list[Detection]) -> tuple[object, ...] | None:
    return (
        (found[0]["expression"], found[0]["method"], found[0]["exact"])
        if found
        else None
    )


@pytest.mark.parametrize("value", TWO_LINES, ids=repr)
@pytest.mark.parametrize("kind", KINDS)
def test_a_field_of_two_lines_names_no_licence(
    corpus_db: LicenseDatabase, tmp_path: Path, kind: str, value: str
) -> None:
    if kind == "setup-cfg" and "\n" not in value:
        pytest.skip("a setup.cfg value is continued by a line feed")
    name, text = _manifest(kind, value)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    assert _detect(corpus_db, file_path=str(path)) == []
    # The same field on one line is read.
    path.write_text(_manifest(kind, "MIT OR ISC")[1], encoding="utf-8")
    assert _top(_detect(corpus_db, file_path=str(path))) == (
        "ISC OR MIT",
        "field",
        True,
    )


@pytest.mark.parametrize("kind", ["package-json", "pyproject", "setup-cfg"])
def test_a_field_of_two_lines_with_no_file_name_names_no_licence(
    corpus_db: LicenseDatabase, kind: str
) -> None:
    """The JSON, TOML and INI an input with no extension is tried as."""
    assert _detect(corpus_db, text=_manifest(kind, "MIT\nOR ISC")[1]) == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("\nMIT OR ISC\n", ("ISC OR MIT", "field", True)),  # breaks at the ends
        (" MIT OR ISC\r\n", ("ISC OR MIT", "field", True)),
        (TITLE, ("GPL-3.0", "field", True)),  # a text's title on two lines
    ],
    ids=repr,
)
@pytest.mark.parametrize("kind", ["package-json", "cargo"])
def test_a_field_of_one_line_is_read_as_before(
    corpus_db: LicenseDatabase,
    tmp_path: Path,
    kind: str,
    value: str,
    expected: tuple[object, ...],
) -> None:
    name, text = _manifest(kind, value)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    assert _top(_detect(corpus_db, file_path=str(path))) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [("MIT\nOR ISC", ("ISC OR MIT", "id", True)), (TITLE, ("GPL-3.0", "name", True))],
    ids=repr,
)
def test_a_whole_input_of_two_lines_keeps_its_answer(
    corpus_db: LicenseDatabase, text: str, expected: tuple[object, ...]
) -> None:
    """Its lines are its layout: no field, no one-line rule."""
    assert _top(_detect(corpus_db, text=text)) == expected


@pytest.mark.parametrize(
    ("value", "broken"),
    [
        ("MIT\nOR ISC", True),
        ("MIT\u2029OR ISC", True),
        ("Apache License,\nVersion 2.0", True),
        ("MIT OR ISC", False),
        ("\nMIT\n", False),
        ("MIT\tOR\u00a0ISC", False),  # white space, no break
        (TITLE, False),
        ("MIT\x1fOR ISC", False),  # no line break: U+001F is a control character
        # A break is the fact, whatever else resolve() would refuse first.
        ("MIT\x1c\nOR ISC", True),
        ("MIT\n" + " " * 2100 + "OR ISC", True),
        ('"MIT\nOR ISC"', True),  # inside quote marks
        ('"MIT OR ISC\n"', False),  # at the end inside quote marks
        # Whatever its length: 29, 30 and 31 words, a licence text.
        ("x\n" * 28 + "x", True),
        ("x\n" * 29 + "x", True),
        ("x\n" * 30 + "x", True),
        ("x\n" * 2001, True),
    ],
    ids=lambda value: repr(value)[:30],
)
def test_broken_field(corpus_db: LicenseDatabase, value: str, broken: bool) -> None:
    assert broken_field(corpus_db, value) is broken


#: Manifests whose field of two lines comes before or beside another field.
BESIDE = {
    "control-first": ("package.json", json.dumps({"license": "MIT\x1c\nOR ISC"})),
    "long-white-space": (
        "package.json",
        json.dumps({"license": "MIT\n" + " " * 2100 + "OR ISC"}),
    ),
    "poetry-after": (
        "pyproject.toml",
        (
            '[project]\nname = "x"\nlicense = "MIT\\nOR ISC"\n'
            '[tool.poetry]\nname = "x"\nlicense = "Apache-2.0"\n'
        ),
    ),
    "licenses-beside": (
        "package.json",
        json.dumps({"license": "MIT\nOR ISC", "licenses": [{"type": "Apache-2.0"}]}),
    ),
    "large": (
        "package.json",
        json.dumps(
            {"name": "x", "description": "word " * 40, "license": "MIT\nOR ISC"}
        ),
    ),
}


@pytest.mark.parametrize("case", BESIDE)
def test_a_broken_field_ends_the_fields_of_its_file(
    corpus_db: LicenseDatabase, tmp_path: Path, case: str
) -> None:
    """No later field answers, no loose ``License:`` reader, no text match."""
    name, text = BESIDE[case]
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    assert _detect(corpus_db, file_path=str(path)) == []


@pytest.mark.parametrize(
    ("groups", "values"),
    [
        ([["MIT"], ["ISC"]], ["MIT", "ISC"]),
        ([["MIT", "MIT\nOR ISC"]], []),
        ([["MIT"], ["MIT\nOR ISC"]], []),
        ([[]], []),
    ],
)
def test_declared_values(
    corpus_db: LicenseDatabase, groups: list[list[str]], values: list[str]
) -> None:
    assert declared_values(corpus_db, groups) == values


#: Sixteen List IDs joined by OR: 31 words.
SIXTEEN = [
    "MIT",
    "ISC",
    "Apache-2.0",
    "0BSD",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "Zlib",
    "Unlicense",
    "MPL-2.0",
    "EPL-2.0",
    "GPL-3.0-only",
    "LGPL-2.1-only",
    "AGPL-3.0-only",
    "BSL-1.0",
    "CC0-1.0",
    "Artistic-2.0",
]


@pytest.mark.parametrize("count", [15, 16])
def test_a_long_field_of_two_lines_names_no_licence(
    corpus_db: LicenseDatabase, tmp_path: Path, count: int
) -> None:
    """29 and 31 words: the length of the value does not matter."""
    value = " OR ".join(SIXTEEN[:count])
    path = tmp_path / "package.json"
    path.write_text(json.dumps({"license": value}), encoding="utf-8")
    top = _top(_detect(corpus_db, file_path=str(path)))
    assert top is not None
    assert top[1:] == ("field", True)
    broken = value.replace(" OR ISC", "\nOR ISC", 1)
    assert len(broken.split()) == 2 * count - 1
    path.write_text(json.dumps({"license": broken}), encoding="utf-8")
    assert _detect(corpus_db, file_path=str(path)) == []


def test_a_licence_text_in_a_field_is_matched_as_text(
    corpus_db: LicenseDatabase, tmp_path: Path
) -> None:
    fixture = Path(__file__).parent / "fixtures" / "license-text-long" / "MIT.json"
    text = json.loads(fixture.read_text(encoding="utf-8"))["license_text"]
    path = tmp_path / "package.json"
    path.write_text(json.dumps({"name": "x", "license": text}), encoding="utf-8")
    (top, *_) = _detect(corpus_db, file_path=str(path))
    assert (top["expression"], top["method"]) == ("MIT", "text")
