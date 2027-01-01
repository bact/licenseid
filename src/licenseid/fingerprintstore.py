# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The fingerprint table: what ``update`` stores and what a match reads.

The scoring is in ``fingerprint.py``, with no SQLite; this module is the
SQL side.
"""

import sqlite3
from collections.abc import Sequence

from licenseid.console import status
from licenseid.dbconnection import Connections
from licenseid.dbschema import placeholders
from licenseid.dbverdict import empty_refusal
from licenseid.fingerprint import (
    FingerprintHits,
    compute_idf_fingerprints,
    extract_ngrams,
)

#: A ``license_fingerprints`` row: licence ID, n-gram, idf_norm.
FingerprintRow = tuple[str, str, float]
_CHUNK = 500  # n-grams per query, well under SQLite's limit of 32,766 parameters


def fingerprint_rows(texts: Sequence[tuple[str, str]]) -> list[FingerprintRow]:
    """The discriminative n-gram fingerprints of *texts* (licence ID, search
    text), as ``license_fingerprints`` rows. See
    ``fingerprint.compute_idf_fingerprints`` for the scoring method. Computed
    before ``update``'s transaction begins: about a second that no reader
    need wait for."""
    status("Computing discriminative fingerprints...", end="")
    if not texts:
        status(" no data.")
        return []
    rows = compute_idf_fingerprints(list(texts))
    status(f" {len(rows)} fingerprints for {len(texts)} licenses.")
    return rows


def write_fingerprints(conn: sqlite3.Connection, rows: list[FingerprintRow]) -> None:
    """Replace the stored fingerprints with *rows* (:func:`fingerprint_rows`
    of the texts written beside them), inside ``update``'s transaction."""
    conn.execute("DELETE FROM license_fingerprints")
    conn.executemany(
        "INSERT INTO license_fingerprints (license_id, ngram, idf_norm)"
        " VALUES (?, ?, ?)",
        rows,
    )


def fingerprint_hits(connections: Connections, norm_input: str) -> FingerprintHits:
    """The fingerprints of the List that *norm_input* holds.

    The ``idf_norm`` value is in ``[0, 1]``: 1.0 means the matching n-gram
    appears in exactly one license in the corpus (maximally discriminative).

    Empty when the table is empty, the input is too short to
    form any n-grams, or no n-grams match. A ready database always has the
    table (``dbschema.has_shape``), so a failed query is a failed database
    and raises.
    """
    # Distinct n-grams, a chunk at a time: a text of 33,000 words would pass
    # more parameters than one SQL statement may hold.
    query_ngrams = list(dict.fromkeys(extract_ngrams(norm_input)))
    hits = FingerprintHits({}, {})
    for start in range(0, len(query_ngrams), _CHUNK):
        chunk = query_ngrams[start : start + _CHUNK]
        sql = (
            f"SELECT license_id, ngram, idf_norm FROM license_fingerprints"
            f" WHERE ngram IN ({placeholders(chunk)})"
        )
        with connections.connection() as conn:
            for license_id, ngram, idf in conn.execute(sql, chunk).fetchall():
                if isinstance(idf, (str, bytes)):
                    # No build writes one: a file edited by hand (dbcache.flag).
                    raise empty_refusal(connections.label)[1]
                known = hits.licenses.get(license_id, 0.0)
                hits.licenses[license_id] = max(idf, known)
                hits.ngrams[ngram] = idf
    return hits
