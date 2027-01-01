# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences a statement of a choice offers, read by fixed shapes
(roadmap item 91).

A statement of ``licenseid.choicenotice`` offers its licences only in one of
the shapes below; any other word in its sentences is a statement not read,
and the choice gives no answer (``choiceanswer``). Each phrase row of
:data:`licenseid.choicenotice.CHOICE_PHRASES` has its own tail: what may
follow the phrase in its sentence.

- "dual licensed under A or B", "dual-licensed under the A and B
  licenses", "Dual licensed under A and B:";
- a phrase alone ("This software is dual licensed.", "... under a choice
  of one of two licenses."), then a sentence that offers: "You may choose
  to be licensed under the terms of A, or B", "At your choice you may use
  it under A or B";
- "either of two licenses, A or B", "Licensed under either of A or B at
  your option" (Rust's list: an item ends at the file that holds its text,
  "(LICENSE-MIT or http://...)"), "EITHER of the following licenses." (it
  points at two texts);
- "licensed under A or B", "available under either A or B";
- "a dual A/B license";
- "Alternatively, [provided that this notice is retained in full,] this
  software may be distributed under the terms of A", beside the licence the
  sentence before grants the work;
- Xen's "...; or, when distributed separately from the Linux kernel or
  incorporated into other software packages, subject to the following
  license:", beside the licence of the clause before it.

A list of names is split at "or", "and", "/" and "," outside brackets; each
name is then judged by ``licenseid.choicenames`` (only the slot words of a
name beside the name of its licence). A few fixed asides are no part of a
name ("as published by the Free Software Foundation", "available from the
file COPYING in the main directory of this source tree", a web address in
brackets).
"""

import re
from typing import Final

from licenseid.choicelines import SENTENCE_END, WORK_NOUN
from licenseid.choicenotice import CHOICE_PHRASES, grants_the_work

__all__ = ["NOT_READ", "UNREAD", "offer_of"]

#: What :func:`offer_of` gives, before the words of the sentence before an
#: "Alternatively" that grants no licence of the whole work, for the licence
#: the "Alternatively" is an alternative to: a text held may be that one
#: where those words grant nothing (``choiceanswer``), else the choice is
#: not read whole.
UNREAD: Final = "(a licence not read)"

#: What :func:`offer_of` gives, before its words, for a sentence of a
#: statement in none of the shapes it reads: the choice is not read whole.
NOT_READ: Final = "(a sentence not read)"

_FLAGS: Final = re.IGNORECASE | re.ASCII

# A sentence after an offer that only says the work may be used under the
# licences offered ("You can redistribute it and/or modify it under the
# terms of either of these two licenses."): no offer of its own, no terms.
_RE_RESTATES: Final = re.compile(
    r"you (?:can|may) (?:(?:redistribute it(?: and/or modify it)?|use (?:it|this"
    r" (?:software|code|program|file|library|project))) under(?: the terms of)?"
    r"|choose|select) either(?: licen[cs]e| of (?:these|the|them)"
    r"(?: two)?(?: licen[cs]es)?)(?:,? at your (?:option|choice))?\.?"
    # Rust's notice: "This file may not be copied, modified, or distributed
    # except according to those terms."
    r"|this (?:file|software|program|project|package|library|code) may not be"
    r" copied, modified,? or distributed except according to those"
    r" terms\.?"
    r"|you may not use this (?:file|software|program|project|package|library)"
    r" except in compliance with those terms\.?",
    _FLAGS,
)

# Comment marks and white space, one space; a "/" stays where it joins two
# words ("BSD/GPLv2", "and/or") or is of a web address ("https://").
_RE_MARKS: Final = re.compile(
    r"[\s*#]+|(?<![A-Za-z0-9:/])/+|(?<!:)(?<!:/)/+(?![A-Za-z0-9/])"
)

_RE_ROWS: Final = {
    name: re.compile(row, _FLAGS) for name, row in CHOICE_PHRASES.items()
}

# Where a file holds a licence's text, after its name ("Apache License,
# Version 2.0, (LICENSE-APACHE or http://...)"): it ends that name, as an
# item of a list does.
_RE_FILE_ASIDE: Final = re.compile(
    r",? \((?:\[(?:LICENSE|COPYING)[-\w.]*\]\([-\w.]*\)|(?:LICENSE|COPYING)[-\w.]*)"
    r"(?: or (?:(?:https?://|www\.)[^\s()]*|(?:LICENSE|COPYING)[-\w.]*))?\),?",
    _FLAGS,
)

# A GNU grant of later versions in its own clause ("; either version 2 of
# the License, or (at your option) any later version"), read as part of the
# name before it.
_RE_EITHER_LATER: Final = re.compile(
    r"[;,]? ?either version (\d+(?:\.\d+)*)(?: of (?:the|that) License)?,? or"
    r" (?:\(at your option\) )?any later version",
    _FLAGS,
)

# The words a list holds that are no part of a name: a reference to the
# text of the GNU licence, the Foundation that publishes it, the MPL's own
# definition and condition, where a text is found (a file, a web address in
# brackets), the "(at your option)" of a GNU grant of later versions.
_RE_ASIDES: Final = re.compile(
    r",? (?:available from the file COPYING in the main directory of this"
    r" source tree|as publi(?:shed|c) by the Free Software Foundation|in which case"
    r" the provisions of the GPL apply instead of those given above)"
    r"|,? \(the \"?License\"?\)|; you may not use this file except in"
    r" compliance with the License"
    r"|(?<= or) \(at your option\)(?= any later\b)"
    r"|,? \((?:see )?(?:https?://|www\.)[^\s()]*\)"
    r"| as shown at (?:https?://|www\.)[^\s()]*(?<![.,])",
    _FLAGS,
)

# The address of the licence's own page after its name, in no brackets
# ("Version 2.0 <https://...>"): any other may say more than the name (the
# version of "GPL", MIT-0, a condition), and what is left of a longer one
# stays on the name. Read once the brackets of a file are
# (:data:`_RE_FILE_ASIDE`), as they may hold one.
_RE_ADDRESS: Final = re.compile(
    r"(\bApache[- ](?:Licen[cs]e,? )?(?:v(?:ersion)? ?)?2\.0(?: licen[cs]e)?):? "
    r"<?https?://(?:www\.)?apache\.org/licenses/LICENSE-2\.0(?:\.txt|\.html)?>?"
    r"|(\bMIT(?: licen[cs]e)?):? <?https?://(?:www\.)?opensource\.org/licenses?/"
    r"(?:MIT|mit-license\.php)/?>?",
    _FLAGS,
)

# An address left after those.
_RE_OTHER_PAGE: Final = re.compile(r"https?://|\bwww\.", _FLAGS)

# What may stand between "available under" and the phrase that offers.
_RE_ARTICLE: Final = re.compile(r" (?:a |the )?", _FLAGS)

# What may open a list: the verb of a sentence that offers ("You may choose
# to be licensed", "At your choice you may use it", "you can redistribute
# it and/or modify it"), then "under the terms of".
_RE_LEAD: Final = re.compile(
    r"[,:]? ?(?:(?:at your (?:choice|option),? )?you (?:may|can)"
    rf" (?:choose to be licensed|use (?:it|this {WORK_NOUN})|redistribute it"
    r"(?: and/or modify it)?) )?(?:licen[cs]ed )?(?:(?:to you )?under |subject to )?"
    r"(?:the (?:terms|conditions) of )?(?:either (?:of )?)?",
    _FLAGS,
)

# What may close a list: "at your option", "as follows", then its end mark.
_RE_CLOSE: Final = re.compile(
    r"(?:,? at your (?:option|choice)|,? as follows)? ?[.:]? ?$", _FLAGS
)

# Where a list is split into names: "or" (not of "or later"), "and", "/",
# a comma.
_RE_JOIN: Final = re.compile(
    r",? \b(?:or|and)\b(?! (?:\(at your option\) )?(?:any )?later\b)"
    r"(?: under\b)? ?"
    r"|(?<=[A-Za-z0-9])/(?=[A-Za-z])|, ",
    _FLAGS,
)

# A piece that is a version alone ("Version 2.0" of "Apache License,
# Version 2.0"): a part of the name before it.
_RE_VERSION_ONLY: Final = re.compile(
    r"(?:version|v) ?\d+(?:\.\d+)*(?: or (?:any )?later(?: version)?)?", _FLAGS
)

# The tail of Xen's "or when separate" row, up to the one licence it
# offers ("the following license:").
_RE_XEN_TAIL: Final = re.compile(
    r" from the Linux kernel(?: or incorporated into other software packages)?,"
    r" subject to (?=\S)",
    _FLAGS,
)

# The words between "Alternatively" and "may be": the whole work, after a
# condition the BSD-licensed kernel headers set.
_RE_ALTERNATIVE_SUBJECT: Final = re.compile(
    r"alternatively,? (?:provided that this notice is retained in full,? )?"
    r"(?:this (?:software|program|file|library|code|work)|the contents of"
    r" this file) may",
    _FLAGS,
)

# A sentence that offers after a phrase alone ("You may choose to be
# licensed under ...", "At your choice you may use it under ...").
_RE_GOES_ON: Final = re.compile(
    r"(?:at your (?:choice|option),? )?(?:you (?:may|can) "
    rf"(?:choose to be licensed|use (?:it|this {WORK_NOUN}))|licen[cs]ed) under\b",
    _FLAGS,
)

# What follows a phrase alone in its sentence: its end mark.
_RE_ALONE: Final = re.compile(r" ?[.:]? ?$")


def _plain(text: str) -> str:
    """*text* with its marks and white space one space."""
    return _RE_MARKS.sub(" ", text).strip()


def _depths(text: str) -> list[int]:
    """How deep in brackets each character of *text* is."""
    depth = 0
    depths: list[int] = []
    for char in text:
        depth += char == "("
        depths.append(depth)
        depth -= char == ")" and depth > 0
    return depths


def _without_asides(tail: str) -> str:
    """*tail* without the words that are no part of a name."""
    tail = _RE_EITHER_LATER.sub(r" version \1 or any later version", tail)
    tail = _RE_FILE_ASIDE.sub(",", _RE_ASIDES.sub("", tail))
    return _RE_ADDRESS.sub(r"\1\2", tail)


def names(tail: str) -> list[str] | None:
    """The names the list *tail* offers, or None where it is no list: each
    name without its asides, a version alone joined to the name before it
    ("Apache License, Version 2.0")."""
    tail = _without_asides(tail)
    tail = _RE_CLOSE.sub("", _RE_LEAD.sub("", tail, count=1), count=1)
    tail = tail.strip(" ,")
    depths = _depths(tail)
    pieces: list[str] = []
    start = 0
    for join in _RE_JOIN.finditer(tail):
        if not depths[join.start()]:
            pieces.append(tail[start : join.start()].strip())
            start = join.end()
    pieces.append(tail[start:].strip())
    named: list[str] = []
    for piece in pieces:
        if named and _RE_VERSION_ONLY.fullmatch(piece):
            named[-1] += ", " + piece
        else:
            named.append(piece)
    return named if all(named) else None


def _xen(sentence: str, match: "re.Match[str]") -> list[str] | None:
    """Xen's offer: the licence of the clause before its "; or" and the
    text after it."""
    tail = _RE_XEN_TAIL.match(sentence, match.end())
    if not tail:
        return None
    clause = sentence[: match.start()].rstrip(" ;").rsplit(";", 1)[-1]
    first = names(clause)
    second = names(sentence[tail.end() :])
    if first and second and len(first) == len(second) == 1:
        return first + second
    return None


def _alternative(sentence: str, match: "re.Match[str]") -> list[str] | None:
    """An "Alternatively" of the whole work: the one licence after it."""
    if not _RE_ALTERNATIVE_SUBJECT.match(match.group()):
        return None
    found = names(sentence[match.end() :])
    return found if found and len(found) == 1 else None


def _pair(sentence: str, match: "re.Match[str]") -> list[str] | None:
    """ "a dual BSD/GPLv2 license", alone in its sentence: the two names."""
    if not _RE_ALONE.fullmatch(sentence, match.end()):
        return None
    return names(re.sub(r"^dual |(?: licen[cs]e)$", "", match.group(), flags=_FLAGS))


def _list(sentence: str, match: "re.Match[str]") -> list[str] | None:
    """The names after a phrase; an empty list for a phrase alone, two
    texts pointed at for "either of the following licenses"."""
    alone = _RE_ALONE.fullmatch(sentence, match.end()) is not None
    if "following" in match.group().lower():
        return ["the following licenses"] if alone else None
    return [] if alone else names(sentence[match.end() :])


def _plain_choice(sentence: str, match: "re.Match[str]") -> list[str] | None:
    """The names of "licensed under A or B", two and no more: beside a third
    the "or" may join two names of one licence ("the MIT license and the
    BSD-3-Clause or new BSD license"), and both be required, which only a
    "dual" says they are not. None with an address that may add a condition."""
    tail = _without_asides(sentence[match.end() :])
    found = None if _RE_OTHER_PAGE.search(tail) else names(tail)
    return found if found and len(found) == 2 else None


# The reader of each phrase row's tail; :func:`_list` for the others.
_TAILS: Final = {
    "or when separate": _xen,
    "alternatively": _alternative,
    "dual pair": _pair,
    "under a or b": _plain_choice,
}


def _tail(name: str, sentence: str, match: "re.Match[str]") -> list[str] | None:
    """The names of the phrase row *name* that *match* found in *sentence*,
    an empty list for a phrase alone, None where its tail is none of its
    shapes."""
    return _TAILS.get(name, _list)(sentence, match)


def _phrase(sentence: str) -> tuple[str, "re.Match[str]"] | None:
    """The first phrase row *sentence* holds, with its match; for "under a or
    b" the row that starts right after its "under", if any ("available under a
    choice of two licenses: A or B")."""
    found = {n: m for n, r in _RE_ROWS.items() if (m := r.search(sentence))}
    if not found:
        return None
    name = min(found, key=lambda row: found[row].start())
    if name == "under a or b":
        after = found[name].end()
        for other, match in found.items():
            if other != name and _RE_ARTICLE.fullmatch(sentence, after, match.start()):
                return other, match
    return name, found[name]


def _sentences(statement: str) -> list[str]:
    """The sentences of *statement*, each plain (:func:`_plain`)."""
    starts = [0, *(m.end() for m in SENTENCE_END.finditer(statement))]
    ends = [*starts[1:], len(statement)]
    plain = (_plain(statement[start:end]) for start, end in zip(starts, ends))
    return [sentence for sentence in plain if re.search(r"[^\W\d_]{2}", sentence)]


def _grant(sentence: str) -> list[str] | None:
    """The one licence *sentence*, a grant of the whole work, grants: its
    words after "under" or "subject to", or after the ";" of "This program
    is free software;"."""
    cut = re.search(r";|\b(?:under|subject to)\b", sentence, _FLAGS)
    found = names(sentence[cut.start() :].lstrip(";")) if cut else None
    return found if found and len(found) == 1 else None


def _offers(sentences: list[str]) -> list[list[str] | None]:
    """The names each offer of *sentences* makes; None for one not read."""
    offers: list[list[str] | None] = []
    index = 0
    while index < len(sentences):
        sentence = sentences[index]
        index += 1
        found = _phrase(sentence)
        if found is None:
            offers.append(_grant(sentence) if index == 1 else None)
            continue
        listed = _tail(found[0], sentence, found[1])
        if listed == [] and index < len(sentences):
            after = sentences[index]
            if _RE_GOES_ON.match(after):
                index += 1
                listed = names(after)
        offers.append(listed or None)
    return offers


def _beside_a_grant(sentence: str) -> bool:
    """Whether *sentence* offers its licence beside the one granted before
    it: an "Alternatively" or a "may also be"."""
    return any(
        _RE_ROWS[row].search(sentence) for row in ("alternatively", "may also be")
    )


def offer_of(statement: str) -> list[str]:
    """The lists of licences *statement* (of
    ``choicenotice.choice_statements``) offers, each its names joined by
    " | ". A sentence in none of the shapes this module reads gives
    :data:`NOT_READ` and its words. An "Alternatively" offers its licence
    (or a "may also be") beside the one the sentence before grants the work;
    where that sentence
    grants none (a condition of a licence text), or there is none,
    :data:`UNREAD` and its words stand for that one. A sentence after the
    first that only restates the choice (:data:`_RE_RESTATES`) is left
    out."""
    sentences = _sentences(statement) or [_plain(statement)]
    sentences = sentences[:1] + [
        sentence for sentence in sentences[1:] if not _RE_RESTATES.fullmatch(sentence)
    ]
    head: list[str] = []
    if _beside_a_grant(sentences[0]):
        head = [UNREAD]
    elif (
        len(sentences) > 1
        and _beside_a_grant(sentences[1])
        and not grants_the_work(sentences[0])
    ):
        head = [f"{UNREAD} {sentences[0]}"]
        sentences = sentences[1:]
    offers = _offers(sentences)
    return head + [
        " | ".join(found) if found else f"{NOT_READ} {sentence}"
        for found, sentence in zip(offers, sentences)
    ]
