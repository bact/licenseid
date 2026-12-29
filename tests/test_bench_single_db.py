# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The database of ``benchmarks/bench_single.py``: a real build of ``update``,
from a List file that is only read."""

import json
from pathlib import Path

import pytest
import requests
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from release_fakes import VERSION, release_bundle, release_tarball

from benchmarks import bench_single_db
from licenseid import LicenseDetector

BUNDLE = f"spdx-bundle-v{VERSION}.json.gz"
TARBALL = f"spdx-data-v{VERSION}.tar.gz"


@pytest.mark.parametrize(
    "name, raw",
    [(BUNDLE, release_bundle()), (TARBALL, release_tarball())],
    ids=["compact", "upstream"],
)
@pytest.mark.filterwarnings("ignore:popularity.csv")
def test_the_database_is_ready_and_the_cache_unchanged(
    tmp_path: Path, name: str, raw: bytes, capsys: pytest.CaptureFixture[str]
) -> None:
    """Each source builds; the List file is only read."""
    cache, folder = tmp_path / "cache", tmp_path / "db"
    cache.mkdir()
    folder.mkdir()
    (cache / name).write_bytes(raw)
    path = bench_single_db.build_database(cache / name, folder)
    assert LicenseDetector(path).detect(license_id="MIT")
    assert "MIT" in bench_single_db.licence_ids(path)
    assert [p.name for p in cache.iterdir()] == [name]
    assert (cache / name).read_bytes() == raw
    assert not capsys.readouterr().out  # only the JSON result goes there


@pytest.mark.parametrize(
    "names, newest",
    [
        (["spdx-bundle-v3.9.json.gz", "spdx-bundle-v3.29.0.json.gz"], 1),
        (["spdx-bundle-v3.28.0.json.gz", "spdx-data-v3.29.0.tar.gz"], 1),
        (["spdx-data-v3.29.0.tar.gz", "spdx-bundle-v3.29.0.json.gz"], 1),
        (["spdx-data-v3.29.0.tar.gz", "spdx-data-v3.30.0.tar.gz.part"], 0),
    ],
)
def test_the_newest_list_file_is_found(
    tmp_path: Path, names: list[str], newest: int
) -> None:
    """By version as numbers, then the compact file."""
    for name in names:
        (tmp_path / name).touch()
    assert bench_single_db.find_list_file(tmp_path).name == names[newest]


@pytest.mark.parametrize("cache", ["", "missing"])
def test_no_list_file_is_an_error(
    tmp_path: Path, cache: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """The JSON result says what to run."""
    with pytest.raises(SystemExit):
        bench_single_db.find_list_file(tmp_path / cache)
    assert "licenseid update" in json.loads(capsys.readouterr().out)["error"]


def test_the_compact_file_wins_within_a_version() -> None:
    """Whatever order the folder lists them in."""
    files = [Path(BUNDLE), Path(TARBALL)]
    key = bench_single_db.version_key
    assert max(files, key=key) == max(reversed(files), key=key) == Path(BUNDLE)


def test_the_popularity_beside_the_list_is_used(tmp_path: Path) -> None:
    """No warning that it could not be downloaded."""
    cache, folder = tmp_path / "cache", tmp_path / "db"
    cache.mkdir()
    folder.mkdir()
    (cache / BUNDLE).write_bytes(release_bundle())
    (cache / "popularity.csv").write_text(
        "num_pushers,spdx_license\n5,MIT\n", encoding="utf-8"
    )
    bench_single_db.build_database(cache / BUNDLE, folder)
    assert (folder / "popularity.csv").is_file()


@pytest.mark.filterwarnings("ignore:popularity.csv")
def test_no_request_leaves_the_machine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The dead proxy holds for every host, whatever ``no_proxy`` says."""
    monkeypatch.setenv("no_proxy", "*")
    monkeypatch.setenv("NO_PROXY", "*")
    seen: list[dict[str, str]] = []

    def note(url: str, *_: object, **__: object) -> None:
        seen.append(requests.utils.get_environ_proxies(url))
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(requests, "get", note)
    cache, folder = tmp_path / "cache", tmp_path / "db"
    cache.mkdir()
    folder.mkdir()
    (cache / BUNDLE).write_bytes(release_bundle())
    bench_single_db.build_database(cache / BUNDLE, folder)
    assert seen
    assert all(p.get("https") == "http://127.0.0.1:9" for p in seen)


@pytest.mark.parametrize(
    "name, raw", [("list.json", b""), (BUNDLE, None), (BUNDLE, b"broken")]
)
@pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")
def test_a_file_that_gives_no_database_is_an_error(
    tmp_path: Path, name: str, raw: bytes | None, capsys: pytest.CaptureFixture[str]
) -> None:
    """Another name, a missing file and a broken one: the JSON result names it."""
    folder = tmp_path / "db"
    folder.mkdir()
    if raw is not None:
        (tmp_path / name).write_bytes(raw)
    with pytest.raises(SystemExit):
        bench_single_db.build_database(tmp_path / name, folder)
    assert name in json.loads(capsys.readouterr().out)["error"]
