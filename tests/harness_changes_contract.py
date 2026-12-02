# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden CLI records moved by the answers to Pitloom's findings on the
contract (roadmap item 80), for ``harness_changes.CLI_CHANGES``:
``{"case#mode": (digest, reason)}``."""

_OFFLINE = (
    "the action of a database that is not ready names the offline command"
    " too: `run 'licenseid update', or offline 'licenseid update --source"
    " packaged'` (finding 4)"
)

CONTRACT_CLI_CHANGES: dict[str, tuple[str, str]] = {
    "detect-missing-db#text": ("c6d23f366f6c", _OFFLINE),
    "detect-missing-db#json": ("db745f984c94", _OFFLINE),
    "resolve-no-list#text": ("5d6e3bc1de9c", _OFFLINE),
    "resolve-no-list#json": ("1ab56a117aa0", _OFFLINE),
}
