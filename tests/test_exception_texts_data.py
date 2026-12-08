# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Exception texts are kept: they reach ``SpdxData`` from the bundle and the
tarball, and the ``exception_texts`` table, normalised, in List order. A
bundle with exceptions where none has a ``text`` key (one built before
exception texts) is refused. No test touches the network."""
# pylint: disable=missing-function-docstring

import contextlib
import dataclasses
import gzip
import json
import sqlite3
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    safe_home,  # an autouse fixture: imported to apply it here
)
from list_entries import lic_entry
from packaged_list import database_of
from release_fakes import (
    BUNDLE,
    TARBALL,
    bundle_url,
    data_line,
    online,
    open_db,
    release_data,
    serve,
    ship,
    tarball,
    tarball_url,
    urls,
    warnings_of,
)

from licenseid import spdx_source
from licenseid.errors import LicenseIdError
from licenseid.normalize import normalize_text
from licenseid.records import exception_text_records
from licenseid.spdxdata import BundleError, SpdxData, to_bundle
from licenseid.types import SpdxExceptionEntry

pytestmark = pytest.mark.usefixtures("printed")

GCC: SpdxExceptionEntry = {"licenseExceptionId": "GCC-exception-3.1", "name": "GCC"}
LLVM: SpdxExceptionEntry = {"licenseExceptionId": "LLVM-exception", "name": "LLVM"}
NONE: SpdxExceptionEntry = {"licenseExceptionId": "No-text-exception", "name": "N"}
GCC_TEXT = "GCC RUNTIME LIBRARY EXCEPTION\n\nVersion 3.1, 31 March 2009"
LLVM_TEXT = "---- LLVM Exceptions to the Apache 2.0 License ----"


def with_exceptions() -> SpdxData:
    """The one-licence release with three exceptions, two of them with a
    text, listed LLVM first so that List order is not ID order."""
    data = release_data()
    return SpdxData(
        version=data.version,
        release_date=data.release_date,
        licenses=data.licenses,
        exceptions=(LLVM, NONE, GCC),
        texts=data.texts,
        templates=data.templates,
        exception_texts=MappingProxyType(
            {"GCC-exception-3.1": GCC_TEXT, "LLVM-exception": LLVM_TEXT}
        ),
    )


def document(raw: bytes) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads(gzip.decompress(raw))
    return doc


def bundle_of(doc: object) -> bytes:
    return gzip.compress(json.dumps(doc).encode("utf-8"), mtime=0)


def pre_exception_texts(raw: bytes) -> bytes:
    """*raw* as a build before exception texts wrote it: no ``text`` key on
    an exception."""
    doc = document(raw)
    for exc in doc["exceptions"]:
        del exc["text"]
    return bundle_of(doc)


# --- the bundle ---


def test_exception_texts_survive_a_round_trip() -> None:
    data = with_exceptions()
    raw = to_bundle(data)
    back = SpdxData.from_bundle(raw, None)
    assert back == data
    assert [exc.get("text") for exc in document(raw)["exceptions"]] == [
        LLVM_TEXT,
        None,
        GCC_TEXT,
    ]
    assert all("text" not in exc for exc in back.exceptions)


def test_a_bundle_built_before_exception_texts_is_refused() -> None:
    raw = pre_exception_texts(to_bundle(with_exceptions()))
    with pytest.raises(BundleError, match="^no exception texts$"):
        SpdxData.from_bundle(raw, None)


def test_one_exception_with_the_key_is_enough() -> None:
    doc = document(to_bundle(with_exceptions()))
    del doc["exceptions"][0]["text"]
    del doc["exceptions"][2]["text"]
    data = SpdxData.from_bundle(bundle_of(doc), None)
    assert not data.exception_texts


def test_a_bundle_with_no_exceptions_needs_no_exception_text() -> None:
    assert not SpdxData.from_bundle(to_bundle(release_data()), None).exceptions


def test_the_packaged_list_reads_a_bundle_without_exception_texts() -> None:
    raw = pre_exception_texts(to_bundle(with_exceptions()))
    data = SpdxData.from_bundle(raw, None, require_texts=False)
    assert len(data.exceptions) == 3
    assert not data.exception_texts


@pytest.mark.parametrize("text", [1, [], {}, True])
def test_an_exception_text_that_is_not_a_string_is_refused(text: object) -> None:
    doc = document(to_bundle(with_exceptions()))
    doc["exceptions"][0]["text"] = text
    with pytest.raises(BundleError, match="^exceptions has a text that is not a"):
        SpdxData.from_bundle(bundle_of(doc), None)


# --- the tarball ---


def test_a_tarball_gives_the_texts_of_its_exceptions(tmp_path: Path) -> None:
    """``text/`` holds licences and exceptions alike: each goes to its own
    map, and a file of no listed ID to neither."""
    root = "license-list-data-9.99"
    licenses = {"licenses": [lic_entry("MIT", "MIT License")]}
    exceptions = {"exceptions": [GCC, NONE]}
    path = tmp_path / TARBALL
    path.write_bytes(
        tarball(
            {
                f"{root}/json/licenses.json": json.dumps(
                    {"licenseListVersion": "9.99", **licenses}
                ).encode(),
                f"{root}/json/exceptions.json": json.dumps(exceptions).encode(),
                f"{root}/text/MIT.txt": b"mit text\n",
                f"{root}/text/GCC-exception-3.1.txt": b"gcc text\r\n",
                f"{root}/text/Unlisted-exception.txt": b"unlisted\n",
            }
        )
    )
    data = SpdxData.from_tarball(path, "9.99")
    assert data.exception_texts == {"GCC-exception-3.1": "gcc text\n"}
    assert data.texts == {"MIT": "mit text\n"}


# --- the rows ---


def test_the_rows_are_normalised_in_list_order() -> None:
    """Normalised as a licence text is; the exception with no text has no row."""
    assert exception_text_records(with_exceptions()) == [
        ("LLVM-exception", normalize_text(LLVM_TEXT)),
        ("GCC-exception-3.1", normalize_text(GCC_TEXT)),
    ]
    assert normalize_text(LLVM_TEXT) != LLVM_TEXT


def test_an_empty_exception_text_is_a_text() -> None:
    """As for a licence: an empty text is a text, a missing one none."""
    data = dataclasses.replace(
        with_exceptions(), exception_texts=MappingProxyType({"LLVM-exception": ""})
    )
    assert exception_text_records(data) == [("LLVM-exception", "")]


def test_an_update_writes_the_exception_texts(tmp_path: Path) -> None:
    path = tmp_path / "licenses.db"
    database_of(to_bundle(with_exceptions()), path)
    with contextlib.closing(sqlite3.connect(path)) as conn:
        rows = conn.execute(
            "SELECT text_id, exception_id FROM exception_texts ORDER BY text_id"
        ).fetchall()
    assert rows == [(1, "LLVM-exception"), (2, "GCC-exception-3.1")]


# --- the sources of update ---


def _routes_with(raw: bytes) -> dict[str, object]:
    routes: dict[str, object] = dict(online())
    routes[bundle_url()] = raw
    return routes


def test_auto_falls_back_to_upstream_from_a_bundle_without_exception_texts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db = open_db(tmp_path)
    raw = pre_exception_texts(to_bundle(with_exceptions()))
    fake = serve(monkeypatch, _routes_with(raw))  # type: ignore[arg-type]
    assert db.update_from_remote()
    err = capsys.readouterr().err
    assert warnings_of(err) == [
        f"WARNING: {BUNDLE}: download unusable: no exception texts; downloading "
        + TARBALL
    ]
    assert data_line(err).endswith(": upstream (remote)")
    assert urls(fake)[1:3] == [bundle_url(), tarball_url()]


def test_a_cached_bundle_without_exception_texts_is_downloaded_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / BUNDLE).write_bytes(pre_exception_texts(to_bundle(with_exceptions())))
    serve(monkeypatch, {bundle_url(): to_bundle(with_exceptions())})
    data, origin = spdx_source.get_bundle(tmp_path, "9.99", use_cache=True)
    assert (len(data.exception_texts), origin) == (2, "remote")
    assert warnings_of(capsys.readouterr().err) == [
        f"WARNING: {BUNDLE}: cache unusable: no exception texts; downloading"
    ]


def test_a_snapshot_without_exception_texts_is_invalid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = open_db(tmp_path)
    ship(monkeypatch, pre_exception_texts(to_bundle(with_exceptions())))
    with pytest.raises(LicenseIdError) as info:
        db.update_from_remote(source="packaged")
    assert str(info.value) == "spdx-bundle.json.gz: invalid: no exception texts"
