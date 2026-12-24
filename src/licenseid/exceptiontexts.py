# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``EXCEPTIONS`` of a ``detect()`` result: the licence exceptions whose
whole text the input holds.

The texts are the rows of ``exception_texts`` (normalised by ``update``),
coded as a corpus of their own (``TextCorpus.of_texts``) and searched as
``TEXTS`` searches the licence texts (``licenseid.wholetexts.found_texts``):

- in the order the input gives them, each text named once;
- a text that lies inside a longer one the input also holds is not named:
  the longer text claims the span (``Autoconf-exception-generic`` inside
  ``Autoconf-exception-generic-3.0``), as a shorter licence text inside a
  longer one is not;
- the IDs of one text are all named, sorted, as ``SAME_TEXT`` names the
  licences of one text;
- None when the input is under 40 tokens, holds no exception text, or is
  too long to search (never a partial list);
- an exception text under 40 tokens is never named, even as the whole input
  (``wholetexts.MIN_WORDS``), unlike a List text under 40 words;
- each ID as the List gives it, a deprecated one too: no variant rule.

``EXCEPTIONS`` is a fact about the input, beside the answer: nothing joins
an exception to a licence (the decisions:
``working-docs/implementation/exception-texts.md``, D2).
:func:`input_exceptions` reads the corpus of a database
(``dbcache.ListTexts.exception_corpus``), built once per rebuild; none is
searched within ``textnames.skipped``, where nothing prints it.

One answer changes (D3): a text answer whose licence text has an exception
text right beside it (:func:`beside`: at most :data:`BESIDE_WORDS`
normalised words between them, before or after) is no answer
(``licenseid.firsttext.settle_texts``; ``REASON=exception text`` on the CLI
record). The text then grants the licence with the exception, which the
text answer would leave out; joining them with ``WITH`` would be a
conclusion neither the List nor the file states. An exception text
elsewhere in the file leaves the answer. That search runs whatever
``textnames.skipped`` says, so every output gives one answer. Counted in
``working-docs/implementation/exception-texts.md`` ("The count before D3").
"""

from collections.abc import Sequence
from typing import Final

from licenseid.database import LicenseDatabase
from licenseid.dbreads import list_texts
from licenseid.detectrequest import PathInput, check_request, target_text_of
from licenseid.normalize import normalize_text
from licenseid.textcorpus import TextCorpus
from licenseid.textnames import skipping
from licenseid.types import InternalMatch, RawMatch
from licenseid.wholetexts import Found, TextSpan, found_texts

__all__ = [
    "BESIDE_WORDS",
    "beside",
    "exception_beside",
    "held_exceptions",
    "input_exceptions",
    "read_exceptions",
    "with_exceptions",
]

#: The most normalised words between a licence text and an exception text
#: right beside it: a heading ("GNU General Public License version 3", 6
#: words; with its date, 10), never a paragraph of its own.
BESIDE_WORDS: Final = 10


def held_exceptions(corpus: TextCorpus, norm_input: str) -> list[str] | None:
    """The exception IDs whose whole text *norm_input* (normalised) holds,
    in the order the input gives them, every ID of one text, or None."""
    found = found_texts(norm_input, corpus, "")
    if found is None:
        return None
    members: dict[str, list[str]] = {}
    for exception_id, name in corpus.representatives.items():
        members.setdefault(name, []).append(exception_id)
    return [ident for row in found.rows for ident in sorted(members[row])]


def input_exceptions(db: LicenseDatabase, target_text: str) -> list[str] | None:
    """:func:`held_exceptions` of the input *target_text* (as read, not yet
    normalised) in the exception texts of *db*; None within
    ``textnames.skipped``."""
    if skipping():
        return None
    corpus = list_texts(db).exception_corpus()
    return held_exceptions(corpus, normalize_text(target_text))


def read_exceptions(
    db: LicenseDatabase,
    text: str | None = None,
    *,
    file_path: PathInput | None = None,
) -> list[str] | None:
    """The licence exceptions whose whole text the input holds, in the order
    it holds them: ``EXCEPTIONS`` of a record of no answer. None when none
    is found, the input has under 40 tokens, or it is too large to search.
    Give one of *text* and *file_path*; raises what ``detect()`` raises for
    them."""
    path = check_request(text, None, file_path, {})
    target_text = target_text_of(text, path)
    with db.reading():
        return input_exceptions(db, target_text)


def with_exceptions(
    db: LicenseDatabase,
    target_text: str,
    results: Sequence[RawMatch | InternalMatch],
) -> Sequence[RawMatch | InternalMatch]:
    """*results*, each given the exceptions the input *target_text* holds
    whole (:func:`input_exceptions`): a fact about the input, so every
    result has it, whatever answered."""
    if results and (held := input_exceptions(db, target_text)):
        for match in results:
            match["exceptions"] = held
    return results


def beside(texts: Found, row: str, exceptions: Sequence[TextSpan]) -> bool:
    """Whether one of the spans *exceptions* lies right beside the first
    span of the text *row* in *texts* (a later copy is another part of the
    file): :data:`BESIDE_WORDS` words or fewer between them (an overlap
    too), before or after. A span inside the text's is part of it (a List
    text that holds an exception), never beside it."""
    text = next((span for span in texts.spans if span.row == row), None)
    if text is None:
        return False
    for exception in exceptions:
        if text.start <= exception.start and exception.end <= text.end:
            continue
        if max(exception.start - text.end, text.start - exception.end) <= BESIDE_WORDS:
            return True
    return False


def exception_beside(
    db: LicenseDatabase, texts: Found, row: str, norm_input: str
) -> bool:
    """Whether the input *norm_input* (normalised), whose List texts are
    *texts*, holds an exception text of *db* right beside the text *row*
    (:func:`beside`)."""
    found = found_texts(norm_input, list_texts(db).exception_corpus(), "")
    return found is not None and beside(texts, row, found.spans)
