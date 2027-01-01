# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an "or" joins two names of one licence, which is no choice:
"the Modified BSD License (also known as New or Revised or 3-Clause BSD)".

For the phrase row "under a or b" of :mod:`licenseid.choicenotice`, whose
"or" has no "dual" or "either" beside it. Names of one family that state two
versions or clause counts ("BSD 2-Clause or BSD 3-Clause") are two licences.
"""

import re
from typing import Final

# The families of ``choicenotice``'s row, each word by the one it stands for.
# "GNU" stands beside the name of a family.
_RE_FAMILY: Final = re.compile(
    r"(?<![A-Za-z0-9])(MIT|ISC|0BSD|BSD|Apache|[AL]?GPL|MPL|Mozilla|EPL|Eclipse|CC0"
    r"|Zlib|zlib|Boost|BSL|Unlicense|UNLICENSE|WTFPL|Artistic)"
    r"(?![A-Za-uw-z]|v(?!\d))"
)
_SAME: Final = {
    "Mozilla": "MPL",
    "Eclipse": "EPL",
    "zlib": "Zlib",
    "UNLICENSE": "Unlicense",
}
_RE_ADDRESS: Final = re.compile(r"\bhttps?://\S*", re.IGNORECASE | re.ASCII)
# "ALv2", but the "11" of "X11" is no version.
_RE_NUMBER: Final = re.compile(r"(?<![A-Za-uw-z\d.])\d+(?:\.\d+)*")
# The clauses a name of the BSD licence says in a word.
_CLAUSES: Final = {
    "two": "2",
    "simplified": "2",
    "freebsd": "2",
    "three": "3",
    "new": "3",
    "revised": "3",
    "modified": "3",
    "four": "4",
    "original": "4",
    "old": "4",
}
_RE_CLAUSES: Final = re.compile(
    rf"\b(?:{'|'.join(_CLAUSES)})\b", re.IGNORECASE | re.ASCII
)
# One licence by its name of 1991 and that of 1999; "Lesser" alone beside a
# "GPL" is the LGPL or the GPL.
_RE_LESSER: Final = re.compile(
    r"\b(?:lesser[\s*#/\"']+or[\s*#/\"']+library"
    r"|library[\s*#/\"']+or[\s*#/\"']+lesser)\b",
    re.IGNORECASE | re.ASCII,
)
_RE_LESSER_WORD: Final = re.compile(r"\b(?:lesser|library)\b", re.IGNORECASE)


def names_one_licence(words: str) -> bool:
    """Whether *words*, the sentence after a "licensed under", name one
    licence however often: one family, and one version at most."""
    words = _RE_ADDRESS.sub(" ", words)
    families = {_SAME.get(name, name) for name in _RE_FAMILY.findall(words)}
    if len(families) != 1:
        return False
    lesser = families == {"GPL"} and _RE_LESSER_WORD.search(words)
    if lesser and not _RE_LESSER.search(words):
        return False
    numbers = {
        re.sub(r"(?:\.0)+$", "", number)
        for number in _RE_NUMBER.findall(_RE_FAMILY.sub(" ", words))
    }
    if families == {"BSD"}:
        numbers |= {_CLAUSES[w.lower()] for w in _RE_CLAUSES.findall(words)}
    # "MIT-0" is another licence than the MIT.
    return len(numbers) <= (0 if families == {"MIT"} else 1)
