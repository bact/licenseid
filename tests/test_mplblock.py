# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The comment block of an MPL notice (``licenseid.mplblock``): the notice
answers only where every other line of its block is one a notice header is
known to carry. Most rows of "other words" name no licence the whole-input
reader (``mplheaders._RE_OTHER``) knows, so only the block rule shares them."""
# pylint: disable=missing-function-docstring

import time

import pytest
from timing import slack

from licenseid.mplblock import notice_alone
from licenseid.mplheaders import mpl_notice

NOTICE = """This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this
file, You can obtain one at http://mozilla.org/MPL/2.0/."""
MPL_1 = """The contents of this file are subject to the Mozilla Public License
Version 1.1 (the "License"); you may not use this file except in compliance
with the License. You may obtain a copy of the License at
http://www.mozilla.org/MPL/

Software distributed under the License is distributed on an "AS IS" basis,
WITHOUT WARRANTY OF ANY KIND, either express or implied. See the License
for the specific language governing rights and limitations under the
License."""
CODE = "\n\nimport os\n\nprint(os.sep)\n"
# The end of a header pasted alone.
END = "\n"


def _hashed(*lines: str) -> str:
    return "\n".join(f"# {line}".rstrip() for line in lines) + END


def _shared(text: str) -> bool:
    notice = mpl_notice(text)
    assert notice is not None
    return notice.shared


@pytest.mark.parametrize(
    "line",
    [
        "Copyright (C) 2016 Canonical Ltd.",
        "© 2020 Foo",
        "All rights reserved.",
        "Authors: Bryan Quigley <bryan.quigley@canonical.com>",
        "Contributor(s):",
        "  René Engelhard <rene@debian.org>",
        "Written by Foo",
        "This file is part of the LibreOffice project.",
        "-*- Mode: C++; tab-width: 4 -*-",
        "vim: set ts=8 sts=2 et sw=2 tw=80:",
        "-*- coding: utf-8 -*-",
        "SPDX-License-Identifier: MPL-2.0",
        "SPDX-FileCopyrightText: 2024 Foo",
        "Copyright 2020 \u5c71\u7530\u592a\u90ce. All Rights Reserved.",
        "Contributor(s): \u0418\u0432\u0430\u043d \u041f\u0435\u0442\u0440\u043e\u0432",
        "",
    ],
    ids=[
        "copyright",
        "sign",
        "rights",
        "authors",
        "contributors",
        "name-email",
        "written-by",
        "part-of",
        "mode-line",
        "vim",
        "coding",
        "spdx-mpl",
        "spdx-copyright",
        "caseless-name",
        "cyrillic-name",
        "blank",
    ],
)
def test_a_line_a_header_carries_leaves_the_notice_alone(line: str) -> None:
    assert not _shared(_hashed(line, *NOTICE.split("\n")))
    assert not _shared(_hashed(*NOTICE.split("\n"), line))


@pytest.mark.parametrize(
    "line",
    [
        "You can redistribute it under the same terms as Ruby.",
        "Portions are also under the APACHE LICENSE, VERSION 2.0.",
        "You may also use it under the mit license.",
        "Some functions are from Expat and X11 code.",
        "Dieser Code steht auch unter der Apache-Lizenz.",
        "This file has been relicensed, see LICENSE.",
        "This file is no longer under the MPL; see COPYING.",
        "Use of this code is governed by a license in the LICENSE file.",
        "Permission is granted to anyone to use this software for any purpose.",
        "SPDX-License-Identifier: Apache-2.0",
        "SPDX-License-Identifier: MPL-2.0 OR MIT",
        "Copyright 2020 Foo. Licensed to you as BSD.",
        "Authors: the Foo team, see LICENSE",
        "This module parses the configuration.",
        "Copyright (c) 2020 Foo Corp. (portions MS-PL)",
        "Contributor: Microsoft Corp. (MS-PL code)",
        "Copyright (c) 2019 Foo, CeCILL-B",
        "Copyright (c) 1991-2016 Unicode, Inc. Unicode-DFS-2016",
        "Written by Bob, who also gives it to you under X11",
        "Authors: Bob (code under X11), Alice",
        "This file is part of Foo (dual X11 or this)",
        "X11 code by Bob <bob@x.org>",
        "SPDX-FileContributor: Bob, X11 too",
        "Copyright 2020 Bob, dual-l\u0456censed with Ap\u0430che",
        "Copyright (c) 2020 Foo. See COPYING for details.",
        "Mode: C; tab-width: 4; MIT: yes",
        "Joe Hewitt",
        "Copyright 2020 " + "a" * 200,
        # Each caught by one rule alone: a mixed script, a seventh word, a
        # code in capitals.
        "Copyright 2020 Bob, l\u0456censed as Exp\u0430t",
        "Written by Bob, who also gives it to you as Expat",
        "Copyright 2020 Foo Inc, Sun-PDL",
        # Names only: a line under a label other than "Contributor(s):", a
        # web address, a word that names no one.
        "Copyright 2020 Foo\n# Read Me First",
        "Copyright 2020 Bob https://example.org/x",
        "Copyright 2020 Bob, ask the team",
        # A sentence in a script with or without capitals; title-case words of
        # a grant; a work with more than one name.
        (
            "Copyright 2020 \u5c71\u7530 "
            "\u307e\u305f\u306f\u30a2\u30d1\u30c3\u30c1\u3067\u3082"
        ),
        (
            "Copyright 2020 \u0399\u03ac\u03bd\u03bd\u03b7\u03c2, "
            "\u03b5\u03c0\u03af\u03c3\u03b7\u03c2"
        ),
        (
            "Contributor(s):\n#   \u0418\u0432\u0430\u043d\n"
            "#   \u0442\u0430\u043a\u0436\u0435"
        ),
        "Copyright (C) 2020 Jane Doe, No Rights Reserved",
        "Copyright 2020 Jane Doe; Free To Use",
        "This file is part of Foo, or the Hippocratic one",
        "jane@example.org, Also Available As Eclipse",
    ],
    ids=[
        "ruby",
        "capitals",
        "lower-case",
        "bare-names",
        "german",
        "relicensed",
        "no-longer",
        "governed",
        "zlib-part",
        "spdx-other",
        "spdx-or",
        "copyright-grant",
        "author-licence",
        "prose",
        "copyright-ms-pl",
        "contributor-ms-pl",
        "copyright-cecill",
        "copyright-unicode",
        "written-by-prose",
        "authors-brackets",
        "part-of-brackets",
        "name-email-x11",
        "spdx-contributor-x11",
        "mixed-script",
        "see-copying",
        "mode-line-mit",
        "bare-name",
        "long-line",
        "mixed-script-alone",
        "seven-words",
        "capital-code",
        "continued",
        "web-address",
        "lower-case-name",
        "caseless-sentence",
        "greek-lower-case",
        "cyrillic-listed",
        "no-rights",
        "free-to-use",
        "two-works",
        "address-prose",
    ],
)
def test_other_words_in_the_block_share_the_notice(line: str) -> None:
    assert _shared(_hashed(*NOTICE.split("\n"), line))


def _block(opener: str, prefix: str, closer: str, extra: str) -> str:
    lines = NOTICE.split("\n") + ["", extra]
    body = "\n".join(f"{prefix}{line}".rstrip() for line in lines)
    return f"{opener}\n{body}\n{closer}{END}"


@pytest.mark.parametrize(
    ("opener", "prefix", "closer"),
    [
        ("/*", " * ", " */"),
        ("/*", "   ", "*/"),
        ("<!--", "  ", "-->"),
        ('"""', "", '"""'),
        ("{-", "", "-}"),
        ("(*", "", "*)"),
    ],
    ids=["c", "c-bare", "xml", "docstring", "haskell", "pascal"],
)
def test_a_block_comment_is_read_to_its_end(
    opener: str, prefix: str, closer: str
) -> None:
    assert not _shared(_block(opener, prefix, closer, "Copyright 2020 Foo"))
    assert _shared(_block(opener, prefix, closer, "Parts are Expat code."))


# Only marks the notice reader reads between its words (``mplheaders._GAP``).
@pytest.mark.parametrize("mark", ["#", "//"])
def test_a_run_of_line_comments_is_one_block(mark: str) -> None:
    lines = [*NOTICE.split("\n"), "", "Parts are Expat code."]
    inside = "\n".join(f"{mark} {line}".rstrip() for line in lines) + END
    assert _shared(inside)


@pytest.mark.parametrize(
    "beside",
    [
        CODE,  # a source file: any comment of it can name another licence
        "\n// The parser below follows the Beerware terms.\n",
        "\n# Parts are Expat code.\n",
        "\nFoo\n",
    ],
    ids=["code", "other-comment", "other-run", "prose"],
)
def test_anything_beside_the_block_shares_the_notice(beside: str) -> None:
    header = _hashed(*NOTICE.split("\n"))
    assert not _shared(header)
    assert _shared(header + beside)
    assert _shared(beside.strip() + "\n\n" + header)


@pytest.mark.parametrize(
    "above",
    [
        "/* Copyright 2020 Foo */\n",
        '"""Copyright 2020\nFoo\n"""\n',
        '"""Copyright 2020 Foo"""\n',
    ],
    ids=["closed-block", "closed-docstring", "one-line-docstring"],
)
def test_a_closed_block_above_is_another_block(above: str) -> None:
    # Not the notice's block, though its line is one a header carries.
    assert _shared(above + _hashed(*NOTICE.split("\n")))


def test_a_plain_notice_is_read_by_its_paragraph() -> None:
    assert not _shared(f"\n{NOTICE}\n\n")
    assert _shared(f"{NOTICE}\nParts are Expat code.")


@pytest.mark.parametrize(
    ("line", "shared"),
    [
        ("#!/bin/sh\n", False),
        ("#!/usr/bin/env python3 -u\n", False),
        ("#! also beerware too\n", True),
    ],
    ids=["path", "env", "prose"],
)
def test_the_interpreter_line_is_kept(line: str, shared: bool) -> None:
    assert _shared(line + _hashed(*NOTICE.split("\n"))) is shared
    # Only at the top of the input.
    assert _shared(_hashed(*NOTICE.split("\n")) + line)


@pytest.mark.parametrize(
    "line",
    ["Version: MPL 1.1", "SPDX-License-Identifier: MPL-1.1"],
    ids=["version", "spdx"],
)
def test_a_line_of_another_mpl_version_shares_the_notice(line: str) -> None:
    assert _shared(_hashed(line, *NOTICE.split("\n")))


def test_the_address_of_another_licence_shares_the_notice() -> None:
    lines = NOTICE.replace("http://mozilla.org/MPL/2.0/", "https://x.org/l/mit/")
    assert _shared(_hashed(*lines.split("\n")))


@pytest.mark.parametrize(
    "lines",
    [
        [
            "***** BEGIN LICENSE BLOCK *****",
            "Version: MPL 1.1",
            *MPL_1.split("\n"),
            "",
            "The Original Code is mozilla.org code.",
            "The Initial Developer of the Original Code is",
            "Netscape Communications Corporation.",
            "Portions created by the Initial Developer are Copyright (C) 1998",
            "the Initial Developer. All Rights Reserved.",
            "Contributor(s):",
            "  Foo Bar <foo@example.org> (Original Author)",
            "  Joe Hewitt",
            "***** END LICENSE BLOCK *****",
        ],
        MPL_1.split("\n")[:4],
        NOTICE.replace("v. 2.0", "version 2.0").split("\n"),
        [
            *NOTICE.split("\n"),
            'This Source Code Form is "Incompatible With Secondary Licenses", as',
            "defined by the Mozilla Public License, v. 2.0.",
        ],
    ],
    ids=["mpl-1.1-block", "mpl-1.1-first", "version-word", "exhibit-b"],
)
def test_each_notice_wording_leaves_nothing(lines: list[str]) -> None:
    assert not _shared(_hashed(*lines))


@pytest.mark.parametrize(
    ("text", "alone"),
    [
        (_hashed("Copyright 2020 Foo", *NOTICE.split("\n")), True),
        (_hashed("Parts are Expat code.", *NOTICE.split("\n")), False),
        ("# Copyright 2020 Foo\n\n" + _hashed(*NOTICE.split("\n")), False),
    ],
    ids=["header", "inside", "apart"],
)
def test_a_notice_alone_reads_the_block_of_its_span(text: str, alone: bool) -> None:
    start = text.index("This Source")
    end = text.index("2.0/.") + 5
    assert notice_alone(text, start, end) is alone


@pytest.mark.parametrize("name", ["Expat", "WTFPL"])
def test_a_licence_word_is_no_name(name: str) -> None:
    # The whole-input reader (``_RE_OTHER``) does not know these names.
    text = _hashed(*NOTICE.split("\n"), f"Copyright 2020 Bob, {name}")
    assert not notice_alone(text, text.index("This"), text.index("2.0/.") + 5)


@pytest.mark.parametrize(
    "tail",
    [
        "A-" * 20_000,
        "# " + "a" * 80_000,
        "*" * 40_000,
        "# A" + " *" * 40_000 + " b",
        "# Jane " + "-" * 40_000 + " Doe",
    ],
    ids=["one-long-word", "one-long-comment", "stars", "marks", "dashes"],
)
def test_a_long_input_is_read_in_linear_time(tail: str) -> None:
    # Was 4 s, 11 s, 8 s, 16 s and 4 s: a backtracking capital word, an e-mail
    # line, stars before a frame, marks at the end of a line.
    text = _hashed(*NOTICE.split("\n")) + "\n" + tail + "\n"
    start = time.monotonic()
    mpl_notice(text)
    assert time.monotonic() - start < slack(0.4)


FRAMED = f"""***** BEGIN LICENSE BLOCK *****
{NOTICE}

***** END LICENSE BLOCK *****"""


@pytest.mark.parametrize(
    ("beside", "shared"),
    [
        (
            "This is a bundle of X.509 certificates.\n\n{}\n@(#) $Revision: 1.80 $",
            False,
        ),
        ("{}\nint main(void) {{ return 0; }}", True),
        ("#include <stdio.h>\n{}", True),
        ("{}\n# Parts are Beerware.", True),
        ("{}\n// a comment", True),
        ("Docs are copyleft-next.\n\n{}", True),
        ("Also under the gplv3.\n\n{}", True),
        ("name: foo\n{}", True),
        ("all:\n\tmake\n{}", True),
        ("<p>About</p>\n{}", True),
        ("{}\nx = 1", True),
        ("{}\nprint(x)", True),
        ("Icons are cc by-sa.\n{}", True),
        ("Scripts are Apache Two.\n{}", True),
        ("Fonts come from SIL.\n{}", True),
        ("Data is ODbL 1.0.\n{}", True),
        ("\u30a2\u30d1\u30c3\u30c1\n{}", True),
        ("About\n\tit\n{}", True),
    ],
    ids=[
        "certifi",
        "statement",
        "include",
        "hash-comment",
        "slash-comment",
        "prose-licence",
        "prose-id",
        "yaml",
        "makefile",
        "html",
        "tab",
        "assignment",
        "call",
        "cc-by",
        "apache-two",
        "sil",
        "name-version",
        "not-ascii",
    ],
)
def test_a_framed_block_answers_in_a_licence_file_only(
    beside: str, shared: bool
) -> None:
    assert _shared(beside.format(FRAMED)) is shared


def test_a_frame_holds_header_lines_only() -> None:
    inside = FRAMED.replace(NOTICE, NOTICE + "\nParts are Expat code.")
    assert _shared(f"About the bundle.\n\n{inside}\n")


def test_a_frame_has_its_stars() -> None:
    bare = FRAMED.replace("*****", "").replace("BLOCK ", "BLOCK")
    assert not _shared(f"About the bundle.\n\n{FRAMED}\n")
    assert _shared(f"About the bundle.\n\n{bare}\n")
