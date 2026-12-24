# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``tools.pypi_licence_files``: which files of a wheel it reads, how, and how
it counts them. No network: a wheel is bytes, a reply is a fake."""
# pylint: disable=missing-function-docstring

import hashlib
import http.client
import io
import json
import lzma
import urllib.error
import zipfile
import zlib
from email.message import Message
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from list_entries import lic_entry
from packaged_list import database_of, synthetic_bundle

from tools.pypi_licence_files import __main__ as tool
from tools.pypi_licence_files import count, wheel
from tools.pypi_licence_sample.__main__ import RETRIES, TOP_URL

MIT = b"MIT License\n\nCopyright (c) 2020 A\n\nPermission is granted.\n"
MIT_OF_B = b"MIT License\n\nCopyright (c) 2021 B\n\nPermission is granted.\n"
MIT_WRAPPED = b"MIT License\nCopyright (c) 2020 A\nPermission  is\r\ngranted.\n"
WHEEL_URL = "https://files.example/a-1-py3-none-any.whl"


def _wheel(members: dict[str, bytes]) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in members.items():
            archive.writestr(name, body)
    return data.getvalue()


@pytest.mark.parametrize(
    ("member", "read"),
    [
        ("a-1.dist-info/LICENSE", True),
        ("a-1.dist-info/licence.txt", True),
        ("a-1.dist-info/UNLICENSE", True),
        ("a-1.dist-info/COPYING.LESSER", True),
        ("a-1.dist-info/NOTICE", True),
        ("a-1.dist-info/Copyright", True),
        ("a-1.dist-info/licenses/AUTHORS.rst", True),
        ("a-1.dist-info/licenses/vendor/x/LICENSE", True),
        ("a-1.dist-info/licenses/", False),
        ("a-1.dist-info/METADATA", False),
        ("a-1.dist-info/sub/LICENSE", False),
        ("a/LICENSE", False),
        ("a/_vendor/b-1.dist-info/LICENSE", False),
        ("LICENSE", False),
    ],
)
def test_the_licence_files_of_a_wheel(member: str, read: bool) -> None:
    assert wheel.is_licence_file(member) is read


def test_a_wheel_is_read_by_range_not_whole() -> None:
    noise = bytes(i * i % 251 for i in range(1_000_003))
    big, largest = b"\0" * 2_097_153, b"\1" * 2_097_152
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:  # stored: the size is the size
        archive.writestr("a/data.bin", noise)
        archive.writestr("a-1.dist-info/LICENSE", MIT)
        archive.writestr("a-1.dist-info/NOTICE", big, zipfile.ZIP_DEFLATED)
        archive.writestr("a-1.dist-info/COPYING", largest, zipfile.ZIP_DEFLATED)
    body = data.getvalue()
    taken = []

    def read(url: str, first: int, last: int) -> bytes:
        assert url == WHEEL_URL
        assert 0 <= first <= last < len(body)
        taken.append(last - first + 1)
        return body[first : last + 1]

    found = dict(wheel.licence_files(WHEEL_URL, len(body), read))
    assert found == {
        "a-1.dist-info/LICENSE": MIT,
        "a-1.dist-info/NOTICE": None,
        "a-1.dist-info/COPYING": largest,
    }
    assert sum(taken) < len(body) / 3


@pytest.mark.parametrize("reply", [(200, b"2345"), (206, b"01"), (404, b"")])
def test_a_reply_that_is_not_the_range_is_an_error(reply: tuple[int, bytes]) -> None:
    with mock.patch.object(wheel, "get", autospec=True, return_value=reply) as get:
        with pytest.raises(wheel.ReplyError):
            wheel.read_range(WHEEL_URL, 2, 5)
        get.return_value = (206, b"2345")
        assert wheel.read_range(WHEEL_URL, 2, 5) == b"2345"
    assert get.call_args.args[1] == {"Range": "bytes=2-5"}


def _http_error(status: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(WHEEL_URL, status, "", Message(), io.BytesIO())


def test_a_server_that_ignores_the_range_is_reported_as_that() -> None:
    def ignored(_url: str, _first: int, _last: int) -> bytes:
        raise wheel.ReplyError("range 0-9: HTTP 200, 99 bytes")

    with pytest.raises(wheel.ReplyError, match="HTTP 200"):  # not "no zip file"
        list(wheel.licence_files(WHEEL_URL, 99, ignored))


def test_a_member_named_twice_is_one_file() -> None:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("a-1.dist-info/LICENSE", b"first")
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr("a-1.dist-info/LICENSE", b"last")
    body = data.getvalue()
    found = list(
        wheel.licence_files(WHEEL_URL, len(body), lambda _, a, b: body[a : b + 1])
    )
    assert found == [("a-1.dist-info/LICENSE", b"last")]


def test_seek_stays_in_the_file() -> None:
    remote = wheel.RangeFile(WHEEL_URL, 10, lambda _, a, b: b"0123456789"[a : b + 1])
    assert remote.seek(-99, io.SEEK_END) == 0
    assert remote.read(3) == b"012"
    assert remote.seek(8) == remote.tell() == 8
    assert remote.read() == b"89"
    assert remote.read(1) == b""


def test_a_broken_connection_is_tried_again() -> None:
    reply = mock.MagicMock()
    reply.__enter__.return_value = mock.Mock(status=200, read=lambda: b"body")
    cut = http.client.IncompleteRead(b"bo")
    with (
        mock.patch("time.sleep", autospec=True) as sleep,
        mock.patch("urllib.request.urlopen", autospec=True) as open_,
    ):
        open_.side_effect = [cut, TimeoutError(), reply]
        assert wheel.get(WHEEL_URL) == (200, b"body")
        open_.side_effect = [_http_error(503), reply]
        assert wheel.get(WHEEL_URL) == (200, b"body")
        for gone in (404, 410):
            open_.side_effect = [_http_error(gone)]
            assert wheel.get(WHEEL_URL) == (gone, b"")
        assert sleep.call_count == 3  # before each second or third try
        open_.side_effect = [cut] * RETRIES
        with pytest.raises(wheel.ReplyError, match="IncompleteRead"):
            wheel.get(WHEEL_URL)


def _file(filename: str, size: int, **more: Any) -> dict[str, Any]:
    kind = "bdist_wheel" if filename.endswith(".whl") else "sdist"
    return {"filename": filename, "size": size, "packagetype": kind, **more}


@pytest.mark.parametrize(
    ("files", "picked"),
    [
        ([_file("a.tar.gz", 1)], None),
        ([_file("a-cp310-x.whl", 5), _file("a-cp311-x.whl", 4)], "a-cp311-x.whl"),
        ([_file("a-cp310-x.whl", 5), _file("a-none-any.whl", 9)], "a-none-any.whl"),
        ([_file("a-none-any.whl", 9, yanked=True), _file("a-x.whl", 10)], "a-x.whl"),
        ([], None),
    ],
)
def test_the_wheel_of_a_release(
    files: list[dict[str, Any]], picked: str | None
) -> None:
    chosen = tool.pick_wheel(files)
    assert (chosen and chosen["filename"]) == picked


CALLS = [
    ("types-a", "1"),
    ("types_b", "1"),
    ("boto3-stubs", "2"),
    ("mypy-boto3-s3", "2"),
    ("azure-core", "3"),
    ("Azure.Identity", "3"),
    ("azure-core", "4"),
    ("requests", "3"),
]


def test_a_file_repeats_after_its_first_call() -> None:
    assert count.repeats(CALLS) == (8, 4)
    assert str(count.repeats(CALLS)) == "4 of 8 (50.0%)"
    assert count.repeats(CALLS, {"1": "x", "2": "x", "3": "y", "4": "y"}) == (8, 6)
    assert str(count.repeats([])) == "0 of 0 (0.0%)"


def test_a_file_counts_once_for_each_family() -> None:
    kept = count.once_a_family(CALLS)
    assert kept == [
        ("types", "1"),
        ("boto3-stubs", "2"),
        ("azure", "3"),
        ("azure", "4"),
        ("requests", "3"),
    ]


def test_the_looser_keys() -> None:
    assert count.folded(MIT) == count.folded(MIT_WRAPPED) != count.folded(MIT_OF_B)
    assert count.without_copyright(MIT) == count.without_copyright(MIT_OF_B)
    assert count.without_copyright(MIT) != count.without_copyright(MIT + b"x")
    for holder in ("(C) 2020 A", "© 2020 A", "COPYRIGHT A"):
        named = f"MIT License\n{holder}\n\nPermission is granted.\n".encode()
        assert count.without_copyright(named) == count.without_copyright(MIT)


def test_the_saving_is_the_time_of_the_repeats() -> None:
    seen: list[bytes] = []
    files = {"1": b"one", "2": b"two\0", "3": b"three"}
    calls = [("a", "1"), ("b", "1"), ("c", "1"), ("d", "2"), ("e", "2"), ("f", "3")]
    seconds = count.seconds_of([s for _, s in calls], files.__getitem__, seen.append)
    assert seen == [b"one", b"three"]  # each file once, the binary one never
    assert set(seconds) == {"1", "3"}
    assert count.saving(calls, {"1": 2.0, "3": 5.0}) == (4, 11.0, 4.0)


ROWS = [
    {"project": name, "download_count": 9}
    for name in ("a", "b", "sdist-only", "bare", "gone", "broken")
]


def _get(url: str, _headers: object = None) -> tuple[int, bytes]:
    if url == TOP_URL:
        return 200, json.dumps({"last_update": "day", "rows": [*ROWS, None]}).encode()
    name = url.split("/")[-2]
    if name == "gone":
        return 404, b""
    if name == "broken":
        return 200, b"<html>"
    urls = [_file("x-none-any.whl", 7, url=name)] if name != "sdist-only" else []
    return 200, json.dumps({"info": {"version": "1"}, "urls": urls}).encode()


def _licence_files(url: str, _size: int) -> list[tuple[str, bytes | None]]:
    found: dict[str, list[tuple[str, bytes | None]]] = {
        "a": [("x/LICENSE", MIT), ("x/NOTICE", None)],
        "b": [("x/LICENSE", MIT)],
        "bare": [],
    }
    return found[url]


def test_fetch_then_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "sample"
    with (
        mock.patch.object(tool, "get", autospec=True, side_effect=_get),
        mock.patch.object(tool, "licence_files", side_effect=_licence_files),
    ):
        assert tool.main(["fetch", "--count", "6", "--out", str(out)]) == 0
    lines = (out / "projects.jsonl").read_text("utf-8").splitlines()
    projects = {p["name"]: p for p in map(json.loads, lines)}
    assert list(projects) == [row["project"] for row in ROWS]
    assert projects["a"]["files"][1] == {"path": "x/NOTICE", "error": "too large"}
    assert projects["a"]["list_updated"] == "day"
    assert projects["gone"]["error"] == "HTTP 404"
    assert projects["broken"]["error"].startswith("JSONDecodeError")
    assert [f.read_bytes() for f in (out / "files").iterdir()] == [MIT]
    capsys.readouterr()

    assert tool.main(["count", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "projects: 6\n" in printed
    for way in (
        "with a licence file: 2",
        "failed: 2",
        "no wheel: 1",
        "a wheel without one: 1",
    ):
        assert f"  {way}\n" in printed
    assert "licence files: 2, distinct: 1, seen once: 0\n" in printed
    assert "  same bytes: 1 of 2 (50.0%)\n" in printed


@pytest.mark.parametrize(
    "raised",
    [
        wheel.ReplyError("x"),
        KeyError("url"),
        TypeError("x"),
        RuntimeError("encrypted"),
        EOFError("x"),
        zipfile.BadZipFile("x"),
        zlib.error("x"),
        lzma.LZMAError("x"),
        OSError("Invalid data stream"),
    ],
)
def test_a_wheel_that_cannot_be_read_is_one_failed_project(
    tmp_path: Path, raised: Exception
) -> None:
    with (
        mock.patch.object(tool, "get", autospec=True, side_effect=_get),
        mock.patch.object(tool, "licence_files", side_effect=raised),
    ):
        project = tool.read_project(ROWS[0], tmp_path)
    assert project["name"] == "a"
    assert project["error"]
    assert "files" not in project


def test_a_disk_that_cannot_be_written_ends_the_run(tmp_path: Path) -> None:
    with (
        mock.patch.object(tool, "get", autospec=True, side_effect=_get),
        mock.patch.object(tool, "licence_files", side_effect=_licence_files),
        pytest.raises(OSError, match="No such file"),
    ):
        tool.read_project(ROWS[0], tmp_path / "none")


@pytest.mark.parametrize("body", [b"<html>", b"[]", b"{}"])
def test_a_list_that_is_no_list_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], body: bytes
) -> None:
    with mock.patch.object(tool, "get", autospec=True, return_value=(200, body)):
        assert tool.main(["fetch", "--out", str(tmp_path)]) == 1
    assert capsys.readouterr().err.startswith("error: ")


def _sample(folder: Path, files: list[bytes]) -> Path:
    """A sample of one project a file, as ``fetch`` writes it."""
    (folder / "files").mkdir()
    lines = []
    for number, data in enumerate(files):
        sha = hashlib.sha256(data).hexdigest()
        (folder / "files" / sha).write_bytes(data)
        lines.append(
            json.dumps(
                {"name": f"kin-p{number}", "wheel": "u", "files": [{"sha256": sha}]}
            )
        )
    (folder / "projects.jsonl").write_text("\n".join(lines) + "\n", "utf-8")
    return folder


def test_each_key_has_its_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _sample(tmp_path, [MIT, MIT, MIT_WRAPPED, MIT_OF_B])
    assert tool.main(["count", str(sample)]) == 0
    printed = capsys.readouterr().out
    assert "  same bytes: 1 of 4 (25.0%)\n" in printed
    assert "  white space folded: 2 of 4 (50.0%)\n" in printed
    assert "  and no copyright lines: 3 of 4 (75.0%)\n" in printed
    assert "  same bytes, once a family: 0 of 3 (0.0%)\n" in printed


def test_the_time_of_a_sample(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """With a real detector: a file in Latin-1 is read, a binary one is not
    timed, and the warnings of the texts are not given."""
    bundle = synthetic_bundle((lic_entry("MIT", "MIT License"),), {"MIT": "Text."})
    db = database_of(bundle, tmp_path / "licenses.db").db_path
    sample = _sample(tmp_path, [MIT, MIT, b"caf\xe9 license", b"\0binary"])
    assert tool.main(["count", str(sample), "--time", "--db", str(db)]) == 0
    printed = capsys.readouterr().out
    assert "detect() of a file: median 0." in printed
    assert "  all: 3 calls, " in printed
    assert tool.main(["count", str(sample), "--time", "--db", str(tmp_path / "x")]) == 1
    assert capsys.readouterr().err.startswith("error: database: not found: ")


def test_count_of_no_sample_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert tool.main(["count", str(tmp_path / "none")]) == 1
    assert capsys.readouterr().err.startswith("error: ")
