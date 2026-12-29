# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Which ``<...>`` are HTML tags (``licenseid.htmltags``)."""

import time

import pytest
from timing import slack

from licenseid.htmltags import is_html, words_kept
from licenseid.wordoffsets import placed_text


@pytest.mark.parametrize(
    "tag",
    ["<p>", "<BR/>", "<br />", "</p>", "</P >", "<h1>", '<a href="x y">', "<a b=c>"]
    + ["<td nowrap>", "<p class='a' id=b>", "<!DOCTYPE html>", "<details open>"]
    + ['<?xml version="1.0"?> <!doctype html>', "<p itemscope data-x>", "<o:p>"]
    + ['<!doctype html PUBLIC "-//W3C//DTD" "http://w3.org/x.dtd">', "<path d='M0'/>"]
    + ["<![if !supportEmptyParas]>", "<![endif]>", "<script nomodule src=x>"],
)
def test_a_tag_stays(tag: str) -> None:
    """The parser drops it, as a browser does."""
    assert words_kept(tag) == tag


@pytest.mark.parametrize(
    "words",
    ["<excluding commercial use>", "<year>", "</year>", "<a user may not>", "<b not"]
    + ["</b not>", "<!-- not for sale -->", "<!not for sale>", "<pay>", "< b>"]
    + ["<p" + " a=b" * 31 + ">", "<!doctype not for sale>", "<?xml not for sale?>"]
    + [
        "<!doctype html not for sale>",
        "<![if not for sale]>",
        "<![if supportnosale]>",
        "<rt>",
        "<template>",
    ],
)
def test_words_are_kept(words: str) -> None:
    """No tag of HTML: shown."""
    assert words_kept(words) == "&lt;" + words[1:]


@pytest.mark.parametrize(
    ("text", "html"), [("a</b>", True), ("a</B >", True), ("<b>a", False)]
)
def test_is_html(text: str, html: bool) -> None:
    """By a closing tag, as ``normalize_text`` asks."""
    assert is_html(text) is html


def test_a_declaration_is_one_at_the_start_only() -> None:
    """Elsewhere it is shown, as the words of a plain text are."""
    assert words_kept("a <!doctype html>") == "a &lt;!doctype html>"


@pytest.mark.parametrize("name", ["rt", "rp", "template"])
def test_what_an_element_holds_is_shown(name: str) -> None:
    """The parser would drop it."""
    words = placed_text(f"<p>a</p><{name}>not for sale</{name}>").words
    assert "not for sale" in " ".join(words)


def test_words_in_brackets_are_words_of_the_text() -> None:
    """In HTML as in plain text; a made-up closing tag is no HTML."""
    assert placed_text("<b>use</b> <but not sell> it").words == [
        *("use", "but", "not", "sell", "it")
    ]
    plain = placed_text("use </year> it")
    assert plain.words == ["use", "year", "it"]
    assert plain.spans is not None


@pytest.mark.parametrize("part", ["<", "<a ", "<a b=", "<a b=\"' c='\" ", " b=c"])
def test_time_is_linear(part: str) -> None:
    """The search of one "<" is bounded: 30 attributes."""
    text = "<a" + part * (100_000 // len(part))
    start = time.perf_counter()
    words_kept(text)
    assert time.perf_counter() - start < slack(1.0)
