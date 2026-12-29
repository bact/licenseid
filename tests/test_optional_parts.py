# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The optional parts of a template as words of the stored text
(``licenseid.optionalparts``), and as rows of ``text_codes``."""

import pytest
from template_texts import long_text, template

from licenseid.normalize import normalize_text
from licenseid.optionalparts import optional_spans, slide_missing
from licenseid.textcorpus import Span, TextCorpus, TextRow
from licenseid.textgrams import split_words
from licenseid.textstore import (
    ENTRY_KINDS,
    HEAD_KINDS,
    TEXT_OPTIONAL,
    RawEntry,
    entry_digest,
    head_digest,
    read_entry,
    read_head,
    stored_rows,
)

B, E = "<<beginOptional>>", "<<endOptional>>"
VAR = '<<var;name="v";original="{}";match=".+">>'


@pytest.mark.parametrize(
    ("source", "text", "spans"),
    [
        (f"{B}title{E} a b", "title a b", ((0, 1),)),
        ("a b", "a b", ()),  # known: none
        (f"a {B}x {B}y{E} z{E} b", "a x y z b", ((1, 4),)),
        (f"{B}title{E}\n1. a", "title a", ((0, 1),)),  # the number is dropped
        (f"{B}by {VAR.format('me')}{E} a", "by me a", ((0, 2),)),
        (f"a {B}b a{E} c", "a b a c", ((0, 2),)),  # as far left as it goes
        # A stored word the template lacks: a term, but within such a part.
        (f"{B}one two{E} a b", "one new two extra a b", ((0, 3),)),
        (f"a {B}x", "a x", None),  # malformed: not known
    ],
)
def test_optional_spans(source: str, text: str, spans: tuple[Span, ...] | None) -> None:
    """The token ranges of each outermost optional part."""
    assert optional_spans(text, [source]) == spans


def test_the_templates_of_a_group_share_a_part() -> None:
    """A word is optional where every template says so; no template, not
    known."""
    text = "t u a"
    assert optional_spans(text, [f"{B}t u{E} a", f"{B}t{E} u a"]) == ((0, 1),)
    assert optional_spans(text, [f"{B}t{E} a u", f"a {B}"]) is not None
    assert optional_spans(text, []) is None


@pytest.mark.parametrize(
    ("license_id", "first"), [("MIT", "mit license"), ("Apache-2.0", "end of terms")]
)
def test_a_list_template(license_id: str, first: str) -> None:
    """The title of MIT, and the appendix of Apache-2.0."""
    source = template(license_id)
    assert source is not None
    text = normalize_text(long_text(license_id))
    spans = optional_spans(text, [source])
    assert spans
    words = split_words(text)
    assert any(" ".join(words[a:b]).startswith(first) for a, b in spans)


@pytest.mark.parametrize(
    ("words", "spans", "moved"),
    [
        ("a b a c", [(1, 3)], [(0, 2)]),
        ("a b c", [(1, 2)], [(1, 2)]),
        ("x a a b", [(2, 3)], [(1, 2)]),
        ("a b b c", [(0, 1), (2, 3)], [(0, 2)]),
    ],
)
def test_slide_missing(
    words: str, spans: list[tuple[int, int]], moved: list[tuple[int, int]]
) -> None:
    """Each cut as far left as it goes; those that meet are one."""
    assert slide_missing(words.split(), spans) == moved


def _raw(bodies: dict[str, str], head: str) -> RawEntry:
    kept = {kind: body for kind, body in bodies.items() if kind in ENTRY_KINDS}
    return RawEntry(
        "X", "t a b", None, kept, entry_digest(head, "X", "t a b", None, kept)
    )


@pytest.mark.parametrize("optional", [None, (), ((0, 1),), ((0, 1), (2, 3))])
def test_stored_and_read_back(optional: tuple[Span, ...] | None) -> None:
    """Not known, none and some are three things."""
    corpus = TextCorpus.build([TextRow("X", "t a b", None, ("X",), optional=optional)])
    bodies = {kind: body for kind, _, body in stored_rows(corpus)}
    heads = {kind: bodies[kind] for kind in HEAD_KINDS}
    head = read_head("now", heads, head_digest("now", heads))
    assert head is not None
    assert (TEXT_OPTIONAL in bodies) == (optional is not None)
    entry = read_entry(head, _raw(bodies, head.digest))
    assert entry == corpus.entry("X")
    assert entry is not None
    assert entry.text.optional == optional


@pytest.mark.parametrize(
    "body",
    ["no json", "{}", "[[0]]", "[[0,true]]", "[[1,1]]", "[[2,1]]", "[[0,4]]"]
    + ["[[-1,1]]", "[[1,2],[0,1]]", "[[0,1],[1,2]]", "[0,1]"],
)
def test_a_wrong_row_is_no_entry(body: str) -> None:
    """Though its check holds: the corpus is then built from the rows."""
    corpus = TextCorpus.build([TextRow("X", "t a b", None, ("X",), optional=())])
    bodies = {kind: stored for kind, _, stored in stored_rows(corpus)}
    heads = {kind: bodies[kind] for kind in HEAD_KINDS}
    head = read_head("now", heads, head_digest("now", heads))
    assert head is not None
    bodies[TEXT_OPTIONAL] = body
    assert read_entry(head, _raw(bodies, head.digest)) is None
