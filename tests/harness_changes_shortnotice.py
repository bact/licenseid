# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when a short input that is one GNU
notice and nothing else (``gplheaders.sole_grant``, roadmap item 47) answers
by its grant, for harness_changes.DETECT_CHANGES: {case: (new value,
reason)}.

Only ``value`` moves; each was no answer. The whole input is the name and
its version, a declaration as a grant sentence is (roadmap item 89)."""

_REASON = "a short input that is one GNU notice answers its grant"

SHORT_NOTICE_CHANGES: dict[str, tuple[str, str]] = {
    f"value/{case}": (answer, _REASON)
    for case, answer in (
        (
            "GNU Affero General Public License (AGPL) version 3.0",
            "AGPL-3.0-only\ttext\tno\t0.8550",
        ),
        ("GNU General Public License Version 3", "GPL-3.0-only\ttext\tno\t0.9450"),
        (
            "GNU Lesser General Public License (LGPL), Version 3",
            "LGPL-3.0-only\ttext\tno\t0.8550",
        ),
        (
            "GNU Lesser General Public License, Version 3 (LGPLv3)",
            "LGPL-3.0-only\ttext\tno\t0.8550",
        ),
    )
}
