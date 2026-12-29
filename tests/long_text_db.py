# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The database of the long-text fixtures: one build for the accuracy tests
(``test_accuracy.matcher``) and the detector goldens (``harness_db``)."""

import json
import sqlite3
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from conftest import seed_ready_metadata
from seed_sql import INSERT_INDEX, fill_norm_columns, store_fingerprints
from sqlite_closing import committing

from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text
from licenseid.optionalparts import optional_spans
from licenseid.records import core_of, same_text_of, uneven_cores
from licenseid.templatevars import row_regions
from licenseid.textcorpus import TextCorpus, TextRow
from licenseid.textentries import write_checks
from licenseid.textstore import stored_rows

LONG_TEXTS = Path(__file__).parent / "fixtures" / "license-text-long"
# Texts only the database of the docs examples holds (``docs_text_db``): in
# the shared database a text would move the golden answers of its neighbours.
DOCS_TEXTS = Path(__file__).parent / "fixtures" / "license-text-docs"
DOCS_DB_PATH = "file:docs_text_detector?mode=memory&cache=shared"
# Real templates of a few licences, for the fixtures generated before
# scripts/generate_fixtures.py wrote ``license_template`` (tests/fixtures/README.md).
TEMPLATES = Path(__file__).parent / "fixtures" / "license-template"
DB_PATH = "file:long_text_detector?mode=memory&cache=shared"
_KEEP_ALIVE: list[object] = []

_LICENSE_SQL = (
    "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
    "is_fsf_libre, is_high_usage, is_deprecated, superseded_by, pop_score, "
    "word_count, core_text, core_word_count, same_text) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)


def fixture_template(data: dict[str, object]) -> str | None:
    """The template of a long-text fixture: its ``license_template``, else
    the file of its ID in TEMPLATES, else None (no core)."""
    template = data.get("license_template")
    if isinstance(template, str):
        return template
    path = TEMPLATES / f"{data['license_id']}.template.txt"
    return path.read_text(encoding="utf-8") if path.is_file() else None


def long_text_rows(
    extra: Path | None = None,
) -> tuple[list[tuple[object, ...]], list[tuple[str, str]]]:
    """The ``licenses`` and ``license_texts`` rows of every long-text fixture
    (and of the files in *extra*),
    in file-name order (the order does not change what a query returns),
    with the core of each that has a template (``records.core_of``) and the
    ``same_text`` of each, as a production build keeps them."""
    licenses: list[tuple[object, ...]] = []
    index: list[tuple[str, str]] = []
    cores: dict[str, str | None] = {}
    paths = list(LONG_TEXTS.glob("*.json"))
    if extra is not None:
        paths += extra.glob("*.json")
    for path in sorted(paths, key=lambda p: p.name):
        data = json.loads(path.read_text(encoding="utf-8"))
        normalized = normalize_text(data["license_text"])
        word_count = len(normalized.split())
        core, core_words = core_of(fixture_template(data), word_count)
        licenses.append(
            (
                data["license_id"],
                data.get("name", data["license_id"]),
                data.get("is_spdx", True),
                data.get("is_osi_approved", False),
                data.get("is_fsf_libre", False),
                data.get("is_high_usage", False),
                data.get("is_deprecated", False),
                data.get("superseded_by"),
                data.get("pop_score", 1),
                word_count,
                core,
                core_words,
            )
        )
        index.append((data["license_id"], normalized))
        cores[data["license_id"]] = core
    return _with_same_text(licenses, index, cores), index


def _with_same_text(
    licenses: list[tuple[object, ...]],
    index: list[tuple[str, str]],
    cores: dict[str, str | None],
) -> list[tuple[object, ...]]:
    """*licenses* with the ``same_text`` of a production build and without
    the cores it drops (``records.same_text_of``, ``records.uneven_cores``)."""
    twins = same_text_of(index)
    dropped = uneven_cores(twins, cores)
    return [
        (
            *row[:10],
            *((None, None) if row[0] in dropped else row[10:]),
            twins.get(str(row[0])),
        )
        for row in licenses
    ]


def _detector(db_path: str, extra: Path | None) -> LicenseDetector:
    """A detector over a shared in-memory database at *db_path* of the
    long-text fixtures (and the files in *extra*)."""
    manager = LicenseDatabase(db_path)  # opened first: it keeps the DB alive
    _KEEP_ALIVE.append(manager)
    licenses, index = long_text_rows(extra)
    with committing(db_path, uri=True) as conn:
        conn.executemany(_LICENSE_SQL, licenses)
        conn.executemany(INSERT_INDEX, index)
        fill_norm_columns(conn)
        store_fingerprints(conn)
    seed_ready_metadata(db_path)
    return LicenseDetector(db_path)


@lru_cache(maxsize=1)
def long_text_detector() -> LicenseDetector:
    """A detector over a shared in-memory database of the long-text fixtures
    (read only: a test must not write to it).

    The fingerprints are stored after the index, as a production build does
    (``LicenseDatabase._update_db_records``): without them near-duplicate
    texts (ISC and Python-2.0, the BSD variants) lose their only signal once
    copyright-notice text is normalised away."""
    return _detector(DB_PATH, None)


@lru_cache(maxsize=1)
def docs_text_detector() -> LicenseDetector:
    """The long-text database and the texts of ``DOCS_TEXTS`` (MPL-2.0, for
    the example of docs/detect-record.md); read only."""
    return _detector(DOCS_DB_PATH, DOCS_TEXTS)


def store_text_codes(conn: sqlite3.Connection) -> None:
    """Store the codes of the texts *conn* holds, as ``update`` does, with
    the variable and optional parts of each licence that has a template."""
    rows = []
    for license_id, text, core, core_words, same in conn.execute(
        "SELECT license_id, search_text, core_text, core_word_count, same_text"
        " FROM license_texts JOIN licenses USING (license_id) ORDER BY text_id"
    ).fetchall():
        group = tuple(same.split()) if same else (license_id,)
        found = [t for m in group if (t := fixture_template({"license_id": m}))]
        kept = core if core_words else None
        rows.append(
            TextRow(
                license_id,
                text,
                kept,
                group,
                *row_regions(text, kept, found),
                optional_spans(text, found),
            )
        )
    conn.execute("DELETE FROM text_codes")
    conn.execute("DELETE FROM text_code_checks")
    conn.executemany(
        "INSERT INTO text_codes (kind, owner_id, body) VALUES (?, ?, ?)",
        stored_rows(TextCorpus.build(rows)),
    )
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO db_metadata (key, value) VALUES ('last_update_datetime', ?)",
        (now,),
    )
    write_checks(conn, now)
