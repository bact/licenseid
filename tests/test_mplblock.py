# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""An MPL notice alone (``licenseid.mplblock.notice_alone``): every line but
the notice is blank, marks, or a line without licence words."""
# pylint: disable=missing-function-docstring

import time

import pytest
from timing import slack

from licenseid.mplblock import notice_alone
from licenseid.mplheaders import MplNotice, mpl_notice

NOTICE = """This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this
file, You can obtain one at http://mozilla.org/MPL/2.0/."""
EXHIBIT_B = """This Source Code Form is "Incompatible With Secondary Licenses", as
defined by the Mozilla Public License, v. 2.0."""
MPL_1 = """The contents of this file are subject to the Mozilla Public License
Version 1.1 (the "License"); you may not use this file except in compliance
with the License. You may obtain a copy of the License at
http://www.mozilla.org/MPL/

Software distributed under the License is distributed on an "AS IS" basis,
WITHOUT WARRANTY OF ANY KIND, either express or implied. See the License
for the specific language governing rights and limitations under the
License."""


def _hashed(*lines: str) -> str:
    return "\n".join(f"# {line}".rstrip() for line in lines) + "\n"


def _with(line: str) -> str:
    return _hashed(line, *NOTICE.split("\n"))


@pytest.mark.parametrize(
    "line",
    [
        "",
        "All rights reserved.",
        "-*- Mode: C++; tab-width: 4; indent-tabs-mode: nil -*-",
        "vim: set ts=8 sts=2 et sw=2 tw=80:",
        "-*- coding: utf-8 -*-",
        "SPDX-License-Identifier: MPL-2.0",
        "***** BEGIN LICENSE BLOCK *****",
    ],
    ids=["blank", "rights", "mode-line", "vim", "coding", "spdx", "frame"],
)
def test_a_line_without_licence_words_leaves_the_notice_alone(line: str) -> None:
    assert notice_alone(_with(line))
    assert notice_alone(_with(line).replace("\n", "\r\n"))


@pytest.mark.parametrize(
    "line",
    [
        "Copyright 2020 Jane Doe",
        "Also available under the MIT licence.",
        "#!/bin/sh",
        "import os",
        "vim: also Ruby Python or Perl at your choice",
        "vim: set et:",
        "-*- Mode: Python; also: Ruby -*-",
        "vim: set ts=8 Also=1 Ruby:",
        "vim: set" + " ts=8" * 50 + ":",
    ],
    ids=[
        "copyright",
        "prose",
        "interpreter",
        "code",
        "vim-prose",
        "vim-no-value",
        "emacs-other-key",
        "vim-capitals",
        "long-line",
    ],
)
def test_any_other_line_does_not(line: str) -> None:
    assert not notice_alone(_with(line))


@pytest.mark.parametrize(
    ("opener", "prefix", "closer"),
    [("/*", " * ", " */"), ("<!--", "  ", "-->"), ('"""', "", '"""'), ("", "// ", "")],
    ids=["c", "xml", "docstring", "slashes"],
)
def test_comment_marks_are_no_words(opener: str, prefix: str, closer: str) -> None:
    body = "\n".join(f"{prefix}{line}" for line in NOTICE.split("\n"))
    assert notice_alone(f"{opener}\n{body}\n{closer}\n")


@pytest.mark.parametrize(
    ("text", "notice"),
    [
        (_hashed(*NOTICE.split("\n")), MplNotice("MPL-2.0", False)),
        (
            _hashed(*NOTICE.split("\n"), "", *EXHIBIT_B.split("\n")),
            MplNotice("MPL-2.0-no-copyleft-exception", False),
        ),
        (_hashed(*MPL_1.split("\n")), MplNotice("MPL-1.1", False)),
        (_hashed("Version: MPL 1.1", *MPL_1.split("\n")), MplNotice("MPL-1.1", False)),
        (_hashed("Version: MPL 1.0", *MPL_1.split("\n")), MplNotice("MPL-1.1", True)),
        (_with("SPDX-License-Identifier: MPL-1.1"), MplNotice("MPL-2.0", True)),
        (
            _hashed(*NOTICE.replace("mozilla.org/MPL", "example.com").split("\n")),
            MplNotice("MPL-2.0", True),
        ),
        (
            _hashed(*NOTICE.replace("mozilla.org/MPL", "x.org/mpl").split("\n")),
            MplNotice("MPL-2.0", False),
        ),
    ],
    ids=[
        "mpl-2",
        "exhibit-b",
        "mpl-1.1",
        "version",
        "other-version",
        "other-spdx",
        "other-address",
        "mpl-address",
    ],
)
def test_each_notice_alone(text: str, notice: MplNotice) -> None:
    assert mpl_notice(text) == notice


@pytest.mark.parametrize(
    "tail",
    ["*" * 100_000, "# A" + " *" * 50_000 + " b", "# " + "-" * 100_000],
    ids=["stars", "marks", "dashes"],
)
def test_a_long_input_is_read_in_linear_time(tail: str) -> None:
    # A pattern anchored at a line's end backtracked: 16 s at 80 kB.
    text = _hashed(*NOTICE.split("\n")) + tail + "\n"
    start = time.monotonic()
    mpl_notice(text)
    assert time.monotonic() - start < slack(0.4)
