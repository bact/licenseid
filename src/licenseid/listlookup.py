# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The reads the resolver makes of an SPDX License List.

The resolver chain (``resolver``, ``looseid``, ``versionkey`` and
``idnormalize.normalize_identifier``) types its list as ``ListLookup``, not as
``licenseid.database.LicenseDatabase``. The database satisfies the protocol
unchanged, and so does the in-memory ``licenseid.listindex.ListIndex``, so
the resolver needs no database file.

Standard library, ``typing_extensions`` and ``licenseid.exprtokens`` only:
no import of the database, so no import cycle.
"""

import contextlib
import re
import string
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Final, Protocol, TypedDict

from typing_extensions import Required

from licenseid.exprtokens import WHITE_SPACE

_ASCII_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)

# A run of white space, U+001C to U+001F not included (``str.split()`` takes
# them): a reader that gets one (the reason of a refused value) must not read
# past it.
_RE_WHITE_RUN: Final = re.compile(f"[{re.escape(WHITE_SPACE)}]+")


def fold_case(value: str) -> str:
    """*value* with ASCII letters lowercased, as SQLite's NOCASE compares.

    ``str.lower`` folds more: the KELVIN SIGN would become ``k``.
    """
    return value.translate(_ASCII_LOWER)


def lookup_case_insensitive(mapping: dict[str, str], key: str) -> str | None:
    """Look up *key* in *mapping*; if the exact-case lookup misses, retry
    with a case-insensitive scan (SPDX IDs are ASCII, so upper-casing
    both sides is safe). A plain mapping: no lookup of a list."""
    value = mapping.get(key)
    if value is not None:
        return value
    key_upper = key.upper()
    for candidate, mapped in mapping.items():
        if candidate.upper() == key_upper:
            return mapped
    return None


class ListedLicense(TypedDict, total=False):
    """The fields of a licence row that the resolver chain reads. The
    database's ``LicenseDetails`` satisfies it; so can an index that has no
    popularity or word count. ``superseded_by`` is absent when the ID has
    no successor, and a database row holds ``None`` there (typed ``str``, as
    ``LicenseDetails`` is): read it as a truth value."""

    license_id: Required[str]
    is_deprecated: bool
    superseded_by: str


class ListedException(TypedDict, total=False):
    """The fields of an exception row that the resolver chain reads (the
    database's ``ExceptionDetails`` satisfies it)."""

    exception_id: Required[str]
    is_deprecated: Required[bool]
    superseded_by: str


class ListedName(TypedDict):
    """The fields of a licence row found by key that the resolver chain
    reads (the database's ``LicenseNameId`` satisfies it)."""

    license_id: str
    is_deprecated: bool


class ListedUrl(TypedDict):
    """A licence or exception that names a URL among its pages (``seeAlso``)."""

    id: str
    is_exception: bool


# One row of a licence's or an exception's page: (owner ID, is_exception,
# URL). Typed as read from a table, which a script may have filled with
# anything.
UrlRow = tuple[object, object, object]


def index_urls(
    rows: Iterable[UrlRow], key: Callable[[str], str | None]
) -> dict[str, list[ListedUrl]]:
    """The owners of *rows* by *key* of each URL, in row order: the
    licences, then the exceptions, each in List order.

    A row whose owner or URL is not a string, or whose URL *key* gives no
    key (``None``), is skipped; so is an owner already named under the same
    key (one licence that lists a page twice, or two spellings of one page).
    """
    index: dict[str, list[ListedUrl]] = {}
    for owner, flag, url in rows:
        if not isinstance(owner, str) or not isinstance(url, str):
            continue
        found = key(url)
        if found is None:
            continue
        owners = index.setdefault(found, [])
        listed = ListedUrl(id=owner, is_exception=bool(flag))
        if listed not in owners:
            owners.append(listed)
    return index


class ListedMetadata(TypedDict, total=False):
    """The metadata the resolver reads (the database's ``DatabaseMetadata``
    satisfies it). ``release_date`` is ``""`` when the list did not say."""

    license_list_version: str
    release_date: str


class ListLookup(Protocol):
    """What the resolver reads of a licence list.

    The contract an implementation copies from ``LicenseDatabase``:

    - Both ID lookups strip surrounding white space from the ID.
    - IDs compare with ASCII case folding only, as SQLite's NOCASE does
      (``fold_case``), never ``str.lower`` or ``str.casefold``: the KELVIN
      SIGN is not a ``k``.
    - ``get_deprecated_mappings`` returns only the deprecated IDs that have a
      successor: the licences in table order, then the exceptions; on a clash
      an exception wins the key.
    - ``get_metadata`` has no ``license_list_version`` key when the list does
      not say. Its ``release_date`` is ``""`` when the list did not say it
      (the resolver does not read it).
    - The return types hold the fields the resolver chain reads, no more, so
      an index need not invent a popularity or a word count. A caller that
      needs the flags (``exprflags.declared_flags``) takes a ``LicenseDatabase``.
    - ``get_ids_by_name`` is keyed by ``str.casefold()`` of the name.
    - ``get_ids_by_url`` holds the ``seeAlso`` pages of the kept licences,
      then of every exception, in List order, grouped by *key* of each URL
      as :func:`index_urls` groups them: the raw URLs are kept, so a change
      of *key* needs no rebuild.
    """

    def reading(self) -> contextlib.AbstractContextManager[None]:
        """One block of queries (one resolution)."""

    def get_license_details(self, license_id: str) -> ListedLicense | None:
        """The row of a licence (ASCII case-insensitive lookup)."""

    def get_exception_details(self, exception_id: str) -> ListedException | None:
        """The row of an exception (case-insensitive lookup)."""

    def get_names_by_key(
        self, key: Callable[[str], str]
    ) -> Mapping[str, Sequence[ListedName]]:
        """The licence rows grouped by *key* of each ID."""

    def get_ids_by_url(
        self, key: Callable[[str], str | None]
    ) -> Mapping[str, Sequence[ListedUrl]]:
        """The licences, then the exceptions, that list a page, by *key* of
        its URL (:func:`index_urls`)."""

    def get_ids_by_name(self, *, deprecated: bool = False) -> dict[str, list[str]]:
        """The licence IDs in use, or the *deprecated* ones, by case-folded
        name."""

    def get_deprecated_mappings(self) -> dict[str, str]:
        """Each deprecated ID that has a successor, with it: the licences in
        table order, then the exceptions (an exception wins a clash)."""

    def get_metadata(self) -> ListedMetadata:
        """The list's metadata (``license_list_version``)."""


class NamesInUse:
    """*lookup* without the names of its deprecated licence IDs: the list as
    ``detect()`` reads a declared value, which never answers a deprecated ID
    for a name (:func:`licenseid.ruleread.detect_read`). Every
    other lookup is *lookup*'s own."""

    def __init__(self, lookup: ListLookup) -> None:
        self._lookup = lookup

    def reading(self) -> contextlib.AbstractContextManager[None]:
        """One block of queries (one resolution)."""
        return self._lookup.reading()

    def get_license_details(self, license_id: str) -> ListedLicense | None:
        """The row of a licence (ASCII case-insensitive lookup)."""
        return self._lookup.get_license_details(license_id)

    def get_exception_details(self, exception_id: str) -> ListedException | None:
        """The row of an exception (case-insensitive lookup)."""
        return self._lookup.get_exception_details(exception_id)

    def get_names_by_key(
        self, key: Callable[[str], str]
    ) -> Mapping[str, Sequence[ListedName]]:
        """The licence rows grouped by *key* of each ID."""
        return self._lookup.get_names_by_key(key)

    def get_ids_by_url(
        self, key: Callable[[str], str | None]
    ) -> Mapping[str, Sequence[ListedUrl]]:
        """The licences, then the exceptions, that list a page."""
        return self._lookup.get_ids_by_url(key)

    def get_ids_by_name(self, *, deprecated: bool = False) -> dict[str, list[str]]:
        """The licence IDs in use by case-folded name; no *deprecated* one."""
        return {} if deprecated else self._lookup.get_ids_by_name()

    def get_deprecated_mappings(self) -> dict[str, str]:
        """Each deprecated ID that has a successor, with it."""
        return self._lookup.get_deprecated_mappings()

    def get_metadata(self) -> ListedMetadata:
        """The list's metadata (``license_list_version``)."""
        return self._lookup.get_metadata()


def ids_named(lookup: ListLookup, name: str) -> list[str]:
    """The IDs that *lookup* names *name* (``str.casefold()``): the IDs in
    use, or where no ID in use has the name, the deprecated ones (``GNU Free
    Documentation License v1.3`` is ``GFDL-1.3``, read on as that ID is). A
    name of both is the ID in use's (``GNU General Public License v2.0 only``
    is ``GPL-2.0-only``, never the deprecated ``GPL-2.0``). A run of white
    space in *name* reads as one space, as the SPDX matching guidelines read
    white space (``MIT  License``); a name the List itself writes with a run
    (``Creative    Commons ...``) still reads as written."""
    one_space = _RE_WHITE_RUN.sub(" ", name).casefold()
    for deprecated in (False, True):
        by_name = lookup.get_ids_by_name(deprecated=deprecated)
        found = by_name.get(name.casefold()) or by_name.get(one_space)
        if found:
            return found
    return []
