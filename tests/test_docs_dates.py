# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``docs_dates`` finds when git last changed a page, past a commit that
only dates it, a merge and a shallow clone (roadmap item 57)."""
# pylint: disable=missing-function-docstring

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from docs_dates import has_history, last_change, plain_environment

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="no git")

_PAGE = "---\nCreated: 2026-01-01\nLast-Modified: {date}\n---\n\n{body}\n"


def _git(
    root: Path, *args: str, day: str = "2026-01-01", stamp: str | None = None
) -> None:
    stamp = stamp or f"{day}T12:00:00+0000"
    env = {
        **plain_environment(),
        "GIT_AUTHOR_NAME": "A",
        "GIT_AUTHOR_EMAIL": "a@example.org",
        "GIT_COMMITTER_NAME": "A",
        "GIT_COMMITTER_EMAIL": "a@example.org",
        "GIT_AUTHOR_DATE": stamp,
        "GIT_COMMITTER_DATE": stamp,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }
    subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, env=env
    )


def _commit(root: Path, day: str, date: str, body: str) -> None:
    (root / "page.md").write_text(_PAGE.format(date=date, body=body), "utf-8")
    _git(root, "add", "page.md", day=day)
    _git(root, "commit", "-q", "-m", day, day=day)


@pytest.fixture(name="repo")
def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _commit(root, "2026-01-01", "2026-01-01", "first")
    return root


def test_the_last_commit_that_changes_the_page_dates_it(repo: Path) -> None:
    _commit(repo, "2026-02-03", "2026-01-01", "second")
    assert has_history(repo)
    assert last_change(repo, "page.md") == "2026-02-03"


def test_a_commit_that_only_dates_the_page_is_no_change(repo: Path) -> None:
    _commit(repo, "2026-02-03", "2026-01-01", "second")
    _commit(repo, "2026-03-04", "2026-02-03", "second")
    assert last_change(repo, "page.md") == "2026-02-03"


@pytest.mark.parametrize("line", ["-- x", "++ y", "--- a", "+++ b"])
def test_a_line_like_a_diff_header_is_a_change(repo: Path, line: str) -> None:
    _commit(repo, "2026-02-03", "2026-01-01", f"first\n{line}")
    _commit(repo, "2026-03-04", "2026-01-01", "first")
    assert last_change(repo, "page.md") == "2026-03-04"


def test_the_user_settings_and_git_variables_change_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _commit(repo, "2026-02-03", "2026-01-01", "second")
    config = tmp_path / "gitconfig"
    config.write_text("[color]\n\tui = always\n[log]\n\tshowSignature = true\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / ".gitconfig").write_text(config.read_text())
    assert has_history(repo)
    assert last_change(repo, "page.md") == "2026-02-03"


def test_a_merge_is_no_change(repo: Path) -> None:
    _git(repo, "checkout", "-q", "-b", "side")
    _commit(repo, "2026-02-03", "2026-02-03", "side")
    _git(repo, "checkout", "-q", "main")
    (repo / "other.md").write_text("other\n", "utf-8")
    _git(repo, "add", "other.md", day="2026-02-04")
    _git(repo, "commit", "-q", "-m", "other", day="2026-02-04")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge", "side", day="2026-03-04")
    assert last_change(repo, "page.md") == "2026-02-03"


def test_a_commit_is_dated_at_utc_minus_12(repo: Path) -> None:
    """Noon at UTC+14 is 22:00 the day before at UTC: 10:00 that day at
    UTC-12, the earliest date its author wrote."""
    (repo / "page.md").write_text("changed\n", "utf-8")
    _git(repo, "add", "page.md")
    _git(repo, "commit", "-q", "-m", "east", stamp="2026-02-03T12:00:00+1400")
    assert last_change(repo, "page.md") == "2026-02-02"
    (repo / "page.md").write_text("again\n", "utf-8")
    _git(repo, "add", "page.md")
    _git(repo, "commit", "-q", "-m", "west", stamp="2026-02-05T11:00:00+0000")
    assert last_change(repo, "page.md") == "2026-02-04"


def test_a_page_git_does_not_hold_has_no_date(repo: Path) -> None:
    (repo / "new.md").write_text("new\n", "utf-8")
    assert last_change(repo, "new.md") is None


def test_a_shallow_clone_and_no_repository_have_no_history(
    repo: Path, tmp_path: Path
) -> None:
    _commit(repo, "2026-02-03", "2026-02-03", "second")
    shallow = tmp_path / "shallow"
    _git(tmp_path, "clone", "-q", "--depth", "1", repo.as_uri(), str(shallow))
    assert not has_history(shallow)
    plain = tmp_path / "plain"
    plain.mkdir()
    assert not has_history(plain)
    assert last_change(plain, "page.md") is None
