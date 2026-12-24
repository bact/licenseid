# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
The answers a detector keeps for texts it meets again.

Off unless ``LicenseDetector(keep_answers=N)`` asks for it. A licence file is
often the same byte for byte in many packages (31 % of the files in the wheels
of the top 5,000 PyPI projects), and each match is made in full. A kept answer
changes nothing a caller can see but the time:

- Key: the SHA-256 of the text, what its file name says, every option, and
  the database (its file's stamp and its ``last_update_datetime``), so an
  ``update`` or another file at the path ends what was kept.
- Warnings: a call answered from a kept result gives them again.
- Results: each caller gets its own copy.
- Bounds: *N* answers, the one used longest ago dropped first, none over
  :data:`MAX_ANSWER_BYTES`. The texts are not kept.
- Threads: a lock guards the table only. Two threads that meet a new text at
  the same time both match it.

A file is read at each call, for its digest. A declared ``license_id`` costs
less than a millisecond and is not kept, nor is a call that raises, a call
inside a ``reading()`` block of its caller, nor any answer of a database with
no file (an in-memory URI). A tie is noted (``textties.noted``) by a match, not
by a kept answer: the CLI, which reads the notes, keeps none.
"""

import copy
import hashlib
import threading
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Final, TypeAlias

from licenseid.database import LicenseDatabase
from licenseid.dbreads import in_reading, list_texts
from licenseid.errors import InvalidInputError
from licenseid.listsource import file_stamp
from licenseid.matchcontext import name_says
from licenseid.onebuild import one_build
from licenseid.result import json_line
from licenseid.textnames import skipping
from licenseid.types import Detection, DetectOptions, InternalMatch, RawMatch
from licenseid.variants import DEFAULT, output_in_force, read_as
from licenseid.warning import Said, give

__all__ = ["MAX_ANSWER_BYTES", "AnswerCache", "TextMatch"]

#: The largest answer kept, as JSON, with its warnings. An answer is a few
#: hundred bytes for each result; one of hundreds of results is that of a
#: doubtful text.
MAX_ANSWER_BYTES: Final = 65_536

_Raw: TypeAlias = Sequence[RawMatch | InternalMatch]


@dataclass(frozen=True)
class TextMatch:
    """The match of a text, to be run: *match* on the other fields, read as
    the ``variant`` in force says. *popularity* is the detector's
    ``enable_popularity``, which an option of the call overrides."""

    match: Callable[[str, str | None, DetectOptions], _Raw]
    text: str
    file_path: str | None
    options: DetectOptions
    popularity: bool = False

    def __call__(self) -> _Raw:
        run = partial(self.match, self.text, self.file_path, self.options)
        return read_as(self.options.get("variant", DEFAULT), run)

    def key(self) -> tuple[object, ...]:
        """All that the answer and its warnings depend on, but the
        database."""
        given = {"enable_popularity": self.popularity, **self.options}
        return (
            _digest(self.text),
            name_says(self.file_path),
            _digest(repr(sorted((k, _frozen(v)) for k, v in given.items()))),
            skipping(),
            output_in_force(),
        )


def _digest(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest()


def _frozen(value: object) -> object:
    """An option's *value* as part of a key: IDs in the order given (their
    warnings keep it), those of a set sorted."""
    if isinstance(value, (set, frozenset)):
        return tuple(sorted(value))
    return tuple(value) if isinstance(value, (list, tuple)) else value


@dataclass(frozen=True)
class _Kept:
    found: list[Detection]
    said: tuple[tuple[Said, bool], ...]


class AnswerCache:
    """At most *limit* answers, for one detector; none for 0."""

    def __init__(self, limit: int) -> None:
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError(f"keep_answers must be int, not {type(limit).__name__}")
        if limit < 0:
            raise InvalidInputError(
                f"option: invalid: keep_answers: {limit}; use 0 or more"
            )
        self._limit = limit
        self._lock = threading.Lock()
        self._answers: OrderedDict[tuple[object, ...], _Kept] = OrderedDict()

    def one_build(
        self,
        db: LicenseDatabase,
        public: Callable[[_Raw], list[Detection]],
        match: Callable[[], _Raw],
    ) -> list[Detection]:
        """``onebuild.one_build``, or the answer kept for the same call."""
        if not self._limit or not isinstance(match, TextMatch):
            return one_build(db, public, match)
        path = str(db.db_path)
        file = file_stamp(path)
        # No file to key by, or the file open is perhaps not the one there now.
        if file is None or isinstance(file, Exception) or in_reading(db):
            return one_build(db, public, match)
        with db.reading():
            build = list_texts(db).stamp()
        key = (*match.key(), file, build)
        kept = self._get(key)
        if kept is not None:
            give(kept.said)
            return copy.deepcopy(kept.found)

        def keep(
            found: list[Detection], said: Sequence[tuple[Said, bool]], read: str | None
        ) -> None:
            if read == build and file_stamp(path) == file:
                self._put(key, _Kept(found, tuple(said)))

        return one_build(db, public, match, keep)

    def _get(self, key: tuple[object, ...]) -> _Kept | None:
        with self._lock:
            kept = self._answers.get(key)
            if kept is not None:
                self._answers.move_to_end(key)
            return kept

    def _put(self, key: tuple[object, ...], answer: _Kept) -> None:
        """Keep a copy of *answer*, unless it is too large or a warning in it
        is for once a process: that one is about the database, not the
        text."""
        size = sum(len(json_line(result)) for result in answer.found)
        size += len(repr(answer.said))
        if size > MAX_ANSWER_BYTES or any(once for _, once in answer.said):
            return
        own = _Kept(copy.deepcopy(answer.found), answer.said)
        with self._lock:
            self._answers[key] = own
            self._answers.move_to_end(key)
            while len(self._answers) > self._limit:
                self._answers.popitem(last=False)
