# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
Exceptions raised by licenseid.
"""


class LicenseIdError(RuntimeError):
    """A failure whose message follows the ``SUBJECT: CONDITION[: DETAIL]
    [; ACTION]`` grammar (see ``licenseid.console``), so the CLI can print it
    as is after ``ERROR:``.

    Subclasses RuntimeError so existing ``except RuntimeError`` callers keep
    working. Other RuntimeErrors (e.g. RecursionError) are not worded this
    way and must not be printed raw.
    """


class DatabaseNotReadyError(LicenseIdError):
    """The license database is missing, empty, invalid, unreadable, of an
    older build (``build vN outdated``) or of a newer one that this version
    cannot read (``build vN newer``), so an answer from it could not be
    trusted. The CLI exits with code 2, not 1, because 1 means "no" for
    ``detect`` and every ``is-*`` command.

    ``resolve(source="packaged")`` raises it too when the bundle shipped in
    the wheel is missing or unusable (``spdx-bundle.json.gz: not found``):
    either way there is no list to read.

    ``condition`` is the CONDITION of the message (``not found``, ``empty``,
    ``invalid``, ``unreadable``, ``build vN outdated``, ``build vN newer``)
    and ``detail`` its DETAIL (the path, and the reason if any), so a caller
    can tell a database that is not there from one that is there but unusable
    without reading the message.
    Each is None when the raiser did not say (nothing is never ``""``).
    """

    condition: str | None
    detail: str | None

    def __init__(
        self,
        message: str,
        condition: str | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.condition = condition
        self.detail = detail


class InvalidInputError(LicenseIdError):
    """An invalid option or input (e.g. a malformed list version or binary
    input): a usage error, so the CLI exits with code 2 rather than 1."""


def fold(value: str) -> str:
    """*value* on one line of a diagnostic: white space (a line break
    included) folded to single spaces, a ";" made ",", as it would
    otherwise read as the start of the ACTION, and any other character that
    does not print (an ESC, a bidi control) written as an escape, so it
    cannot reach the terminal."""
    return _escaped(_folded(value))


def _folded(value: str) -> str:
    """:func:`fold` before its escapes."""
    return _spaced(value).replace(";", ",")


def _escaped(value: str) -> str:
    """*value* with each character that does not print written as its
    Python escape (``\\x1b``, ``\\u202e``); a backslash stays as it is."""
    return "".join(map(_escape, value))


def _escape(char: str) -> str:
    return char if char.isprintable() else char.encode("unicode_escape").decode()


def _spaced(value: str) -> str:
    """*value* with its white space (a line break included) folded to single
    spaces."""
    return " ".join(value.split())


def _cut(value: str) -> str:
    """*value* cut to 60 characters, as one detail must not fill a line."""
    return value[:60] + "..." if len(value) > 60 else value


def shown(name: str) -> str:
    """*name* (a path, a file name) as the DETAIL of a diagnostic, whole: a
    control character (a line break or a tab in a file name) is written as
    an escape, so the message stays one line, and a ";" becomes ",", as it
    would start the ACTION. Anything else is as given, a backslash too: a
    diagnostic is for a person, and a Windows path reads as typed."""
    return _escaped(name.replace(";", ","))


def typed(exc: BaseException) -> str:
    """*exc* as the DETAIL of a diagnostic: ``Type: text``, folded (``fold``);
    the type alone when the text folds to nothing."""
    text = fold(str(exc))
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def one_line(value: str) -> str:
    """*value* as one DETAIL of a diagnostic: folded (``fold``), and cut to
    60 characters, escapes counted, as one error must not fill the terminal;
    never inside an escape."""
    pieces: list[str] = []
    size = 0
    for char in _folded(value):
        piece = _escape(char)
        if size + len(piece) > 60:
            return "".join(pieces) + "..."
        pieces.append(piece)
        size += len(piece)
    return "".join(pieces)


def reason_detail(value: str) -> str:
    """*value* as the DETAIL of a ``reason`` of ``resolve()``: on one line and
    cut as :func:`one_line` makes it, but with its ";" kept. A reason is a
    field of a result, not a diagnostic: it has no ACTION for a ";" to start,
    and the result's own writer escapes what a field cannot hold."""
    return _cut(_spaced(value))


def invalid_id_error(option: str, value: str) -> InvalidInputError:
    """The one wording for a value declared as a license ID that names no
    single license. *option* is what the caller spells it: ``--id`` on the
    command line, ``license_id`` in the API. A minified line can be declared
    too, so the value goes through ``one_line``; one that folds to nothing
    (``\\x1f``), or that shows no character (U+200B, U+FEFF), is named by
    its code points, and an empty one as ``""``: a DETAIL is never empty or
    invisible.
    """
    detail = one_line(value)
    if not any(char.isprintable() and not char.isspace() for char in value):
        points = " ".join(f"U+{ord(char):04X}" for char in dict.fromkeys(value))
        detail = _cut(points) or '""'
    return InvalidInputError(
        f"option: invalid: {option}: {detail}; pass one license ID"
    )
