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
#: ``agent-rules.md`, "Section"`` and ``agent-rules.md` ("Section")``.
SECTIONS = re.findall(r'agent-rules\.md`,? \(?"([^"]+)"', AGENTS)


def test_agents_md_is_under_the_hard_limit() -> None:
    lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").count("\n")
    assert lines <= 800, "move the detail of a rule to agent-rules.md"


def test_each_section_named_in_agent_rules_is_there() -> None:
    text = (NOTES / "agent-rules.md").read_text(encoding="utf-8")
    headings = re.findall(r"(?m)^#{2,4} (.+)$", text)
    assert len(SECTIONS) >= 8, SECTIONS
    # "Result values" may stand for "Result values: score, ...".
    missing = [s for s in SECTIONS if not any(h.startswith(s) for h in headings)]
    assert not missing


@pytest.mark.parametrize("name", sorted(set(re.findall(r"`([\w./-]+\.md)`", AGENTS))))
def test_each_page_named_is_there(name: str) -> None:
    assert (ROOT / name).is_file() or (NOTES / name).is_file()
