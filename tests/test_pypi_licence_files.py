# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``tools.pypi_licence_files``: which files of a wheel it reads, how, and how
it counts them. No network: a wheel is bytes, a reply is a fake."""
# pylint: disable=missing-function-docstring

import http.client
import io
import json
import zipfile
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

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
    big = b"\0" * (wheel.MAX_MEMBER + 1)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:  # stored: the size is the size
        archive.writestr("a/data.bin", noise)
        archive.writestr("a-1.dist-info/LICENSE", MIT)
        archive.writestr("a-1.dist-info/NOTICE", big, zipfile.ZIP_DEFLATED)
    body = data.getvalue()
    taken = []

    def read(url: str, first: int, last: int) -> bytes:
        assert url == WHEEL_URL
        assert 0 <= first <= last < len(body)
        taken.append(last - first + 1)
        return body[first : last + 1]

    found = dict(wheel.licence_files(WHEEL_URL, len(body), read))
    assert found == {"a-1.dist-info/LICENSE": MIT, "a-1.dist-info/NOTICE": None}
    assert sum(taken) < len(body) / 3


@pytest.mark.parametrize("reply", [(200, b"0123456789"), (206, b"01"), (404, b"")])
def test_a_reply_that_is_not_the_range_is_an_error(reply: tuple[int, bytes]) -> None:
    with mock.patch.object(wheel, "get", autospec=True, return_value=reply) as get:
        with pytest.raises(wheel.ReplyError):
            wheel.read_range(WHEEL_URL, 2, 5)
        get.return_value = (206, b"2345")
        assert wheel.read_range(WHEEL_URL, 2, 5) == b"2345"
    assert get.call_args.args[1] == {"Range": "bytes=2-5"}


def test_a_broken_connection_is_tried_again() -> None:
    reply = mock.MagicMock()
    reply.__enter__.return_value = mock.Mock(status=200, read=lambda: b"body")
    cut = http.client.IncompleteRead(b"bo")
    with (
        mock.patch("time.sleep", autospec=True),
        mock.patch("urllib.request.urlopen", autospec=True) as open_,
    ):
        open_.side_effect = [cut, TimeoutError(), reply]
        assert wheel.get(WHEEL_URL) == (200, b"body")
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


def test_count_of_no_sample_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert tool.main(["count", str(tmp_path / "none")]) == 1
    assert capsys.readouterr().err.startswith("error: ")
