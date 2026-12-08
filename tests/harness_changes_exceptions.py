# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden CLI records moved by ``EXCEPTIONS`` (roadmap item 70, D2), for
``harness_changes.CLI_CHANGES``: ``{"case#mode": (digest, reason)}``."""

_FIELD = (
    "every detect record has EXCEPTIONS before TEXTS (JSON exceptions), empty:"
    " no golden input holds an exception text"
)

_MOVED = """
detect-id#text feed8f510915
detect-id#json fc35ca12e35e
detect-id-deprecated#text aabbf4bdbbc1
detect-id-deprecated#json 93edf05d8171
detect-name#text 5f5de39063e0
detect-name#json 9c86f0b00677
detect-flag-id#text b1320190ea12
detect-flag-id#json 1c1750547930
detect-flag-id-plus#text 8077570a8757
detect-flag-id-plus#json 6e5966a934a3
detect-flag-id-unknown#text 81771b0aaa5a
detect-flag-id-unknown#json 7c84dc2c4f29
detect-text#text a143bd2e5f58
detect-text#json c3110e0aa071
detect-text-no-answer#text ede891dce450
detect-text-no-answer#json c7907bcd2a85
detect-tag#text a3348c4ea984
detect-tag#json d5bc82827c0d
detect-tag-or-later#text 4d13d5267ee8
detect-tag-or-later#json cb3f3fb9c403
detect-top-three#text fb6bfb7685c8
detect-top-three#json 5118b4f3d46b
detect-terse#json 04d785b91d41
detect-terse-no-answer#json b38b821fd568
detect-terse-top-three#json 7306c9714e40
detect-stdin#text 2707db3a2dbe
detect-stdin#json b0a0ca1eaf3b
detect-unreadable-text#text 04bf6de29fca
detect-unreadable-text#json 0cbb6778c01b
detect-several-texts#text 4bb3d64c1d3e
detect-several-texts#json 4d6f1937b216
"""

EXCEPTION_CLI_CHANGES: dict[str, tuple[str, str]] = {
    case: (digest, _FIELD)
    for case, digest in (line.split() for line in _MOVED.strip().splitlines())
}
