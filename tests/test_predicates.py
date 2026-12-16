# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Predicate tests for licenseid."""
# pylint: disable=redefined-outer-name,duplicate-code,missing-function-docstring

import sqlite3
import uuid
from collections.abc import Generator

import pytest
from conftest import seed_ready_metadata
from seed_sql import fill_norm_columns
from sqlite_closing import committing

from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector


@pytest.fixture
def test_db() -> Generator[str, None, None]:
    db_id = str(uuid.uuid4())[:8]
    db_path = f"file:test_pred_{db_id}?mode=memory&cache=shared"
    # pylint: disable-next=unused-variable
    db_manager = LicenseDatabase(db_path)  # noqa: F841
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
            ("GPL-3.0-only", "GNU GPL v3.0", True, False, True),
        )
        conn.execute(
            "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
            "is_fsf_libre) VALUES (?, ?, ?, ?, ?)",
            ("Proprietary", "Proprietary License", False, False, False),
        )
        conn.execute(
            "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
            "is_fsf_libre) VALUES (?, ?, ?, ?, ?)",
            ("0BSD", "BSD Zero Clause License", True, True, False),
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


def test_is_spdx(test_db: str) -> None:
    matcher = LicenseDetector(test_db)
    assert matcher.is_spdx(license_id="MIT") is True
    assert matcher.is_spdx(license_id="Proprietary") is False
    assert matcher.is_spdx(license_id=" MIT  ") is True
    assert matcher.is_spdx(license_id="mit") is True


def test_is_osi(test_db: str) -> None:
    matcher = LicenseDetector(test_db)
    assert matcher.is_osi(license_id="MIT") is True
    assert matcher.is_osi(license_id="GPL-3.0-only") is False
    assert matcher.is_osi(license_id="0BSD") is True


def test_is_fsf(test_db: str) -> None:
    matcher = LicenseDetector(test_db)
    assert matcher.is_fsf(license_id="MIT") is True
    assert matcher.is_fsf(license_id="GPL-3.0-only") is True
    assert matcher.is_fsf(license_id="0BSD") is False


def test_the_union_is_osi_or_fsf(test_db: str) -> None:
    """No ``is_open``; OSI-or-FSF is the two predicates joined."""
    matcher = LicenseDetector(test_db)
    assert not hasattr(matcher, "is_open")
    for license_id, union in [("MIT", True), ("0BSD", True), ("Proprietary", False)]:
        osi = matcher.is_osi(license_id=license_id)
        assert bool(osi or matcher.is_fsf(license_id=license_id)) is union


def test_predicate_with_text(test_db: str) -> None:
    matcher = LicenseDetector(test_db)
    text = (
        "Permission is hereby granted, free of charge, to any person obtaining a copy"
    )
    assert matcher.is_osi(text=text) is True
    assert matcher.is_spdx(text=text) is True
