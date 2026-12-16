# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when a GNU notice without "or later"
whose grant sentence ties the licence's name to its version scored 0.90, not
0.88 (``gplheaders.licence_grants``, roadmap item 89), for
harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

Only ``mixed`` moves."""

_ONLY = "a GNU notice's grant sentence without 'or later' answers: 0.855, was 0.836"

NOTICE_CHANGES: dict[str, tuple[str, str]] = {
    f"mixed/mixed-content/{licence}/1_README.md": (
        f"{licence}\ttext\tno\t0.8550",
        _ONLY,
    )
    for licence in ("GPL-2.0-only", "LGPL-3.0-only")
}
