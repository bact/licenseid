# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Each name of ``vulture_whitelist.py`` is defined in the modules its line
names, and only there: vulture matches a name anywhere in ``src/``, so a dead
namesake elsewhere would hide, and a name defined nowhere is a stale line."""
# pylint: disable=missing-function-docstring

import ast
import re
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_ENTRY = re.compile(r"^(\w+)  # ([\w, ]+)(?::.*)?$")


def entries(text: str) -> dict[str, set[str]]:
    """Each name of the whitelist *text* and the modules its line names."""
    found: dict[str, set[str]] = {}
    for line in text.split('"""')[-1].splitlines():  # after the docstring
        if line[:1].isalpha() or line.startswith("_"):
            match = _ENTRY.match(line)
            assert match, f"no modules named: {line}"
            found[match[1]] = set(match[2].split(", "))
    return found


def _stored(node: ast.AST) -> list[str]:
    """The names *node* defines: a def, a class, an assigned name or
    attribute."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Store):
        return [node.id if isinstance(node, ast.Name) else node.attr]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]  # a field: "name: str" stores nothing
    return []


def definitions(package: Path) -> dict[str, set[str]]:
    """Each name defined in *package* and the modules that define it."""
    found: dict[str, set[str]] = defaultdict(set)
    for path in package.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            for name in _stored(node):
                found[name].add(path.stem)
    return found


def _wrong(listed: dict[str, set[str]], package: Path) -> dict[str, set[str]]:
    defined = definitions(package)
    return {n: m for n, m in listed.items() if defined.get(n, set()) != m}


def test_each_name_is_defined_only_where_its_line_says() -> None:
    listed = entries((ROOT / "vulture_whitelist.py").read_text(encoding="utf-8"))
    assert len(listed) == 38
    assert _wrong(listed, ROOT / "src" / "licenseid") == {}


@pytest.mark.parametrize(
    ("files", "wrong"),
    [
        ({"resolvertypes": "class T(TypedDict):\n    trust: str\n"}, False),
        (
            {
                "resolvertypes": "class T(TypedDict):\n    trust: str\n",
                "other": "def trust() -> None: ...\n",
            },
            True,
        ),
        ({"resolvertypes": "x = 1\n"}, True),
    ],
    ids=["field", "dead-namesake", "stale"],
)
def test_a_namesake_or_a_stale_line_fails(
    tmp_path: Path, files: dict[str, str], wrong: bool
) -> None:
    for module, source in files.items():
        (tmp_path / f"{module}.py").write_text(source, encoding="utf-8")
    listed = entries("trust  # resolvertypes: a field\n")
    assert bool(_wrong(listed, tmp_path)) is wrong
