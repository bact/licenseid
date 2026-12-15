# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The import contracts of ``pyproject.toml`` name the CLI modules by hand:
a new ``cli*`` module must join them, or a library module could import it
unseen (``lint-imports`` checks only the modules a contract names)."""

import sys
from pathlib import Path

import pytest

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10: no tomllib; skip rather than add a dependency
    tomllib = pytest.importorskip("tomli")

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "licenseid"
#: The modules of the CLI that are not named ``cli*``.
OTHER_CLI = {"output", "usage"}


def _cli_contract() -> dict[str, list[str]]:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    contracts = config["tool"]["importlinter"]["contracts"]
    (contract,) = [c for c in contracts if c["type"] == "protected"]
    return {
        key: list(contract[key]) for key in ("allowed_importers", "protected_modules")
    }


def test_the_cli_contract_names_every_cli_module() -> None:
    """Both lists hold the modules on disk, no more and no fewer."""
    on_disk = {
        f"licenseid.{path.stem}"
        for path in PACKAGE.glob("*.py")
        if path.stem.startswith("cli") or path.stem in OTHER_CLI
    }
    contract = _cli_contract()
    assert set(contract["allowed_importers"]) == on_disk
    assert set(contract["protected_modules"]) == on_disk | {"click"}
