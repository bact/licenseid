# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden CLI records moved by ``EXCEPTIONS`` (roadmap item 70, D2), then by
``CLAUSES`` (item 99), for ``harness_changes.CLI_CHANGES``:
``{"case#mode": (digest, reason)}``."""

_FIELD = (
    "every detect record has CLAUSES and EXCEPTIONS before TEXTS (JSON clauses,"
    " exceptions), empty: no golden input holds a clause or an exception text"
)

_MOVED = """
detect-id#text 160a603e95ad
detect-id#json 2751bfb80afe
detect-id-deprecated#text 6513f7606c99
detect-id-deprecated#json ee902ac02653
detect-name#text 2857cc6874ba
detect-name#json cb1fdde02c0a
detect-flag-id#text e6a76d43a8cd
detect-flag-id#json 70647455df13
detect-flag-id-plus#text f33087d77e4f
detect-flag-id-plus#json 293a5de6c4f0
detect-flag-id-unknown#text 888cbaedf69e
detect-flag-id-unknown#json b5aec61352bd
detect-text#text 1e781abf91d0
detect-text#json f2a2e7c2dcb1
detect-text-no-answer#text ff288eab7eed
detect-text-no-answer#json aae7cf055df6
detect-tag#text 0599fbfbbb4a
detect-tag#json d8ff5b3774bd
detect-tag-or-later#text 48398d111bac
detect-tag-or-later#json 94118f105872
detect-top-three#text d3d713b6e268
detect-top-three#json 53cc2a4ec3f5
detect-terse#json b78e41304763
detect-terse-no-answer#json e5b0ceb58118
detect-terse-top-three#json a1a250a55ad7
detect-stdin#text fe7a6cc41988
detect-stdin#json 66a6986bc010
detect-unreadable-text#text 0deaf0ab9f7b
detect-unreadable-text#json c36de0d5a088
detect-several-texts#text 39aa6cbb1e13
detect-several-texts#json 3f77e0e5a5ff
"""

EXCEPTION_CLI_CHANGES: dict[str, tuple[str, str]] = {
    case: (digest, _FIELD)
    for case, digest in (line.split() for line in _MOVED.strip().splitlines())
}
