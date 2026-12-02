# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Family B: the predicate subcommands (``is-osi`` and friends).

``B1`` every input source, ``B2`` several inputs at once (two are refused),
``B3`` flags that belong to ``detect`` only,
``B4`` argument syntax, ``B5`` one identifier asked of every predicate and of
``detect --json``, so their answers can be checked against each other,
``B6`` the same record as JSON (``--json``).
"""

from __future__ import annotations

import itertools
import shlex

from tools.cli_matrix.model import (
    FRAG,
    IDS,
    OTHER,
    PREDS,
    SRC,
    CellSet,
    licenseid,
    source,
)

#: (description, arguments, expected exit or None) where more than one
#: input is supplied: two are a usage error; a pipe beside one is not read.
PRECEDENCE: list[tuple[str, str, int | None]] = [
    ("--id + --text", "--id MIT --text {o}", 2),
    ("--id + arg", "--id MIT Nope-1.0", 2),
    ("--text + arg", "--text {f} Nope-1.0", 2),
    ("arg + stdin", "MIT", 0),
    ("--text + stdin", "--text {f}", None),  # a fragment: the answer varies
    ("--id + stdin", "--id MIT", 0),
    ("--id + --text + arg + stdin", "--id MIT --text {o} Nope-1.0", 2),
    ("--id wrong + --text right", "--id Nope-1.0 --text {f}", 2),
    ("--id twice", "--id Nope-1.0 --id MIT", None),
    ("--text twice", "--text {o} --text {f}", None),
    ("--id + dash", "--id MIT -", 2),
]

#: Flags that only ``detect`` accepts: a predicate must reject each of them.
MATCH_ONLY = (
    "--verbose",
    "--diff",
    "--pop",
    "--no-pop",
    "--top 1",
    "--threshold 0.5",
)

#: (description, arguments) for predicate argument syntax.
SYNTAX = (
    ("--id=MIT", "--id=MIT"),
    ("--text=MIT", "--text=MIT"),
    ("blank --id", "--id ''"),
    ("blank --text", "--text ''"),
    ("blank arg", "''"),
    ("--id missing value", "--id"),
    ("expression id", "--id 'MIT WITH Font-exception-2.0'"),
    ("deprecated +", "--id 'GPL-2.0+'"),
    ("LicenseRef", "--id LicenseRef-x"),
    ("lowercase", "--id mit"),
)


def add_cells(cells: CellSet) -> None:
    """Add families B1 to B5 to *cells*."""
    _add_sources(cells)
    _add_precedence(cells)
    _add_match_only_flags(cells)
    _add_syntax(cells)
    _add_identifier_consistency(cells)
    _add_json(cells)


#: The one object of ``is-* --json`` for a licence found.
_PREDICATE_JSON = r'\{"expression":"[^"]+","is_[a-z_]+":(true|false)\}\n'
#: ... and for none: no licence, so no flag, never a false "no".
_PREDICATE_NONE = r'\{"expression":null,"is_[a-z_]+":null\}\n'


def _add_json(cells: CellSet) -> None:
    """B6: ``--json``, found and not, by argument and standard input."""
    for cmd in PREDS:
        for desc, pre, args, rc, out in (
            ("found", "", "MIT", 0, _PREDICATE_JSON),
            ("not-found", "", "--id Nope-1.0", 1, _PREDICATE_NONE),
            ("stdin", "cat $F/mit.txt | ", "", 0, _PREDICATE_JSON),
        ):
            cells.add(
                "B6",
                f"{cmd} --json {desc}",
                f"{pre}{licenseid(f'{cmd} --json {args}'.rstrip())}",
                kind="predicate",
                exp_exit=rc,
                exp_out=out,
            )


def _add_sources(cells: CellSet) -> None:
    """B1: every predicate against every input source."""
    for cmd, found, name in itertools.product(PREDS, (True, False), SRC):
        pre, args, tag = source(name, found)
        cell = cells.add(
            "B1",
            f"{cmd} src={name} {'found' if found else 'not-found'}",
            f"{pre}{licenseid(f'{cmd} {args}')}",
            kind="predicate",
            exp_exit=_source_exit(name, found),
            group=_source_group(cmd, found, name),
        )
        cell.tags.add(f"src:{tag}")


def _source_exit(name: str, found: bool) -> int:
    """The exit of a predicate given the source *name*: 2 for none, else 0
    when the licence is *found* and 1 when not."""
    if name == "none":
        return 2
    return 0 if found else 1


def _source_group(cmd: str, found: bool, name: str) -> str | None:
    """The group of cells that must answer alike: the text sources (a file
    argument, ``--text``, standard input) are one; no source is in none."""
    if name == "none":
        return None
    kind_of_source = "text" if name in ("arg_file", "text", "stdin") else name
    return f"B1-{cmd}-{found}-{kind_of_source}"


def _add_precedence(cells: CellSet) -> None:
    """B2: which input wins when several are supplied at once."""
    for cmd in PREDS:
        for desc, template, exit_code in PRECEDENCE:
            args = template.format(o=shlex.quote(OTHER), f=shlex.quote(FRAG))
            pre = "printf 'The quick brown fox jumps' | " if "stdin" in desc else ""
            cells.add(
                "B2",
                f"{cmd} precedence: {desc}",
                f"{pre}{licenseid(f'{cmd} {args}')}",
                kind="predicate",
                exp_exit=exit_code,
            )


def _add_match_only_flags(cells: CellSet) -> None:
    """B3: a predicate given a flag only ``detect`` has must be a usage error."""
    for cmd in PREDS:
        for flag in MATCH_ONLY:
            cells.add(
                "B3",
                f"{cmd} with detect-only flag {flag}",
                licenseid(f"{cmd} MIT {flag}"),
                kind="predicate",
                exp_exit=2,
                exp_out="",
            )


def _add_syntax(cells: CellSet) -> None:
    """B4: predicate argument syntax."""
    for cmd in PREDS:
        for desc, args in SYNTAX:
            cells.add(
                "B4",
                f"{cmd} syntax: {desc}",
                licenseid(f"{cmd} {args}"),
                kind="predicate",
            )


def _add_identifier_consistency(cells: CellSet) -> None:
    """B5: every predicate, and ``detect --json``, asked about the same
    identifier.

    Judged relationally: each predicate says yes exactly when the flag of
    ``detect``'s top result is true (``is-open`` and ``is-free``, the union,
    were checked against ``is-osi`` and ``is-fsf`` until they were removed).
    """
    for ident in IDS:
        for cmd in PREDS:
            cells.add(
                "B5",
                f"{cmd} --id '{ident}' (consistency group)",
                licenseid(f"{cmd} --id {shlex.quote(ident)}"),
                kind="predicate",
            )
        cells.add(
            "B5",
            f"detect --id '{ident}' (consistency group)",
            licenseid(f"detect --json --top 1 --id {shlex.quote(ident)}"),
            kind="detect",
            outflags=frozenset({"json"}),
            top=1,
        )
