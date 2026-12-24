# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice a README writes with links or as Rust's list ("Licensed under
either of", a blank line, a bullet a licence): ``detect()`` reads it as
prose (``licenseid.choicelinks``, roadmap item 91)."""
# pylint: disable=missing-function-docstring,protected-access

import time
from unittest.mock import create_autospec

import pytest
from template_texts import template_texts_db
from timing import slack

from licenseid.choicelinks import plain_choice
from licenseid.choicematch import _listed
from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector

PAIR = "Apache-2.0 OR MIT"
LEAD = "Licensed under either of\n\n"
APACHE = " * [Apache License, Version 2.0](LICENSE-APACHE)\n"
MIT = " * [MIT license](LICENSE-MIT)\n"
CLOSE = "\nat your option.\n"
WORK = LEAD.replace("Licensed", "This project is licensed")
RUST = LEAD + APACHE + MIT + CLOSE
LINKS = "Dual-licensed under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE)."
REFERENCES = """\
Dual-licensed under [MIT][m] or [Apache 2.0][a].

[m]: LICENSE-MIT
[a]: LICENSE-APACHE 'The text'
"""
HTML = """\
<sup>
Licensed under either of <a href="LICENSE-APACHE">Apache License, Version
2.0</a> or <a href="LICENSE-MIT">MIT license</a> at your option.
</sup>
"""
CONTRIBUTION = """
### Contribution

Unless you explicitly state otherwise, any contribution intentionally submitted
for inclusion in the work by you, as defined in the Apache-2.0 license, shall be
dual licensed as above, without any additional terms or conditions.
"""


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    ids = ("Apache-2.0", "BSD-3-Clause", "GPL-3.0-only", "ISC", "MIT")
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("c"), ids)))


def _answer(detector: LicenseDetector, text: str) -> str:
    """The answer at the CLI's default threshold, or an empty string."""
    found = detector.detect(text=text)
    return found[0]["expression"] or "" if found and found[0]["score"] >= 0.85 else ""


@pytest.mark.parametrize(
    "text",
    [
        RUST,
        LEAD + APACHE + MIT,
        LEAD.replace("of", "of:") + APACHE + "\n" + MIT + CLOSE,
        RUST.replace("Licensed", "This project is licensed"),
        LEAD
        + " * Apache License, Version 2.0, ([LICENSE-APACHE](LICENSE-APACHE) or\n"
        "   http://www.apache.org/licenses/LICENSE-2.0)\n"
        " * MIT license ([LICENSE-MIT](LICENSE-MIT) or\n"
        "   <http://opensource.org/licenses/MIT>)\n" + CLOSE,
        LEAD
        + "- Apache 2.0, ([LICENSE-APACHE](https://example.org/LICENSE-APACHE) / "
        "<http://www.apache.org/licenses/LICENSE-2.0>)\n"
        "- MIT ([`LICENSE-MIT`](LICENSE-MIT) / <http://opensource.org/licenses/MIT>)\n",
        RUST + CONTRIBUTION,
        RUST.replace("\n", "\r\n"),
        LINKS,
        REFERENCES,
        HTML,
        "# foo\n\n[![License](https://img.shields.io/badge/license-MIT-blue)](\n"
        "https://example.org/license)\n\nSee the JSON doc.\n\n"
        "- [Usage](#usage)\n- [License](#license)\n\n## License\n\n" + RUST,
    ],
    ids=[
        "list", "no-close", "loose-list", "subject", "files", "slash",
        "contribution", "crlf", "links", "references", "html", "readme",
    ],
)  # fmt: skip
def test_a_linked_choice_answers_both(detector: LicenseDetector, text: str) -> None:
    assert _answer(detector, text) == PAIR


@pytest.mark.parametrize(
    "text",
    [
        LEAD + APACHE + MIT + " * [ISC](LICENSE-ISC)\n" + CLOSE,
        LEAD + APACHE + CLOSE,
        LEAD + APACHE + " * [Commercial](terms)\n" + CLOSE,
        LEAD + APACHE.replace(")\n", ") for code\n") + MIT + CLOSE,
        LEAD + APACHE + MIT + "\nat your option, except src/foo.\n",
        LEAD + APACHE + MIT + "\nbut not vendor/\n",
        WORK + APACHE + MIT + "\nbut not vendor/\n",
        WORK + APACHE + MIT + "\nat your option, except src/foo.\n",
        RUST + "\nThe files in vendor/ are GPL.\n",
        "## bar\n\nGPL-3.0-only\n\n## foo\n\n" + RUST,
        RUST.replace("Licensed", "The examples are licensed"),
        RUST.replace("Licensed", "This software is not licensed"),
        RUST + CONTRIBUTION.replace("Apache-2.0", "GPL"),
        LINKS.replace(").", "), except [vendor](v)."),
        "[![License: GPL v3](https://example.org/b.svg)](x)\n\n" + LINKS,
        "- [GPL parts](#gpl)\n\n" + LINKS,
        "* Licensed under either of\n * MIT\n * ISC, for docs and examples only\n",
    ],
    ids=[
        "three", "one", "unknown", "condition", "except", "but",
        "work-but", "work-except", "vendor",
        "other-before", "part", "negated", "other-contribution", "link-except",
        "gpl-badge", "gpl-contents", "comment",
    ],
)  # fmt: skip
def test_a_doubtful_linked_choice_answers_none(
    detector: LicenseDetector, text: str
) -> None:
    assert " OR " not in _answer(detector, text)


@pytest.mark.parametrize(
    "after",
    [
        ", [except the parser](#parser).",
        " [with some exceptions](#third-party-code).",
        ". [See the exceptions](#third-party-code).",
        " ![for the docs only](x.png).",
        "[*](#exceptions).",
        ".\n\n[gpl]: COPYING\n",
        ".\n\n[![License](https://example.org/license-WTFPL.svg)](x)\n",
    ],
)
def test_a_condition_in_a_link_answers_none(
    detector: LicenseDetector, after: str
) -> None:
    text = LINKS.replace("Dual-licensed", "This project is dual-licensed")
    assert _answer(detector, text) == PAIR
    # "Dual-licensed ..." with no subject: what comes after it counts too.
    text = LINKS if "\n" in after else text
    assert " OR " not in _answer(detector, text.removesuffix(".") + after)


@pytest.mark.parametrize(
    "after",
    [
        "\nat your option.\nCommercial use requires a paid license.",
        "\nat your option.\nThis applies only to the library.",
        "Non-commercial use only.",
        "\n   Only for the documentation.",
        "\n\n * ISC",
        "<!-- more -->\n * [ISC](c)",
        "\n      * ISC",
        "\n1. ISC",
        "\n\n\u2022 ISC",
    ],
)
def test_what_goes_on_with_the_list_is_read(
    detector: LicenseDetector, after: str
) -> None:
    assert _answer(detector, WORK + APACHE + MIT) == PAIR
    assert " OR " not in _answer(detector, WORK + APACHE + MIT + after + "\n")


@pytest.mark.parametrize(
    "name",
    [
        *("GPLv3", "AGPLv3", "LGPLv2.1", "MPLv2", "Unlicensed", "NonCommercial"),
        *("CC BY 4.0", "CC_BY_4.0", "GNU General Public License v3", "ODbL"),
        *("Mozilla Public License 2.0", "Eclipse Public License"),
    ],
)
def test_a_badge_of_another_licence_is_kept(name: str) -> None:
    badge = f"[![License: {name}](https://example.org/badge.svg)](LICENSE)"
    assert name in plain_choice(badge)
    assert "example" not in plain_choice(badge.replace(name, "MIT"))


def test_a_half_never_answers_where_the_text_as_written_gives_none(
    detector: LicenseDetector,
) -> None:
    # Read as prose the list is of one entry ("other terms" after it), so
    # the tiers would answer; as written it is a choice not read.
    text = RUST + "\n## Icons\n\nMIT license\n"
    assert _answer(detector, text) == ""


def test_the_evidence_is_the_text_as_written(detector: LicenseDetector) -> None:
    found = detector._match_raw(text=RUST)()[0]
    assert found.get("evidence", {}).get("value") == RUST


@pytest.mark.parametrize(
    "text",
    [
        "Dual-licensed under MIT or ISC.",
        "a[0] = b[1]; f(x)",
        " * Licensed under either of\n * the MIT license\n * or ISC\n",
        "1 < 2 and 3 > 2",
    ],
)
def test_text_without_links_or_a_list_is_left_alone(text: str) -> None:
    assert plain_choice(text) == text


def test_a_list_becomes_one_sentence() -> None:
    assert plain_choice(RUST) == (
        "Licensed under either of Apache License, Version 2.0 or MIT license at"
        " your option.\n"
    )


@pytest.mark.parametrize(
    "unit",
    ["[", "[a](", "![", "<a ", "<https://", " * a\n", " * a\n   b\n", " * a\n\n"],
)
def test_a_long_input_is_rewritten_in_linear_time(unit: str) -> None:
    text = LEAD + unit * 20000
    start = time.perf_counter()
    plain_choice(text)
    assert time.perf_counter() - start < slack(1.0)


def test_an_everyday_word_is_no_licence_before_a_statement() -> None:
    rows = [
        {"license_id": lic, "name": lic, "is_deprecated": False}
        for lic in ("DOC", "ISC", "JSON", "EPL-2.0")
    ]
    database = create_autospec(LicenseDatabase, instance=True)
    database.get_all_names_and_ids.return_value = rows
    listed = _listed(database)
    assert [listed(word) for word in ("isc", "EPL", "epl-2.0")] == [True] * 3
    assert [listed(word) for word in ("doc", "json", "chart")] == [False] * 3
