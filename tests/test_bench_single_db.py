# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The database of ``benchmarks/bench_single.py``: a real build of ``update``,
from a List file that is only read."""

import json
from pathlib import Path

import pytest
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
    assert bench_single_db.safe_names(path)["MIT"] == "MIT"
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


def test_another_file_is_refused(tmp_path: Path) -> None:
    """A name `update` does not cache has no version."""
    with pytest.raises(SystemExit):
        bench_single_db.build_database(tmp_path / "list.json", tmp_path)
