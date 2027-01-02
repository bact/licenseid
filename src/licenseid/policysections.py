# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The sections of a manifest that say which licences a project accepts from
its dependencies. They are the settings of a licence checker, and say nothing
of the project's own licence, so they are no text to match: a list with "GNU
Lesser General Public License v2 or later" in it read as a notice."""

import re
from typing import Final

# A header line, of TOML ("[tool.liccheck]", "[[bin]]") or INI ("[Licenses]").
# A line ends as manifest._toml_text_lines ends it, at a lone CR too.
_START: Final = r"(?<![^\r\n])[ \t]*"
_END: Final = r"[ \t]*(?:[#;][^\r\n]*)?(?![^\r\n])"
_HEADER: Final = re.compile(rf"{_START}\[\[?[^\[\]\r\n]*\]\]?{_END}")
# liccheck, licensecheck and pip-licenses in pyproject.toml, or in setup.cfg
# without "tool."; "[Licenses]" in liccheck.ini, "[licenses]" in cargo-deny's
# deny.toml. Each with its tables ("[tool.liccheck.authorized_packages]").
_POLICY: Final = re.compile(
    rf"{_START}\[[ \t]*(?:tool\.)?(?:liccheck|licensecheck|pip-licenses|licenses)"
    rf"(?:\.[^\[\]\r\n]*)?[ \t]*\]{_END}",
    re.IGNORECASE | re.ASCII,
)


def without_policy_sections(text: str) -> str:
    """*text*, a TOML or INI file, without the sections of its licence
    checkers: each from its header to the next one, or to the end."""
    kept, at = [], 0
    while policy := _POLICY.search(text, at):
        kept.append(text[at : policy.start()])
        following = _HEADER.search(text, policy.end())
        at = following.start() if following else len(text)
    return "".join([*kept, text[at:]])
