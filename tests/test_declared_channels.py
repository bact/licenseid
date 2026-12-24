# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A declared value follows ``resolve()``'s character rules in every channel
(roadmap item 85): the channel decides where the value starts and ends, and
``resolve()`` how the characters inside it read. One grid holds every
channel to ``resolve()``: each character at each position gives the
expression and ``exact`` that ``resolve()`` gives, or no answer where it
refuses. The cells that differ are listed below as data, each with its
reason; a cell that comes to agree fails too, so the list stays true."""

# pylint: disable=missing-function-docstring

import json
import warnings
from pathlib import Path

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import

from licenseid import LicenseDatabase, LicenseIdWarning, resolve
from licenseid.detector import LicenseDetector
from licenseid.errors import LicenseIdError
from licenseid.resolvefirst import is_exact

CHARS = {
    "nbsp": "\u00a0",
    "tab": "\t",
    "emsp": "\u2003",
    "idsp": "\u3000",
    "fs": "\x1c",
    "us": "\x1f",
    "zwsp": "\u200b",
    "shy": "\u00ad",
    "vt": "\x0b",
    "ls": "\u2028",
}
POSITIONS = {
    "name": "The{c}Unlicense",
    "operands": "MIT OR{c}ISC",
    "grant": "GPL-2.0{c}or later",
    "end": "MIT{c}",
    "plus": "GPL-2.0{c}+",
    "glued": "MIT{c}OR ISC",
    "url": "https://opensource.org/licenses/MIT{c}License",
    "with": "GPL-2.0-only{c}WITH Classpath-exception-2.0",
}
CHANNELS = ["text", "tag", "package-json", "pyproject", "license-id"]

_ONE_ID = "license_id declares one licence, judged by is_simple_expression"
_TEXT = "a whole input resolve() refuses is free text, matched by the tiers"
_LINES = "a whole input of detect() is a text whose lines are its layout"
_TAG_BREAK = "a tag's value ends at CR or LF only: VT and LS stay inside it"
_CONTROL = (
    "a tag or field reads U+001C to U+001F between tokens as white space;"
    " refusing it in a tag needs a rule of its own (roadmap)"
)
_CUT = (
    "a tag's expression ends at a character no operator bridges, and the tag"
    " keeps the ID before it; resolve() refuses the value (pre-existing)"
)
_URL = (
    "a tag or field reads each word that is a licence URL as its ID"
    " (urls_as_ids), and a whole input resolve() refuses is free text;"
    " resolve() refuses a URL with a word after it (pre-existing)"
)
_SPACES = ("nbsp", "tab", "emsp", "idsp")
#: (character, position, channel): why that cell differs from resolve().
EXCEPTIONS: dict[tuple[str, str, str], str] = {
    **{
        (char, position, "license-id"): _ONE_ID
        for char in CHARS
        for position in POSITIONS
        # resolve()'s character rules, then the shape (roadmap item 85)
        if position not in ("end", "with") or char in ("zwsp", "shy")
    },
    **{(char, "grant", "text"): _TEXT for char in ("fs", "us")},
    **{
        (char, position, "text"): _LINES
        for char in ("vt", "ls")
        for position in ("name", "operands", "grant", "with")
    },
    **{
        (char, position, "tag"): _TAG_BREAK
        for char in ("vt", "ls")
        for position in ("operands", "grant", "with")
    },
    **{
        (char, position, channel): _CONTROL
        for char in ("fs", "us")
        for position in ("operands", "grant", "with")
        for channel in ("tag", "package-json", "pyproject")
    },
    **{(char, "glued", "tag"): _CUT for char in ("zwsp", "shy")},
    **{(char, "with", "tag"): _CUT for char in ("zwsp", "shy")},
    **{(char, "plus", "tag"): _CUT for char in ("zwsp", "shy")},
    **{
        (char, "glued", channel): _CONTROL
        for char in ("fs", "us")
        for channel in ("tag", "package-json", "pyproject")
    },
    **{(char, "glued", "text"): _LINES for char in ("vt", "ls")},
    **{(char, "glued", "tag"): _TAG_BREAK for char in ("vt", "ls")},
    **{
        (char, "url", channel): _URL
        for char in _SPACES
        for channel in ("text", "tag", "package-json", "pyproject")
    },
    **{
        (char, "url", channel): _URL
        for char in ("fs", "us")
        for channel in ("tag", "package-json", "pyproject")
    },
    **{
        (char, "url", channel): _URL
        for char in ("vt", "ls")
        for channel in ("text", "tag")
    },
}


def _top(found: list[object]) -> tuple[object, object] | None:
    if not found:
        return None
    first = found[0]
    assert isinstance(first, dict)
    return (first["expression"], first["exact"])


def _read(db: LicenseDatabase, tmp_path: Path, channel: str, value: str) -> object:
    detector = LicenseDetector(db.location)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", LicenseIdWarning)
        if channel == "text":
            return _top(list(detector.detect(value)))
        if channel == "tag":
            return _top(list(detector.detect(f"SPDX-License-Identifier: {value}")))
        if channel == "license-id":
            try:
                return _top(list(detector.detect(license_id=value)))
            except LicenseIdError as error:
                return type(error).__name__
        if channel == "package-json":
            path = tmp_path / "package.json"
            path.write_text(json.dumps({"license": value}), encoding="utf-8")
        else:
            path = tmp_path / "pyproject.toml"
            text = f'[project]\nname = "x"\nlicense = {json.dumps(value)}\n'
            path.write_text(text, encoding="utf-8")
        return _top(list(detector.detect(file_path=str(path))))


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("position", POSITIONS)
@pytest.mark.parametrize("char", CHARS)
def test_a_declared_value_reads_as_resolve_reads_it(
    corpus_db: LicenseDatabase, tmp_path: Path, char: str, position: str, channel: str
) -> None:
    value = POSITIONS[position].format(c=CHARS[char])
    resolved = resolve(value, corpus_db)
    want = (
        (resolved["expression"], is_exact(resolved))
        if resolved["expression"] is not None
        else None
    )
    got = _read(corpus_db, tmp_path, channel, value)
    if (char, position, channel) in EXCEPTIONS:
        assert got != want, EXCEPTIONS[char, position, channel]
    else:
        assert got == want
