# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when a GNU notice without "or later"
scored 0.90, not 0.88 (``markers._header_score``, roadmap item 73), for
harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

Only ``mixed`` moves."""

_ONLY = "a GNU notice without 'or later' answers: floor 0.855, was 0.836"
_ANSWER = {
    "GPL-2.0-only": "GPL-2.0-only\ttext\tno\t0.8550",
    "LGPL-3.0-only": "LGPL-3.0-only\ttext\tno\t0.8550",
}

NOTICE_CHANGES: dict[str, tuple[str, str]] = {
    f"mixed/{case}": (_ANSWER[case.split("/")[1]], _ONLY)
    for case in (
        "mixed-content/GPL-2.0-only/1_README.md",
        "mixed-content/GPL-2.0-only/README.md",
        "mixed-content/LGPL-3.0-only/1_README.md",
        "mixed-content/LGPL-3.0-only/README.md",
    )
} | {
    "mixed/mixed-content-curated/GPL-2.0-only_WITH_Linux-syscall-note/"
    "linux-kernel.txt": (
        _ANSWER["GPL-2.0-only"],
        _ONLY + "; the exception is lost (the harness database reads no tag)",
    ),
}
