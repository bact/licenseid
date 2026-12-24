# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Read the licence files of a wheel on a web server, by HTTP range: the
zip's directory and the members asked for, not the whole wheel."""

import http.client
import io
import re
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Iterator
from typing import Any, Final

from tools.pypi_licence_sample.__main__ import RETRIES, USER_AGENT

#: One read of a range takes at least this much, so the many small reads of
#: ``zipfile`` are few requests.
CHUNK: Final = 1 << 16
#: A member longer than this is no licence file, or is no honest one.
MAX_MEMBER: Final = 2 * 1024 * 1024
#: The licence files of a wheel, in any case: all under ``licenses/`` of the
#: root ``*.dist-info/``, and the usual names beside it.
_LICENCE_FILE: Final = re.compile(
    r"[^/]+\.dist-info/(?:licenses/.*[^/]"
    r"|(?:licen[cs]e|unlicen[cs]e|copying|notice|copyright)[^/]*)",
    re.IGNORECASE,
)

#: The bytes of a URL from a first to a last offset, both in.
ReadRange = Callable[[str, int, int], bytes]


class ReplyError(Exception):
    """A request that failed :data:`RETRIES` times, or whose reply is not
    what was asked for. No ``OSError``: ``zipfile`` reads one as "not a zip
    file"."""


def get(url: str, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
    """The status and body at *url*; 404 and 410 are a status, not an error."""
    reason = "no attempt"
    for attempt in range(RETRIES):
        if attempt:
            time.sleep(2 * attempt)
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, **(headers or {})}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, bytes(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                return exc.code, b""
            reason = f"HTTP {exc.code}"
        except (OSError, http.client.HTTPException) as exc:
            reason = f"{type(exc).__name__}: {exc}"
    raise ReplyError(reason)


def read_range(url: str, first: int, last: int) -> bytes:
    """The bytes *first* to *last* of *url*. A server that sends the whole
    file instead (200) is an error: the offsets would be wrong."""
    status, body = get(url, {"Range": f"bytes={first}-{last}"})
    if status != 206 or len(body) != last - first + 1:
        raise ReplyError(f"range {first}-{last}: HTTP {status}, {len(body)} bytes")
    return body


class RangeFile(io.RawIOBase):
    """A read-only file of *size* bytes at *url*."""

    def __init__(self, url: str, size: int, read: ReadRange = read_range) -> None:
        super().__init__()
        self._url, self._size, self._read = url, size, read
        self._at = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._at

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self._at, io.SEEK_END: self._size}
        self._at = max(0, base[whence] + offset)
        return self._at

    def readinto(self, buffer: Any) -> int:
        count = min(len(buffer), self._size - self._at)
        if count <= 0:
            return 0
        buffer[:count] = self._read(self._url, self._at, self._at + count - 1)
        self._at += count
        return count


def is_licence_file(member: str) -> bool:
    """Whether the zip member *member* is a licence file of the wheel."""
    return _LICENCE_FILE.fullmatch(member) is not None


def licence_files(
    url: str, size: int, read: ReadRange = read_range
) -> Iterator[tuple[str, bytes | None]]:
    """The name and bytes of each licence file of the wheel of *size* bytes
    at *url*; None for one over :data:`MAX_MEMBER`."""
    remote = io.BufferedReader(RangeFile(url, size, read), CHUNK)
    with zipfile.ZipFile(remote) as wheel:
        members = {info.filename: info for info in wheel.infolist()}
        for info in members.values():  # of one name, the last, as unzip does
            if is_licence_file(info.filename):
                small = info.file_size <= MAX_MEMBER
                yield info.filename, wheel.read(info) if small else None
