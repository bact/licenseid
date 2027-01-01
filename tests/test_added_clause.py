# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""An input that names the Commons Clause gets no answer from its text, and
says why (``licenseid.addedclause``, roadmap item 99). The shapes are those of
46 files in npm and PyPI packages that answered the licence alone."""
# pylint: disable=missing-function-docstring

import json
import time
from collections.abc import Generator
from pathlib import Path

import pytest
from click.testing import CliRunner
from matcher_db import GPL2_ROWS, Lic, seeded_db
from timing import slack

from licenseid.addedclause import names_added_clause
from licenseid.cli import cli
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text

CLAUSE = """"Commons Clause" License Condition v1.0

The Software is provided to you by the Licensor under the License, as defined
below, subject to the following condition.

Without limiting other conditions in the License, the grant of rights under the
License will not include, and the License does not grant to you, the right to
Sell the Software.
"""
NOTICE = """Copyright 2026 A. Person

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
"""


def _full_text(license_id: str) -> str:
    folder = Path(__file__).parent / "fixtures" / "license-text-short"
    record = json.loads((folder / f"{license_id}.json").read_text(encoding="utf-8"))
    return str(record["license_text"])


MIT = _full_text("MIT")


@pytest.fixture(name="db_path", scope="module")
def _db_path() -> Generator[str, None, None]:
    rows = [
        *GPL2_ROWS,
        Lic("MIT", "MIT License", search_text=normalize_text(MIT)),
        Lic(
            "Apache-2.0",
            "Apache License 2.0",
            search_text=normalize_text(_full_text("Apache-2.0")),
        ),
    ]
    yield from seeded_db("test_added_clause", rows)


@pytest.mark.parametrize(
    "shape",
    [
        "{clause}\n{text}",
        "{text}\n{clause}",
        "MIT + Commons Clause License Condition\n\n{text}",  # the title alone
        "{text}\nCOMMONS CLAUSE RESTRICTION: NO SELLING\n",  # its own words
    ],
)
@pytest.mark.parametrize("licence", ["text", "notice"])
def test_a_text_beside_the_clause_is_no_answer(
    db_path: str, shape: str, licence: str
) -> None:
    text = MIT if licence == "text" else NOTICE
    detector = LicenseDetector(db_path)
    alone = detector.detect(text)[0]  # answered without it
    assert (alone["method"], alone["score"] >= 0.85) == ("text", True)
    assert detector.detect(shape.format(clause=CLAUSE, text=text)) == []


@pytest.mark.parametrize(
    ("text", "expression"),
    [
        (f"SPDX-License-Identifier: MIT\n\n{CLAUSE}", "MIT"),
        ("LicenseRef-MIT-Commons-Clause", "LicenseRef-MIT-Commons-Clause"),
        ('{"license": "MIT", "description": "No Commons Clause"}', "MIT"),
    ],
)
def test_a_declared_licence_stands(db_path: str, text: str, expression: str) -> None:
    (found, *_) = LicenseDetector(db_path).detect(text)
    assert found["expression"] == expression


def test_an_unread_tag_that_names_the_clause(db_path: str) -> None:
    """The tag is taken out of the text that is matched, not what it says."""
    detector = LicenseDetector(db_path)
    tag = "SPDX-License-Identifier: Foo WITH "
    assert detector.detect(f"{tag}Bar\nMIT License")
    assert detector.detect(f"{tag}Commons-Clause\nMIT License") == []


def test_the_record_says_added_clause(db_path: str) -> None:
    args = ["--db", db_path, "detect", "--text"]
    text = f"{MIT}\n{CLAUSE}"
    done = CliRunner().invoke(cli, [*args, text, "--json"])
    record = json.loads(done.stdout)
    assert done.exit_code == 1
    assert (record["reason"], record["texts"]) == ("added clause", ["MIT"])
    done = CliRunner().invoke(cli, [*args, "MIT License with Commons Clause", "-v"])
    assert (done.exit_code, "REASON=added clause" in done.stdout) == (1, True)


@pytest.mark.parametrize("name", ["Commons\u00a0Clause", "CommonsClauseLicense"])
def test_a_choice_beside_the_clause_is_no_answer(db_path: str, name: str) -> None:
    choice = "This project is dual licensed under MIT or Apache-2.0."
    detector = LicenseDetector(db_path)
    assert detector.detect(choice)
    assert detector.detect(f"{choice}\n\nSee {name}.") == []


def test_a_declared_licence_keeps_its_own_reason(db_path: str) -> None:
    text = f"SPDX-License-Identifier: GPL-2.0\n\n{CLAUSE}"
    args = ["--db", db_path, "detect", "--exact", "--json", "--text", text]
    record = json.loads(CliRunner().invoke(cli, [*args, "--variant=only"]).stdout)
    assert record["reason"] == "not exact"


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("the\n * Commons\n * Clause", True),
        ("Commons\n *" + " " * 13 + "Clause", True),
        ("Commons\r\n; Clause", True),
        ("Commons" + "\n" * 40 + "Clause", True),
        ("licenses/Commons/Clause", True),
        ("**Commons** **Clause**", True),
        ('"Commons" Clause', True),
        ("<b>Commons</b> Clause", True),
        ("Commons&nbsp;Clause", True),
        ("Commons\u00a0Clause", True),
        ("Commons\u2013Clause", True),
        ("LicenseRef_Apache_Commons_Clause", True),
        ("https://commonsclause.com/", True),
        ("CommonsClauseLicense.txt", True),
        ("COMMON\u2019S CLAUSE", True),
        ("Common Clause", True),
        ("The Common\u2019s\n * Clause", True),
        ("mit license (common clause)", True),
        ("mit, common-clause", True),
        ("It has a CommonClause", True),
        ("Common Clauses", True),
        ("Common ClauseV1", True),
        ("Common\n  // ClauseLicense", True),
        ('Commons<span class="font-weight-bold">Clause</span>', True),
        ("the common clausewitz", False),
        ("the Common\u2013Clause", True),
        ("Creative Commons, and the Commons Clause", True),
        ("a Creative Commons clause", False),
        ("Creative-Commons  clause", False),
        ("Creative\n * Commons clause", False),
        ("shares in common. Clause 3 applies", False),
        ("for the commons. Clause 3 applies", False),
        ("an uncommons clause", False),
        ("an UnCommon Clause", False),
        ("in the Commons (Clause 5)", False),
        ("a Creative Common clause", False),
        ("terms in common\nclause 3", False),
        ('#include "common/clause.h"', False),
        ("parse_common_clause(x)", False),
        ("Commons" + "\n" * 41 + "Clause", False),
    ],
)
def test_what_names_the_clause(text: str, named: bool) -> None:
    assert names_added_clause(text) is named


_MARKS = (
    " ",
    "\n",
    "\n//",
    "\n  //",
    "\n;",
    "\r\n",
    "/",
    "_",
    "<b>",
    "&nbsp;",
    "\n #",
    "-",
)


@pytest.mark.parametrize("mark", _MARKS)
@pytest.mark.parametrize("words", ["commons", "common", "creative commons", "common's"])
def test_the_reader_is_linear(words: str, mark: str) -> None:
    """No run of marks is read in two ways: that doubles the time with each."""
    gap = mark * 40
    text = gap.join([*words.split(), "x "]) * 200
    started = time.monotonic()
    assert not names_added_clause(text)
    assert time.monotonic() - started < slack(2)
