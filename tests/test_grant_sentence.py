# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A GNU notice's "-only" grant is sure only where one grant sentence ties
the licence's name to its version (``gplheaders.HeaderGrant.granted``,
roadmap item 89): prose that names a GNU licence near a version number, an
FAQ, a negation, an exception text, is none."""
# pylint: disable=missing-function-docstring

import re
import time

import pytest
from timing import slack

from licenseid import variants
from licenseid.gplheaders import (
    _RE_CHOICE,
    _RE_CLEAN_TAIL,
    _RE_GRANT_LEAD,
    _RE_NAME_TO_VERSION,
    _RE_REDISTRIBUTE,
    _RE_SENTENCE_END,
    header_grants,
    licence_grants,
    sole_grant,
)
from licenseid.types import Variant

GPL = "GNU General Public License"
LGPL = "GNU Lesser General Public License"
# The first paragraph of the List's Qt-LGPL-exception-1.1: no grant.
QT_EXCEPTION = f"""As an additional permission to the {LGPL} version
2.1, the object code form of a "work that uses the Library" may incorporate
material from a header file that is part of the Library."""


def _granted(text: str) -> list[tuple[str, bool]]:
    return [(g.license_id, g.granted) for g in header_grants(text)]


@pytest.mark.parametrize(
    "text",
    [
        (
            "This program is free software: you can redistribute it and/or modify "
            f"it under the terms of the {GPL} as published by the Free Software "
            "Foundation, version 3."
        ),
        (
            "/*\n * This program is free software; you can redistribute it and/or\n"
            f" * modify it under the terms of the {GPL} version 3 as\n"
            " * published by the Free Software Foundation.\n */"
        ),
        (
            "This library is free software; you may redistribute it and/or modify "
            f"it under the terms of the {GPL} as "
            "published by the Free Software Foundation; version 3 of the License."
        ),
        f"# Licensed under the {GPL} v3",
        f"Copyright 2020 Foo. Released under the {GPL}, version 3.",
        f"This file is licensed under the {GPL} version 3.",
        f"This software is distributed under the terms and conditions of the {GPL} v3.",
        f"This project is free software, made available under the {GPL} v3.",
        f"README\r\n\r\nLicensed under the {GPL} v3",
        f'Licensed under the {GPL} ("GPL") version 3 of the License, dated June, 2007.',
        (
            f"Licensed under the {GPL} as published by the Free Software Foundation in"
            " version 3."
        ),
    ],
    ids=[
        "notice",
        "comment",
        "semicolon",
        "first-word",
        "after-sentence",
        "this-file",
        "conditions",
        "made-available",
        "crlf",
        "short-name",
        "foundation-in",
    ],
)
def test_a_grant_sentence_states_the_grant(text: str) -> None:
    assert _granted(text) == [("GPL-3.0-only", True)]


@pytest.mark.parametrize(
    "text",
    [
        # An FAQ: the subject is another work.
        (
            "Q: Can I use FooLib in a project that is distributed under the "
            f"{GPL} version 3?"
        ),
        # A negation, the version in another sentence.
        (
            f"This file is NOT licensed under the {GPL}. It was tested with Python "
            "version 3 on Linux."
        ),
        f"Nothing here is covered by the {GPL} any more. Install CMake version 3.",
        # A word between the verb and the name.
        f"This program is licensed under the MIT licence, unlike the {GPL} version 3.",
        f"It can be combined with code under the {GPL} version 3.",
        # The version is in the next sentence.
        f"This program is licensed under the {GPL}. Version 3 is attached.",
        f"This program is licensed under the {GPL}\n\nversion 3 is attached.",
        f"This program is licensed under the {GPL}\r\n\r\nVersion 3 of Python.",
        # A version of the same sentence that is not the name's.
        f"This program is licensed under the {GPL}, and requires Python version 3.",
        # Words before the subject.
        f"None of the code is licensed under the {GPL} version 3.",
        f"If this library is licensed under the {GPL} version 3, ship its source.",
        # Another work: a dependency of a README.
        f"The library is licensed under the {GPL} version 3, so install it apart.",
        # More terms after the version.
        f"This file is licensed under the {GPL} version 3 or the MIT License.",
        f"This library is distributed under the {GPL} version 3 with this exception.",
        f"This program is licensed under the {GPL} version 3 except the vendor files.",
        f"This program is licensed under the {GPL} version 3, but not its manual.",
        # A question.
        f"Licensed under the {GPL} version 3? No: this project uses the MIT License.",
    ],
    ids=[
        "faq",
        "negation",
        "cmake",
        "word-between",
        "no-subject",
        "next-sentence",
        "blank-line",
        "crlf-blank-line",
        "python-version",
        "none-of",
        "if-this",
        "dependency",
        "choice",
        "with",
        "except",
        "but",
        "question",
    ],
)
def test_prose_near_a_gnu_name_states_no_grant(text: str) -> None:
    assert _granted(text) == [("GPL-3.0-only", False)]


def test_an_exception_text_states_no_grant() -> None:
    assert {granted for _, granted in _granted(QT_EXCEPTION)} == {False}


def test_an_exception_text_that_holds_a_notice_states_its_grant() -> None:
    # 389-exception and CLISP-exception-2.0 open with the GPL's notice: a
    # file that holds one is GPL-2.0-only beside the exception.
    text = (
        "This Program is free software; you can redistribute it and/or modify "
        f"it under the terms of the {GPL} as published by the Free Software "
        "Foundation; version 2 of the License.\n\nIn addition, as a special "
        "exception, Red Hat, Inc. gives You the additional right to link."
    )
    assert _granted(text) == [("GPL-2.0-only", True)]


@pytest.mark.parametrize(
    ("text", "shared"),
    [
        (f"Licensed under the {GPL} version 3 or later, or the MIT License.", True),
        (f"Licensed under the {GPL} v3.0 or later, or commercial terms.", True),
        (f"Licensed under the {LGPL} version 2.1 or the Mozilla Public License.", True),
        # The "or" of a grant joins nothing.
        (
            (
                f"Licensed under the {GPL}; either version 3 of the License, or (at "
                "your option) any later version."
            ),
            False,
        ),
        (f"Licensed under the {GPL} v3.0 or later.", False),
        (f"Licensed under the {GPL} version 3. Or ask us for MIT terms.", False),
        # An exception is no choice; a new line with a capital ends a header
        # with no full stop, one with "Or" does not.
        (f"Licensed under the {GPL} version 3, with the Classpath exception.", False),
        (f"Licensed under the {GPL} version 3\n * Contributions welcome, but", False),
        (f"Licensed under the {GPL} version 3\n * Or the MIT License.", True),
    ],
    ids=[
        "or-later-or-mit",
        "commercial",
        "lgpl-or-mpl",
        "notice",
        "v3",
        "next",
        "exception",
        "new-line",
        "new-line-or",
    ],
)
def test_a_grant_shared_with_more_terms_is_one_half(text: str, shared: bool) -> None:
    # Roadmap item 88: "or later" or not, the sentence grants a choice.
    assert [g.shared for g in header_grants(text)] == [shared]


def test_a_debian_file_of_several_licences_states_no_grant() -> None:
    # Each "License:" stanza of a DEP-5 file covers some files only.
    notice = (
        "This program is free software; you can redistribute it and/or modify it "
        f"under the terms of the {GPL} version 3."
    )
    one = f"Files: *\nLicense: GPL-3\n {notice}\n"
    assert _granted(one) == [("GPL-3.0-only", True)]
    several = one + "\nFiles: lib/*\nLicense: public-domain\n"
    assert _granted(several) == [("GPL-3.0-only", False)]


def test_a_sentence_start_out_of_reach_is_no_first_word() -> None:
    # 300 characters back and no sentence end: the sentence's head, "is
    # not", is out of reach, so "licensed" is no first word.
    gap = " " * 300
    assert _granted(f"This file is not{gap}licensed under the {GPL} v3") == [
        ("GPL-3.0-only", False)
    ]
    assert _granted(f"This file is not. {gap[:250]}Licensed under the {GPL} v3") == [
        ("GPL-3.0-only", True)
    ]


def test_each_licence_is_given_once_by_its_surest_grant() -> None:
    text = (
        f"Unlike the {GPL} version 2, this is a notice. This program is free "
        f"software; you can redistribute it and/or modify it under the terms of "
        f"the {GPL} version 2."
    )
    assert [g.granted for g in header_grants(text)] == [False, True]
    assert [(g.license_id, g.granted) for g in licence_grants(text)] == [
        ("GPL-2.0-only", True)
    ]
    doubted = text.replace("version 2.", "version 2 or greater.")
    assert [(g.license_id, g.granted) for g in licence_grants(doubted)] == [
        ("GPL-2.0-only", False)
    ]


def test_a_whole_input_that_is_one_notice_states_its_grant() -> None:
    # The second name reads no grant sentence; the input is still one notice.
    text = f"Licensed under the {GPL} version 2 ({GPL} version 2)"
    assert [g.granted for g in header_grants(text)] == [True, False]
    grant = sole_grant(text)
    assert grant is not None and (grant.license_id, grant.granted) == (
        "GPL-2.0-only",
        True,
    )
    bare = sole_grant(f"{GPL} v2")
    assert bare is not None and bare.granted
    asked = sole_grant(f"{GPL} v2?")
    assert asked is not None and not asked.granted


@pytest.mark.parametrize(
    ("variant", "text", "answer"),
    [
        ("as-written", "Foundation, version 2.", "GPL-2.0"),
        ("as-written", f"{GPL} version 2 only.", "GPL-2.0-only"),
        # An "only" that is not the licence's.
        ("as-written", f"{GPL} version 2. For internal use only.", "GPL-2.0"),
        ("as-written", "", "LGPL-2.1"),
        ("auto", "", "LGPL-2.1-only"),
        ("only", "", "LGPL-2.1-only"),
        ("or-later", "", "LGPL-2.1-only"),
    ],
)
def test_a_notice_id_is_bare_only_as_written(
    variant: Variant, text: str, answer: str
) -> None:
    lic_id = "GPL-2.0-only" if text else "LGPL-2.1-only"
    with variants.reading(variant):
        assert variants.notice_id(lic_id, text) == answer
        assert variants.notice_id("MIT", text) == "MIT"


@pytest.mark.parametrize(
    ("pattern", "how"),
    [
        (_RE_GRANT_LEAD, "fullmatch"),
        (_RE_NAME_TO_VERSION, "fullmatch"),
        (_RE_REDISTRIBUTE, "search"),
        (_RE_CLEAN_TAIL, "fullmatch"),
        (_RE_CHOICE, "match"),
        (_RE_SENTENCE_END, "search"),
    ],
    ids=["lead", "gap", "redistribute", "tail", "choice", "end"],
)
def test_the_grant_regexes_do_not_backtrack(pattern: re.Pattern[str], how: str) -> None:
    # Each as the reader calls it.
    call = getattr(pattern, how)
    for text in (
        "x" + " " * 10_000,
        "under" + " *" * 5_000,
        "this program is" + " \t" * 5_000,
        "as published by" + " \r\n" * 5_000,
        " " * 10_000 + "1",
    ):
        start = time.monotonic()
        call(text)
        assert time.monotonic() - start < slack(0.05)


def test_an_exception_doubts_and_a_new_line_ends_the_grant() -> None:
    # Roadmap item 88: "with" is no choice, but no sure ID either; a header
    # with no full stop ends at a new line that starts with a capital.
    notice = f"Licensed under the {GPL} version 3"
    assert _granted(f"{notice}, with the Classpath exception.") == [
        ("GPL-3.0-only", False)
    ]
    assert _granted(f"{notice}\n * Contributions welcome, but sign off.") == [
        ("GPL-3.0-only", True)
    ]
    assert _granted(f"{notice}\n * or the MIT License.") == [("GPL-3.0-only", False)]


def test_the_gpl_appendix_sample_notice_grants_nothing() -> None:
    # Its "or later" phrase is read off as the sample's, not the input's:
    # the "-only" reading left is no grant either.
    text = (
        "How to Apply These Terms to Your New Programs\n\n<one line to give "
        "the program's name and a brief idea of what it does.>\nCopyright (C) "
        "<year> <name of author>\n\nThis program is free software: you can "
        f"redistribute it and/or modify it under the terms of the {GPL} as "
        "published by the Free Software Foundation, either version 3 of the "
        "License, or (at your option) any later version."
    )
    assert _granted(text) == [("GPL-3.0-only", False)]


@pytest.mark.parametrize(
    "tail",
    [
        " and newer",
        " and all later versions",
        " onwards",
        " & later",
        " (and any later one)",
        " until the next release",
    ],
)
def test_only_the_known_words_may_follow_the_version(tail: str) -> None:
    # A grant no reader knows is no sure "-only" grant (an allowlist).
    assert _granted(f"This program is licensed under the {GPL} version 2{tail}.") == [
        ("GPL-2.0-only", False)
    ]


@pytest.mark.parametrize(
    "tail",
    [
        " of the License",
        " only",
        " only, version only",
        " (only)",
        " as published by the Free Software Foundation",
        ", dated June, 2007",
        " (GPLv2)",
        ' (the "GPL")',
    ],
)
def test_the_known_words_after_the_version_keep_the_grant(tail: str) -> None:
    assert _granted(f"This program is licensed under the {GPL} version 2{tail}.") == [
        ("GPL-2.0-only", True)
    ]


@pytest.mark.parametrize(
    "rest",
    [
        "As a special exception, you may link this library with OpenSSL.",
        "Additional permission under GNU GPL version 3 section 7 applies.",
        "This file is provided under a dual BSD/GPLv2 license.",
        "Everything else is MIT licensed.",
    ],
    ids=["exception", "permission", "bsd", "mit"],
)
def test_other_terms_anywhere_doubt_the_only_grant(rest: str) -> None:
    notice = f"This program is licensed under the {GPL} version 2."
    grants = list(header_grants(f"{notice}\n\n{rest}"))
    assert [(g.granted, g.doubted) for g in grants][:1] == [(True, True)]
    # Lower-case words are no licence's name: "mit" in German, "isc".
    assert [g.doubted for g in header_grants(f"{notice} Fragen mit uns.")] == [False]


P = (
    "This program is free software; you can redistribute it and/or modify it "
    f"under the terms of the {GPL} as published by the Free Software "
    "Foundation; "
)


@pytest.mark.parametrize(
    ("text", "shared"),
    [
        # A choice right after the grant, past a dash, "at your option",
        # "under the terms of the".
        (f"{P}version 2 - or the MIT License.", True),
        (f"{P}version 2 and/or the Apache License 2.0.", True),
        (f"{P}version 2, alternatively under the Apache License 2.0.", True),
        (f"{P}version 2; or, at your option, the MIT License.", True),
        (f"{P}version 2 or version 3.", True),
        (
            (
                "This library is free software; you can redistribute it and/or modify "
                f"it under the terms of either the {LGPL} version 2.1 or the Mozilla "
                "Public License version 1.1."
            ),
            True,
        ),
        # An "or" that joins something else, or no licence after it.
        (f"{P}version 2 or greater.", False),
        (f"{P}version 2 (see COPYING or LICENSE for details).", False),
        (
            (
                f"{P}version 2 of the License, or (at your option) any later version; "
                "see the file COPYING or http://www.gnu.org/licenses/."
            ),
            False,
        ),
        (f"{P}version 2 or later, but WITHOUT ANY WARRANTY.", False),
        (f"{P}version 2, which you can find at https://gnu.org or in COPYING.", False),
    ],
    ids=[
        "dash",
        "and-or",
        "alternatively",
        "option",
        "version",
        "either",
        "greater",
        "see",
        "or-later-see",
        "warranty",
        "find",
    ],
)
def test_a_choice_touches_the_grant(text: str, shared: bool) -> None:
    # Roadmap item 88's review: an "or" further on is no choice.
    assert [g.shared for g in header_grants(text)][:1] == [shared]
