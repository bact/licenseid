# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The MPL notice reader (``licenseid.mplheaders``, roadmap item 69): a
notice alone answers its licence; one with another licence beside it (a dual
or tri-licence, work taken in under another licence) is half an answer, and
neither it nor a GNU notice answers.

The detect() rows run on the long-text database with the MPL-2.0 text
(``docs_text_detector``), so the text is there to win."""
# pylint: disable=missing-function-docstring

from unittest.mock import create_autospec

import pytest
from conftest import GivenWarnings
from long_text_db import docs_text_detector, long_text_detector
from ordering_helpers import ids, im

from licenseid.markerfloor import notice_beside_texts
from licenseid.mplheaders import _RE_OTHER, MplNotice, mpl_notice
from licenseid.textcandidates import TextCandidates

MPL_2 = """This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this
file, You can obtain one at http://mozilla.org/MPL/2.0/."""
# certifi's LICENSE: the notice after a description of the bundle.
CERTIFI = f"""This package contains a modified version of ca-bundle.crt:

ca-bundle.crt -- Bundle of CA Root Certificates

This is a bundle of X.509 certificates of public Certificate Authorities
(CA). These were automatically extracted from Mozilla's root certificates
file (certdata.txt).  It contains the certificates in PEM format and therefore
can be directly used with curl / libcurl / php_curl, or with
an Apache+mod_ssl webserver for SSL client authentication.

***** BEGIN LICENSE BLOCK *****
{MPL_2}

***** END LICENSE BLOCK *****"""
WRAPPED = "/*\n * " + MPL_2.replace("\n", "\n * ") + "\n */"
NO_COPYLEFT = (
    MPL_2 + '\n\nThis Source Code Form is "Incompatible With Secondary Licenses", '
    "as defined by the Mozilla Public License, v. 2.0."
)
MPL_1 = """The contents of this file are subject to the Mozilla Public License
Version 1.1 (the "License"); you may not use this file except in compliance
with the License. You may obtain a copy of the License at
http://www.mozilla.org/MPL/"""
# LibreOffice: its notice, then an Apache notice of the work it took in.
LIBREOFFICE = f"""/*
 * This file is part of the LibreOffice project.
 *
 * {MPL_2}
 *
 * This file incorporates work covered by the following license notice:
 *
 *   Licensed to the Apache Software Foundation (ASF) under one or more
 *   contributor license agreements. The ASF licenses this file to you under
 *   the Apache License, Version 2.0 (the "License"); you may not use this
 *   file except in compliance with the License. You may obtain a copy of
 *   the License at http://www.apache.org/licenses/LICENSE-2.0 .
 */"""
# LibreOffice's ScriptForge: a choice of MPL-2.0 or LGPL-3.0-or-later.
SCRIPTFORGE = """#    ScriptForge is free software; you can redistribute it \
and/or modify it under the terms of either (at your option):

#    1) The Mozilla Public License, v. 2.0. If a copy of the MPL was not
#    distributed with this file, you can obtain one at \
http://mozilla.org/MPL/2.0/ .

#    2) The GNU Lesser General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version. If a copy of the LGPL was not
#    distributed with this file, see http://www.gnu.org/licenses/ ."""
TRI = f"""{MPL_1}

Alternatively, the contents of this file may be used under the terms of
either the GNU General Public License Version 2 or later (the "GPL"), or
the GNU Lesser General Public License Version 2.1 or later (the "LGPL")."""
# Another licence beside a notice, in wordings an independent review found.
BESIDE = [
    MPL_2 + "\n\nThis file may also be used under the terms of the Apache "
    "License, Version 2.0.",
    MPL_2 + "\n\nLicensed under either of Apache License, Version 2.0 or MIT "
    "license, as you choose.",
    "This project is released under the MIT License. See LICENSE.\n\nThe file "
    "vendor/foo.js is third-party code: " + MPL_2,
    "This file is dual licensed under the MPL 2.0 and the GPL v2.\n\n" + MPL_2,
    MPL_1 + "\n\nAlternatively, this file may be distributed under the terms "
    "of the GNU General Public License.",
    "This file may be used either under the terms of the LGPL or the MPL.\n\n" + MPL_1,
    MPL_2 + "\n * Apache\n * License 2.0 covers the rest.",
]
# A GNU notice beside an MPL one, nothing between them.
GNU_BESIDE = f"""{MPL_2}

This program is free software; you can redistribute it and/or modify it
under the terms of the GNU Lesser General Public License version 2.1 as
published by the Free Software Foundation."""
# Cairo's dual notice, its credits cut: LGPL-2.1 or MPL-1.1.
CAIRO = """/*
 * This library is free software; you can redistribute it and/or
 * modify it either under the terms of the GNU Lesser General Public
 * License version 2.1 as published by the Free Software Foundation
 * (the "LGPL") or, at your option, under the terms of the Mozilla
 * Public License Version 1.1 (the "MPL"). If you do not alter this
 * notice, a recipient may use your version of this file under either
 * the MPL or the LGPL.
 *
 * The contents of this file are subject to the Mozilla Public License
 * Version 1.1 (the "License"); you may not use this file except in
 * compliance with the License. You may obtain a copy of the License at
 * http://www.mozilla.org/MPL/
 */"""
# Another licence's text that names no licence, beside a notice: the Zlib
# text with one sentence changed (the search finds no whole text), FSFAP.
ZLIB_EDITED = """This software is provided 'as-is', without any express or implied
warranty. In no event will the authors be held liable for any damages
arising from the use of this software.

Permission is granted to anyone to use this software for any purpose,
including commercial applications, and to alter it and redistribute it
freely, subject to the following restrictions:

1. The origin of this software must not be misrepresented; you must not
   claim that you wrote the original software. If you use this software
   in a product, you must credit Foo in the documentation.
2. Altered source versions must be plainly marked as such, and must not be
   misrepresented as being the original software.
3. This notice may not be removed or altered from any source distribution."""
FSFAP = """Copying and distribution of this file, with or without modification,
are permitted in any medium without royalty provided the copyright notice
and this notice are preserved. This file is offered as-is, without any
warranty."""
# A source file: a notice, then 150 lines of code.
CODE = "\n".join(
    f"static int f{i}(int *t, int v) {{ return t[{i}] * v; }}" for i in range(150)
)


def _comment(text: str) -> str:
    return "/*\n * " + text.replace("\n", "\n * ") + "\n */\n"


@pytest.mark.parametrize(
    ("text", "notice"),
    [
        (MPL_2, MplNotice("MPL-2.0", False)),
        (WRAPPED, MplNotice("MPL-2.0", False)),
        (MPL_2.replace("v. 2.0", "version 2.0"), MplNotice("MPL-2.0", False)),
        (NO_COPYLEFT, MplNotice("MPL-2.0-no-copyleft-exception", False)),
        (MPL_1, MplNotice("MPL-1.1", False)),
        (MPL_1.replace("1.1", "1.0"), MplNotice("MPL-1.0", False)),
        (MPL_1 + "\n\n" + MPL_2, MplNotice("MPL-1.1", True)),
        (LIBREOFFICE, MplNotice("MPL-2.0", True)),
        (SCRIPTFORGE, MplNotice("MPL-2.0", True)),
        (TRI, MplNotice("MPL-1.1", True)),
        # The licence text: its Exhibit A is a sample of the notice.
        ("Exhibit A - Source Code Form License Notice\n\n" + MPL_2, None),
        (MPL_2 + "\n\n# Loops exhibit a cost.", MplNotice("MPL-2.0", True)),
        ("Licensed under the Mozilla Public License 2.0.", None),
        (MPL_2.replace("2.0", "3.0"), None),
        ("subject to the Mozilla Public License Version 1.2", None),
    ],
    ids=[
        "mpl-2",
        "wrapped",
        "version-word",
        "no-copyleft",
        "mpl-1.1",
        "mpl-1.0",
        "two-versions",
        "libreoffice",
        "scriptforge",
        "tri-licence",
        "exhibit-a",
        "exhibit-a-prose",
        "name-only",
        "no-version-3",
        "no-version-1.2",
    ],
)
def test_the_notice_and_whether_another_licence_stands_beside_it(
    text: str, notice: MplNotice | None
) -> None:
    assert mpl_notice(text) == notice


@pytest.mark.parametrize("text", BESIDE, ids=[str(i) for i in range(len(BESIDE))])
def test_another_licence_beside_shares_the_notice(text: str) -> None:
    notice = mpl_notice(text)
    assert notice is not None and notice.shared


@pytest.mark.parametrize(
    "words",
    [
        "Parts come from GNU Emacs.",
        "The rest is licensed under its own terms.",
        "Other files are released under other terms.",
        "Use it under the terms of the Foo Licence.",
        "This file is dual-licensed.",
        "Choose either of the two.",
        "Parts are GPLv2+.",
        "Parts are under the MIT terms.",
        "Parts follow the Boost Software License.",
        "Parts follow the Expat License.",
        "Parts follow the Sleepycat Public License.",
        "Parts are Apache-2.0.",
        "Parts are OSL-3.0.",
        "Parts are zlib.",
        "Parts follow the Unlicense.",
        "Alternatively, use it under other terms.",
        "Parts follow the Artistic License.",
        "Parts follow the Eclipse Public License.",
        "Parts follow Creative Commons terms.",
        "Parts are in the public domain.",
        "Use it at your option.",
        "It incorporates work covered by other terms.",
        "Holders of commercial Qt licenses may use it.",
        "It is also distributed under the gpl.",
        "Or use it under the gnu lgpl.",
        "Parts are Perl Artistic.",
        "This file is not subject to them.",
        "Permission is hereby granted, free of charge, to any person.",
        "Permission to use this file is granted.",
        "Use it under the same terms as Perl itself.",
        "Parts are NCSA.",
        "Parts are W3C.",
        "Parts are PSF.",
        "Parts come from OpenSSL.",
        "Parts come from PostgreSQL.",
        "Parts are CeCILL-C.",
        "Parts follow LPPL-1.3c.",
        "Tables come from Unicode-DFS-2016.",
        "Parts are Ms-PL.",
        "Parts are X11 code.",
        "Parts are proprietary.",
        "helper.c is not under the MPL.",
        "Redistribution is not allowed.",
        "There is no implied warranty.",
        "No author is held liable.",
    ],
    ids=[
        "gnu",
        "licensed-under",
        "released-under",
        "terms",
        "dual",
        "either-of",
        "gplv2",
        "mit",
        "boost",
        "expat",
        "public-name",
        "apache-id",
        "osl-id",
        "zlib",
        "unlicense",
        "alternatively",
        "artistic",
        "eclipse",
        "cc",
        "public-domain",
        "at-your-option",
        "incorporates",
        "qt-licenses",
        "the-gpl",
        "gnu-lgpl",
        "artistic",
        "not-subject",
        "permission-granted",
        "permission-to-use",
        "same-terms",
        "ncsa",
        "w3c",
        "psf",
        "openssl",
        "postgresql",
        "cecill",
        "lppl",
        "unicode",
        "ms-pl",
        "x11",
        "proprietary",
        "not-under",
        "redistribution",
        "implied-warranty",
        "held-liable",
    ],
)
def test_each_signal_alone_shares_the_notice(words: str) -> None:
    assert _RE_OTHER.search(words) is not None
    assert mpl_notice(f"{MPL_2}\n\n{words}") == MplNotice("MPL-2.0", True)


@pytest.mark.parametrize(
    "name",
    [
        "GPL2",
        "LGPL2.1",
        "ASLv2",
        "APL_2",
        "BSD3",
        "EUPL1.2",
        "0BSD",
        "OFL",
        "EPL",
        "CC0",
        "CC-BY",
        "Apache2",
    ],
)
def test_a_short_name_with_its_version_shares_the_notice(name: str) -> None:
    words = f"Parts are {name.replace('_', ' ')}."
    assert mpl_notice(f"{MPL_2}\n\n{words}") == MplNotice("MPL-2.0", True)


@pytest.mark.parametrize(
    "text",
    [
        MPL_2 + "\n\n# see https://www.gnu.org/software/gettext/manual/",
        CERTIFI,  # "Apache+mod_ssl webserver", "LICENSE BLOCK"
        MPL_2 + "\n\n# The Mozilla Public License covers this file.",
        MPL_2 + "\n\n# gpl is lower case here, mit too.",
        MPL_2 + "\n\n# MPL-2.0 is its ID.",
        MPL_2 + "\n\n# A socket in /tmp/.X11-unix.",
        MPL_2 + "\n\n# See the MPL license for details.",
        MPL_2 + "\n\n# A commercial license is for sale.",
    ],
    ids=[
        "gnu-url",
        "certifi",
        "mozilla-name",
        "lower-case",
        "own-id",
        "x11-path",
        "mpl-license",
        "commercial",
    ],
)
def test_a_word_that_names_no_licence_shares_nothing(text: str) -> None:
    # The whole-input list alone: any line beside the notice shares it.
    assert _RE_OTHER.search(text) is None


_EXHIBIT_B = 'This Source Code Form is "Incompatible With Secondary Licenses".'


@pytest.mark.parametrize(
    "text",
    [
        MPL_2 + '\nUnlike others, this file is not "Incompatible With Secondary'
        ' Licenses".',
        MPL_2 + "\n" + _EXHIBIT_B.replace('"', "'"),
        MPL_2 + "\n" + _EXHIBIT_B.replace('"', "&quot;"),
        MPL_2 + "\n-- " + _EXHIBIT_B.replace("Incompatible", "\n-- Incompatible"),
    ],
    ids=["not", "single-quotes", "entity", "lua-comment"],
)
def test_the_no_copyleft_words_unread_give_no_notice(text: str) -> None:
    assert mpl_notice(text) is None


def test_a_keyword_ignores_case_in_ascii_only() -> None:
    assert mpl_notice(MPL_2.upper()) == MplNotice("MPL-2.0", False)
    assert mpl_notice(MPL_2.replace("License", "Licen\u017fe")) is None


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        (CERTIFI, "MPL-2.0"),
        (WRAPPED, "MPL-2.0"),
        (LIBREOFFICE, None),
        (SCRIPTFORGE, None),  # was LGPL-3.0-or-later, half of the choice
        (TRI, None),
        (GNU_BESIDE, None),
        (CAIRO, None),  # not its LGPL-2.1 half (#319)
        (BESIDE[2], "MIT"),  # a README naming its own licence and a vendored file
        (f"{MPL_2}\n\n{ZLIB_EDITED}", None),  # was MPL-2.0 0.9185
        (f"{MPL_2}\n\n{FSFAP}", None),  # was MPL-2.0
        (f"{WRAPPED}\n{_comment(ZLIB_EDITED)}{CODE}", None),  # was MPL-2.0
        (f"{WRAPPED}\n{CODE}", None),  # a source file: any comment may name more
        (f"{_comment(MPL_1)}{CODE}", None),
        (_comment(MPL_1), "MPL-1.1"),
    ],
    ids=[
        "certifi",
        "wrapped",
        "libreoffice",
        "scriptforge",
        "tri",
        "gnu-beside",
        "cairo",
        "readme",
        "zlib-edited",
        "fsfap",
        "zlib-edited-code",
        "code",
        "mpl-1.1-code",
        "mpl-1.1",
    ],
)
def test_a_notice_alone_answers(
    text: str, answer: str | None, given: GivenWarnings
) -> None:
    found = docs_text_detector().detect(text=text)
    top = found[0] if found else None
    assert (top["expression"] if top and top["score"] >= 0.85 else None) == answer
    given.take()


_HIDAPI = (
    "\n// for any reason so long as the copyright notice in the source files"
    " remains intact"
)


def test_one_sentence_of_a_short_text_gives_no_answer(given: GivenWarnings) -> None:
    # Half of HIDAPI's grams: neither HIDAPI nor MPL-1.0, a near copy of the
    # notice. The database of the long texts (no MPL-2.0 row: MPL-1.1 stands
    # for it).
    found = long_text_detector().detect(text=_comment(MPL_1) + _HIDAPI)
    assert not [r["expression"] for r in found if r["score"] >= 0.85]
    given.take()


_ISC_DISCLAIMER = (
    '\nTHE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES'
    " WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF"
    " MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY"
    " SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER"
    " RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF"
    " CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN"
    " CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE."
)


def test_a_disclaimer_beside_a_notice_gives_no_answer() -> None:
    # Half of 0BSD, which answered 0.89 when the text held answered.
    text = _comment(MPL_1) + _ISC_DISCLAIMER + CODE
    assert long_text_detector().detect(text=text) == []


def test_certifi_answers_by_the_notice() -> None:
    # 0.6387 by its text alone: the notice is 25 of its 133 words.
    top = docs_text_detector().detect(text=CERTIFI)[0]
    assert (top["expression"], top["score"]) == ("MPL-2.0", 0.9185)


_RANKED = ["MPL-2.0", "MPL-2.0-no-copyleft-exception", "NPL-1.1", "Zlib"]


@pytest.mark.parametrize(
    ("text", "held", "kept"),
    [
        # Two licences: neither the notice's, a near copy of it (NPL-1.1),
        # nor the text held (a disclaimer alone is half of 0BSD).
        (MPL_2, ["Zlib"], []),
        # Half of the notice's own text, in its twin's row, is no other text.
        (
            NO_COPYLEFT,
            ["MPL-2.0"],
            _RANKED,
        ),
        (MPL_2, [], _RANKED),
        # A notice beside another name: three licences, none the answer.
        (BESIDE[0], ["Zlib"], []),
    ],
    ids=["other", "own-twin", "none", "shared"],
)
def test_a_notice_beside_another_text_holds_its_licence_back(
    text: str, held: list[str], kept: list[str]
) -> None:
    texts = create_autospec(TextCandidates, instance=True)
    texts.held.return_value = held
    ranked = [im(i, 0.5) for i in _RANKED]
    found = notice_beside_texts(ranked, texts, text, docs_text_detector().db)
    assert ids(found) == kept
