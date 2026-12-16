# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Explicit API tests for licenseid."""
# pylint: disable=redefined-outer-name,duplicate-code,missing-function-docstring
# pylint: disable=protected-access

import sqlite3
from collections.abc import Generator
from typing import Any

import pytest
from conftest import seed_ready_metadata
from seed_sql import fill_norm_columns
from sqlite_closing import committing

from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector
from licenseid.errors import InvalidInputError


@pytest.fixture
def test_db() -> Generator[str, None, None]:
    import uuid

    db_id = str(uuid.uuid4())[:8]
    db_path = f"file:test_api_{db_id}?mode=memory&cache=shared"

    # pylint: disable-next=unused-variable
    db_manager = LicenseDatabase(db_path)  # noqa: F841
    # Keep a connection open to keep the in-memory DB alive
    keep_alive = sqlite3.connect(db_path, uri=True)

    with committing(db_path, uri=True) as conn:
        conn.execute(
            "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
            "is_fsf_libre) VALUES (?, ?, ?, ?, ?)",
            ("MIT", "MIT License", True, True, True),
        )
        conn.execute(
            "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
            "is_fsf_libre) VALUES (?, ?, ?, ?, ?)",
            ("Apache-2.0", "Apache License 2.0", True, True, True),
        )
        conn.execute(
            "INSERT INTO license_texts (license_id, search_text) VALUES (?, ?)",
            (
                "MIT",
                (
                    "permission is hereby granted free of charge to any person "
                    "obtaining a copy"
                ),
            ),
        )
        conn.execute(
            "INSERT INTO db_metadata (key, value) VALUES (?, ?)",
            ("last_check_datetime", "2026-01-01T00:00:00"),
        )
        fill_norm_columns(conn)

    seed_ready_metadata(db_path)
    yield db_path
    keep_alive.close()
    # The database will be destroyed when the last connection is closed
    # which happens after the test ends and any matcher is GC'd


def test_match_explicit_id(test_db: str) -> None:
    matcher = LicenseDetector(test_db)

    # Normal ID
    res = matcher.detect(license_id="MIT")
    assert len(res) == 1
    assert res[0]["expression"] == "MIT"
    assert res[0]["score"] == 1.0

    # Case-insensitive and trimmed ID
    res = matcher.detect(license_id=" mit ")
    assert len(res) == 1
    assert res[0]["expression"] == "MIT"

    # Non-existent ID
    res = matcher.detect(license_id="NonExistent")
    assert len(res) == 0


def test_match_explicit_file(test_db: str, tmp_path: Any) -> None:
    # We still need tmp_path for the actual file input test

    matcher = LicenseDetector(test_db)

    license_file = tmp_path / "LICENSE"
    license_file.write_text(
        "Permission is hereby granted, free of charge, to any person obtaining a copy"
    )

    res = matcher.detect(file_path=str(license_file))
    assert len(res) == 1
    assert res[0]["expression"] == "MIT"


def test_match_explicit_text(test_db: str) -> None:
    matcher = LicenseDetector(test_db)

    text = (
        "Permission is hereby granted, free of charge, to any person obtaining a copy"
    )
    res = matcher.detect(text=text)
    assert len(res) == 1
    assert res[0]["expression"] == "MIT"


@pytest.mark.parametrize(
    "text",
    [
        "SPDX-License-Identifier: \ud800+",
        "\ud800",
        "MIT License \udcff permission is hereby granted",
        '{"license": "\ud800"}',
    ],
    ids=["tag", "alone", "inside", "json"],
)
def test_a_lone_surrogate_in_a_text_is_invalid_input(test_db: str, text: str) -> None:
    """No encoder takes one: it was a raw UnicodeEncodeError from SQLite's
    parameter binding. Like a license_id, it is invalid input, whatever the
    entry point."""
    matcher = LicenseDetector(test_db)
    with pytest.raises(InvalidInputError, match=r"^input: invalid: text: lone"):
        matcher.detect(text=text)
    with pytest.raises(InvalidInputError, match=r"^input: invalid: text: lone"):
        matcher._resolve_record(text)
    with pytest.raises(InvalidInputError, match=r"^input: invalid: text: lone"):
        matcher.is_osi(text)


def test_the_error_names_the_character_of_the_first_surrogate(test_db: str) -> None:
    matcher = LicenseDetector(test_db)
    with pytest.raises(InvalidInputError) as caught:
        matcher.detect(text="MIT\ud800 \udc00")
    assert str(caught.value) == "input: invalid: text: lone surrogate at character 3"


def test_a_pair_of_surrogates_written_as_one_character_is_text(test_db: str) -> None:
    """Only a lone half is refused: U+1F600 is valid, however it was built."""
    matcher = LicenseDetector(test_db)
    text = "Permission is hereby granted, free of charge, to any person \U0001f600"
    assert isinstance(matcher.detect(text=text), list)
