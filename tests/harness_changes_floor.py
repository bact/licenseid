# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when the first whole text of an input
got a floor on its score (``licenseid.firsttext.with_floor``, roadmap item
82), for harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

``long``, ``mixed``, ``several``, ``id``, ``name``, ``value`` and ``cli`` do
not move."""

_FINDING = (
    "FINDING, a new wrong answer on this database only: the slice is the"
    " whole Abstyles text, which holds the Linux-man-pages-copyleft-2-para"
    " text whole (roadmap item 77), and the long-text database has no"
    " Abstyles row, so nothing shares more of the input and the guard does"
    " not hold; on the whole List the input is Abstyles, exact"
)

FLOOR_CHANGES: dict[str, tuple[str, str]] = {
    "short/Abstyles/tail_1500": (
        "Linux-man-pages-copyleft-2-para\ttext\tno\t0.9694",
        _FINDING,
    ),
}
