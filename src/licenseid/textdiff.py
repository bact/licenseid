# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The two sides of the word diff that ``detect --diff`` shows."""

from licenseid.dbreads import list_texts, snapshot, text_parts
from licenseid.markers import MarkerDetector
from licenseid.matchcontext import match_context, without_tags
from licenseid.similarity import calculate_base_similarity, query_of, with_core
from licenseid.types import DetectOptions
from licenseid.wordregion import WordRegions


def diff_pair(markers: MarkerDetector, text: str, license_id: str) -> tuple[str, str]:
    """The two sides of a word diff of *text* against *license_id*: the
    normalised input Tier 2 read (a short one without its tags) and the
    part of the license's normalised text it aligned with, widened to
    whole words. ("", "") if the license has no text. The alignment Tier
    2 makes, made again for one license."""
    db = markers.db
    with snapshot(db):
        # A "WITH Font-exception-2.0" the License List has no row for is
        # ranked on its license's text (markers, the font-exception rule).
        details = db.get_license_details(license_id) or db.get_license_details(
            license_id.split(" WITH ")[0]
        )
        if not details:
            return "", ""
        ctx = match_context(text, None, DetectOptions())
        candidate = with_core(
            markers.to_candidate(details, 0.0),
            text_parts(db).get(details["license_id"]),
        )
        norm_input = without_tags(ctx, markers.without_spdx_tags).norm_input
        # Read here, in the one transaction.
        corpus = list_texts(db).source().corpus([details["license_id"]])
    regions = WordRegions(norm_input, lambda: corpus)
    query = query_of(norm_input, regions, snap=True)
    return norm_input, calculate_base_similarity(query, candidate)[2]
