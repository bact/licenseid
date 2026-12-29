# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice of licences in the header of a source file with its code after it
(roadmap item 91, ``licenseid.choicecode``)."""
# pylint: disable=missing-function-docstring

import time

import pytest
from template_texts import template_texts_db
from timing import slack

from licenseid.choicecode import opening_comments
from licenseid.choicelines import MARKS
from licenseid.detector import LicenseDetector

CHOICE = "Dual licensed under the MIT or ISC licenses."
JS = "(function () {\n  var out = [];\n  return out.join('&');\n})();\n"
PY = "import os\n\n\ndef walk(path):\n    return os.listdir(path)\n"
HEADER = f"/*!\n * Foo v1.2\n * Copyright 2013, Ludo Boom\n *\n * {CHOICE}\n */\n"


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    ids = ("ISC", "MIT", "Apache-2.0")
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("c"), ids)))


def _answer(detector: LicenseDetector, text: str) -> str:
    return "".join(r["expression"] for r in detector.detect(text=text)[:1])


@pytest.mark.parametrize("times", [1, 20], ids=["short", "long"])
@pytest.mark.parametrize(
    ("header", "code"),
    [
        (HEADER, JS),
        (f"// {CHOICE}\n", JS),
        (f"# Copyright 2013 Ludo Boom\n#\n# {CHOICE}\n", PY),
        (f"#!/usr/bin/env python\n# coding: utf-8\n# {CHOICE}\n#\n", PY),
        (f'"""{CHOICE}"""\n', PY),
        (f"-- Foo\n--\n-- {CHOICE}\n", "SELECT walk FROM paths;\n"),
        (f"; {CHOICE}\n", "(defun walk (path) (list path))\n"),
        (f"% {CHOICE}\n", "function y = walk(x)\n"),
        (f"<!-- {CHOICE} -->\n", "<ul><li>walk</li></ul>\n"),
        (f"<?php\n{HEADER}", "function walk() { return 1; }\n"),
        (f"#ifndef FOO_H\n#define FOO_H\n{HEADER}", "int walk(int path);\n"),
        (f"/* eslint-env browser */\n{HEADER}", JS),
        (HEADER, "import zlib\nloop = zlib.compress\n"),  # words of code, no IDs
        (f"# {CHOICE} See\n# the LICENSE file in the root of this repository.\n", PY),
        (f"{HEADER}\n/** Joins the parts of a path. */\n", JS),
    ],
)
def test_code_after_the_header_hides_no_choice(
    detector: LicenseDetector, header: str, code: str, times: int
) -> None:
    assert _answer(detector, header + code * times) == "ISC OR MIT"


@pytest.mark.parametrize(
    "text",
    [
        "/* bar, released under the Apache License 2.0 */\n" + HEADER + JS,
        HEADER + JS + "/* bar, released under the Apache License 2.0 */\n" + JS,
        HEADER + JS + "/* bar: Apache-2.0 */\n" + JS,
        JS + HEADER + JS,  # a bundle: the header is of a part
        f"# Foo is dual licensed under the MIT or ISC licenses.\nBar is ours.\n{PY}",
        f"/* {CHOICE[:-1]}, except the icons. */\n{JS}",
    ],
    ids=[
        "a licence before",
        "a licence after",
        "an ID after",
        "code before",
        "markdown",
        "a condition",
    ],
)
def test_no_choice_of_one_file_among_others(
    detector: LicenseDetector, text: str
) -> None:
    assert " OR " not in _answer(detector, text)


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("/* a */\ncode", 1),
        ("/* a */", 1),
        ("/* a */\n/* b */\ncode", 2),
        ("// a\n// b\ncode", 1),
        ("/* a", 0),
        ("# a\ncode", 0),  # a heading of Markdown
        ("#include <a.h>\n#include <b.h>\ncode", 0),
        ("code /* a */ code", 0),
        ("/* a */\n" * 9 + "code", 4),
    ],
)
def test_the_comments_a_file_opens_with(text: str, count: int) -> None:
    assert len(list(opening_comments(text))) == count


@pytest.mark.parametrize("mark", ["/*!", "//!", "--", ";;", "%", '"""', "/***!"])
def test_every_mark_is_one_the_prose_readers_know(mark: str) -> None:
    close = {"/": " */", '"': '"""'}.get(mark[0], "") if mark != "//!" else ""
    ((words, _),) = opening_comments(f"{mark} Foo{close}\n")
    assert MARKS.sub(" ", words).strip() == "Foo"


@pytest.mark.parametrize(
    "unit", ["# \n", "//\n", "/* ", '"""', "\n ", "#define a\n", "'"]
)
def test_long_openings_are_read_once(unit: str) -> None:
    text = unit * 50_000 + "x"
    started = time.monotonic()
    list(opening_comments(text))
    assert time.monotonic() - started < slack(1.0)
