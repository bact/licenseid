# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``compare()`` with the names of another work in the text, as PSF-2.0 in
the licence of matplotlib: each is a ``filled`` run, a changed term is not."""
# pylint: disable=redefined-outer-name

import re

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from template_texts import long_text, template_texts_db

from licenseid.comparetypes import TextRun
from licenseid.coretext import pieces
from licenseid.detector import LicenseDetector
from licenseid.templatevars import var_regions
from licenseid.textcorpus import VarRegion
from licenseid.textruns import Pair, _goes_past_a_mark, _runs_on

PSF = "PSF-2.0"
CMU = "BSD-Attribution-HPND-disclaimer"
BSD = "BSD-4-Clause"
MIT_CMU = "MIT-CMU"
IDS = (BSD, CMU, MIT_CMU, PSF)


@pytest.fixture(scope="module")
def detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    """A detector on the real texts and templates of IDS."""
    folder = tmp_path_factory.mktemp("compare_names")
    return LicenseDetector(template_texts_db(folder, IDS))


def renamed() -> str:
    """The text of PSF-2.0 as the Foo Project would write it."""
    text = long_text(PSF)
    start = text.index("Copyright (c) 2001")
    end = text.index("All Rights Reserved", start)
    text = text[:start] + "Copyright (c) 2012- Foo Project; " + text[end:]
    for old, new in (("Python", "Foo"), ("PYTHON", "FOO"), ("PSF", "FP")):
        text = text.replace(old, new)
    return text


def inside(
    detector: LicenseDetector, text: str, license_id: str = PSF
) -> list[TextRun]:
    """The runs of *text* but those before and after the licence."""
    result = detector.compare(text, license_id)
    assert result["status"] == "compared"
    return [r for r in result["runs"] or [] if r["place"] not in ("before", "after")]


def test_the_names_of_another_work_are_filled(detector: LicenseDetector) -> None:
    """The notice of clause 2, whose years are not the template's, and the
    two names round the mark of clause 4, each word still readable."""
    runs = [run for run in inside(detector, renamed()) if run["kind"] != "omitted"]
    assert {(run["kind"], run["accepted"]) for run in runs} == {("filled", True)}
    words = [run["file_words"] for run in runs]
    assert "i e copyright c 2012 foo project all rights reserved" in words
    assert "foo fp is" in words
    shown = next(run for run in runs if run["file_words"] == "foo fp is")
    assert (shown["file_text"] or "").split() == ["Foo.", "4.", "FP", "is"]
    assert shown["open"] is True


@pytest.mark.parametrize(
    ("old", "new", "run"),
    [
        ("royalty-free", "paid", ("replaced", "paid")),
        ("are retained in", "are not retained in", None),
        ("making Foo", "not making Foo", None),
    ],
)
def test_a_changed_term_is_still_seen(
    detector: LicenseDetector, old: str, new: str, run: tuple[str, str] | None
) -> None:
    """A term beside an open part may be in its run: its words are there."""
    text = renamed()
    assert text.count(old) == 1
    runs = inside(detector, text.replace(old, new))
    if run is not None:
        assert run in [(r["kind"], r["file_words"]) for r in runs]
    added = set(new.split()) - set(old.split())
    assert all(any(w in (r["file_words"] or "").split() for r in runs) for w in added)


def test_a_notice_taken_out_is_filled_by_nothing(detector: LicenseDetector) -> None:
    """The template allows it (``.*``): the run has no file words."""
    text = long_text(PSF)
    start, end = text.index('i.e., "Copyright'), text.index("are retained in")
    (run,) = inside(detector, text[:start] + text[end:])
    assert (run["kind"], run["file_words"], run["accepted"]) == ("filled", None, True)
    assert (run["license_text"] or "").startswith("i e copyright c 2001")


def changed(text: str, *edits: tuple[str, str]) -> str:
    """*text* with each old words (any white space) replaced by the new."""
    for old, new in edits:
        text, count = re.subn(r"\s+".join(map(re.escape, old.split())), new, text)
        assert count
    return text


RENAMED = ("by the organization", "by the Foo Project")
ACKNOWLEDGED = ("Computing Services", "Foo Services")
SALE = "You may not sell this work."
TERM = f"Foo Project.\n\n{SALE}"
DISCLAIMER = "THE COPYRIGHT HOLDER DISCLAIM"


@pytest.mark.parametrize(
    ("license_id", "edits", "accepted", "added"),
    [
        # A part after the mark "4.", and one after an empty line.
        (BSD, [RENAMED], True, None),
        (CMU, [ACKNOWLEDGED], True, None),
        # The same with a term added or changed: not taken as a name.
        (BSD, [RENAMED, ("Foo Project.", TERM)], False, "neither the name of"),
        (MIT_CMU, [(DISCLAIMER, f"{SALE}\n\nFOO LTD DISCLAIMS")], False, "foo ltd"),
        (CMU, [("DISCLAIMS ALL", "GIVES ALL")], False, "carnegie mellon university"),
    ],
)
def test_the_last_paragraph_of_a_part(
    detector: LicenseDetector,
    license_id: str,
    edits: list[tuple[str, str]],
    accepted: bool,
    added: str | None,
) -> None:
    """Of the part where that takes it, else an added run."""
    runs = inside(detector, changed(long_text(license_id), *edits), license_id)
    assert (runs[0]["kind"], runs[0]["accepted"]) == ("filled", accepted)
    words = [run["file_words"] or "" for run in runs[1:]]
    assert len(words) == (added is not None)
    assert all(run.startswith(added or "") for run in words)


def _template(name: str, match: str, around: str = "kept in {} by all") -> str:
    var = f'<<var;name="{name}";original="2001 2002 Foo";match="{match}">>'
    return around.format(var)


EMPTY = 'kept in <<var;name="copyright";original="";match=".*">> by all'


@pytest.mark.parametrize(
    ("template", "stored", "expected"),
    [
        # Other words than the template's, between two words that match.
        (_template("copyright", ".*"), "kept in 2001 2009 foo by all", [(2, 5)]),
        (_template("copyrightHolder4", ".*"), "kept in bar by all", [(2, 3)]),
        # No holder or notice; a pattern that refuses them; nothing there.
        (_template("software", ".*"), "kept in 2001 2009 foo by all", []),
        (_template("copyright", "[0-9 ]+Foo"), "kept in bar by all", []),
        (_template("copyright", ".*"), "kept in by all", []),
        # Words where the template has none.
        (EMPTY, "kept in bar by all", []),
        # A word beside it that does not match, before or after.
        (_template("copyright", ".*"), "kept on bar by all", []),
        (_template("copyright", ".*"), "kept in bar for all", []),
        # At the start or the end of the text no word ends it.
        (_template("copyright", ".*", "{} by all"), "bar by all", []),
        (_template("copyright", ".*", "kept in {}"), "kept in bar", []),
    ],
)
def test_a_notice_whose_words_differ_is_a_part(
    template: str, stored: str, expected: list[tuple[int, int]]
) -> None:
    """All between the two words beside it, or no part at all."""
    found = var_regions(template, stored.split(), True)
    assert [(region.start, region.end) for region in found] == expected


@pytest.mark.parametrize(
    ("template", "name"),
    [
        (_template("copyright", ".*"), "copyright"),
        ('<<var;original="a";match=".">>', ""),
    ],
)
def test_a_piece_holds_the_name_of_its_var(template: str, name: str) -> None:
    """An empty one for a var with no name."""
    found = pieces(template)
    assert found is not None
    assert [piece.name for piece in found if piece.kind == "var"] == [name]


MARK = ".{0,20}"


@pytest.mark.parametrize(
    ("chain", "expected"),
    [
        ([(5, 6, ".*"), (6, 6, MARK), (6, 8, ".*")], True),
        ([(5, 5, MARK), (5, 7, ".*")], False),  # the mark before a name
        ([(5, 6, ".*"), (6, 6, MARK)], False),  # the mark of the terms
        ([(5, 6, ".*"), (6, 6, MARK), (6, 6, MARK)], False),
        ([(5, 6, ".*"), (6, 8, ".*")], False),
    ],
)
def test_a_part_after_a_list_mark(
    chain: list[tuple[int, int, str]], expected: bool
) -> None:
    """Only there is a paragraph before the terms of a part."""
    assert _goes_past_a_mark([VarRegion(*part) for part in chain]) is expected


@pytest.mark.parametrize(
    "words",
    [
        "The names of the copyright holder and its contributors",
        "the name of the copyright holder nor the names of its contributors",
        "Foo Labs and its contributors",
        "its contributors",
    ],
)
def test_a_ban_turned_round_after_a_list_mark_is_added(
    detector: LicenseDetector, words: str
) -> None:
    """Clause 4 of BSD-4-Clause, "Neither ... may be used to endorse": its
    opening is a part after a mark, as the name that ends clause 3."""
    ban = "Neither the name of the copyright holder nor the names of its contributors"
    text = long_text(BSD)
    assert ban in text
    runs = inside(detector, text.replace(ban, words), BSD)
    added = [run["file_text"] for run in runs if run["kind"] == "added"]
    assert added == [f"{words} may"]
    assert all("\n\n" not in (r["file_text"] or "") for r in runs if not r["accepted"])


@pytest.mark.parametrize(
    ("patterns", "words", "expected"),
    [
        (("by foo.*", "bar makes"), "by foo ltd | bar makes", True),
        # The words before the break are all that the parts ask for.
        (("by foo", "(bar makes)?"), "by foo | bar makes", False),
        # The first part does not take the words before the break.
        (("by foo", "bar makes"), "by you | bar makes", False),
        # Nor does the other take those after it.
        ((".*", "makes"), "not for sale | bar makes", False),
        # Two breaks, or none.
        (("by foo.*", "bar makes"), "by foo | ltd | bar makes", False),
        (("by foo.*", "bar makes"), "by foo ltd bar makes", False),
    ],
)
def test_an_empty_line_between_two_parts(
    patterns: tuple[str, str], words: str, expected: bool
) -> None:
    """Each part takes its side of it, and the first is not all there is."""
    parts = [part.split() for part in words.split("|")]
    file = [word for part in parts for word in part]
    breaks = [sum(map(len, parts[:at])) for at in range(1, len(parts))]
    chain = [VarRegion(0, 2, patterns[0]), VarRegion(2, 4, patterns[1])]
    pair = Pair(["by", "foo", "bar", "makes"], file, None, chain, paragraphs=breaks)
    assert _runs_on(pair, chain, (0, len(file))) is expected
