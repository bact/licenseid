# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input that holds a GNU notice grants more than that licence
anywhere else (roadmap item 89's review): an exception or an added
permission in licence wording, or another licence. The notice's own
"-only" grant is then no sure answer, though its sentence grants it alone.

Licence wording only: "exception" and "BSD" are words of source code
(``catch (Exception e)``, ``#ifdef BSD``), and a file of code with a GPL
header keeps its answer. Standard library only.
"""

import re
from typing import Final

# An exception or an added permission as a licence words one ("As a special
# exception", "the Classpath exception", "an exception to the GPL",
# "Additional permission under GNU GPL version 3 section 7", "with the
# following exception"); not "with the exception of".
_RE_EXCEPTION: Final = re.compile(
    r"\b(?a:special)\s(?a:exceptions?)\b"
    r"|\b(?a:additional)\s(?a:permissions?)\b"
    r"|\b(?a:exceptions?)\s(?a:to|as)\b"
    r"|\b(?a:linking|classpath|runtime|bison|autoconf|syscall|gcc|openssl)"
    r"(?:\s(?a:library))?\s(?a:exceptions?)\b"
    r"|\b(?a:with)\s(?:(?a:the)\s)?(?!(?a:the|an?)\b)(?a:\w+)\s(?a:exceptions?)\b",
    re.IGNORECASE,
)
# A licence as a noun ("the MIT License", "a commercial license", "X11
# license"). The words before it decide whose it is.
_RE_LICENCE_NOUN: Final = re.compile(r"\b(?a:licen[cs]es?)\b", re.IGNORECASE)
# The words before a licence noun that make it the GNU licence's own ("the
# GNU General Public License", "GPL license") or the notice's ("the
# License", "this License", "a copy of the License"); a file name in upper
# case ("see LICENSE") is no licence either. Not "any" or "same": "any
# license approved by the OSI", "the same license as Perl".
_RE_OWN_LICENCE: Final = re.compile(
    r"(?:(?a:general)[\s*#/]+(?a:public)|(?a:[al]?gpl)(?:-?v?\d+(?:\.\d+)?\+?)?|"
    r"\b(?a:the|this|that|a|such|its|your|each|which))[\s*#/]*$",
    re.IGNORECASE,
)
# How far before a licence noun its words are read.
_OWN_SPAN: Final = 40
# A licence noun that names no licence: a heading alone on its line ("##
# License"), a field ("License: GPL-2", "License :: OSI Approved"), a
# part of a name or path ("License-File", "common-licenses/GPL-2",
# "gnu.org/licenses/").
_RE_HEADING_BEFORE: Final = re.compile(r"(?:^|\n)[ \t#*=-]*$")
_RE_HEADING_AFTER: Final = re.compile(r"[ \t]*(?:\n|$)")
_RE_FIELD_AFTER: Final = re.compile(r"[ \t]*:|[-/]")
# The names of other licences, in their own case: "mit" or "isc" may be
# words, "BSD" or "MIT" a word of code ("#ifdef BSD", "MIT-SHM").
_NAMES = (
    r"(?a:MIT|BSD|Apache|Mozilla|MPL|Artistic|ISC|Zlib|CDDL|EPL|Eclipse|CC0|"
    r"CC-BY(?:-SA|-NC|-ND)*|Unlicense|WTFPL|PSF|BSL|Boost|EUPL)"
)
# Another licence in other words: a pair with a GNU licence ("BSD/GPL",
# "GPL/MIT"; not a path, "common-licenses/GPL-2"), a name as a licence (an
# ID, "Apache-2.0", "BSD-3-Clause", "3-clause BSD"; after "under (the terms
# of) the" or "licensed", where the phrase ends or a version or "license"
# follows: "under the CDDL.", "under the MPL 2.0", "licensed MIT"; or two
# names after "under (either) (the)": "under either the MIT or Apache",
# "under the MIT/Apache", not "under the Apache/Nginx server"; not code,
# "Apache 2 servers", "#ifdef BSD4_4", "under the BSD sockets API"),
# "placed in the public domain" (not "in the public domain folder"), "the
# same terms as Perl itself", "MIT licensed", and the head of a second
# grant ("Alternatively, ...", at the start of a sentence).
_RE_OTHER_LICENCE: Final = re.compile(
    r"\b(?a:[A-Z][A-Za-z0-9]*)/(?a:[AL]?GPL)"
    r"|\b(?a:[AL]?GPL)(?a:v?\d*(?:\.\d+)?)/(?a:[A-Z][A-Za-z0-9]*)"
    rf"|\b{_NAMES}-\d+(?:\.\d+)+\b|\b(?a:BSD)-\d-(?a:Clause)\b"
    r"|\b\d-(?i:(?a:clause))\s(?a:BSD)\b"
    r"|\b(?i:(?a:under)\s(?:(?a:the)\s(?:(?a:terms)\s(?a:of)\s(?:(?a:the)\s)?)?)?"
    rf"|(?a:licen[cs]ed)\s){_NAMES}\b"
    r"(?=[ \t]*(?:-?(?a:v)?\d|[.,;:)\n]|$|(?i:licen[cs]|(?a:terms|or|and)\b)))"
    r"|\b(?i:(?a:under)\s(?:(?a:either)\s)?(?:(?a:the)\s)?)"
    rf"{_NAMES}(?:/|\s(?i:(?a:or))\s(?:(?i:(?a:the))\s)?){_NAMES}\b"
    r"|\b(?i:(?a:placed|released|dedicated|put|is|are)\s(?a:in|into|to)\s"
    r"(?:(?a:the)\s)?(?a:public)\s(?a:domain))\b"
    r"(?![ \t]*(?i:(?a:folders?|director(?:y|ies)|dirs?|subdirector(?:y|ies)"
    r"|trees?|repositor(?:y|ies)|repos?)\b))"
    r"|\b(?i:(?a:same)\s(?a:terms)\s(?a:as)\s(?a:Perl))\b"
    r"|(?:^|[.!?]\s|\n[ \t*#/]*)(?i:(?a:alternatively)),"
    r"|\b(?!(?a:GPL|LGPL|AGPL|GNU)\b)(?a:[A-Z][A-Za-z0-9]*)[- ](?a:licen[cs]ed)\b"
)


def names_other_terms(text: str) -> bool:
    """Whether *text* holds an exception or another licence (see the module
    note)."""
    if _RE_EXCEPTION.search(text) or _RE_OTHER_LICENCE.search(text):
        return True
    return any(_names_another(text, m) for m in _RE_LICENCE_NOUN.finditer(text))


def _names_another(text: str, noun: re.Match[str]) -> bool:
    """Whether the licence noun *noun* in *text* names another licence."""
    start, end = noun.span()
    if noun[0].isupper() or text[start - 1 : start] in ("/", ".", "-"):
        return False  # a file name ("see LICENSE") or part of a path or name
    if _RE_FIELD_AFTER.match(text, end):
        return False
    before = text[max(0, start - _OWN_SPAN) : start]
    if _RE_HEADING_BEFORE.search(before) and _RE_HEADING_AFTER.match(text, end):
        return False
    return _RE_OWN_LICENCE.search(before) is None
