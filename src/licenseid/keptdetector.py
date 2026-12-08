# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``licenseid.detect()``, ``licenseid.texts()`` and
``licenseid.exceptions()``: one call on the database at the default path.

A :class:`licenseid.detector.LicenseDetector` costs a handful of connections
to build, and a database of a newer build warns when it is opened. So the
function keeps one detector while the default path and its file are the same
(the stamp ``licenseid.listsource.file_stamp`` reads), as ``listsource``
keeps its choice of list, and gives each build warning once per process
(``licenseid.warning.once``), as ``resolve()`` does: at every call to a
caller whose warnings filter says ``always`` (the kept detector keeps its
warnings for that, ``licenseid.warning.again``). A detector that could
not be built is never kept, and neither is one on a path with no file to
stamp (an in-memory URI).
``reset()`` forgets the detector, for a test that swaps the home directory
or the file behind the default path.
"""

import threading

from typing_extensions import Unpack

from licenseid.datadir import get_default_db_path
from licenseid.detector import LicenseDetector
from licenseid.detectrequest import PathInput, check_request
from licenseid.exceptiontexts import read_exceptions
from licenseid.listsource import file_stamp
from licenseid.types import Detection, DetectOptions, Variant
from licenseid.variants import DEFAULT
from licenseid.warning import Said, again, kept, once

# Held to look the detector up and to store it, never while building one: a
# build waits on SQLite and warns through ``licenseid.warning``, which takes
# its own lock.
_LOCK = threading.Lock()
_kept: tuple[str, tuple[int, ...], LicenseDetector, tuple[Said, ...]] | None = None


def detect(
    text: str | None = None,
    *,
    license_id: str | None = None,
    file_path: PathInput | None = None,
    **options: Unpack[DetectOptions],
) -> list[Detection]:
    """Detect the licence of a *text*, a file or a declared *license_id*.

    ``LicenseDetector(...).detect(...)`` on the database at the default
    path, with one detector kept while that file is unchanged. Raises
    :class:`licenseid.errors.DatabaseNotReadyError` when that database is
    not ready (missing, empty, invalid, unreadable, or of older rules:
    ``build vN outdated``), and :class:`licenseid.errors.InvalidInputError`
    as the method does. The
    inputs are checked first: a wrong call is a :class:`TypeError` or an
    InvalidInputError, with a database or without one.
    """
    check_request(text, license_id, file_path, options)
    return _detector().detect(
        text, license_id=license_id, file_path=file_path, **options
    )


def texts(
    text: str | None = None,
    *,
    file_path: PathInput | None = None,
    variant: Variant = DEFAULT,
) -> list[str] | None:
    """The List texts the input holds whole, with no answer to name first:
    ``LicenseDetector(...).texts(...)`` on the database at the default path,
    with the detector :func:`detect` keeps. Raises what :func:`detect`
    raises."""
    check_request(text, None, file_path, {"variant": variant})
    return _detector().texts(text, file_path=file_path, variant=variant)


def exceptions(
    text: str | None = None, *, file_path: PathInput | None = None
) -> list[str] | None:
    """The licence exceptions whose whole text the input holds:
    ``licenseid.exceptiontexts.read_exceptions`` on the database at the
    default path, with the detector :func:`detect` keeps. Raises what
    :func:`detect` raises."""
    check_request(text, None, file_path, {})
    return read_exceptions(_detector().db, text, file_path=file_path)


def _detector() -> LicenseDetector:
    """The detector on the default database: the kept one, or a new one."""
    global _kept  # pylint: disable=global-statement
    path = get_default_db_path()
    stamp = file_stamp(path)  # before the build: a change meanwhile is seen
    if isinstance(stamp, Exception) or stamp is None:
        with once():
            return LicenseDetector(path)  # nothing to key by
    with _LOCK:
        known = _kept
    if known is not None and known[:2] == (path, stamp):
        again(known[3])
        return known[2]
    with kept() as said, once():
        built = LicenseDetector(path)  # a raise keeps nothing
    with _LOCK:
        _kept = (path, stamp, built, tuple(said))
    return built


def reset() -> None:
    """Forget the kept detector."""
    global _kept  # pylint: disable=global-statement
    with _LOCK:
        _kept = None
