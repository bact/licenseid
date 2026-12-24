# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A README's stated choice of licences as plain sentences (roadmap item
91): the names it writes as links ("[MIT](LICENSE-MIT)", "<a href=...>MIT
license</a>") and Rust's list ("Licensed under either of", a blank line,
one bullet a licence, "at your option."). The readers of a choice
(``licenseid.choicenotice``, ``licenseid.choiceoffer``) then judge it as
they judge prose: this module decides nothing. A pure reader: standard
library only.
"""

import re
from typing import Final

__all__ = ["plain_choice"]

_FLAGS: Final = re.IGNORECASE | re.ASCII

# Where a link leads, right after its text: an address, or a reference.
_TARGET: Final = r"(?:\([^()]{0,500}\)|\[[^\[\]\n]{0,100}\])"
# An image ("![License](https://img.shields.io/...)"), a link round it or not.
_IMAGE: Final = rf"(?:!\[[^\[\]\n]{{0,200}}\]{_TARGET})"
# A line of badges alone, which says nothing in words. An image beside words
# stands as its text ("MIT or ISC ![for the docs only](x.png)").
_RE_BADGES: Final = re.compile(
    rf"^[ \t]*(?:(?:{_IMAGE}|\[\s{{0,5}}{_IMAGE}\s{{0,5}}\]{_TARGET})[ \t]*)+$",
    re.MULTILINE,
)
# An entry of a page's contents for its licence ("- [License](#license)");
# any other link in a page may hold a condition ("[except src/](#src)").
_RE_CONTENTS: Final = re.compile(
    r"^[ \t]*(?:[-*+]|\d{1,3}\.)[ \t]+"
    r"\[licen[cs](?:es?|ing)\]\(#[^()\s]{0,200}\)[ \t]*$",
    _FLAGS | re.MULTILINE,
)
# A licence other than Rust's two in a badge or a definition ("License: GPL
# v3"): it stands, and makes the choice doubtful.
_RE_OTHER: Final = re.compile(
    r"(?<![a-z])(?:[al]?gpl|mpl|epl|bsd|isc|zlib|boost|bsl|unlicen[cs]ed?|cc0"
    r"|cc[-_ ]?by|creative|artistic|wtfpl|ofl|sspl|busl|eupl|cddl|cecill|proprietary"
    r"|(?:non)?commercial|osl|ms-?pl|elastic|hippocratic"
    r"|gnu|general[-_ ]public|mozilla|eclipse|odbl|ipl)"
    r"(?!(?!v\d)[a-z])",
    _FLAGS,
)
# The definition of a link ("[mit]: LICENSE-MIT"), on a line of its own.
_RE_DEFINITION: Final = re.compile(
    r"^ {0,3}\[[^\[\]\n]{1,100}\]:[ \t]*\S{1,500}(?:[ \t]+[\"'(][^\n]{0,200})?[ \t]*$",
    re.MULTILINE,
)
# A link, inline or by reference: its text (group 1) stands.
_RE_LINK: Final = re.compile(rf"\[([^\[\]]{{1,200}})\]{_TARGET}")
# A file, then the address of the same text ("LICENSE-MIT / <http://...>").
_RE_OR_AT: Final = re.compile(r"(?<=[\w)]) / (?=<?https?://)", _FLAGS)
# The tags that carry a statement in HTML: an anchor's text stands.
_RE_TAG: Final = re.compile(
    r"</?(?:a|b|br|em|i|p|strong|sub|sup)(?:\s[^<>]{0,500})?/?>", _FLAGS
)
# An address in angle brackets.
_RE_AUTOLINK: Final = re.compile(r"<(https?://[^\s<>]{1,500})>", _FLAGS)

# Rust's term for contributions, with its heading: of the same licences.
_CONTRIBUTION: Final = (
    "unless you explicitly state otherwise, any contribution intentionally"
    " submitted for inclusion in WORK by you, as defined in the apache-2.0"
    " license, shall be dual licensed as above, without any additional terms or"
    " conditions."
)
_RE_CONTRIBUTION: Final = re.compile(
    r"(?:^[# ]*contributions?:?[ \t]*\n(?:[-=]+[ \t]*\n)?\s*)?^"
    + re.escape(_CONTRIBUTION)
    .replace(r"\ ", r"\s+")
    .replace(r"dual\s+", r"dual[\s-]")
    .replace("WORK", r"[^.;\n]{1,60}(?:\n[^.;\n]{1,60})?"),
    _FLAGS | re.MULTILINE,
)

# A bullet, and an item: its line and the lines indented under it.
_BULLET: Final = r"^[ \t]{0,4}[-*+][ \t]+"
_ITEM: Final = rf"{_BULLET}\S[^\n]*(?:\n|\Z)(?:^[ \t]+(?![-*+][ \t])\S[^\n]*(?:\n|\Z))*"
# "Licensed under either of", its bullets, and what closes them.
_RE_LIST: Final = re.compile(
    r"^(?P<lead>(?![ \t]*[-*+#/])[^\n]{0,200}\bunder[ \t]+either[ \t]+of)"
    r"[ \t]*:?[ \t]*\n\s{0,20}?"
    rf"(?P<items>(?:{_ITEM}(?:[ \t]*\n(?={_BULLET}))?)+)"
    r"(?P<close>\s{0,20}^[ \t]*at[ \t]+your[ \t]+(?:option|choice)\.?[ \t]*$)?",
    _FLAGS | re.MULTILINE,
)
_RE_BULLET: Final = re.compile(_BULLET, re.MULTILINE)


# What goes on with a list after it, a blank line or a comment between: one
# more bullet, or a paragraph indented as part of its last item.
_RE_TAIL: Final = re.compile(
    r"(?:\s{0,50}<!--(?:(?!-->)[\s\S]){0,500}-->)?(?:[ \t]*\n){0,50}"
    r"(?:[ \t]{2,}\S|[ \t]*(?:[-*+\u2022]|\d{1,3}[.)])[ \t])"
)


def _sentence(match: "re.Match[str]") -> str:
    """The list *match* found as one sentence, its items joined by "or",
    that what follows it goes on with; as written where the list itself goes
    on (:data:`_RE_TAIL`)."""
    if _RE_TAIL.match(match.string, match.end()):
        return match[0]
    items = [
        " ".join(item.split()).rstrip(" ,;.")
        for item in _RE_BULLET.split(match["items"])
    ]
    offer = " or ".join(item for item in items if item)
    end = " at your option." if match["close"] else "\n"
    return f"{match['lead']} {offer}{end}"


def _unless_named(match: "re.Match[str]") -> str:
    """Nothing for a badge or a definition, or all of it where it names a
    licence of :data:`_RE_OTHER`."""
    return match[0] if _RE_OTHER.search(match[0]) else ""


def _name(match: "re.Match[str]") -> str:
    """The text of a link, without the marks of code round it; a link of
    marks alone ("[*](#exceptions)") as a word no reader knows."""
    name = match[1].strip("`")
    return name if re.search(r"\w", name) else " (note) "


def plain_choice(text: str) -> str:
    """*text* with the names it writes as links, and Rust's list, as plain
    sentences; equal to it where it has none."""
    plain = _RE_CONTENTS.sub("", text.replace("\r\n", "\n"))
    plain = _RE_BADGES.sub(_unless_named, plain)
    plain = _RE_DEFINITION.sub(_unless_named, plain)
    plain = _RE_OR_AT.sub(" or ", _RE_LINK.sub(_name, plain))
    plain = _RE_AUTOLINK.sub(r"\1", _RE_TAG.sub("", plain))
    return _RE_LIST.sub(_sentence, _RE_CONTRIBUTION.sub("", plain))
