# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
What the matching tiers read of a :class:`licenseid.database.LicenseDatabase`.

Functions, not methods: the class keeps its few public methods, and these
stay internal.
"""

import contextlib
import sqlite3
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, cast

from licenseid.dbcache import ListTexts, flag
from licenseid.dbschema import placeholders
from licenseid.gramselect import ListFlags
from licenseid.textgrams import GramTable
from licenseid.types import CandidateMatch, TextParts

if TYPE_CHECKING:
    from licenseid.database import LicenseDatabase
    from licenseid.nameindex import NameIndex


def exception_words(db: "LicenseDatabase") -> list[frozenset[str]]:
    """The normalised words of each exception's name and ID of *db* (see
    dbcache.TableCache.exception_words): a function, not a method, so the
    class keeps its public methods."""
    return db._tables.exception_words()  # pylint: disable=protected-access


def text_parts(db: "LicenseDatabase") -> dict[str, TextParts]:
    """The core and the same-text group of each licence that has one (see
    ``dbcache.TableCache.text_parts``): a function, not a method, as the
    class has as many public ones as the linter allows."""
    return db._tables.text_parts()  # pylint: disable=protected-access


def gram_scores(
    db: "LicenseDatabase", norm_text: str, limit: int | None = None
) -> GramTable:
    """The List texts that share a word 3-gram with *norm_text* (normalised),
    each with its shared grams, size and score, in row order (see
    ``licenseid.gramstore``): from the stored postings when they are those of
    the rows, else from an index built in memory. Only the first *limit* of
    its distinct grams are looked up when given; the table says so
    (``bounded``)."""
    texts = db._tables.texts()  # pylint: disable=protected-access
    return texts.gram_scores(norm_text, limit)


def list_flags(db: "LicenseDatabase") -> dict[str, ListFlags]:
    """What the filters of ``detect()`` read of each licence, by ID (see
    ``dbcache.TableCache.list_flags``)."""
    return db._tables.list_flags()  # pylint: disable=protected-access


# The columns of a candidate: its text, the rest from its licence row.
_CANDIDATE_ROWS = """
    SELECT
        t.license_id,
        t.search_text,
        l.word_count,
        l.is_spdx,
        l.is_high_usage,
        l.is_osi_approved,
        l.is_fsf_libre,
        l.pop_score,
        l.is_deprecated,
        l.superseded_by
    FROM license_texts t
    JOIN licenses l ON t.license_id = l.license_id
    WHERE t.rowid IN ({})
"""


_CANDIDATE_FLAGS = (
    "is_spdx",
    "is_high_usage",
    "is_osi_approved",
    "is_fsf_libre",
    "is_deprecated",
)


def candidate_rows(db: "LicenseDatabase", ids: Sequence[str]) -> list[CandidateMatch]:
    """The candidates of Tier 2 for the licences *ids* (exact case), in that
    order, each with its text: one query, by the rowid of each text (the
    first row of an ID, as ``text_posting_ids`` numbers them). An ID with no
    text or no row is left out. At most ``gramselect.MOST`` IDs are asked,
    well under SQLite's limit of bound values."""
    tables = db._tables  # pylint: disable=protected-access
    index = tables.index_rows()
    rowids = [index[license_id] for license_id in ids if license_id in index]
    if not rowids:
        return []
    with db._connection() as conn:  # pylint: disable=protected-access
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            _CANDIDATE_ROWS.format(placeholders(rowids)), rowids
        ).fetchall()
    label = db._connections.label  # pylint: disable=protected-access
    for row in rows:  # refused as the other readers refuse it (dbcache.flag)
        for key in _CANDIDATE_FLAGS:
            flag(row[key], label)
    found = {row["license_id"]: cast(CandidateMatch, dict(row)) for row in rows}
    return [found[i] for i in dict.fromkeys(ids) if i in found]


def list_texts(db: "LicenseDatabase") -> ListTexts:
    """The List texts and the exception texts one call reads, coded, for the
    search of the texts an input holds whole and for Tier 2 (see
    ``dbcache.ListTexts``)."""
    return db._tables.texts()  # pylint: disable=protected-access


def own_fingerprints(db: "LicenseDatabase") -> Callable[[str], list[str]]:
    """A lookup of the fingerprint n-grams kept of a licence, by its ID: none
    for one without a text."""
    sql = "SELECT ngram FROM license_fingerprints WHERE license_id = ?"

    def read(license_id: str) -> list[str]:
        with db._connection() as conn:  # pylint: disable=protected-access
            return [str(ngram) for (ngram,) in conn.execute(sql, (license_id,))]

    return read


def in_reading(db: "LicenseDatabase") -> bool:
    """Whether the caller is inside a ``reading()`` block of *db*: what it
    reads is of the file open there, whatever lies at the path now."""
    return bool(db._connections.current_block())  # pylint: disable=protected-access


def snapshot(db: "LicenseDatabase") -> contextlib.AbstractContextManager[None]:
    """One read transaction for the queries of a block (see
    ``dbcache.TableCache.snapshot``): the postings, ids and coded texts of
    one call are read in it."""
    return db._tables.snapshot()  # pylint: disable=protected-access


def name_index(db: "LicenseDatabase") -> "NameIndex":
    """What the name tier reads from the names of *db*, worked out once per
    rebuild of its tables (see ``dbcache.TableCache.name_index``); its
    ``rows`` are ``db.get_all_names_and_ids()``."""
    return db._tables.name_index()  # pylint: disable=protected-access
