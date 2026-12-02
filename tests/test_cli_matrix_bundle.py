# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The CLI matrix gives one verdict with or without a packaged bundle.

A wheel ships the SPDX bundle, so a failed ``update`` download falls back to
it and exits 0; an editable install has none and exits 1. The three cells
that fail the download (``D4-001``, ``D4-002``, ``D8-003``) carry both
expectations (``Cell.with_bundle``), and the interpreter is asked which it
has (``config._has_bundle``).
"""

from __future__ import annotations

import stat
from pathlib import Path

import pytest
from cli_matrix_env import make_cell, make_config, make_file_db, make_result

from tools.cli_matrix import judge as judge_mod
from tools.cli_matrix.cells import build_cells
from tools.cli_matrix.config import Interpreter, Workspace, _has_bundle
from tools.cli_matrix.model import WithBundle
from tools.cli_matrix.runner import run_cell

PACKAGED_ERR = "WARNING: x: download failed; using packaged data v3.29.0\n"
CELL = {
    "kind": "update",
    "progress": True,
    "exp_exit": 1,
    "with_bundle": WithBundle(exp_exit=0, exp_err="using packaged data v"),
}


def _verdict(bundled: bool, rc: int, err: str = "") -> str:
    """The verdict of the failed-download cell for one run."""
    result = make_result(rc=rc, err=err, bundled=bundled)
    return judge_mod.judge(make_cell(**CELL), result)[0]


@pytest.mark.parametrize(
    ("bundled", "rc", "err", "expected"),
    [
        pytest.param(False, 1, "", "PASS", id="no-bundle-fails"),
        pytest.param(False, 0, "", "FLAG", id="no-bundle-succeeds"),
        pytest.param(True, 0, PACKAGED_ERR, "PASS", id="bundle-falls-back"),
        pytest.param(True, 1, PACKAGED_ERR, "FLAG", id="bundle-still-fails"),
        pytest.param(True, 0, "", "FLAG", id="bundle-without-the-warning"),
    ],
)
def test_expectation_follows_the_bundle(
    bundled: bool, rc: int, err: str, expected: str
) -> None:
    """Each side keeps its own exit status; neither hides the other's."""
    assert _verdict(bundled, rc, err) == expected


def test_a_result_without_the_key_is_judged_without_a_bundle() -> None:
    """An old results row has no ``bundled``: the plain expectation holds."""
    result = make_result(rc=1)
    assert judge_mod.judge(make_cell(**CELL), result)[0] == "PASS"


def test_the_download_failure_cells_carry_both_expectations() -> None:
    """D4-001, D4-002 and D8-003 are the ones, and no other cell is."""
    both = {c.id for c in build_cells().cells if c.with_bundle is not None}
    assert both == {"D4-001", "D4-002", "D8-003"}


def _fake_python(path: Path, answer: str) -> Path:
    """A script that prints *answer*, standing in for an interpreter."""
    path.write_text(f"#!/bin/sh\necho {answer}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("True", True), ("False", False), ("", False), ("Traceback", False)],
)
def test_the_interpreter_is_asked_for_its_bundle(
    tmp_path: Path, answer: str, expected: bool
) -> None:
    """Only the word ``True`` from the probe means a bundle is shipped."""
    python = _fake_python(tmp_path / "python", answer)
    workspace = Workspace(*([tmp_path] * 6))
    assert _has_bundle(python, workspace) is expected


def test_a_missing_interpreter_has_no_bundle(tmp_path: Path) -> None:
    """A probe that cannot run is no bundle, not a crash."""
    workspace = Workspace(*([tmp_path] * 6))
    assert _has_bundle(tmp_path / "absent", workspace) is False


def test_the_run_records_the_interpreters_bundle(tmp_path: Path) -> None:
    """``run_cell`` copies ``Interpreter.bundled`` into the result row."""
    config = make_config(
        tmp_path / "out", make_file_db(tmp_path / "src" / "licenses.db")
    )
    base = config.interpreters[0]
    for flag in (True, False):
        interpreter = Interpreter(
            base.label, base.python, base.script, base.launcher, flag
        )
        cell = make_cell(cmd="true")
        result = run_cell(cell, "bash", interpreter, config.workspace)
        assert result["bundled"] is flag
