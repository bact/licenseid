# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answers moved when a choice stated in prose came to be
read (``licenseid.choiceanswer``, roadmap item 91), for
harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

``long``, ``mixed``, ``several``, ``id``, ``name`` and ``cli`` do not
move."""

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
    "value/Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License": (
        "-\t-\t-\t-",
        (
            "a choice with one party's own licence is no List expression: none,"
            " where a row under 0.85 named a licence the value does not"
            " (CECILL-2.1, 0.5968; pull request 398)"
        ),
    ),
}
