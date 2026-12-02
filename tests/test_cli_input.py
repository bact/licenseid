# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Unit tests for the CLI's --text handling: taken as written (escapes were
decoded), with file and stdin line ends."""
# pylint: disable=missing-function-docstring

import errno
import os
import sys
from types import SimpleNamespace

import click
import pytest

from licenseid.cli import cli
from licenseid.cliinput import read_input, read_text_option


@pytest.mark.parametrize(
    "text",
    [
        "a\\nb\\tc",
        "\\u00e9 \\x41",
        "back\\\\nslash",
        "\\N{BULLET}",
        "C:\\temp\\new",  # a Windows path reads as typed
        "Copyright \u00a9 Zo\u00eb \u20ac\\n",
    ],
    ids=[
        "newline_tab",
        "hex_unicode",
        "backslashes",
        "named",
        "windows_path",
        "non_ascii",
    ],
)
def test_text_is_taken_as_written(text: str) -> None:
    """A backslash is a backslash: no escape is decoded."""
    assert read_text_option(click.Context(cli), text) == text


@pytest.mark.parametrize("text", ["a\r\nb", "a\rb"])
def test_text_option_line_ends_match_file_input(text: str) -> None:
    """--text gets the same LF line ends as file or stdin input."""
    assert read_text_option(click.Context(cli), text) == "a\nb"


def test_blank_text_is_refused_by_the_reader_too() -> None:
    """checked_inputs refuses it first; the reader keeps its own guard."""
    with pytest.raises(click.exceptions.Exit) as raised:
        read_text_option(click.Context(cli), " \r\n")
    assert raised.value.exit_code == 2


def test_a_failed_read_of_stdin_is_unreadable(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def eio() -> bytes:  # a lost terminal
        raise OSError(errno.EIO, os.strerror(errno.EIO))

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=SimpleNamespace(read=eio)))
    with pytest.raises(click.exceptions.Exit) as raised:
        read_input(click.Context(cli), None)
    assert raised.value.exit_code == 2
    assert capsys.readouterr().err == (
        f"ERROR: input: unreadable: stdin: {os.strerror(errno.EIO)}\n"
    )
