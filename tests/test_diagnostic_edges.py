# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Edges of the diagnostic writers: a closed standard error, an empty status,
a command without --help, a warning filter's compiled pattern."""
# pylint: disable=missing-function-docstring,protected-access

import io
import re
import sys

import click
import pytest

from licenseid import console, warning
from licenseid.output import EchoHelpCommand


def test_a_closed_stderr_takes_a_line_without_a_crash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed = io.TextIOWrapper(io.BytesIO())
    closed.close()
    monkeypatch.setattr(sys, "stderr", closed)
    console.error("output: write failed")  # nothing raised


def test_an_empty_status_leaves_the_line_as_it_was(
    capsys: pytest.CaptureFixture[str],
) -> None:
    for opened in (False, True):
        console.status("Preparing", end="" if opened else "\n")
        console.status("", end="")
        assert console._state["line_open"] is opened
    console.end_line()
    assert capsys.readouterr().err == "Preparing\nPreparing\n"


def test_a_command_without_help_gets_no_help_option() -> None:
    command = EchoHelpCommand("x", add_help_option=False)
    assert command.get_help_option(click.Context(command)) is None


@pytest.mark.parametrize(
    ("pattern", "value", "matched"),
    [
        (None, "anything", True),
        ("licenseid", "licenseid", True),
        ("licenseid", "licenseid.x", False),
        (re.compile("licenseid"), "licenseid.x", True),  # from the start
        (re.compile("x"), "licenseid.x", False),
    ],
)
def test_a_filter_field_matches_as_cpython_reads_it(
    pattern: re.Pattern[str] | str | None, value: str, matched: bool
) -> None:
    assert warning._matches(pattern, value) is matched
