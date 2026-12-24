# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The GNU GPL, LGPL and AGPL notice headers of a text: each grant, the
licence ID it names (``GPL-2.0-or-later``), and whether the font exception
of the GPL stands beside it. Pure: the caller looks the IDs up
(``markers.MarkerDetector``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
from collections.abc import Iterator
from typing import Final, NamedTuple

from licenseid.choicenotice import negated
from licenseid.classify import OR_LATER_PHRASE
from licenseid.denied import denied
from licenseid.otherterms import names_other_terms

# Font-exception-2.0: "As a special exception...embed this font..."
# The font exception's whole paragraph, read off before other terms are
# looked for (``otherterms``): ``markers`` reads it into the answer. It ends
# before another exception or permission ("As a special exception, you may
# also link this font with OpenSSL"), and takes no other exception before
# "embed this font".
_RE_FONT_PARAGRAPH = re.compile(
    r"(?a:as)\s+a\s+(?a:special)\s+(?a:exception)"
    r"(?:(?!(?a:special)\s+(?a:exception)|(?a:additional)\s+"
    r"(?a:permission)).)"
    r"{0,400}?embed\s+(?a:this)\s+font.{0,600}?"
    r"(?:(?a:from)\s+(?a:your)\s+(?a:version)\.|\n[ \t\r*#/]*\n|$"
    r"|(?=\b(?a:special|additional)\s+(?a:exception|permission)))",
    re.IGNORECASE | re.DOTALL,
)
_RE_FONT_EXCEPTION = re.compile(
    r"(?a:as)\s+a\s+(?a:special)\s+(?a:exception).{0,400}embed\s+(?a:this)\s+font",
    re.IGNORECASE | re.DOTALL,
)

# GPL/LGPL/AGPL copyright notice header detection.
# Matches "GNU [Lesser|Library|Affero] General Public License".
# White space between two words of a notice, with the comment marks of a
# wrapped line ("Public\n * License"); not \s+[\s*#/]*, which backtracks.
_GAP = r"\s[\s*#/]*"
_RE_GPL_FAMILY = re.compile(
    rf"GNU{_GAP}((?a:Lesser|Library|Affero){_GAP})?General{_GAP}(?a:Public)"
    rf"{_GAP}(?a:License)",
    re.IGNORECASE,
)
# Version number appearing in or near the license grant.
# "either version 2" / "version 2.1" / "v3" / "GPLv3"; a "v" inside a
# word ("rev 3") is none.
_RE_GPL_VERSION = re.compile(
    rf"(?:(?a:either){_GAP})?(?a:(?:(?<![a-z])|(?<=gpl))v(?:ersion)?)(?:{_GAP})?"
    r"(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
# "or later" signals within the license grant window: the phrases every
# other reader uses (classify.OR_LATER_PHRASE), so a header reads the same
# here as in the tie-breaker. "either version" alone implies "or any later
# version" in GPL boilerplate.
_RE_GPL_OR_LATER = re.compile(
    OR_LATER_PHRASE.pattern + r"|\b(?a:either)\s+(?a:version)\b", re.IGNORECASE
)

# After a version, a grant no reader here reads ("version 3 or greater",
# "and later", "3+"; also past "of the License" and with "any version":
# "version 3 of the License, or any version greater"): the notice is no
# sure "-only" (item 73's review); but for a "+", its licence gets no
# answer (``unread_grants``, item 92). Anywhere, a second licence ("dual
# licensed", "a dual-license model"): no sure grant, "or later" or not
# (item 88).
_RE_UNREAD_GRANT = re.compile(
    rf"\s*\+|(?:,?{_GAP}(?a:of){_GAP}(?a:the){_GAP}(?a:license))?"
    rf",?{_GAP}(?a:or|and){_GAP}"
    rf"(?:\([^)]{{0,50}}\){_GAP}|(?a:at){_GAP}(?a:your){_GAP}(?a:option){_GAP})?"
    rf"(?:(?a:any){_GAP})?(?:(?a:version){_GAP})?"
    r"(?a:greater|above|higher|later)\b",
    re.IGNORECASE,
)
# A Debian copyright file (DEP-5) of several "License:" stanzas grants each
# licence to some files only: none of its grant sentences is the input's.
_RE_LICENSE_FIELD = re.compile(r"^(?a:License):", re.MULTILINE)
_RE_DUAL = re.compile(
    r"\b(?a:dual(?:ly)?)[- ](?a:licen[cs](?:ed|e|ing))\b", re.IGNORECASE
)

# A grant sentence: what stands between the start of the sentence and the
# GNU name when the sentence grants that licence to the text it is in
# (roadmap item 89). The subject is the text itself, the sentence's first
# words ("This program is licensed under", "you can redistribute it and/or
# modify it under"), or none ("Licensed under", the sentence's first word);
# a word before the subject ("None of the code is", "If the library is") or
# between verb and name ("is NOT licensed under", "code under") is no grant.
# Not "The library": in a README that is often another one, a dependency.
_SUBJECT = (
    rf"(?a:this){_GAP}(?a:(?:source{_GAP})?code|application|component|"
    r"driver|file|header|library|module|package|plugin|program|project|script|"
    rf"software|tool|work){_GAP}(?a:is|are)"
    rf"(?:{_GAP}(?a:free){_GAP}(?a:software)[,;:]?)?(?:{_GAP}(?a:made))?{_GAP}"
)
_VERB = r"(?a:licen[cs]ed|released|distributed|available|provided)"
_REDISTRIBUTE = (
    rf"(?a:you){_GAP}(?a:can|may){_GAP}(?a:redistribute){_GAP}(?a:it){_GAP}"
    rf"(?a:and/or){_GAP}(?a:modify){_GAP}(?a:it)"
)
_UNDER = (
    rf"(?:{_GAP}(?a:either))?{_GAP}(?a:under)(?:{_GAP}(?a:the){_GAP}(?a:terms){_GAP}"
    rf"(?:(?a:and){_GAP}(?a:conditions){_GAP})?(?a:of))?(?:{_GAP}(?a:either))?"
    rf"(?:{_GAP}(?a:the))?{_GAP}$"
)
# Matched at the start of the sentence, comment marks aside; the verb alone
# is the sentence's first word ("Licensed under the GNU ...").
_RE_GRANT_LEAD = re.compile(rf"[\s*#/]*(?:{_SUBJECT})?{_VERB}{_UNDER}", re.IGNORECASE)
# The notice's own words, anywhere in the sentence ("The GNU C Library is
# free software; you can redistribute it ..."). Its "it" is not checked: a
# notice quoted for a dependency reads as the input's (a known risk).
_RE_REDISTRIBUTE = re.compile(rf"{_REDISTRIBUTE}{_UNDER}", re.IGNORECASE)
# What may stand between the name and its version in a grant sentence: a
# comma, the short name ("(the "GPL")"), or "as published by the Free
# Software Foundation" ("; only", "in"). Any other words may be another
# sentence's version ("..., and requires Python version 3").
# One class of marks before and after the words (not two runs side by side:
# quadratic on a run of spaces).
_SHORT_NAME = rf"\((?:(?a:the){_GAP})?\"(?a:[A-Z]+)\"\)"
_PUBLISHED = (
    rf"(?a:as){_GAP}(?a:published){_GAP}(?a:by){_GAP}(?a:the){_GAP}(?a:Free)"
    rf"{_GAP}(?a:Software){_GAP}(?a:Foundation)"
)
_RE_NAME_TO_VERSION = re.compile(
    rf"[\s*#/]*(?:(?:,|{_SHORT_NAME}|{_PUBLISHED}[,;]?(?:{_GAP}(?a:only|in))?)"
    r"[\s*#/]*)?",
    re.IGNORECASE,
)
# What may follow the version to the end of its sentence in a sure grant:
# "of the License", "(version) only", the short name, "as published by the Free
# Software Foundation", and marks (the full stop that ends the input
# too). Any other words may grant more: a choice
# ("or the Mozilla Public License"), an exception ("with"), or a grant no
# reader knows ("and newer", "onwards"). The "-only" grant is then no sure
# one.
# "dated June, 2007".
_DATED = (
    rf"(?a:dated){_GAP}(?a:January|February|March|April|May|June|July|August|"
    rf"September|October|November|December),?{_GAP}(?a:\d{{4}})"
)
_CLEAN = (
    rf"[\s*#/]*(?:(?:[,;:.!]|(?a:of){_GAP}(?a:the){_GAP}(?a:License)"
    rf"|(?a:only)|(?a:versions?)\b"
    rf"|\((?a:only)\)|{_SHORT_NAME}|{_PUBLISHED}|{_DATED})[\s*#/]*)*"
)
_RE_CLEAN_TAIL = re.compile(_CLEAN, re.IGNORECASE)
# The version a sentence's rest starts with, or what an "or later" phrase
# left of it ("version 3 or later" leaves "version").
_RE_LEAD_VERSION = re.compile(
    r"^[\s*#/]*(?:(?a:version)\b|(?a:v)(?=\d))?[\s*#/]*(?:\d+(?:\.\d+)*)?",
    re.IGNORECASE,
)
# Right after the version and what may follow it, a choice of another
# licence: "or", "and/or" or "alternatively" (a dash before it; "at your
# option", "if you prefer", "alternatively", "else", "optionally", "under
# the terms of the" after it), then a licence: a name that ends in
# "License", an ID ("Apache-2.0"), an acronym ("MIT", "MPL"), "commercial",
# "proprietary", a ``LicenseRef-`` or another version ("or the Mozilla
# Public License", "or a commercial license", "or version 3", "or 3"); the
# licence's own short name in brackets may stand before it. The notice is
# one half of what the sentence grants, and no licence answers, "or later"
# or not (roadmap items 88 and 91). An "or" further on joins something
# else ("see COPYING or LICENSE"), as does one before a word that names no
# licence ("or GitHub", "or LICENSE file"); an exception ("with") is a
# doubt, not a choice.
_OPTION = (
    rf"(?a:at){_GAP}(?a:your){_GAP}(?a:option|choice|discretion)"
    rf"|(?a:if){_GAP}(?a:you){_GAP}(?a:prefer|wish)"
    r"|(?a:alternatively|else|optionally)"
)
# The names of licences a choice may offer without "License" ("or MIT", "or
# the Lesser GPL", "or zlib"), a version glued or not ("or GPLv3", "or
# Apache 2.0"): not any word in capitals ("or US law"); an ID only with a
# dash ("or CeCILL-2.1", not "or Python 3 compatible").
_CHOICE_NAMES = (
    r"(?a:MIT|BSD|Apache|MPL|Mozilla|L?GPL|AGPL|CDDL|EPL|EUPL|ISC|Expat|zlib|"
    r"Artistic|PSF|CC0|Unlicense|WTFPL|Boost|Perl|Lesser\s+GPL)"
)
_CHOICE_LICENCE = (
    r"(?:(?!(?a:see|read|check|consult|view|in|at|the|this|that|an?|your)\b)"
    r"(?a:[\w.+'\"-]+)[\s*#/]+){1,5}(?a:licen[cs]e)\b"
    r"|(?-i:[A-Z])(?a:[A-Za-z0-9.+]*-v?\d)|(?a:LicenseRef-[A-Za-z0-9.]+)"
    rf"|{_CHOICE_NAMES}(?:[ -]?v?\d+(?:\.\d+)*)?\b"
    r"|(?a:commercial|proprietary|version)\b|v?\d"
)
# The licence's own short name in brackets before a choice ("v3.0 or later
# (GPLv3+), or a commercial license"; "(GPL-3.0-only)"): read past.
_OWN_SHORT_NAME = (
    r"(?:\((?a:[AL]?GPL)(?a:[-v.\d+]|only|or|later){0,12}\)"
    r",?[\s*#/]*)?"
)
_RE_CHOICE = re.compile(
    rf"{_CLEAN}{_OWN_SHORT_NAME}"
    r"(?:(?:[-\u2013\u2014]+|\()[\s*#/]*)?(?a:and/or|or|alternatively)"
    rf",?{_GAP}(?:\(?(?:{_OPTION})\)?,?{_GAP})?"
    rf"(?:(?a:under){_GAP})?(?:(?a:the){_GAP}(?a:terms){_GAP}(?a:of){_GAP})?"
    rf"(?:(?a:the|an?){_GAP})?[\"'(]?(?:{_CHOICE_LICENCE})",
    re.IGNORECASE,
)
# Where the rest of a sentence stops for a header with no full stop: a line
# that starts with a capital ("Foundation\n * Contributions welcome, but
# ..."), not "Or" (a grant may go on: "Foundation;\n * Or, at your option").
_RE_NEW_LINE = re.compile(r"\r?\n[ \t\r*#/]*(?=[A-Z])(?!(?:Or|OR)\b)")
# Where a sentence ends: a full stop, "!" or "?" before white space, or a
# blank line (comment marks aside; "\r\n" too). Not ";" or ",":
# "Foundation; version 2".
SENTENCE_END: Final = r"[.!?](?=\s)|\r?\n[ \t\r*#/]*\n"
_RE_SENTENCE_END = re.compile(SENTENCE_END)
# How far back from the GNU name its sentence is read.
_LEAD_SPAN = 300

# Where the licence text, not a notice, speaks of the "or later" wording.
_APPENDIX = "How to Apply These Terms to Your New Programs"
# Section 9 (GPL-2.0) or Section 14 (GPL-3.0) explains "or later" without
# being a grant itself.
_TERMS_GPL_2 = (
    "specifies a version number of this License which applies to it "
    'and "any later version"'
)
_TERMS_GPL_3 = (
    "specifies that a certain numbered version of the GNU General Public License"
)
# How far after the licence's name its version and grant are read: 1000
# characters covers the typical notice.
_WINDOW = 1000


class HeaderGrant(NamedTuple):
    """One grant of a GNU notice header."""

    license_id: str  # "GPL-2.0-or-later"
    family: str  # "GPL", "LGPL" or "AGPL"
    or_later: bool
    doubted: bool = False  # other words may grant more, or another licence
    shared: bool = False  # its grant sentence grants more terms than it
    granted: bool = False  # one grant sentence ties the name to its version
    unread: bool = False  # its grant sentence grants more ("or higher")


class _Anchors(NamedTuple):
    """Where the licence text itself speaks of "or later" (-1: nowhere)."""

    appendix: int
    terms: int


def header_grants(text: str) -> Iterator[HeaderGrant]:
    """Each grant of a GNU notice header in *text*, in order: a licence name
    with a version after it, read "or later" where the window after the name
    grants it; none that the text denies. Repeats are left to the caller."""
    anchors = _anchors(text)
    # "This project is not dual-licensed." denies a second licence.
    dual = any(not negated(text, m.start()) for m in _RE_DUAL.finditer(text))
    # The font exception is read into the answer ("WITH Font-exception-2.0").
    other = names_other_terms(_RE_FONT_PARAGRAPH.sub(" ", text))
    several = len(_RE_LICENSE_FIELD.findall(text)) > 1
    matches = list(_RE_GPL_FAMILY.finditer(text))
    for i, m in enumerate(matches):
        # The window is capped at the next GPL-family match (if any) so a
        # second, nearby grant's own or-later wording can't leak into it.
        next_start = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        window_end = min(len(text), m.end() + _WINDOW, next_start)
        version = _RE_GPL_VERSION.search(text[m.start() : window_end])
        if not version or denied(text, m.start()):
            continue
        or_later = _or_later(text, window_end, anchors, m.start())
        family = _family((m.group(1) or "").strip().lower())
        after = _RE_UNREAD_GRANT.match(text, m.start() + version.end())
        # "either version 3, or any version greater": "either" reads as "or
        # later" here, but no phrase every reader reads grants it. Words
        # that phrase reads ("or (at your option) any later") are read.
        unread = (
            after is not None
            and "+" not in after.group()
            and not OR_LATER_PHRASE.search(after.group())
            and not (or_later and OR_LATER_PHRASE.search(text, m.start(), window_end))
        )
        # "Dual licensed" doubts an "or later" grant too: one half (item 88).
        doubted = dual or (not or_later and (after is not None or other))
        stated, shared = _read_sentence(
            text, m, m.start() + version.start(), m.start() + version.end()
        )
        # An "or later" phrase read off as the licence text's own (its
        # appendix, its terms): no grant of the input's.
        sample = not or_later and _RE_GPL_OR_LATER.search(text, m.start(), window_end)
        yield HeaderGrant(
            f"{family}-{_version(version.group(1))}"
            + ("-or-later" if or_later else "-only"),
            family,
            or_later,
            doubted,
            shared,
            stated and not (several or sample),
            unread and _grant_sentence(text, m, m.start() + version.start()),
        )


def denies_a_grant(text: str) -> bool:
    """Whether *text* names a GNU licence, and denies it wherever it does
    ("not licensed under the GNU General Public License")."""
    names = [denied(text, m.start()) for m in _RE_GPL_FAMILY.finditer(text)]
    return bool(names) and all(names)


def offers_a_choice(text: str) -> bool:
    """Whether a grant sentence of a GNU notice in *text* grants more terms
    than its licence ("... version 2, or the MIT License"): the notice is
    one half of a choice, and no licence answers for the input (roadmap
    item 88), the text tier's match of the notice's own words included."""
    return any(grant.shared for grant in header_grants(text))


def unread_grants(text: str) -> frozenset[str]:
    """Both IDs of each GNU licence that a grant sentence of *text* grants
    with words after its version that grant more, in a way no reader here
    reads ("version 3 or greater", "or higher", "and later"): neither
    "-only" nor "-or-later" is sure, so the input gets no answer where one
    of them comes first (roadmap item 92). Not a "+" ("v3+"), which keeps
    its own readers."""
    return frozenset(
        f"{grant.license_id.removesuffix('-only').removesuffix('-or-later')}{suffix}"
        for grant in header_grants(text)
        if grant.unread
        for suffix in ("-only", "-or-later")
    )


def leaves_no_answer(text: str, top: str) -> bool:
    """Whether *text* leaves the text tiers no answer, *top* their first ID:
    a GNU notice that is one half of a choice (:func:`offers_a_choice`), or
    a grant of *top*'s licence whose words no reader reads
    (:func:`unread_grants`)."""
    return offers_a_choice(text) or top in unread_grants(text)


def declares_a_choice(text: str) -> bool:
    """Whether a GNU name and its version in *text*, a value read whole (an
    input of Tier 0), go on with a choice in their sentence ("GNU General
    Public License v2.0 only, or a commercial license"): a declaration needs
    no grant lead, so this holds wherever :func:`offers_a_choice` does
    (roadmap item 91)."""
    for name in _RE_GPL_FAMILY.finditer(text):
        window_end = min(len(text), name.end() + _WINDOW)
        version = _RE_GPL_VERSION.search(text, name.start(), window_end)
        if version is None or not _version_follows(text, name, version.start()):
            continue
        _, whole, _ = _rest_of_sentence(text, version.start(), version.end())
        if _RE_CHOICE.match(_after_version(whole)):
            return True
    return False


def licence_grants(text: str) -> list[HeaderGrant]:
    """Each licence :func:`header_grants` reads in *text* once, in order of
    its first grant, by its surest grant: one a grant sentence states and
    nothing doubts, else the first."""
    best: dict[str, HeaderGrant] = {}
    for grant in header_grants(text):
        kept = best.setdefault(grant.license_id, grant)
        if _sure(grant) and not _sure(kept):
            best[grant.license_id] = grant
    return list(best.values())


def _sure(grant: HeaderGrant) -> bool:
    return grant.granted and not grant.doubted


def _read_sentence(
    text: str, name: re.Match[str], version_start: int, version_end: int
) -> tuple[bool, bool]:
    """Whether the sentence of the GNU *name* states its grant, and whether
    it grants more terms than it (one half of a choice); neither where it is
    no grant sentence (:func:`_grant_sentence`) or asks a question."""
    if not _grant_sentence(text, name, version_start):
        return False, False
    tail, whole, asked = _rest_of_sentence(text, version_start, version_end)
    clean = _RE_CLEAN_TAIL.fullmatch(_after_version(tail)) is not None
    # A choice is read past a new line: a name may run on ("the Mozilla\n
    # * Public License").
    return clean and not asked, _RE_CHOICE.match(_after_version(whole)) is not None


def _after_version(tail: str) -> str:
    """What follows the version and an "or later" phrase in *tail* ("v3.0 or
    later"). The phrase starts at the version's last digit: kept, so "v3 or
    later" leaves "v3" for the version to strip, not a bare "v"."""
    return _RE_LEAD_VERSION.sub("", _RE_GPL_OR_LATER.sub(_digit_left, tail), count=1)


def _rest_of_sentence(
    text: str, version_start: int, version_end: int
) -> tuple[str, str, bool]:
    """The rest of a version's sentence from the version on (its number
    kept, so an "or later" phrase is read whole: "v3.0 or later"; no further
    than ``_WINDOW``), cut at a new line that starts a capital and not, and
    whether the sentence is a question."""
    end = _RE_SENTENCE_END.search(text, version_end, version_end + _WINDOW)
    stop = end.start() if end else min(len(text), version_end + _WINDOW)
    whole = text[version_start:stop]
    line = _RE_NEW_LINE.search(text, version_end, stop)
    if line:
        return text[version_start : line.start()], whole, False
    return whole, whole, end is not None and text[end.start()] == "?"


def _grant_sentence(text: str, name: re.Match[str], version_start: int) -> bool:
    """Whether the sentence of the GNU *name* grants that licence: it starts
    with a grant (``_RE_GRANT_LEAD``) or holds the notice's
    (``_RE_REDISTRIBUTE``), and its version follows the name
    (``_RE_NAME_TO_VERSION``)."""
    if not _version_follows(text, name, version_start):
        return False
    head = max(0, name.start() - _LEAD_SPAN)
    ends = list(_RE_SENTENCE_END.finditer(text, head, name.start()))
    # The start of the sentence must be in reach.
    if not ends and head > 0:
        return False
    start = ends[-1].end() if ends else head
    return bool(
        _RE_GRANT_LEAD.fullmatch(text, start, name.start())
        or _RE_REDISTRIBUTE.search(text, start, name.start())
    )


def _version_follows(text: str, name: re.Match[str], version_start: int) -> bool:
    """Whether the version at *version_start* follows the GNU *name* in its
    sentence (``_RE_NAME_TO_VERSION``)."""
    return not _RE_SENTENCE_END.search(text, name.end(), version_start) and bool(
        _RE_NAME_TO_VERSION.fullmatch(text, name.end(), version_start)
    )


# The words a notice of one sentence holds besides the licence's name, its
# version, its grant and its short name: "This program is released under the
# terms of the GNU General Public License (GPL), version 2" (item 47).
# Not "or", "and", "any", "later", "license": the grant phrases are read
# off first, so one left joins or names another licence ("or any free
# software license", "or the later version").
_NOTICE_WORDS = frozenset(
    {
        "a",
        "an",
        "are",
        "as",
        "available",
        "by",
        "code",
        "distributed",
        "either",
        "foundation",
        "free",
        "is",
        "it",
        "its",
        "library",
        "licenced",
        "licensed",
        "of",
        "package",
        "program",
        "project",
        "published",
        "released",
        "software",
        "terms",
        "the",
        "this",
        "under",
        "version",
    }
)
# The versions the FSF published under each name: the Library GPL is 2.0,
# the Lesser GPL 2.1 and 3.0, so "GNU Lesser General Public License v2.0"
# names no licence.
_NAMED_VERSIONS = {
    "": ("1.0", "2.0", "3.0"),
    "library": ("2.0",),
    "lesser": ("2.1", "3.0"),
    "affero": ("3.0",),
}
# The short name of a GNU licence after a version was read off it ("GPLv3").
_SHORT_NAMES = {"gpl": "GPL", "lgpl": "LGPL", "agpl": "AGPL"}
_NUMBER = re.compile(r"\d+(?:\.\d+)*")
_LETTERS = re.compile(r"[^\W\d_]+")


def sole_grant(text: str) -> HeaderGrant | None:
    """The grant of *text* where *text* is one GNU notice and nothing else:
    one licence, every number its version, every other word a notice word or
    its short name. None for a "+" ("v3+": a grant no reader here reads), a
    second licence, or a word that changes the grant ("not", "with")."""
    # Whether a sentence grants it is decided below, for the whole input.
    grants = {grant._replace(granted=False) for grant in header_grants(text)}
    if "+" in text or len(grants) != 1:
        return None
    grant = grants.pop()
    # "version 3 and later": a grant no reader here reads; "either version
    # 2" alone grants "or later" only in the long notice; a phrase before
    # the name ("GPLv3 or later (GNU ...)") is one the grant did not read.
    if grant.doubted or grant.or_later != bool(OR_LATER_PHRASE.search(text)):
        return None
    version = grant.license_id.split("-")[1]
    for m in _RE_GPL_FAMILY.finditer(text):
        name = (m[1] or "").strip(" *#/\t\n").lower()
        if _family(name) != grant.family or version not in _NAMED_VERSIONS[name]:
            return None
    if any(_version(n) != version for n in _NUMBER.findall(text)):
        return None
    # The phrase keeps the digit it starts with ("v2 or later"), so the
    # version is read off as a whole.
    rest = _RE_GPL_OR_LATER.sub(_digit_left, _RE_GPL_FAMILY.sub(" ", text))
    for word in _LETTERS.findall(_RE_GPL_VERSION.sub(" ", rest)):
        # ASCII only: the Kelvin sign lowers to "k".
        word = word.lower() if word.isascii() else word
        if word not in _NOTICE_WORDS and _SHORT_NAMES.get(word) != grant.family:
            return None
    # The whole input is the name and its version: a declaration, as a
    # grant sentence is; not a question.
    return grant._replace(granted="?" not in text)


def _digit_left(match: re.Match[str]) -> str:
    """The digit an "or later" phrase starts with, else a space."""
    return match[0][0] if match[0][0].isdigit() else " "


def has_font_exception(text: str) -> bool:
    """Whether *text* holds the font exception of the GPL ("As a special
    exception...embed this font")."""
    return _RE_FONT_EXCEPTION.search(text) is not None


def _anchors(text: str) -> _Anchors:
    """Where the GPL's appendix and its own explanation of "or later" start."""
    terms = text.find(_TERMS_GPL_2)
    if terms == -1:
        terms = text.find(_TERMS_GPL_3)
    return _Anchors(text.find(_APPENDIX), terms)


def _version(number: str) -> str:
    """A version as the List writes it: "2" is "2.0", "2.1" stays."""
    return number if "." in number else number + ".0"


def _family(modifier: str) -> str:
    """The GPL family from the regex's captured modifier group."""
    if "lesser" in modifier or "library" in modifier:
        return "LGPL"
    if "affero" in modifier:
        return "AGPL"
    return "GPL"


def _or_later(text: str, window_end: int, anchors: _Anchors, match_start: int) -> bool:
    """Detect the raw "or later" signal within the grant's lookahead
    window, then suppress it if the match falls in the GPL appendix's
    sample notice or near the license's own explanation of the "or
    later" wording (Section 9/14) — both mention the phrase without
    being an actual grant."""
    window = text[match_start:window_end]
    if not _RE_GPL_OR_LATER.search(window):
        return False
    if _in_sample_notice(text, anchors.appendix, match_start):
        return False
    # Within a reasonable distance of the terms explanation (e.g. within the
    # same paragraph), it is likely just the terms.
    return not (anchors.terms != -1 and abs(match_start - anchors.terms) < 500)


def _in_sample_notice(text: str, appendix: int, match_start: int) -> bool:
    """Whether the match at *match_start* is the sample notice of the GPL's
    appendix.

    The canonical GPL appendix places a "<one line to give the program's
    name...>" placeholder, then a "Copyright (C) <year> <name of author>"
    line, then the grant sentence — in that order, ~220 chars apart in the
    actual upstream text (measured directly against the real GPL-2.0
    appendix). Require BOTH anchors, in that order, within a tight
    backward-only window: the placeholder alone is too generic to trust on
    its own — a document can legitimately quote it elsewhere (e.g.
    contributor guidance on how to license new code) while stating its own,
    separate, real or-later grant nearby, and a placeholder-only check would
    wrongly suppress that real grant."""
    if appendix == -1 or match_start <= appendix:
        return False
    lookback_start = max(appendix, match_start - 300)
    preceding = text[lookback_start:match_start].lower()
    placeholder = preceding.find("one line to give the program's name")
    return placeholder != -1 and "copyright (c" in preceding[placeholder:]
