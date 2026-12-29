# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``LicenseDetector.compare()``: every difference of a text from a List
text, in order, with its place, and no difference left out."""
# pylint: disable=redefined-outer-name

import re
import shutil
import time
from pathlib import Path

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from sqlite_closing import committing
from template_texts import long_text, template_texts_db
from timing import slack

from licenseid import InvalidInputError, TextComparison, TextRun, textlocate
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text
from licenseid.textgrams import split_words
from licenseid.wordoffsets import placed_text

IDS = ("Apache-2.0", "BSD-3-Clause", "ISC", "MIT", "Zlib")
SENTENCE = "The Software shall not be used for any commercial purpose"


@pytest.fixture(scope="module")
def detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    """A detector on the real texts and templates of IDS."""
    folder = tmp_path_factory.mktemp("compare")
    return LicenseDetector(template_texts_db(folder, IDS))


def named(license_id: str) -> str:
    """The List text with a holder's name filled in."""
    text = long_text(license_id)
    return re.sub(
        r"<year> <(copyright holders|owner)>\.?|\[yyyy\] \[name of copyright owner\]",
        "2024 Example Developers",
        text,
    )


def edited(license_id: str, old: str, new: str) -> str:
    """:func:`named` with *old* (any white space) once replaced by *new*."""
    pattern = r"\s+".join(map(re.escape, old.split()))
    text, count = re.subn(pattern, lambda _: new, named(license_id), count=1)
    assert count == 1
    return text


def brief(run: TextRun) -> tuple[str, str, str | None, str | None]:
    """What a run says, less its positions."""
    return run["kind"], run["place"], run["file_words"], run["license_text"]


def runs_of(result: TextComparison) -> list[TextRun]:
    """The runs of a compared text."""
    assert result["status"] == "compared"
    assert result["runs"] is not None
    return result["runs"]


def terms(result: TextComparison) -> list[tuple[str, str, str | None, str | None]]:
    """The runs but the holder's name."""
    return [
        brief(run)
        for run in runs_of(result)
        if "2024 example developers" not in (run["file_words"] or "")
    ]


@pytest.mark.parametrize("license_id", IDS)
def test_a_list_text_has_no_difference(
    detector: LicenseDetector, license_id: str
) -> None:
    """However it is wrapped, quoted, commented or cased."""
    text = long_text(license_id)
    for copy in (
        text,
        text.replace("\n", "\r\n"),
        text.replace('"', "\u201c"),
        text.upper(),
        "\n".join(f"# {line}" for line in text.split("\n")),
    ):
        result = detector.compare(copy, license_id.lower())
        assert (result["license_id"], result["runs"]) == (license_id, [])


@pytest.mark.parametrize(
    ("license_id", "old", "new", "run"),
    [
        (
            "MIT",
            "without restriction",
            "with restrictions",
            ("replaced", "inside", "with restrictions", "without restriction"),
        ),
        (
            "MIT",
            "shall be included",
            "need not be included",
            ("replaced", "inside", "need not", "shall"),
        ),
        ("MIT", "modify, merge,", "", ("missing", "inside", None, "modify merge")),
        (
            "Apache-2.0",
            "may reproduce and",
            "may not reproduce and",
            ("added", "inside", "not", None),
        ),
        (
            "Apache-2.0",
            "fifty percent",
            "ten percent",
            ("replaced", "inside", "ten", "fifty"),
        ),
    ],
)
def test_an_edit_of_the_terms(
    detector: LicenseDetector,
    license_id: str,
    old: str,
    new: str,
    run: tuple[str, str, str | None, str | None],
) -> None:
    """One edit is one run, inside the terms."""
    text = edited(license_id, old, new)
    assert terms(detector.compare(text, license_id)) == [run]


def test_the_run_points_into_the_text(detector: LicenseDetector) -> None:
    """``start`` and ``end`` are positions of the text as given, before any
    normalisation: a quote, a CRLF and a comment mark move them."""
    text = "# \u201cNote\u201d\r\n" + edited("MIT", "free of charge", "For A FEE")
    run = next(r for r in runs_of(detector.compare(text, "MIT")) if "a fee" in str(r))
    assert run["file_text"] == text[run["start"] : run["end"]] == "For A FEE"
    assert (run["file_words"], run["license_text"]) == ("for a fee", "free of charge")


@pytest.mark.parametrize(
    ("paragraph", "place"), [(0, "before"), (3, "inside"), (5, "after")]
)
def test_an_added_sentence(
    detector: LicenseDetector, paragraph: int, place: str
) -> None:
    """It is one run of its own words, placed against the terms."""
    parts = named("MIT").strip().split("\n\n")
    assert len(parts) == 5
    text = "\n\n".join([*parts[:paragraph], f"{SENTENCE}.", *parts[paragraph:]])
    result = detector.compare(text, "MIT")
    assert terms(result) == [("added", place, SENTENCE.lower(), None)]


@pytest.mark.parametrize("gap", [". ", "\n\n", " - "])
def test_words_beside_a_holder_are_in_its_run(
    detector: LicenseDetector, gap: str
) -> None:
    """Where the name ends cannot be told: the run has all the words, and
    says that the part takes any."""
    extra = "One server per licensee."
    text = named("MIT").replace("Developers", f"Developers{gap}{extra}")
    (run,) = runs_of(detector.compare(text, "MIT"))
    assert (run["kind"], run["place"]) == ("filled", "variable")
    assert "one server per licensee" in str(run["file_words"])
    assert (run["accepted"], run["open"]) == (True, True)


def test_a_sentence_beside_a_fixed_part_is_added(detector: LicenseDetector) -> None:
    """ "Software" may read "Materials", not a sentence."""
    text = named("MIT").replace(
        "portions of the Software.", f"portions of the Software.\n\n{SENTENCE}."
    )
    result = detector.compare(text, "MIT")
    assert terms(result) == [("added", "inside", SENTENCE.lower(), None)]


@pytest.mark.parametrize("extra", ["Not", "Do no evil with it.", "No resale."])
def test_a_list_mark_takes_only_a_mark(detector: LicenseDetector, extra: str) -> None:
    """The template lets any 20 characters stand for "3.": words there are
    added to the terms."""
    text = named("BSD-3-Clause").replace("2. Redis", f"2. {extra} Redis")
    result = detector.compare(text, "BSD-3-Clause")
    words = normalize_text(extra)
    assert terms(result) == [("added", "inside", words, None)]


def test_another_list_mark_is_a_fill(detector: LicenseDetector) -> None:
    """A mark that normalisation keeps ("Clause b"-like, no bullet)."""
    text = named("BSD-3-Clause").replace("2. Redis", "2 Redis")
    (run,) = [
        r
        for r in runs_of(detector.compare(text, "BSD-3-Clause"))
        if r["file_words"] == "2"
    ]
    assert (run["kind"], run["accepted"], run["open"]) == ("filled", True, False)


def test_a_sentence_beside_the_lists_own_words_is_added(
    detector: LicenseDetector,
) -> None:
    """The part takes any words, but its own are there, unchanged."""
    text = long_text("MIT").replace("holders>", f"holders>. {SENTENCE}.", 1)
    result = detector.compare(text, "MIT")
    assert SENTENCE.lower() in [run["file_words"] for run in runs_of(result)]
    assert all(run["kind"] == "added" for run in runs_of(result))
    # With no end of a sentence it is a longer name.
    text = named("MIT").replace("COPYRIGHT HOLDERS BE", "COPYRIGHT HOLDERS OR X INC BE")
    assert terms(detector.compare(text, "MIT")) == [
        (
            "filled",
            "variable",
            "the authors or copyright holders or x inc",
            "the authors or copyright holders",
        )
    ]


def test_a_changed_term_is_no_copyright_notice(detector: LicenseDetector) -> None:
    """The "must" beside "copyright" of BSD: a caller may set runs of a
    notice aside."""
    text = edited(
        "BSD-3-Clause", "must retain the above copyright", "(c) may retain copyright"
    )
    for run in runs_of(detector.compare(text, "BSD-3-Clause")):
        assert not (
            run["copyright"] and run["place"] == "inside" and run["license_text"]
        )


def test_a_part_the_pattern_refuses(detector: LicenseDetector) -> None:
    """``may be used`` made ``must be used`` in the third clause of BSD."""
    text = edited("BSD-3-Clause", "contributors may be", "contributors must be")
    (run,) = [
        r for r in runs_of(detector.compare(text, "BSD-3-Clause")) if "must" in str(r)
    ]
    assert (run["kind"], run["accepted"], run["open"]) == ("filled", False, True)


def test_a_missing_title_is_optional(detector: LicenseDetector) -> None:
    """The template marks it so. Zlib's core has no fewer words than its
    text: its title is known by the template alone."""
    mit = detector.compare(named("MIT").replace("MIT License", ""), "MIT")
    assert terms(mit) == [("omitted", "optional", None, "mit license")]
    zlib = detector.compare(long_text("Zlib").replace("zlib License", ""), "Zlib")
    assert [run["place"] for run in runs_of(zlib)] == ["optional"]


def test_the_appendix_is_optional(detector: LicenseDetector) -> None:
    """Apache-2.0 without what follows END OF TERMS AND CONDITIONS."""
    text = named("Apache-2.0").split("APPENDIX")[0]
    places = {run["place"] for run in runs_of(detector.compare(text, "Apache-2.0"))}
    assert places == {"optional", "variable"}


def test_the_copyright_line_is_told_apart(detector: LicenseDetector) -> None:
    """Around the licence too: a notice before the terms is a run by itself."""
    text = f"Copyright (c) 2020 A. Person\n{SENTENCE}.\n\n{named('MIT')}"
    before = [
        r for r in runs_of(detector.compare(text, "MIT")) if r["place"] == "before"
    ]
    assert [run["copyright"] for run in before] == [True, False]
    assert before[1]["file_text"] == SENTENCE


@pytest.mark.parametrize(
    ("text", "status"),
    [
        ("", "not located"),
        ("MIT", "not located"),
        ("word " * 60_000, "too long"),
        ("x" * 400_001, "too long"),
    ],
)
def test_not_compared_is_said(
    detector: LicenseDetector, text: str, status: str
) -> None:
    """Never an empty list of runs, which says that nothing differs."""
    result = detector.compare(text, "MIT")
    assert (result["status"], result["runs"], result["start"]) == (status, None, None)


def test_another_licence_is_not_located(detector: LicenseDetector) -> None:
    """A text that holds under half of the licence is not compared."""
    assert detector.compare(long_text("ISC"), "MIT")["status"] == "not located"


@pytest.mark.parametrize("license_id", ["", "Nothing-1.0", "MIT OR ISC", "MIT+"])
def test_an_id_not_on_the_list_is_refused(
    detector: LicenseDetector, license_id: str
) -> None:
    """As ``detect(license_id=...)`` words it."""
    with pytest.raises(InvalidInputError, match="^option: invalid: license_id: "):
        detector.compare("text", license_id)


def test_wrong_arguments(detector: LicenseDetector) -> None:
    """A lone surrogate, and a type that is no str."""
    with pytest.raises(InvalidInputError, match="lone surrogate"):
        detector.compare("a \ud800", "MIT")
    with pytest.raises(TypeError, match="text must be str, not bytes"):
        detector.compare(b"MIT", "MIT")  # type: ignore[arg-type]


def test_html_has_no_positions(detector: LicenseDetector) -> None:
    """Its words are compared; where they stand in the markup is not known."""
    text = f"<p>{edited('MIT', 'free of charge', 'for a fee')}</p>"
    result = detector.compare(text, "MIT")
    assert ("replaced", "inside", "for a fee", "free of charge") in terms(result)
    assert {(r["start"], r["end"], r["file_text"]) for r in runs_of(result)} == {
        (None, None, None)
    }


def _rebuilt(licence: str, given: str, result: TextComparison) -> bool:
    """Whether the licence with each run put in place of its words is the
    file: walked word by word, no word of either side may be left over."""
    words, file = split_words(licence), split_words(normalize_text(given))
    spans = placed_text(given).spans
    assert spans is not None
    at = low = 0
    for run in runs_of(result):
        gone = split_words(run["license_text"] or "")
        new = split_words(run["file_words"] or "")
        while (spans[low][0] if new else (spans[low - 1][1] if low else 0)) != run[
            "start"
        ]:
            assert words[at] == file[low]
            at, low = at + 1, low + 1
        assert (words[at : at + len(gone)], file[low : low + len(new)]) == (gone, new)
        at, low = at + len(gone), low + len(new)
    return words[at:] == file[low:]


@pytest.mark.parametrize("license_id", IDS)
def test_no_difference_is_left_out(detector: LicenseDetector, license_id: str) -> None:
    """The runs rebuild the file from the licence, whatever was changed."""
    text = named(license_id)
    licence = normalize_text(long_text(license_id))
    words = list(re.finditer(r"\S+", text))
    for number, word in enumerate(words[:: max(1, len(words) // 40)]):
        start, end = word.span()
        change = ("", f"not {word.group()}", SENTENCE, "the")[number % 4]
        given = f"The MIT License. {text[:start]}{change}{text[end:]}\n\n{SENTENCE}"
        assert _rebuilt(licence, given, detector.compare(given, license_id))


def test_a_long_insertion_keeps_both_halves(detector: LicenseDetector) -> None:
    """300 new words in the middle part the licence, which is one still."""
    clause = " ".join(f"clause{number}" for number in range(300))
    text = named("MIT").replace(
        "The above copyright", f"{clause}\n\nThe above copyright"
    )
    assert terms(detector.compare(text, "MIT")) == [("added", "inside", clause, None)]


@pytest.mark.parametrize("license_id", [*IDS])
def test_the_placed_text_is_the_normalised_one(license_id: str) -> None:
    """One list of steps: the words and what they stand for agree."""
    text = (
        f"// \u00a9 {long_text(license_id)} co\u2011owner \u0130 the copyright owner &"
    )
    placed = placed_text(text)
    assert placed.text == normalize_text(text)
    assert placed.words == split_words(placed.text)
    assert placed.spans is not None
    assert all(a[0] <= b[0] for a, b in zip(placed.spans, placed.spans[1:]))


def test_a_rewritten_word_stands_for_all_it_replaced() -> None:
    """Both words of "copyright owner", the whole of a "\u00a9"."""
    placed = placed_text("a copyright owner, \u00a9")
    assert placed.words == ["a", "copyright", "holder", "c"]
    assert placed.spans == [(0, 1), (2, 17), (2, 17), (19, 20)]


def test_optional_parts_not_known(detector: LicenseDetector, tmp_path: Path) -> None:
    """A database whose stored codes fail their check is read from its rows,
    which do not hold the optional parts: no place is said to be the terms."""
    path = tmp_path / "copy.db"
    shutil.copy(str(detector.db.db_path), path)
    with committing(path) as conn:
        conn.execute("UPDATE text_code_checks SET digest = 'x'")
    result = LicenseDetector(path).compare(
        edited("MIT", "free of charge", "for a fee").replace("MIT License", ""), "MIT"
    )
    assert {run["place"] for run in runs_of(result)} == {"unknown"}


@pytest.mark.parametrize(
    "text",
    [
        "copyright" + " " * 100_000,
        "copyright " * 20_000,
        "the " * 40_000,
        "# " * 60_000,
        "a" * 200_000,
    ],
    ids=["spaces", "copyright", "the", "marks", "one-word"],
)
def test_a_made_up_input_is_quick(detector: LicenseDetector, text: str) -> None:
    """Every cost is bounded."""
    start = time.monotonic()
    detector.compare(long_text("MIT") + text, "MIT")
    assert time.monotonic() - start < slack(2.0)


@pytest.mark.parametrize(
    "words", ["<excluding commercial use>", "<!-- not for sale -->", "<a fee applies>"]
)
def test_words_in_brackets_are_seen_in_html(
    detector: LicenseDetector, words: str
) -> None:
    """One closing tag makes a text HTML, whose parser drops each <...>."""
    text = "<b></b>" + edited("MIT", "to deal in", f"{words} to deal in")
    (run,) = [r for r in runs_of(detector.compare(text, "MIT")) if r["kind"] == "added"]
    assert run["place"] == "inside"
    assert run["file_words"] == " ".join(re.findall("[a-z]+", words))


def test_a_term_in_the_place_of_an_optional_word(detector: LicenseDetector) -> None:
    """It is added to the terms, not "replaced optional"."""
    text = edited("BSD-3-Clause", "without specific prior", "without paying for prior")
    found = [
        (run["kind"], run["place"], run["file_words"] or run["license_text"])
        for run in runs_of(detector.compare(text, "BSD-3-Clause"))
        if run["kind"] != "filled"
    ]
    assert found == [
        ("omitted", "optional", "specific"),
        ("added", "inside", "paying for"),
    ]


@pytest.mark.parametrize(
    ("before", "after", "want"),
    [
        ("No ", "", ("inside", "no")),
        ("", " for a fee", ("inside", "for a fee")),
        ("A note.\n", "", ("before", "a note")),
        ("A note\n", "", ("before", "a note")),
        ("", ".\nA note", ("after", "a note")),
    ],
)
def test_words_joined_to_the_terms_are_inside(
    detector: LicenseDetector, before: str, after: str, want: tuple[str, str]
) -> None:
    """On the line and in the sentence of the first or last term."""
    head, start, terms = long_text("MIT").strip().rstrip(".").partition("Permission is")
    text = f"{head}{before}{start}{terms}{after}"
    added = [
        (run["place"], run["file_words"])
        for run in runs_of(detector.compare(text, "MIT"))
        if run["kind"] == "added"
    ]
    assert added == [want]


def test_a_paragraph_that_runs_into_the_terms_is_no_name(
    detector: LicenseDetector,
) -> None:
    """After a copyright line, which takes any words, and an empty line."""
    runs = runs_of(
        detector.compare(edited("MIT", "Permission is", "No permission is"), "MIT")
    )
    assert ("added", "inside", "no") in [
        (run["kind"], run["place"], run["file_words"]) for run in runs
    ]


def test_a_term_that_speaks_of_copyright_is_no_notice(
    detector: LicenseDetector,
) -> None:
    """The "(c) You must" of Apache-2.0, and "copyright notice ... 2." on a line."""
    apache = edited("Apache-2.0", "(c) You must retain", "(c) You must not retain")
    line = edited("BSD-3-Clause", "must reproduce", "must not reproduce")
    for license_id, text in (
        ("Apache-2.0", apache),
        ("BSD-3-Clause", " ".join(line.split())),
    ):
        added = [
            run
            for run in runs_of(detector.compare(text, license_id))
            if run["file_words"] == "not"
        ]
        assert [(run["place"], run["copyright"]) for run in added] == [
            ("inside", False)
        ]


def test_list_marks_of_a_text_on_one_line(detector: LicenseDetector) -> None:
    """Each is accepted, also before a replaceable part; letters that spell a
    word are none."""
    text = " ".join(named("BSD-3-Clause").split())
    runs = runs_of(detector.compare(text, "BSD-3-Clause"))
    assert {run["kind"] for run in runs} == {"filled"}
    assert all(run["accepted"] for run in runs)
    spelt = edited("BSD-3-Clause", "1. Redistributions", "n o t Redistributions")
    runs = runs_of(detector.compare(spelt, "BSD-3-Clause"))
    assert ("inside", "n o t") in [(r["place"], r["file_words"]) for r in runs]


@pytest.mark.parametrize("end", ["", "END OF TERMS AND CONDITIONS\n\n"])
@pytest.mark.parametrize(
    "words",
    ["You may not use this file", "You may not use the work"]
    + ["You may not distribute the work"],
)
def test_a_sentence_is_not_read_as_a_missing_appendix(
    detector: LicenseDetector, words: str, end: str
) -> None:
    """The appendix of Apache-2.0 has these words ("you may not use this file
    except in compliance with the License"), most copies have no appendix."""
    terms = long_text("Apache-2.0").partition("END OF TERMS")[0] + end
    runs = runs_of(detector.compare(terms, "Apache-2.0"))
    assert {run["kind"] for run in runs} == {"missing", "omitted"}
    runs = runs_of(detector.compare(f"{terms}{words}.", "Apache-2.0"))
    added = [(r["place"], r["file_words"]) for r in runs if r["file_words"]]
    assert added == [("after", words.lower())]


def test_the_notice_of_an_appendix_is_read(detector: LicenseDetector) -> None:
    """Apache-2.0 without the instructions of its appendix: its notice is
    long enough to be found, and the copyright line is one."""
    head, _, rest = long_text("Apache-2.0").partition("APPENDIX")
    notice = rest[rest.index("Copyright [yyyy]") :]
    text = head + notice.replace("[yyyy] [name of copyright owner]", "2024 Foo")
    runs = runs_of(detector.compare(text, "Apache-2.0"))
    assert [r["file_words"] for r in runs if r["file_words"]] == ["copyright 2024 foo"]
    assert runs[-1]["copyright"]


@pytest.mark.parametrize("prefix", ["", "# ", " * ", "// ", "; "])
def test_an_empty_line_of_a_comment(detector: LicenseDetector, prefix: str) -> None:
    """It ends the copyright notice too."""
    text = edited("MIT", "Permission is", "No permission is")
    runs = runs_of(
        detector.compare("\n".join(prefix + x for x in text.split("\n")), "MIT")
    )
    assert ("inside", "no") in [(run["place"], run["file_words"]) for run in runs]


def test_a_part_left_as_it_is_gives_no_run(detector: LicenseDetector) -> None:
    """The placeholders of the List's own text, and a changed term after."""
    text = long_text("MIT").replace("Permission is", "No permission is", 1)
    (run,) = runs_of(detector.compare(text, "MIT"))
    assert (run["kind"], run["file_words"]) == ("added", "no")


def test_a_search_past_a_limit_gives_no_runs(
    detector: LicenseDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The limits are those of the search of whole texts."""
    monkeypatch.setattr(textlocate, "MAX_VOTES", 0)
    result = detector.compare(edited("MIT", "to deal", "to not deal"), "MIT")
    assert (result["status"], result["runs"]) == ("limit reached", None)


def test_a_licence_without_a_text(detector: LicenseDetector, tmp_path: Path) -> None:
    """The List has some, all deprecated."""
    path = tmp_path / "copy.db"
    shutil.copy(str(detector.db.db_path), path)
    with committing(path) as conn:
        conn.execute("DELETE FROM license_texts WHERE license_id = 'MIT'")
    result = LicenseDetector(path).compare(long_text("MIT"), "MIT")
    assert (result["status"], result["runs"]) == ("no text", None)


@pytest.mark.parametrize(
    ("old", "new", "run"),
    [
        ("may not use this", "may use this", ("missing", None, "not")),
        ("agreed to in", "refused in", ("replaced", "refused", "agreed to")),
        ("express or implied", "express or any implied", ("added", "any", None)),
    ],
)
def test_a_change_in_an_optional_part(
    detector: LicenseDetector,
    old: str,
    new: str,
    run: tuple[str, str | None, str | None],
) -> None:
    """The file keeps the part, so it is no part left out: some hold terms, as
    that of LGPL-3.0, which is the whole GPL-3.0."""
    head, mark, rest = long_text("Apache-2.0").partition("APPENDIX")
    assert old in rest
    result = detector.compare(head + mark + rest.replace(old, new), "Apache-2.0")
    assert [
        (r["kind"], r["file_words"], r["license_text"]) for r in runs_of(result)
    ] == [run]
    assert runs_of(result)[0]["place"] == "optional"
