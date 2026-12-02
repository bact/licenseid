# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A file name in a diagnostic stays on its one line: a line break, a tab
or a control character in it is written as an escape, and a ";" as ",", as
the database's path already was. A backslash stays as it is: a
diagnostic is read by a person, and a Windows path reads as typed. A value
or an exception in a diagnostic escapes a control character too, so an ESC
in it cannot reach the terminal (tech-debt roadmap, item 75)."""
# pylint: disable=missing-function-docstring

from pathlib import Path

import pytest
from click.testing import CliRunner
from conftest import DIAGNOSTIC_RE, make_ready_db_path, posix_only
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import

from licenseid.cli import cli
from licenseid.errors import fold, invalid_id_error, one_line, shown, typed


@pytest.mark.parametrize(
    ("value", "written"),
    [
        ("LICENSE", "LICENSE"),
        ("C:\\Users\\me\\LICENSE", "C:\\Users\\me\\LICENSE"),
        ("a\nb", "a\\nb"),
        ("a\tb\rc", "a\\tb\\rc"),
        ("a;b", "a,b"),
        ("caf\u00e9 \u201cx\u201d", "caf\u00e9 \u201cx\u201d"),
        ("a\u2028b\x1b", "a\\u2028b\\x1b"),
    ],
    ids=["plain", "windows", "newline", "tab-cr", "semicolon", "unicode", "controls"],
)
def test_a_name_is_shown_on_one_line(value: str, written: str) -> None:
    assert shown(value) == written


@pytest.mark.parametrize(
    ("value", "written"),
    [
        ("MIT", "MIT"),
        ("a\x1b[31mb", "a\\x1b[31mb"),
        ("a\x07b\x7f", "a\\x07b\\x7f"),
        ("a\u202eb", "a\\u202eb"),
        ("a\n\tb;c", "a b,c"),
        ("caf\u00e9", "caf\u00e9"),
    ],
    ids=["plain", "esc", "bell-del", "bidi", "folded", "unicode"],
)
def test_a_value_is_folded_and_its_controls_escaped(value: str, written: str) -> None:
    assert fold(value) == written
    assert one_line(value) == written
    assert typed(ValueError(value)) == f"ValueError: {written}"


@pytest.mark.parametrize(
    ("exc", "detail"),
    [
        (ValueError("\n "), "ValueError"),
        (KeyError(), "KeyError"),
        (KeyError("k"), "KeyError: 'k'"),
    ],
    ids=["blank", "no-args", "key-quoted"],
)
def test_an_exception_whose_text_folds_to_nothing_is_its_type(
    exc: Exception, detail: str
) -> None:
    assert typed(exc) == detail


@pytest.mark.parametrize(
    ("value", "detail"),
    [
        ("x" * 60, "x" * 60),
        ("x" * 61, "x" * 60 + "..."),
        ("x" * 56 + "\x1b", "x" * 56 + "\\x1b"),  # 60 shown: no cut
        ("x" * 57 + "\x1b", "x" * 57 + "..."),  # the escape would pass 60
        ("\U000e0001" * 80, "\\U000e0001" * 6 + "..."),  # escapes counted
        ("x" * 54 + "\ud800", "x" * 54 + "\\ud800"),  # a lone surrogate
        ("x" * 55 + "\ud800", "x" * 55 + "..."),
    ],
    ids=[
        "ascii-60",
        "ascii-61",
        "fits",
        "escape-past-60",
        "long-escapes",
        "surrogate-fits",
        "surrogate-past-60",
    ],
)
def test_a_value_is_cut_at_60_shown_characters(value: str, detail: str) -> None:
    assert one_line(value) == detail
    assert len(detail) <= 63


@pytest.mark.parametrize(
    ("value", "detail"),
    [("\u200b", "U+200B"), ("\x1f", "U+001F"), ("a\x1bb", "a\\x1bb")],
    ids=["zero-width", "unit-separator", "esc"],
)
def test_an_invisible_id_is_named_by_its_code_points(value: str, detail: str) -> None:
    assert str(invalid_id_error("--id", value)) == (
        f"option: invalid: --id: {detail}; pass one license ID"
    )


def test_an_escape_sequence_in_an_option_does_not_reach_the_terminal() -> None:
    db_path, keep = make_ready_db_path("test_shown_path_esc")
    try:
        result = CliRunner().invoke(
            cli, ["--db", db_path, "detect", "--variant", "\x1b[2Jx", "MIT"]
        )
    finally:
        keep.close()
    assert result.exit_code == 2
    assert "\x1b" not in result.stderr
    assert "--variant: \\x1b[2Jx" in result.stderr


@posix_only  # Windows refuses a line break in a file name
@pytest.mark.parametrize(
    ("content", "condition"),
    [
        (b"\x00\x01", "binary file"),
        # Ten words or more, so the only warning is the encoding's.
        (
            b"caf\xe9: permission is hereby granted, free of charge, to any person",
            "not UTF-8, read as Latin-1",
        ),
        (b"   \n", "empty"),
    ],
    ids=["binary", "latin-1", "empty"],
)
def test_a_file_name_with_a_line_break_keeps_the_diagnostic_on_one_line(
    tmp_path: Path, content: bytes, condition: str
) -> None:
    path = tmp_path / "a\nb;c"
    path.write_bytes(content)
    db_path, keep = make_ready_db_path("test_shown_path")
    try:
        result = CliRunner().invoke(cli, ["--db", db_path, "detect", str(path)])
    finally:
        keep.close()
    lines = [line for line in result.stderr.splitlines() if line]
    assert len(lines) == 1, result.stderr
    assert DIAGNOSTIC_RE.fullmatch(lines[0]), lines[0]
    assert f"input: {condition}: {shown(str(path))}" in lines[0]
