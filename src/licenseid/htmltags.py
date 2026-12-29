# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Which ``<...>`` of a text are HTML tags, and which are words.

One closing tag makes ``normalize_text`` read a whole text as HTML, and an
HTML parser drops every ``<...>``: ``<excluding commercial use>`` too. A
comparison must show those words, so ``words_kept`` writes each ``<`` that
opens no tag of HTML as ``&lt;`` before the parser sees it. A comment is
shown too. The content of ``<script>`` and ``<style>``, and attributes, are
still dropped.

Standard library only.
"""

import re
from typing import Final

# The elements of HTML 4 and HTML (WHATWG), the obsolete ones included, and
# those of SVG that are no word of a sentence. Not "rt", "rp" and "template":
# the parser drops what they hold.
_ELEMENTS: Final = (
    "a abbr acronym address applet area article aside audio b base basefont bdi"
    " bdo big blink blockquote body br button canvas caption center cite code col"
    " colgroup data datalist dd del details dfn dialog dir div dl dt em embed"
    " fieldset figcaption figure font footer form frame frameset h1 h2 h3 h4 h5 h6"
    " head header hgroup hr html i iframe img input ins isindex kbd label legend"
    " li link main map mark marquee menu meta meter nav nobr noframes noscript"
    " object ol optgroup option output p param picture pre progress q ruby s"
    " samp script search section select slot small source span strike strong style"
    " sub summary sup svg table tbody td textarea tfoot th thead time"
    " title tr track tt u ul var video wbr"
    " circle clippath defs ellipse g lineargradient path polygon polyline"
    " radialgradient rect symbol o:p"
)
_NAME: Final = "(?:" + "|".join(_ELEMENTS.split()) + ")"
# An attribute has a value, or is one of the few that need none: the words of
# "<a commercial user may not>" would else be attributes.
_ATTRIBUTE: Final = (
    r"\s+(?:[a-z_:@][\w:.-]*\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s\"'<>]+)"
    r"|(?:allowfullscreen|async|autofocus|autoplay|checked|compact|controls"
    r"|crossorigin|default|defer|disabled|download|hidden|inert|ismap|itemscope"
    r"|loop|multiple|muted|nomodule|noshade|novalidate|nowrap|open|playsinline"
    r"|readonly|required|reversed|selected|(?:aria|data)-[\w-]+)(?=[\s/>]))"
)
# The conditional marks Word writes: "<![if !supportEmptyParas]>".
_CONDITION: Final = (
    r"!\[(?:if\s+!?(?:support(?:annotations|emptyparas|fields|footnotes"
    r"|linebreaknewline|lists|misaligned(?:columns|rows)|nestedanchors)"
    r"|mso|vml|ie)|endif)\]>"
)
_QUOTED: Final = "(?:\"[^\"<>]*\"|'[^'<>]*')"
# The declarations a page may start with. Elsewhere they are words.
_RE_HEAD: Final = re.compile(
    rf"\s*(?:<\?xml(?:\s+(?:version|encoding|standalone)\s*=\s*{_QUOTED}){{1,3}}"
    rf"\s*\?>\s*)?(?:<!doctype\s+html(?:\s+(?:public|system))?"
    rf"(?:\s+{_QUOTED}){{0,2}}\s*>)?",
    re.IGNORECASE,
)
# At most 30 attributes, so that a "<" costs a bounded search.
_CLOSING: Final = rf"</{_NAME}\s*>"
_RE_CLOSING: Final = re.compile(_CLOSING, re.IGNORECASE)
_RE_WORDS: Final = re.compile(
    rf"<(?!{_CLOSING[1:]}|{_NAME}(?:{_ATTRIBUTE}){{0,30}}\s*/?>|{_CONDITION})",
    re.IGNORECASE,
)


def is_html(text: str) -> bool:
    """Whether *text* has a closing tag of an HTML element."""
    return _RE_CLOSING.search(text) is not None


def words_kept(text: str) -> str:
    """*text* with every ``<`` that opens no HTML tag as ``&lt;``."""
    head = _RE_HEAD.match(text)
    start = head.end() if head else 0
    return text[:start] + _RE_WORDS.sub("&lt;", text[start:])
