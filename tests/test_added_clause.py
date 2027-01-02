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

import licenseid
from licenseid.addedclause import clause_spans, names_added_clause
from licenseid.cli import cli
from licenseid.detector import LicenseDetector
from licenseid.errors import InvalidInputError
from licenseid.normalize import normalize_text
from licenseid.result import text_line

FIXTURES = Path(__file__).parent / "fixtures"
# The clause as real files give it (its text: <https://commonsclause.com/>).
CLAUSE = (FIXTURES / "commons-clause.txt").read_text(encoding="utf-8")
NOTICE = """Copyright 2026 A. Person

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy at http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software distributed
under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied.
"""


def _full_text(license_id: str) -> str:
    folder = FIXTURES / "license-text-short"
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
        ("Commons&#160;Clause", True),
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


def _fields(db_path: str, text: str) -> dict[str, object]:
    args = ["--db", db_path, "detect", "--json", "--text", text]
    fields: dict[str, object] = json.loads(CliRunner().invoke(cli, args).stdout)
    return fields


@pytest.mark.parametrize(
    "text",
    [
        CLAUSE,
        CLAUSE.replace("the Licensor", "Example Ltd"),  # as real files do
        "// " + CLAUSE.replace("\n", "\n// "),
        f"{CLAUSE}\n{CLAUSE}",  # named once
    ],
)
def test_the_whole_clause_is_named(db_path: str, text: str) -> None:
    record = _fields(db_path, f"{MIT}\n{text}")
    assert (record["clauses"], record["texts"]) == (["Commons-Clause-1.0"], ["MIT"])
    assert licenseid.clauses(f"{MIT}\n{text}") == ["Commons-Clause-1.0"]
    (found, *_) = LicenseDetector(db_path).detect(
        f"SPDX-License-Identifier: MIT\n\n{text}"
    )
    assert (found["expression"], found["clauses"]) == ("MIT", ["Commons-Clause-1.0"])
    line = text_line(found)
    assert "\tREASON=\tCLAUSES=Commons-Clause-1.0\tEXCEPTIONS=\t" in line


@pytest.mark.parametrize(
    "text",
    [
        "MIT License with Commons Clause",
        CLAUSE.replace("for a fee", "for no fee"),  # a changed term
        CLAUSE[: CLAUSE.index("Any")],  # the last sentence left out
        MIT,
    ],
)
def test_what_is_not_the_whole_clause_is_not_named(db_path: str, text: str) -> None:
    assert _fields(db_path, text)["clauses"] is None
    assert licenseid.clauses(text) is None


def test_clauses_reads_a_file_and_needs_no_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    path = tmp_path / "LICENSE"
    path.write_text(CLAUSE, encoding="utf-16")
    with pytest.raises(InvalidInputError, match="binary file"):
        licenseid.clauses(file_path=path)
    path.write_text(f"{MIT}\n{CLAUSE}", encoding="utf-8-sig")
    assert licenseid.clauses(file_path=path) == ["Commons-Clause-1.0"]
    assert [found.name for found in tmp_path.iterdir()] == ["LICENSE"]


def test_clauses_takes_one_input() -> None:
    assert licenseid.clauses("") is None
    with pytest.raises(InvalidInputError, match="input: missing"):
        licenseid.clauses()
    with pytest.raises(InvalidInputError, match="text: with file_path"):
        licenseid.clauses(MIT, file_path="LICENSE")
    with pytest.raises(TypeError, match="text must be str"):
        licenseid.clauses(b"MIT")  # type: ignore[arg-type]


def test_the_record_of_no_answer_holds_the_clause(db_path: str) -> None:
    args = ["--db", db_path, "detect", "-v", "--text", CLAUSE]
    done = CliRunner().invoke(cli, args)
    assert "\tREASON=added clause\tCLAUSES=Commons-Clause-1.0\tEXC" in done.stdout


def test_a_filtered_answer_keeps_the_clause(db_path: str) -> None:
    text = f"SPDX-License-Identifier: GPL-2.0\n\n{CLAUSE}"
    args = ["--db", db_path, "detect", "--exact", "--json", "--text", text]
    record = json.loads(CliRunner().invoke(cli, [*args, "--variant=only"]).stdout)
    assert (record["reason"], record["clauses"]) == (
        "not exact",
        ["Commons-Clause-1.0"],
    )


_CORE = CLAUSE[CLAUSE.index("Without") : CLAUSE.index("Software: example")]
_COPYRIGHT = "Copyright (c) 2024 Jane Doe"


@pytest.mark.parametrize(
    "text",
    [
        f"{CLAUSE}\n{MIT}",
        f"{MIT}\n{CLAUSE}",
        f"{MIT}\n{CLAUSE}\n{CLAUSE}",
        f"{_CORE}\n{_COPYRIGHT}\n\n{MIT[MIT.index('Permission') :]}",
        f"{_COPYRIGHT}. {_CORE}\n{MIT}",
        MIT.replace("THE SOFTWARE IS", f"{_CORE}\nTHE SOFTWARE IS"),
    ],
    ids=["above", "below", "twice", "copyright", "one-line", "within"],
)
def test_compare_names_the_clause_of_each_run(db_path: str, text: str) -> None:
    """Every word of the clause that is in a run is in one that names it."""
    compared = LicenseDetector(db_path).compare(text, "MIT")
    assert compared["status"] == "compared" and compared["runs"]
    assert any(run["clause"] == "Commons-Clause-1.0" for run in compared["runs"])
    for run in compared["runs"]:
        words = run["file_words"] or ""
        of_clause = any(w in words for w in ("foregoing sell means", "also include"))
        assert bool(run["clause"]) >= of_clause, run


def test_compare_names_no_clause_where_none_is_held(db_path: str) -> None:
    detector = LicenseDetector(db_path)
    for text in (f"{MIT}\nNot for sale.", f"{MIT}\n{_CORE.replace('a fee', 'fee')}"):
        runs = detector.compare(text, "MIT")["runs"]
        assert runs and all(run["clause"] is None for run in runs)


def test_a_run_that_only_touches_the_clause_has_no_name(db_path: str) -> None:
    text = f"{MIT}\n{_COPYRIGHT}\n{_CORE}\n{_COPYRIGHT}\n"
    runs = LicenseDetector(db_path).compare(text, "MIT")["runs"]
    assert runs is not None
    after = [(run["copyright"], run["clause"]) for run in runs[-3:]]
    assert after == [(True, None), (False, "Commons-Clause-1.0"), (True, None)]


def test_where_the_clause_stands() -> None:
    words = normalize_text(_CORE).split()
    size = len(words)
    assert clause_spans(["x", "y", *words, "z", *words]) == [
        (2, 2 + size),
        (3 + size, 3 + 2 * size),
    ]
    assert not clause_spans([*words[:-1], "notices"])
    assert not clause_spans([])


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
