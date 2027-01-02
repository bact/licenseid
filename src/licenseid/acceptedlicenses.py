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
    r"(?:(?:un)?authorized_licenses|(?:only|ignore|fail)_licenses"
    r"|allow-only|fail-on)"
)
# The same with the indent of its line, when it starts one (INI, YAML).
_SETTING: Final = rf"(?<![^\r\n])(?P<indent>[ \t]*){_KEY}|(?<![\w-]){_KEY}"
# pip-licenses on a command line, in tox.ini or a task.
_OPTION: Final = r"(?<![\w-])--(?:allow-only|fail-on)"
# An array of TOML or JSON, which may hold brackets (a comment "# see [1]"); a
# string (its quote marks may be escaped, in a string of their own); or the rest
# of the line and the lines after it that are indented more than the name, up to
# a blank line where the name has a value on its own line. Each stops at the
# first character it cannot hold, so a long input cannot make the pattern
# backtrack.
_ARRAY: Final = r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]"
_STRING: Final = r"\\?\"[^\"\r\n]*\"|'[^'\r\n]*'"
_LINES: Final = (
    r"(?:[^\s][^\r\n]*(?:(?:\r\n?|\n)(?P=indent)[ \t]+[^\s][^\r\n]*)*"
    r"|(?:[\r\n]+(?P=indent)[ \t][^\r\n]*)*)"
)
_LIST: Final = re.compile(
    rf"({_SETTING})[\"']?[ \t]*[=:][ \t]*(?:{_ARRAY}|{_STRING}|null\b|{_LINES})"
    # One argument in quote marks; then a name and a value, in one or in two.
    rf"|(?<=[\"'])({_OPTION})=[^\\\"'\r\n][^\"'\r\n]*"
    rf"|({_OPTION})(?:=|[ \t]+|[\"'],[ \t]*)(?:{_STRING}|[^\s\"']*)"
)


def without_accepted_licenses(text: str) -> str:
    """*text* without the value of each setting that lists the licences
    accepted or refused in dependencies; the setting's name stays."""
    return _LIST.sub(r"\1\3\4", text)
