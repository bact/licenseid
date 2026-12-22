# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answer moved when a choice stated in prose came to be
read (``licenseid.choiceanswer``, roadmap item 91), for
harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

``long``, ``mixed``, ``several``, ``id``, ``name``, ``value`` and ``cli`` do
not move."""

CHOICE_CHANGES: dict[str, tuple[str, str]] = {
    "short/Brian-Gladman-3-Clause/tail_700": (
        "-\t-\t-\t-",
        (
            "the slice holds the text's own \"ALTERNATIVELY, ... the GNU General"
            ' Public License" but not the whole text: an offer read with no text'
            " held gives none, where the tiers answered the wrong variant"
            " (Brian-Gladman-3-Clause-no-conversion, 0.8245)"
        ),
    ),
}
