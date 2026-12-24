# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``AGENTS.md`` stays short enough to be read whole, and the notes and
sections it sends a reader to exist."""
# pylint: disable=missing-function-docstring

import re

import pytest
from docs_blocks import ROOT

NOTES = ROOT / "working-docs" / "implementation"
#: White space folded, so that a pointer may wrap.
AGENTS = re.sub(r"\s+", " ", (ROOT / "AGENTS.md").read_text(encoding="utf-8"))
#: ``note.md`, "Section"`` and ``note.md` ("Section")``: the note and the section.
SECTIONS = sorted(set(re.findall(r'`(?:[\w-]+/)*([\w-]+\.md)`,? \(?"([^"]+)"', AGENTS)))


def test_agents_md_is_within_the_hard_limit() -> None:
    lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").count("\n")
    assert lines <= 800, "move the detail of a rule to agent-rules.md"


def test_the_pointers_to_sections_are_found() -> None:
    """The regular expression still reads the pointers of the page."""
    assert len(SECTIONS) >= 12
    assert ("agent-rules.md", "Expression readers") in SECTIONS


@pytest.mark.parametrize(("note", "section"), SECTIONS)
def test_each_section_named_is_there(note: str, section: str) -> None:
    text = (NOTES / note).read_text(encoding="utf-8")
    assert section in re.findall(r"(?m)^#{2,4} (.+)$", text)


@pytest.mark.parametrize("name", sorted(set(re.findall(r"`([\w./-]+\.md)`", AGENTS))))
def test_each_page_named_is_there(name: str) -> None:
    """With a folder, or a file of the root, else a note."""
    at_root = "/" in name or name.partition(".")[0].isupper()
    assert ((ROOT if at_root else NOTES) / name).is_file()
