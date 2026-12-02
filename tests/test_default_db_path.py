# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The default database path is a pure lookup: only building creates it."""

# pylint: disable=redefined-outer-name,missing-function-docstring

import re
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner
from conftest import clear_cache_line, fake_requests_get, line_fields
from db_asserts import UPDATE_ACTION
from db_variants import creating_update

from licenseid import LicenseDetector, detect, resolve, texts
from licenseid.cli import cli
from licenseid.database import LicenseDatabase
from licenseid.datadir import get_default_db_path
from licenseid.errors import DatabaseNotReadyError

NO_HOME = "ERROR: database: not found: no home directory; pass --db\n"


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home directory with nothing in it, as the only home there is."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # Path.home() on Windows
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    return tmp_path


def test_default_path_creates_nothing(home: Path) -> None:
    assert get_default_db_path() == str(
        home / ".local" / "share" / "licenseid" / "licenses.db"
    )
    assert not list(home.iterdir())


@pytest.mark.parametrize("args", [["detect", "MIT"], ["is-osi", "MIT"]])
def test_read_command_reports_a_missing_default_database(
    home: Path, args: list[str]
) -> None:
    """A read command on a fresh home exits 2 and leaves the home as it was."""
    result = CliRunner().invoke(cli, args)
    expected = home / ".local" / "share" / "licenseid" / "licenses.db"
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr == f"ERROR: database: not found: {expected}{UPDATE_ACTION}\n"
    assert not list(home.iterdir())


def test_the_api_and_the_cli_say_one_line_for_a_missing_database(home: Path) -> None:
    """Pitloom's finding 4: the action names the command that needs no
    network too, and is the CLI's, word for word."""
    path = home / ".local" / "share" / "licenseid" / "licenses.db"
    line = (
        f"database: not found: {path}; run 'licenseid update',"
        " or offline 'licenseid update --source packaged'"
    )
    with pytest.raises(DatabaseNotReadyError) as by_default:
        LicenseDetector()
    with pytest.raises(DatabaseNotReadyError) as by_path:
        LicenseDetector(path)
    with pytest.raises(DatabaseNotReadyError) as by_resolve:
        resolve("MIT", source="database")
    result = CliRunner().invoke(cli, ["detect", "MIT"])
    assert str(by_default.value) == line
    assert str(by_path.value) == line
    assert str(by_resolve.value) == line
    assert result.stderr == f"ERROR: {line}\n"


def _no_home(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_home() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "home", staticmethod(no_home))


def test_no_home_names_the_parameter_of_the_api_called(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Pitloom's finding 4: ``--db`` is the CLI's; a library caller is told
    the parameter of what it called."""
    _no_home(monkeypatch)
    head = "database: not found: no home directory; pass "
    with pytest.raises(DatabaseNotReadyError) as by_function:
        get_default_db_path()
    with pytest.raises(DatabaseNotReadyError) as by_detector:
        LicenseDetector()
    with pytest.raises(DatabaseNotReadyError) as by_detect:
        detect("MIT")
    with pytest.raises(DatabaseNotReadyError) as by_resolve:
        resolve("MIT", source="database")
    with pytest.raises(DatabaseNotReadyError) as by_texts:
        texts("MIT")
    # detect() and texts() take no path: the hint names what does.
    assert str(by_function.value) == head + "db_path to LicenseDetector"
    assert str(by_detector.value) == head + "db_path to LicenseDetector"
    assert str(by_detect.value) == head + "db_path to LicenseDetector"
    assert str(by_texts.value) == head + "db_path to LicenseDetector"
    assert str(by_resolve.value) == head + "db"


@pytest.mark.parametrize(
    "args",
    [
        ["detect", "MIT"],
        ["resolve", "MIT"],
        ["resolve", "--source", "database", "MIT"],
        ["resolve", "--json", "MIT"],
    ],
)
def test_no_home_names_the_option_of_the_cli(
    monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    """``resolve`` calls ``resolve()``, whose hint is ``db``: the CLI's own
    stands (no packaged list here, so ``auto`` has nothing to read)."""
    _no_home(monkeypatch)
    result = CliRunner().invoke(cli, args)
    assert (result.exit_code, result.stdout, result.stderr) == (2, "", NO_HOME)


@pytest.mark.parametrize("args", [["detect", "MIT"], ["is-osi", "MIT"], ["update"]])
def test_no_home_directory_is_an_error_line_not_a_traceback(
    monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    """A service account or a container user may have none, and exit 1 would
    read as "no"."""

    _no_home(monkeypatch)
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr == NO_HOME


@pytest.mark.parametrize("args", [["detect", "--help"], ["is-osi", "--help"], []])
def test_help_and_a_bare_run_need_no_home_directory(
    monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    """The default database is only looked up by a command that opens it."""

    def no_home() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "home", staticmethod(no_home))
    result = CliRunner().invoke(cli, args)
    assert "no home directory" not in result.stderr
    assert (result.exit_code, bool(result.stdout or result.stderr)) == (
        (2 if not args else 0),
        True,
    )


def test_clear_cache_without_a_home_directory_is_an_error_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_home() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "home", staticmethod(no_home))
    result = CliRunner().invoke(cli, ["clear-cache"])
    assert (result.exit_code, result.stderr) == (2, NO_HOME)


def test_an_empty_home_is_no_home(monkeypatch: pytest.MonkeyPatch) -> None:
    """USERPROFILE or HOME set to nothing: Path.home() is the current
    directory, and the database would be made there."""
    monkeypatch.setattr(Path, "home", staticmethod(Path))
    with pytest.raises(DatabaseNotReadyError, match="no home directory") as raised:
        get_default_db_path()
    # No home is no database file: not found, as a missing file is.
    assert (raised.value.condition, raised.value.detail) == (
        "not found",
        "no home directory",
    )


def test_update_builds_the_default_directory(home: Path) -> None:
    """Building is where the directory is created."""
    with mock.patch.object(
        LicenseDatabase,
        "update_from_remote",
        autospec=True,
        side_effect=creating_update,
    ):
        result = CliRunner().invoke(cli, ["update"])
    database = home / ".local" / "share" / "licenseid" / "licenses.db"
    assert result.exit_code == 0
    fields = line_fields(result.stdout.rstrip("\n"))
    assert (fields["STATUS"], fields["PATH"]) == ("updated", str(database))
    assert database.is_file()


def test_update_does_not_build_the_directory_of_an_explicit_path(
    tmp_path: Path,
) -> None:
    """Only the default location is made for the user; a typo in --db is not.

    The failure surfaces as the generic ``update failed`` line."""
    missing = tmp_path / "typo" / "licenses.db"
    with mock.patch.object(
        LicenseDatabase,
        "update_from_remote",
        autospec=True,
        side_effect=creating_update,
    ):
        result = CliRunner().invoke(cli, ["--db", str(missing), "update"])
    assert result.exit_code == 1
    assert not missing.parent.exists()
    assert result.stderr.startswith("ERROR: database: update failed: ")


def test_clear_cache_on_a_fresh_home_works(home: Path) -> None:
    """Nothing to clear: it succeeds and does not make the directory."""
    result = CliRunner().invoke(cli, ["clear-cache"])
    assert result.exit_code == 0
    assert result.exception is None or isinstance(result.exception, SystemExit)
    database = home / ".local" / "share" / "licenseid" / "licenses.db"
    assert result.stdout == clear_cache_line("nothing", database)
    assert not database.parent.exists()


def test_clear_cache_with_a_file_where_the_default_directory_would_be(
    home: Path,
) -> None:
    """A file where the directory should be is no reason for a traceback."""
    blocker = home / ".local" / "share" / "licenseid"
    blocker.parent.mkdir(parents=True)
    blocker.write_text("not a directory")
    result = CliRunner().invoke(cli, ["clear-cache"])
    assert result.exit_code == 0
    assert result.stdout == clear_cache_line("nothing", blocker / "licenses.db")
    assert blocker.read_text() == "not a directory"


def _blocked_update(
    monkeypatch: pytest.MonkeyPatch, *extra: str
) -> tuple[int, str, mock.Mock]:
    get = fake_requests_get(monkeypatch)
    result = CliRunner().invoke(cli, ["update", *extra])
    return result.exit_code, result.stderr, get


@pytest.mark.parametrize("extra", [(), ("--source", "packaged")], ids=["remote", "pkg"])
def test_update_names_the_directory_it_cannot_make(
    home: Path, extra: tuple[str, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file where ``.local`` should be: its own subject, an action, exit 1,
    and nothing downloaded."""
    (home / ".local").write_text("not a directory")
    directory = home / ".local" / "share" / "licenseid"
    code, err, get = _blocked_update(monkeypatch, *extra)
    assert code == 1
    assert re.fullmatch(
        rf"ERROR: directory: write failed: {re.escape(str(directory))}: "
        r"[^;\n]+; pass --db\n",
        err,
    )
    get.assert_not_called()


def test_update_names_an_unwritable_home(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``mkdir`` refused (a read-only home): the OS reason, not the type."""
    directory = home / ".local" / "share" / "licenseid"
    refusal = PermissionError(13, "Permission denied", str(home / ".local"))
    monkeypatch.setattr(Path, "mkdir", mock.Mock(side_effect=refusal))
    code, err, get = _blocked_update(monkeypatch)
    assert code == 1
    assert err == (
        f"ERROR: directory: write failed: {directory}: Permission denied; pass --db\n"
    )
    get.assert_not_called()
