# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The check that the build of the release SBOM read ``LICENSE``."""
# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any

import pytest

from scripts.check_sbom_license_text import main

# As Pitloom 0.26.0 writes it.
READ = {
    "kind": "package-file",
    "method": "matched",
    "source": "LICENSE",
    "technique": "license-text",
    "tool": "licenseid 0.11.2",
}
STATED = {"kind": "build-backend", "tool": "hatchling 1.33.0", "value": "Apache-2.0"}


def sbom_of(folder: Path, license_claims: Any, kind: str = "Annotation") -> str:
    statement = json.dumps({"field": {"license": license_claims}})
    path = folder / "sbom.json"
    graph = [{"type": "software_Package"}, {"type": kind, "statement": statement}]
    path.write_text(json.dumps({"@graph": graph}), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize(
    "claims",
    [
        [{**STATED, "agrees": [{"source": "codemeta.json"}, READ]}],
        [STATED, {**READ, "value": "Apache-2.0"}],
        {**READ, "value": "Apache-2.0"},
    ],
    ids=["agrees", "own claim", "one claim, no list"],
)
def test_a_text_licenseid_read_passes(
    tmp_path: Path, claims: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--license", "Apache-2.0", sbom_of(tmp_path, claims)]) == 0
    assert "LICENSE_TEXT=Apache-2.0" in capsys.readouterr().out


@pytest.mark.parametrize(
    "claims",
    [
        [STATED],
        [STATED, {**READ, "value": "ECL-2.0"}],
        [{**STATED, "value": "MIT", "agrees": [READ]}],
        [{**STATED, "agrees": [{**READ, "source": "x.dist-info/LICENSE"}]}],
        [{**STATED, "agrees": [{**READ, "technique": "license-tag"}]}],
        [{**STATED, "agrees": [{**READ, "tool": "other 1.0"}]}],
        [{**STATED, "agrees": None}, "text", None],
        [],
    ],
    ids=[
        "metadata only",
        "read as another licence",
        "agrees on another licence",
        "text of a dependency",
        "not the text",
        "another tool",
        "odd claims",
        "none",
    ],
)
def test_a_text_licenseid_did_not_read_fails(
    tmp_path: Path, claims: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--license", "Apache-2.0", sbom_of(tmp_path, claims)]) == 1
    assert "no usable licence database" in capsys.readouterr().err


def test_only_an_annotation_holds_claims(tmp_path: Path) -> None:
    claims = [{**READ, "value": "Apache-2.0"}]
    path = sbom_of(tmp_path, claims, kind="software_File")
    assert main(["--license", "Apache-2.0", path]) == 1


def test_other_annotations_are_passed_over(tmp_path: Path) -> None:
    field = {"field": {"license": [{**READ, "value": "Apache-2.0"}]}}
    others: list[Any] = [None, "no JSON", "[]", '{"field": {}}', '{"kind": "run"}']
    graph: list[Any] = ["text", {"type": "Annotation"}]
    graph += [{"type": "Annotation", "statement": other} for other in others]
    path = tmp_path / "sbom.json"
    path.write_text(json.dumps({"@graph": graph}), encoding="utf-8")
    assert main(["--license", "Apache-2.0", str(path)]) == 1
    graph.append({"type": "Annotation", "statement": json.dumps(field)})
    path.write_text(json.dumps({"@graph": graph}), encoding="utf-8")
    assert main(["--license", "Apache-2.0", str(path)]) == 0


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"@graph": 1}'])
def test_what_is_no_sbom_fails(tmp_path: Path, text: str) -> None:
    path = tmp_path / "sbom.json"
    path.write_text(text, encoding="utf-8")
    assert main(["--license", "Apache-2.0", str(path)]) == 1
    assert main(["--license", "Apache-2.0", str(tmp_path / "none.json")]) == 1
