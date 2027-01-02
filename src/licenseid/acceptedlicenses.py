# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The settings of a licence checker that list the licences a project accepts
or refuses in its dependencies. Such a list says nothing of the project's own
licence, so it is no text to match: one with "GNU Lesser General Public License
v2 or later" in it read as a notice.

Only the list goes. What stands beside it stays: a tag, a comment, a
``license`` of its own (licensecheck has one)."""

import re
from typing import Final

# The settings that hold a list: liccheck's, licensecheck's, pip-licenses'. The
# name is enough, in any table, section or format.
_KEY: Final = (
    r"(?<![\w-])(?:(?:un)?authorized_licenses|(?:only|ignore|fail)_licenses"
    r"|allow-only|fail-on)"
)
# pip-licenses on a command line, in tox.ini or a task.
_OPTION: Final = r"(?<![\w-])--(?:allow-only|fail-on)"
# An array of TOML or JSON, which may hold brackets (a comment "# see [1]"); a
# string (its quote marks may be escaped, in a string of their own); or, as INI
# and YAML write it, the indented lines after an empty one, else the rest of the
# line alone (the next may be another setting). Each stops at the first character
# it cannot hold, so a long input cannot make the pattern backtrack.
_ARRAY: Final = r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]"
_STRING: Final = r"\\?\"[^\"\r\n]*\"|'[^'\r\n]*'"
_LINES: Final = r"(?:[\r\n]+[ \t][^\r\n]*)+|[^\r\n]*"
_LIST: Final = re.compile(
    rf"({_KEY})[\"']?[ \t]*[=:][ \t]*(?:{_ARRAY}|{_STRING}|{_LINES})"
    rf"|({_OPTION})(?:=|[ \t]+)(?:{_STRING}|[^\s\"']*)"
)


def without_accepted_licenses(text: str) -> str:
    """*text* without the value of each setting that lists the licences
    accepted or refused in dependencies; the setting's name stays."""
    return _LIST.sub(r"\1\2", text)
