# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A manifest field that is a List name with an end mark is not exact, as
``resolve()`` is not for it (``separator``): the name lookup left the mark
off (roadmap item 83). Before, a name in use (``MIT License.``) and the name
of a deprecated ID that ``detect()`` reads only by name (``wxWindows Library
License.``) were exact; a name the prose rule also reads (``Nunit License.``)
was not. A tag is judged by its leading expression and stays as it was."""
# pylint: disable=missing-function-docstring

import json
from pathlib import Path

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import

from licenseid import LicenseDatabase, resolve
from licenseid.detector import LicenseDetector

#: Each field value, the answer, and whether it is exact.
FIELDS = [
    ("MIT License", "MIT", True),
    ("MIT License.", "MIT", False),
    ("MIT License;", "MIT", False),
    ("MIT License,", "MIT", False),
    ("MIT License:", "MIT", False),
    ("MIT License ", "MIT", True),  # white space is no cut
    ("MIT License\t", "MIT", True),
    ("MIT License\u00a0", "MIT", True),
    ("wxWindows Library License", "wxWindows", True),
    ("wxWindows Library License.", "wxWindows", False),
    ("Nunit License.", "Nunit", False),
    ("GNU General Public License v2.0 only", "GPL-2.0-only", True),
    ("GNU General Public License v2.0 only.", "GPL-2.0-only", False),
    ('BSD 3-Clause "New" or "Revised" License.', "BSD-3-Clause", False),
]


def _top(
    db: LicenseDatabase, text: str | None = None, file_path: str | None = None
) -> tuple[str | None, bool | None]:
    found = LicenseDetector(db.db_path).detect(text, file_path=file_path)
    return (found[0]["expression"], found[0]["exact"]) if found else (None, None)


@pytest.mark.parametrize(("value", "expression", "exact"), FIELDS)
def test_a_json_field_with_an_end_mark_is_not_exact(
    bundle_db: LicenseDatabase, value: str, expression: str, exact: bool
) -> None:
    text = json.dumps({"license": value})
    assert _top(bundle_db, text=text) == (expression, exact)


@pytest.mark.parametrize(("value", "expression", "exact"), FIELDS)
def test_a_pyproject_field_is_judged_as_a_json_one(
    bundle_db: LicenseDatabase,
    tmp_path: Path,
    value: str,
    expression: str,
    exact: bool,
) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text(
        f'[project]\nname = "x"\nlicense = {json.dumps(value)}\n', encoding="utf-8"
    )
    assert _top(bundle_db, file_path=str(path)) == (expression, exact)


@pytest.mark.parametrize("value", ["MIT License.", "wxWindows Library License."])
def test_resolve_does_not_call_the_cut_name_exact(
    bundle_db: LicenseDatabase, value: str
) -> None:
    steps = [step["kind"] for step in resolve(value, bundle_db)["steps"]]
    assert steps[0] == "separator"


def test_a_tag_with_a_name_and_an_end_mark_is_as_it_was(
    bundle_db: LicenseDatabase,
) -> None:
    text = "SPDX-License-Identifier: MIT License."
    assert _top(bundle_db, text=text) == ("MIT", True)
