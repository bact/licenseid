# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``licenseid.clauses()``: the clauses added to a licence that one input
holds. A module of its own: ``addedclause`` reads text only, and
``keptdetector`` loads the detector and needs a database, which this does
not."""

from licenseid.addedclause import held_clauses
from licenseid.detectrequest import PathInput, check_request, target_text_of


def clauses(
    text: str | None = None, *, file_path: PathInput | None = None
) -> list[str] | None:
    """The known clauses added to a licence (``Commons-Clause-1.0``) whose
    whole text the input holds: ``clauses`` of a result and ``CLAUSES`` of a
    record, with no answer needed first. None when none is found; a clause
    that is only named is not listed. Reads no database. Give one of *text*
    and *file_path*; raises what :func:`licenseid.detect` raises for them."""
    path = check_request(text, None, file_path, {})
    return held_clauses(target_text_of(text, path))
