# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Unit tests for licenseid.textinput: how input bytes become match text."""
# pylint: disable=missing-function-docstring

import ast
import os
import re
import threading
import unicodedata
from pathlib import Path

import pytest
from conftest import GivenWarnings, posix_only
from db_asserts import probe_read_does_not_hang
from input_payloads import PAYLOADS, Payload

import licenseid
from licenseid.errors import InvalidInputError
from licenseid.textinput import (
    decode_input,
    has_lone_surrogate,
    read_text_file,
    reject_lone_surrogate,
)

_TEXT = [p for p in PAYLOADS if p.text is not None]
_BINARY = [p for p in PAYLOADS if p.text is None]
_WARNING = "WARNING: input: not UTF-8, read as Latin-1: {}\n"


@pytest.mark.parametrize("payload", _TEXT, ids=lambda p: p.name)
def test_text_decodes_with_the_warning_only_for_latin1(
    payload: Payload, given: GivenWarnings
) -> None:
    assert decode_input(payload.data, "LICENSE") == payload.text
    expected = _WARNING.format("LICENSE") if payload.latin1 else ""
    assert given.lines() == expected


@pytest.mark.parametrize("payload", _BINARY, ids=lambda p: p.name)
def test_any_nul_byte_is_binary(payload: Payload) -> None:
    """The binary rule applies whether or not the bytes happen to be valid
    UTF-8, so the same text is not accepted or rejected by accident."""
    with pytest.raises(InvalidInputError, match=r"^input: binary file: f$"):
        decode_input(payload.data, "f")


@pytest.mark.parametrize("payload", PAYLOADS, ids=lambda p: p.name)
def test_a_file_is_read_as_its_bytes_are_decoded(
    payload: Payload, tmp_path: Path, given: GivenWarnings
) -> None:
    """read_text_file is decode_input over the file's bytes, named by its path."""
    path = tmp_path / "LICENSE"
    path.write_bytes(payload.data)
    if payload.text is None:
        with pytest.raises(
            InvalidInputError, match=f"^input: binary file: {re.escape(str(path))}$"
        ):
            read_text_file(str(path))
    else:
        assert read_text_file(str(path)) == payload.text
        expected = _WARNING.format(path) if payload.latin1 else ""
        assert given.lines() == expected


def test_a_missing_file_is_not_found(tmp_path: Path) -> None:
    path = tmp_path / "nope"
    with pytest.raises(
        InvalidInputError, match=f"^input: not found: {re.escape(str(path))}$"
    ):
        read_text_file(str(path))


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "^input: invalid: file path: empty$"),
        ("a\x00b", "^input: invalid: file path: "),
        ("a\ud800b", "^input: invalid: file path: "),
    ],
    ids=["empty", "nul", "lone-surrogate"],
)
def test_a_path_the_os_cannot_take_is_invalid(name: str, message: str) -> None:
    with pytest.raises(InvalidInputError, match=message):
        read_text_file(name)


def test_a_directory_is_not_a_regular_file(tmp_path: Path) -> None:
    with pytest.raises(
        InvalidInputError,
        match=f"^input: unreadable: {re.escape(str(tmp_path))}: not a regular file$",
    ):
        read_text_file(str(tmp_path))


@posix_only
def test_a_file_without_permission_is_unreadable(tmp_path: Path) -> None:
    path = tmp_path / "LICENSE"
    path.write_text("MIT")
    path.chmod(0)
    if os.access(path, os.R_OK):  # root reads anything
        pytest.skip("permission bits not enforced")
    with pytest.raises(
        InvalidInputError,
        match=f"^input: unreadable: {re.escape(str(path))}: Permission denied$",
    ):
        read_text_file(str(path))


@posix_only
def test_a_named_pipe_is_refused_not_opened(tmp_path: Path) -> None:
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    assert probe_read_does_not_hang(fifo) == (
        f"InvalidInputError input: unreadable: {fifo}: not a regular file\n"
    )


@posix_only
def test_a_named_pipe_with_a_writer_is_refused_not_opened(tmp_path: Path) -> None:
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)

    def write() -> None:  # blocks in open() until a reader comes
        with open(fifo, "wb"):
            pass

    writer = threading.Thread(target=write, daemon=True)
    writer.start()
    try:
        assert probe_read_does_not_hang(fifo) == (
            f"InvalidInputError input: unreadable: {fifo}: not a regular file\n"
        )
        assert writer.is_alive()  # nobody opened it for reading
    finally:
        # A read-write open frees the writer (as the matrix cell does)
        reader = os.open(fifo, os.O_RDWR)
        writer.join(timeout=10)
        os.close(reader)
    assert not writer.is_alive()


@pytest.mark.parametrize(
    "module", ["cli", "cliinput", "clidetect", "cliupdate", "cliresolve", "detector"]
)
def test_only_textinput_opens_a_users_file(module: str) -> None:
    """The CLI and the API read a file through read_text_file, so they cannot
    decode it differently: neither module calls `open`, `io.open`,
    `Path.open`, `read_bytes` or `read_text`. (database.py and spdx_source.py
    open SPDX data strictly on purpose.)"""
    path = Path(str(licenseid.__path__[0])) / f"{module}.py"
    called = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            func = node.func
            called.add(
                func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            )
    assert not called & {"open", "read_bytes", "read_text"}


@pytest.mark.parametrize("code", range(0xD800, 0xE000), ids=hex)
def test_every_surrogate_is_lone_and_agrees_with_unicode_category(code: int) -> None:
    char = chr(code)
    assert unicodedata.category(char) == "Cs"
    for text in (char, f"MIT{char}", f"{char}MIT", f"a{char}b"):
        assert has_lone_surrogate(text)
        with pytest.raises(InvalidInputError, match="lone surrogate at character"):
            reject_lone_surrogate(text)


@pytest.mark.parametrize(
    "text",
    ["", "MIT", "caf\u00e9", "\u3042", "\U0001f600", "\U0010ffff", "\ufffd", "\ue000"],
    ids=["empty", "ascii", "latin", "bmp", "astral", "max", "replacement", "private"],
)
def test_no_other_character_is_a_lone_surrogate(text: str) -> None:
    assert not has_lone_surrogate(text)
    reject_lone_surrogate(text)


def test_the_position_is_the_first_lone_surrogate() -> None:
    with pytest.raises(InvalidInputError, match="at character 4"):
        reject_lone_surrogate("MIT\U0001f600\udcff\ud800")


@posix_only
def test_a_path_the_os_cannot_stat_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "loop").symlink_to("loop")  # ELOOP, which root gets too
    with pytest.raises(InvalidInputError, match=r"^input: unreadable: .*loop: "):
        read_text_file(str(tmp_path / "loop"))


def test_a_file_that_fails_to_open_after_its_stat_is_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "LICENSE"
    path.write_text("MIT")

    def denied(*_: object) -> None:  # a change since the stat
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("builtins.open", denied)
    with pytest.raises(
        InvalidInputError, match=r"^input: unreadable: .*LICENSE: Permission denied$"
    ):
        read_text_file(str(path))
