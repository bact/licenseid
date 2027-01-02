# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice of licences in the header of a source file with its code after it
(roadmap item 91, ``licenseid.choicecode``)."""
# pylint: disable=missing-function-docstring

import time
from pathlib import Path

import pytest
from template_texts import template_texts_db
from timing import slack

from licenseid import choiceanswer, choicematch
from licenseid.choiceanswer import Choice, Held
from licenseid.choicecode import HEADER_REACH, header_of
from licenseid.choicelines import MARKS
from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector
from licenseid.types import Variant
from licenseid.warning import LicenseIdWarning

CHOICE = "Dual licensed under the MIT or ISC licenses."
JS = "(function () {\n  var out = [];\n  return out.join('&');\n})();\n"
PY = "import os\n\n\ndef walk(path):\n    return os.listdir(path)\n"
HEADER = f"/*!\n * Foo v1.2\n * Copyright 2013, Ludo Boom\n *\n * {CHOICE}\n */\n"


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    ids = ("ISC", "MIT", "Apache-2.0", "Zlib", "curl", "snprintf")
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
        (HEADER, "#include <curl/curl.h>\nint n = snprintf(b, 4, s);\n"),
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


# What may come after a header and is of another file, or takes something out.
OTHER_TERMS = [
    "/* bar: Permission to use, copy, modify is granted. */",
    "/* bar: free software, same terms as Perl itself */",
    "/* walk() is (c) 2001 Bar Foundation; All Rights Reserved */",
    "/* This notice must stay intact for legal use. */",
    "/* You may use, modify and distribute this code. */",
    "/* lgpl v2.1 */",
    "/* This package may be freely used and transmitted. */",
    "/* Copying and distribution of this file are permitted in any medium. */",
    "/* json2.js\n * This file is in the public\n * domain. */",
    "/* inflate.js, Zlib */",
    "/* icons by Bar, CC BY 4.0 */",
    "/* fonts: SIL OFL 1.1 */",
    "/* The icons may not\n * be copied. */",
    "/* Theme (c) Bar GmbH, no reuse without permission */",
    "/* bar is freeware, for personal use only */",
    "/* As of version 2.0 this choice no longer applies. */",
    "/* Both apply: you must comply with both. */",
    "/* As of version 2.0, foo is no longer dual-licensed. */",
]


@pytest.mark.parametrize("after", OTHER_TERMS)
def test_other_terms_after_the_header_give_none(
    detector: LicenseDetector, after: str
) -> None:
    assert _answer(detector, HEADER + JS) == "ISC OR MIT"
    assert " OR " not in _answer(detector, f"{HEADER}{JS}{after}\n{JS}")


def test_terms_wrapped_over_any_mark_give_none(detector: LicenseDetector) -> None:
    code = "(defun walk (path) (list path))\n"
    text = f";; {CHOICE}\n\n{code};; This file is in the public\n;; domain.\n{code}"
    assert " OR " not in _answer(detector, text)


@pytest.mark.parametrize(
    "comment",
    [
        "Null is not permitted here",
        "callers may freely mutate the result",
        "This should not be used in a loop",
        "Load third-party plugins first.",
        "EACCES: permission is denied",
        "open font files",
        "U+0040 COMMERCIAL AT",
    ],
)
def test_words_of_ordinary_code_are_no_terms(
    detector: LicenseDetector, comment: str
) -> None:
    assert _answer(detector, f"{HEADER}{JS}// {comment}\n{JS}") == "ISC OR MIT"


@pytest.mark.parametrize(
    ("target", "answer"),
    [
        ("https://github.com/commercialhaskell/stack", "ISC OR MIT"),
        ("LICENSE", "ISC OR MIT"),
        ("LICENSE-COMMERCIAL", ""),
        ("LICENSE-ENTERPRISE", ""),
        ("docs/exceptions.txt", ""),
        ("LICENSE.additional-terms", ""),
    ],
)
def test_a_pointer_to_more_terms_is_none(
    detector: LicenseDetector, target: str, answer: str
) -> None:
    text = f"This project is dual licensed under the MIT or ISC licenses. See {target}"
    assert _answer(detector, f"{text} for details.") == answer


@pytest.mark.parametrize(
    "header",
    [
        f"// In src/vendor/libfoo:\n\n// {CHOICE}\n\n",
        f"/* Third-party code: */\n/* {CHOICE} */\n",
        f"<?php /* Third-party code: */\n/* {CHOICE} */\n",
        f"/* eslint-disable */ /* In vendor/libfoo: */\n/* {CHOICE} */\n",
        f"/* Global widgets, bundled here: */\n/* {CHOICE} */\n",
        f"/* The notice below covers src/parser.c only. */\n\n/* {CHOICE} */\n",
        f"// {CHOICE}\n\n// The files in icons/ are a gift of Bar Inc.\n",
        f"/* {CHOICE[:-1]} */\n/* for schools only. */\n",
        "/* This program is dual licensed under the MIT or ISC licenses.\n"
        + "See LICENSE-THIRD-PARTY for more information. */\n",
    ],
)
def test_a_comment_beside_the_header_is_read_with_it(
    detector: LicenseDetector, header: str
) -> None:
    assert " OR " not in _answer(detector, header + JS)


@pytest.mark.parametrize(
    ("text", "rest"),
    [
        ("/* a */\ncode", "\ncode"),
        ("/* a */", ""),
        ("/* a */\n/* b */\n\n/* c */", "\n\n/* c */"),
        ("// a\n\n// b\ncode", "code"),
        ("/* eslint-env browser */\n/* a */code", "code"),
        ("/* global $, jQuery */\n// vim: ts=2\n/* a */code", "code"),
        ("<?php\n\n/* a */code", "code"),
        ("<?php declare(strict_types=1);\n/* a */code", "code"),
        ("/*global navigator*/\n/* a */code", "code"),
        ("// global foo\n/* a */code", "code"),
        ("/* -*- Mode: C++; tab-width: 2 -*- */\n/* a */code", "code"),
        ('# -*- encoding: utf-8 -*-\n"""a"""code', "code"),
        ('# -*- mode: python; coding: utf-8 -*-\n"""a"""code', "code"),
        ('# Notes on coding: libfoo is bundled\n"""a"""code', None),
        ("<!DOCTYPE html>\n<!-- a --><p>", "<p>"),
        ("/* a", None),
        ("# a\ncode", None),  # a heading of Markdown
        ("#include <a.h>\n#include <b.h>\ncode", None),
        ("code /* a */ code", None),
        (f"/*{'a' * HEADER_REACH}*/", None),
    ],
)
def test_the_header_of_a_file(text: str, rest: str | None) -> None:
    found = header_of(text)
    assert (found and text[found[1] :]) == rest


@pytest.mark.parametrize("mark", ["//", "#", "--", ";", "%"])
@pytest.mark.parametrize("width", range(1, 8))
def test_a_run_of_lines_cut_at_the_limit_is_no_header(mark: str, width: int) -> None:
    line = f"{mark} {'a' * width}\n"
    assert header_of(line * HEADER_REACH) is None
    fits = line * (HEADER_REACH // len(line))
    assert header_of(f"{fits}code") is not None


@pytest.mark.parametrize("mark", ["/*!", "//!", "--", ";;", "%", '"""', "/***!"])
def test_every_mark_is_one_the_prose_readers_know(mark: str) -> None:
    close = {"/": " */", '"': '"""'}.get(mark[0], "") if mark != "//!" else ""
    found = header_of(f"{mark} Foo{close}\n")
    assert found is not None
    assert MARKS.sub(" ", found[0]).strip() == "Foo"


def test_the_code_is_not_read_where_the_header_states_no_choice(
    detector: LicenseDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    read: list[int] = []

    def spy(text: str, at: int) -> str:
        read.append(at)
        return text[at:]

    monkeypatch.setattr(choicematch, "words_after", spy)
    detector.detect(text=f"/* Foo v1.2, Copyright 2013 Ludo Boom */\n{JS * 20}")
    assert not read
    detector.detect(text=HEADER + JS * 20)
    assert len(read) == 1


@pytest.mark.parametrize(
    ("start", "unit"),
    [
        ("", "# \n"),
        ("", "//\n"),
        ("", "// \n\n "),
        ("", "/* "),
        ("", "/**/\n"),
        ("", '"""'),
        ("", "\n "),
        ("", "#define a\n"),
        ("", "'"),
        ("", " "),
        ("", "\r"),
        ("\n" + " " * 50_000, "\r"),
        ("# coding: a", " "),
        ("/* a */", " "),
        ("/* a */", "\n"),
        ("/* a */\n", " "),
        ("/* eslint", " "),
        ("/* global a", " "),
        ("# a\n# b\n", " "),
        ("<?php", " "),
        ("<?php declare(", " "),
        ("#", " "),
        ("#define a", " "),
        ("//", " "),
        ("'use strict'", "\t"),
    ],
)
def test_a_long_opening_is_read_once(start: str, unit: str) -> None:
    text = start + unit * 50_000 + "x"
    started = time.monotonic()
    header_of(text)
    assert time.monotonic() - started < slack(0.5)


POINTER = " See the LICENSE file in the root of this repository for complete details."


@pytest.mark.parametrize("pointer", ["", " See LICENSE for details.", POINTER])
@pytest.mark.parametrize(
    "names",
    [
        "the terms of the Apache License, Version 2.0, and the BSD License.",
        "the MIT license and a commercial license.",
        "the ISC and BSD licenses.",
    ],
)
@pytest.mark.parametrize("after", ["", "# The license is read by walk().\n"])
@pytest.mark.parametrize("lines", [1, 2])
def test_half_a_choice_in_a_header_is_no_answer(
    detector: LicenseDetector, names: str, pointer: str, after: str, lines: int
) -> None:
    """The code after it is no next entry of a list, so no tier answers the half
    it knows ("Apache-2.0"); no word of a licence in the code brings it back."""
    header = f"# This file is dual licensed under {names}\n#{pointer}\n\n"
    if lines == 1:
        header = header.replace("\n#", "", 1)
    assert _answer(detector, header + PY + after) == ""


@pytest.mark.parametrize("opening", ["", "# Foo, dual-licensed\n\n", "# License\n\n"])
def test_a_heading_takes_no_answer_away(
    detector: LicenseDetector, opening: str
) -> None:
    text = detector.db.get_search_text("MIT")
    assert _answer(detector, opening + text) == "MIT"


@pytest.mark.parametrize(
    "terms",
    [
        "MPLv2", "MPL 1.1", "BSD3", "BSD-2", "ASL 2.0", "EPLv1", "EPL", "Ms-PL",
        "SSPL", "EUPL", "CeCILL", "freeware", "shareware", "closed source",
        "a trade secret", "do not distribute", "for evaluation only",
        "for research use only", "may not distribute", "for research purposes",
    ],
)  # fmt: skip
def test_terms_of_a_file_bundled_after_it_are_seen(
    detector: LicenseDetector, terms: str
) -> None:
    bundled = f"{HEADER}{JS}/* bar.js 1.2 by Bar, {terms} */\n{JS}"
    assert _answer(detector, bundled) == ""


def test_plot_code_is_no_mpl(detector: LicenseDetector) -> None:
    assert _answer(detector, HEADER + "import matplotlib as mpl\n") == "ISC OR MIT"


def test_a_text_held_is_listed_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The whole input and its header are both read for a choice, over one
    search of the texts."""
    ids = ("ISC", "MIT", "GPL-2.0-only")
    path = str(template_texts_db(tmp_path, ids))
    detector = LicenseDetector(path)
    text = LicenseDatabase(path, create=False).get_search_text("ISC")
    header = (
        f"/*\n{text}\n\nAlternatively, this software may be distributed under the"
        " terms of the GNU\nGeneral Public License version 2\n*/\n"
    )
    asked: list[str] = []
    choice_of = choiceanswer.choice_of

    def spy(said: str, held: Held, variant: Variant) -> Choice | None:
        asked.append(said)
        assert held.ids() is held.ids()  # one search, its answer kept
        return choice_of(said, held, variant)

    monkeypatch.setattr(choicematch, "choice_of", spy)
    with pytest.warns(LicenseIdWarning, match="variant not stated"):
        (result,) = detector.detect(text=header + "for (;;) {}\n" * 9)
    assert result["expression"] == "GPL-2.0-only OR ISC"
    assert result["texts"] == ["ISC"]
    assert len(asked) == 2
