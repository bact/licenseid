# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when a short input that is one GNU
notice and nothing else (``gplheaders.sole_grant``, roadmap item 47) answers
by its grant, for harness_changes.DETECT_CHANGES: {case: (new value,
reason)}.

Only ``value`` moves; each was no answer. An "-only" grant scores 0.836,
under the bar (roadmap item 89)."""

_REASON = "a short input that is one GNU notice gives its grant, '-only' under the bar"

SHORT_NOTICE_CHANGES: dict[str, tuple[str, str]] = {
    f"value/{case}": (answer, _REASON)
    for case, answer in (
        (
            "GNU Affero General Public License (AGPL) version 3.0",
            "AGPL-3.0-only\ttext\tno\t0.8360",
        ),
        ("GNU General Public License Version 3", "GPL-3.0-only\ttext\tno\t0.9440"),
        (
            "GNU Lesser General Public License (LGPL), Version 3",
            "LGPL-3.0-only\ttext\tno\t0.8360",
        ),
        (
            "GNU Lesser General Public License, Version 3 (LGPLv3)",
            "LGPL-3.0-only\ttext\tno\t0.8360",
        ),
    )
}
