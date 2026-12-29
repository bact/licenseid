# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A README that states its choice of licences below a paragraph on the
work: whose choice it is (``licenseid.choicework``, roadmap item 91)."""
# pylint: disable=missing-function-docstring

from __future__ import annotations

import time

import pytest
from timing import slack

from licenseid.choicenotice import choice_statements, of_one_entry

ABOUT = "A tool that does things.\n\n"
TERMS = "dual-licensed under the MIT license and the ISC license."


def _readme(subject: str, title: str = "# Foo", heading: str = "## License") -> str:
    """A README of *title* whose section *heading* starts with *subject*."""
    return f"{title}\n\n{ABOUT}{heading}\n\n{subject} {TERMS}"


@pytest.mark.parametrize(
    ("subject", "title"),
    [
        ("Foo is", "# Foo"),
        ("foo is", "# FOO"),
        ("Foo is", "#Foo"),
        ("`foo` is", "# foo"),
        ("**Foo** is", "# Foo"),
        ("Foo is", "Foo\n==="),
        ("Foo is", "Foo - a tool"),
        ("Foo is", "[![CI](ci.svg)](https://ci.example)\n\n# Foo [![x][y]](z)"),
        ("Foo is", "# Foo &emsp; [![x][y]](z)"),
        ("Foo is", "# Foo: a tool for React"),
        ("foo-bar is", "# foo-bar"),
        ("foo.js is", "# foo.js"),
        ("Tokio Util is", "# Tokio Util"),
        ("The Foo library is", "# Foo"),
        ("The Foo library is", "# Foo (a tool)"),
        ("Foo is", "<h1 align=center>Foo</h1>"),
        ("Foo is", "![logo](x.svg)\n<p>\n\n# Foo"),
        ("Foo is", ".. image:: x.svg\n   :alt: Foo\n\n=====\nFoo\n====="),
        ("Foo is", "Foo\n---\n\n```\n# comment\n```"),
        ("The `foo` crate is", "# Foo"),
        ("The library is", "# Foo"),
        ("The crate is", "# RustCrypto: SHA-2"),
        ("This repository is", "# Foo"),
        ("Copyright 2020 Alice Smith\n\nFoo is", "# Foo"),
    ],
)
def test_the_work_of_the_page_is_named_below_a_paragraph(
    subject: str, title: str
) -> None:
    text = _readme(subject, title)
    # A copyright line before it is no part of the statement.
    statement = f"{subject.splitlines()[-1]} {TERMS}"
    assert choice_statements(text) == [statement]


@pytest.mark.parametrize(
    "text",
    [
        # The title itself needs no heading of the licence.
        f"# Foo\n\n{ABOUT}Foo is {TERMS}",
        f"# Foo\n\n{ABOUT}## Usage\n\nFoo is {TERMS}",
        f"# Foo for React\n\n{ABOUT}Foo for React is {TERMS}",
        # Any form of the heading of the licence.
        _readme("The library is", heading="# Licence"),
        _readme("The library is", heading="License\n-------"),
        _readme("The library is", heading="### Copyright and licensing"),
        # "The" work by the name of the title is the title.
        f"# Foo\n\n{ABOUT}The Foo library is {TERMS}",
        # The headings of a block of code are none.
        _readme("The library is", heading="```\n# x\n```\n\n## License"),
        _readme("The library is", heading="~~~\n```\n# x\n~~~\n\n## License"),
        # The heading before it at the level of the licence holds nothing.
        f"# Foo\n\n## Usage\n\n### API\n\n{ABOUT}## License\n\nThe library is {TERMS}",
    ],
)
def test_where_the_statement_stands(text: str) -> None:
    assert len(choice_statements(text)) == 1


@pytest.mark.parametrize(
    "text",
    [
        # Another name, or a part of the work.
        _readme("Bar is"),
        _readme("The Bar library is"),
        _readme("The documentation is"),
        _readme("Documentation is", "# Foo documentation"),
        _readme("Foo is", "# Foobar"),
        _readme("Foo Bar is", "# Foo"),
        _readme("Foo is", "# ???"),
        # A name the title gives as another work.
        _readme("React is", "# Foo for React"),
        _readme("React is", "# React Datepicker"),
        _readme("The jQuery library is", "# jQuery Lightbox"),
        _readme("MultiSelect is", "# jQuery UI MultiSelect Widget"),
        _readme("Bar is", "# Rust bindings to Bar"),
        # Below no heading of the licence: only the whole title will do.
        _readme("The library is", heading="## Dependencies"),
        _readme("MultiSelect is", "# jQuery MultiSelect", heading="## Usage"),
        _readme("Bar is built here.\n\nThe library is"),
        # A section on another work.
        _readme("The library is", heading="## jQuery\n\n### License"),
        _readme("The library is", heading="# jQuery\n\n## License"),
        _readme("The library is", heading="jQuery\n------\n\n### License"),
        _readme("The library is", heading="jQuery\n------\n\nLicense\n^^^^^^^"),
        _readme("The library is", heading="jQuery\n~~~~~~\n\nLicense\n-------"),
        _readme("The library is", heading="jQuery\n^^^^^^\n\nLicense\n-------"),
        _readme("The library is", heading="jQuery\n------\n\nLicense\n*******"),
        _readme("The library is", heading="jQuery\n######\n\nLicense\n-------"),
        _readme("The library is", heading="Notes\n~~~~~~\n\nLicense\n-------"),
        _readme("bar is", "<!--\nbar\n-->\n\nMyApp."),
        _readme("The library is", heading="<h2>jQuery</h2>\n\n### License"),
        _readme("The library is", heading="## jQuery\n\n**License**"),
        _readme("The library is", "Foo\n===", "## jQuery\n\n### License"),
        _readme("The library is", "<h1>Foo</h1>", "## jQuery\n\n### License"),
        # A comment of a shell, and an entry of a list, are no title.
        f"Foo\n---\n\n```sh\n# bar\n```\n\n{ABOUT}bar is {TERMS}",
        f"Foo\n---\n\n~~~\n```\n# bar\n~~~\n\n{ABOUT}bar is {TERMS}",
        f"MyApp ships with this software.\n\n# bar\n\n{ABOUT}bar is {TERMS}",
        # A first line is a title only for the heading of the licence.
        f"Foo\n\n{ABOUT}Foo is {TERMS}",
        _readme("Foo is", heading="## Third-party licenses\n\n### Foo"),
        # Another time, or a condition.
        _readme("Foo was"),
        _readme("Foo is no longer"),
        _readme("Foo is not"),
        _readme("Until 2.0, Foo is"),
        _readme("Foo is, for customers only,"),
        # The work was granted before.
        _readme("Foo is licensed under the GPL.\n\nFoo is"),
    ],
)
def test_another_work_or_time_is_no_choice(text: str) -> None:
    assert not choice_statements(text)


MORE = "\n\n## Credits\n\nIcons by Jane Roe."
RUST = """# Foo

## License

Foo is licensed under either of:

 * [Apache License, Version 2.0](http://www.apache.org/licenses/LICENSE-2.0)
 * [MIT license](http://opensource.org/licenses/MIT)

at your option.

### Contribution

Unless you explicitly state otherwise, any contribution intentionally submitted
for inclusion in the work by you, as defined in the Apache-2.0 license, shall be
dual licensed as above, without any additional terms or conditions.

[LICENSE-MIT]: https://example.org/LICENSE-MIT
"""


@pytest.mark.parametrize(
    ("text", "one_entry"),
    [
        (_readme("Foo is") + MORE, False),
        (_readme("The library is") + MORE, False),
        (_readme("This project is") + MORE, False),
        (_readme("Foo is", "Foo\n===") + MORE, False),
        (_readme("Foo is") + "\n\nAlso as CC0-1.0.", True),
        (_readme("Foo is") + "\n\n## MyApp\n\nGPLv3", True),
        # Rust's list, its sentence on contributions and a link's target.
        (RUST, False),
        (RUST.replace("either of:", "either of"), False),
        (RUST.replace("without any", "and MyApp is GPL, without any"), True),
        (RUST + "\n* MyApp: GPLv3\n", True),
        ("[![License]][l]\n\n" + RUST, False),
        (RUST + "\n[1]: The vendored parser is GPL-3.0.\n", True),
        (_readme("Foo is") + "\n\nIcons: CC BY 4.0", True),
        # A list the statement does not lead in, no full stop before it.
        (_readme("Foo is").rstrip(".") + "\n\n- libbar: GPL-3.0\n", True),
        # A list of works, each below a heading of its own.
        (_readme("Foo is") + "\n\n# MyApp\n\nGPLv3", True),
        (_readme("Foo is", "Foo\n===") + "\n\nMyApp\n=====\n\nGPLv3", True),
        # The first line of words is a title only by its place.
        (_readme("Foo is", "Foo") + "\n\nMyApp: GPLv3", True),
        (f"Foo\n\nFoo is {TERMS}\n\nMyApp: GPLv3", True),
        # Only below the heading of the licence.
        (f"# Foo\n\n{ABOUT}Foo is {TERMS}\n\n## MyApp\n\nGPLv3", True),
    ],
)
def test_a_page_of_one_work_is_no_list(text: str, one_entry: bool) -> None:
    statements = choice_statements(text)
    assert len(statements) == 1
    assert of_one_entry(text, statements, "CC0-1.0".__eq__) is one_entry


def test_the_title_is_not_the_statement_itself() -> None:
    # A page whose first line of words comes only with the statement.
    text = f"---\n\nBar, a tool, uses it: Foo is {TERMS}"
    assert not choice_statements(text)


def test_a_title_is_looked_for_near_the_start() -> None:
    line = "[![x](y)](z)\n"
    near, far = line * 200, line * 300
    assert choice_statements(near + _readme("Foo is"))
    assert not choice_statements(far + _readme("Foo is"))


@pytest.mark.benchmark
def test_many_headings_and_statements_take_linear_time() -> None:
    text = "# Foo\n\n" + f"## b\n\n### License\n\nFoo is {TERMS}\n\n" * 5000
    start = time.perf_counter()
    choice_statements(text)
    assert time.perf_counter() - start < slack(10)
