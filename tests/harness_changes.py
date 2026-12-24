# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The changes the golden snapshots of the pre-release harness accept, as
``resolver_corpus.EXPECTED_CHANGES`` does for the resolver: a pull request
that moves a golden value lists it here with the new value and the reason,
and no other value may move. Regenerate the golden file once the release is
frozen (``python -m tools.golden --write``) and empty these tables.

``DETECT_CHANGES``: ``{"kind/case": ("expression\\tmethod\\texact\\tscore",
reason)}`` for the ``detect()`` golden. ``CLI_CHANGES``:
``{"case#mode": (digest, reason)}``, the digest from ``tools.golden``
(``python -m tools.golden`` prints it)."""

from harness_changes_aliases import ALIAS_CHANGES
from harness_changes_choice import CHOICE_CHANGES
from harness_changes_contract import CONTRACT_CLI_CHANGES
from harness_changes_cutversion import CUTVERSION_CHANGES
from harness_changes_exact import EXACT_CHANGES
from harness_changes_exceptions import EXCEPTION_CLI_CHANGES
from harness_changes_fields import FIELDS_CHANGES
from harness_changes_firsttext import FIRSTTEXT_CHANGES, FIRSTTEXT_CLI_CHANGES
from harness_changes_floor import FLOOR_CHANGES
from harness_changes_grams import GRAM_CHANGES
from harness_changes_nametier import NAME_TIER_CHANGES
from harness_changes_nametier2 import NAME_TIER2_CHANGES
from harness_changes_notice import NOTICE_CHANGES
from harness_changes_region import REGION_CHANGES
from harness_changes_resolvefirst import RESOLVE_FIRST_CHANGES
from harness_changes_review090 import REVIEW090_CHANGES
from harness_changes_shortnotice import SHORT_NOTICE_CHANGES
from harness_changes_slash import SLASH_CHANGES
from harness_changes_ties import TIES_CHANGES
from harness_changes_urls import URL_CHANGES
from harness_changes_variant import VARIANT_CHANGES, VARIANT_CLI_CHANGES
from harness_changes_versioned import VERSIONED_CHANGES
from harness_changes_wrappers import WRAPPER_CHANGES

_FIRST = "resolve() reads the whole value: Apache-2.0 alone, nothing measured"
_SHORT = "still no answer, now with resolve()'s reason: input: too few words for text"

DETECT_CHANGES: dict[str, tuple[str, str]] = {
    **RESOLVE_FIRST_CHANGES,
    **NAME_TIER_CHANGES,
    **WRAPPER_CHANGES,
    **ALIAS_CHANGES,  # last: a value it moves again has its answer now
    **VERSIONED_CHANGES,
    **URL_CHANGES,  # last: a value it moves again has its answer now
    **SLASH_CHANGES,  # over the resolve-first row: `MIT/Apache-2.0` is read
    **EXACT_CHANGES,  # only `exact` moves, on the answers above
    **VARIANT_CHANGES,  # last: `variant` keeps a bare ID, over the rows above
    **CUTVERSION_CHANGES,  # last: over the `exact` rows, which were an answer
    **NAME_TIER2_CHANGES,  # last: moves `GNU ... v3` of NAME_TIER_CHANGES again
    **REVIEW090_CHANGES,  # only `exact` moves, on the answers above
    **FIRSTTEXT_CHANGES,  # several texts, the answer's not first
    **GRAM_CHANGES,  # Tier 1 from word grams moves rows of the above
    **REGION_CHANGES,  # last: Tier 2 on the word region moves rows of GRAM's
    **FLOOR_CHANGES,  # last: the floor of a first text moves a row of GRAM's
    **NOTICE_CHANGES,  # a GNU notice's grant sentence without "or later"
    **SHORT_NOTICE_CHANGES,  # a short input that is one GNU notice
    **CHOICE_CHANGES,  # a choice stated in prose
    **TIES_CHANGES,  # last: a fragment another licence's text fits as well
}
CLI_CHANGES: dict[str, tuple[str, str]] = {
    "detect-name#text": ("bea927311e33", _FIRST),
    "detect-name#json": ("486cff182afc", _FIRST),
    "detect-text-no-answer#text": ("e22d744658d1", _SHORT),
    "detect-text-no-answer#json": ("0f14c7433df9", _SHORT),
    "detect-unreadable-text#text": ("0df77ec6c59b", _SHORT),
    "detect-unreadable-text#json": ("13301d901e3b", _SHORT),
    **VARIANT_CLI_CHANGES,  # every record has a new last field
    **FIELDS_CHANGES,  # and another after it
    **FIRSTTEXT_CLI_CHANGES,  # last: several texts, no answer
    **CONTRACT_CLI_CHANGES,  # the action of a database that is not ready
    **EXCEPTION_CLI_CHANGES,  # last: EXCEPTIONS before TEXTS
}
