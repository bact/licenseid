# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Family A: the ``detect`` subcommand.

``A1`` every input source against every combination of output flags,
``A2`` ``--top`` against ``--threshold`` against popularity,
``A3`` an all-pairs sweep over every ``detect`` factor at once,
``A4`` adversarial option syntax, where ``click`` itself is under test.
"""

from __future__ import annotations

import itertools
import shlex
from typing import Any

from tools.cli_matrix.model import (
    FRAG,
    MISSING,
    OUTS,
    SRC,
    CellSet,
    conflicting,
    licenseid,
    source,
)
from tools.cli_matrix.pairwise import pairwise

TOPS = ["", "1", "2", "3", "5", "0", "-1", "abc", "1.5"]
THRS = ["", "0", "0.5", "0.85", "0.99", "1", "1.5", "-1", "abc", "nan"]
#: Tops refused with exit 2: not a whole number, or below 1.
BAD_TOPS = ("abc", "1.5", "0", "-1")
#: Thresholds refused with exit 2: not a number, or outside the 0-1 score.
BAD_THRS = ("1.5", "-1", "abc", "nan")

#: Every ``detect`` factor, for the all-pairs sweep. ``pos`` is where the
#: options sit relative to the input and whether ``--opt=value`` is used.
FACTORS: dict[str, list[Any]] = {
    "src": ["arg_file", "arg_id", "text", "id", "stdin"],
    "found": [True, False],
    "out": list(range(len(OUTS))),
    "top": ["", "1", "5", "0", "-1"],
    "thr": ["", "0", "0.99", "1.5", "nan"],
    "pop": ["", "--pop", "--no-pop"],
    "pos": ["after", "before", "eq"],
}

#: (description, argument string, expected exit or None) for A4. These are
#: about the parser, not the detector: abbreviations, repeats, ``--``, empty
#: values, and flags swallowed as the value of the option before them.
SYNTAX: list[tuple[str, str, int | None]] = [
    ("repeat --json", "--json --json MIT", 0),
    ("repeat --top (last wins?)", "--top 1 --top 2 MIT", None),
    ("--pop --no-pop", "--pop --no-pop MIT", 0),
    ("--no-pop --pop", "--no-pop --pop MIT", 0),
    ("--top=2 --threshold=0.5", "--top=2 --threshold=0.5 MIT", None),
    ("options before positional", "--json --top 1 MIT", 0),
    ("--id-only is gone", "--id-only MIT", 2),
    ("-- then id", "-- MIT", 0),
    ("-- then dash file", "-- -dash.txt", None),
    ("-- then --json as input", "-- --json", None),
    ("abbreviation --js", "--js MIT", 2),
    ("abbreviation --thr", "--thr 0.5 MIT", 2),
    ("-h", "-h", 2),
    ("--json=true", "--json=true MIT", 2),
    ("--text missing value", "--text", 2),
    ("--text takes --json as value", "--text --json", None),
    ("--id takes --verbose as value", "--id --verbose", None),
    ("--top missing value", "MIT --top", 2),
    ("--threshold= empty", "--threshold= MIT", 2),
    ("--top '' empty", "--top '' MIT", 2),
    ("--top 03", "--top 03 MIT", None),
    ("--top +2", "--top +2 MIT", None),
    ("--top ' 2'", "--top ' 2' MIT", None),
    ("--threshold 1e-1", "--threshold 1e-1 MIT", None),
    ("--threshold .5", "--threshold .5 MIT", None),
    ("--threshold 1,5", "--threshold 1,5 MIT", 2),
    ("--top 99999999999999999999", "--top 99999999999999999999 MIT", None),
    ("--threshold inf", "--threshold inf MIT", 2),
    ("two positionals", "MIT Apache-2.0", 2),
    ("unknown flag", "--nope MIT", 2),
    ("short flag -j", "-j MIT", 2),
    ("--id and positional", "--id MIT Apache-2.0", 2),
    ("--text and positional", "--text MIT Apache-2.0", 2),
    ("--id and --text", "--id MIT --text MIT", 2),
    ("--text= empty form", "--text= MIT", None),
    ("--id= empty form", "--id= MIT", None),
    ("--variant only", "--variant only GPL-2.0", 0),
    ("--variant=or-later", "--variant=or-later GPL-2.0", 0),
    ("--variant unknown", "--variant nope MIT", 2),
    ("--variant missing value", "MIT --variant", 2),
    ("--variant '' empty", "--variant '' MIT", 2),
    ("repeat --variant (last wins?)", "--variant only --variant auto MIT", None),
]


def add_cells(cells: CellSet) -> None:
    """Add families A1 to A4 to *cells*."""
    _add_sources(cells)
    _add_top_threshold(cells)
    _add_pairwise(cells)
    _add_syntax(cells)


def _add_sources(cells: CellSet) -> None:
    """A1: each source x each output combination, found and not found."""
    for found, out, name in itertools.product((True, False), OUTS, SRC):
        pre, args, tag = source(name, found)
        flags = " ".join(f"--{o}" for o in out)
        cell = cells.add(
            "A1",
            f"detect src={name} {'found' if found else 'not-found'} "
            f"out={'+'.join(out) or 'plain'}",
            f"{pre}{licenseid(f'detect {args} {flags}')}",
            kind="detect",
            outflags=frozenset(out),
            exp_exit=_source_exit(name, found, out),
            group=_source_group(name, found, out),
            exp_err=_source_expected_stderr(name, out),
        )
        cell.tags.add(f"src:{tag}")


def _source_exit(name: str, found: bool, out: tuple[str, ...]) -> int:
    """2 for no source or two outputs that conflict, else 0 when the
    licence is *found* and 1 when not."""
    if name == "none" or conflicting(out):
        return 2
    return 0 if found else 1


def _source_group(name: str, found: bool, out: tuple[str, ...]) -> str | None:
    """Sources that must give the same answer belong to the same group."""
    if name in ("arg_file", "text", "stdin", "dash"):
        return f"A1-text-{found}-{'+'.join(out)}"
    if name in ("arg_id", "id"):
        return f"A1-id-{found}-{'+'.join(out)}"
    return None


def _source_expected_stderr(name: str, out: tuple[str, ...]) -> str | None:
    """The diagnostic a source is required to produce, if any: a "no" has
    none (exit 1, nothing on stderr). Two outputs are refused first."""
    if conflicting(out):
        return r"ERROR: option: invalid: --diff: with --json; pass one of them"
    return MISSING if name == "none" else None


def _add_top_threshold(cells: CellSet) -> None:
    """A2: ``--top`` x ``--threshold`` x output, then x popularity."""
    _add_top_threshold_output(cells)
    _add_top_threshold_popularity(cells)
    _add_exact(cells)


def _joined(*words: str) -> str:
    """The non-empty *words*, one space apart."""
    return " ".join(w for w in words if w)


def _add_top_threshold_output(cells: CellSet) -> None:
    """A2: ``--top`` x ``--threshold`` x plain or JSON output."""
    for top, thr, mode in itertools.product(TOPS, THRS, ("", "--json")):
        args = _joined(
            f"--text {shlex.quote(FRAG)}",
            f"--top {top}" if top else "",
            f"--threshold {thr}" if thr else "",
            mode,
        )
        bad = top in BAD_TOPS or thr in BAD_THRS
        cells.add(
            "A2",
            f"detect FRAG top={top or 'default'} "
            f"threshold={thr or 'default'} {mode or 'plain'}",
            licenseid(f"detect {args}"),
            kind="detect",
            outflags=frozenset({"json"} if mode else ()),
            exp_exit=2 if bad else None,
            top=_top_bound(top),
        )


def _add_top_threshold_popularity(cells: CellSet) -> None:
    """A2: ``--top`` x ``--threshold`` x popularity, JSON output."""
    for top, thr, pop in itertools.product(
        ["", "1", "5"], ["", "0"], ["--pop", "--no-pop"]
    ):
        args = _joined(
            f"--text {shlex.quote(FRAG)}",
            f"--top {top}" if top else "",
            f"--threshold {thr}" if thr else "",
            pop,
            "--json",
        )
        cells.add(
            "A2",
            f"detect FRAG top={top or 'default'} "
            f"threshold={thr or 'default'} {pop} json",
            licenseid(f"detect {args}"),
            kind="detect",
            outflags=frozenset({"json"}),
            top=int(top) if top else None,
        )


def _add_exact(cells: CellSet) -> None:
    """A2: ``--exact`` keeps an exact answer (an ID) and drops a close one
    (a piece of a licence text)."""
    for args, exit_code in (
        ("--exact MIT", 0),
        ("--exact --json --top 1 --id MIT", 0),
        (f"--exact --text {shlex.quote(FRAG)}", 1),
        (f"--exact --threshold 0 --text {shlex.quote(FRAG)}", 1),
        ("--exact --verbose --pop MIT", 0),
        (f"--exact --diff --no-pop --text {shlex.quote(FRAG)}", 1),
    ):
        cells.add(
            "A2",
            f"detect {args.split(' --text', maxsplit=1)[0]}",
            licenseid(f"detect {args}"),
            kind="detect",
            outflags=frozenset(
                f for f in ("json", "verbose", "diff") if f"--{f}" in args
            ),
            exp_exit=exit_code,
            top=1 if "--top 1" in args else None,
        )


def _top_bound(top: str) -> int | None:
    """*top* as a result-count bound, or None when it is not a valid count."""
    if top.lstrip("-").isdigit() and int(top) >= 1:
        return int(top)
    return None


def _add_pairwise(cells: CellSet) -> None:
    """A3: an all-pairs sweep over every ``detect`` factor at once."""
    for row in pairwise(FACTORS):
        out = OUTS[row["out"]]
        pre, args, tag = source(row["src"], row["found"])
        joined = _pairwise_options(row, out)
        body = f"{joined} {args}" if row["pos"] == "before" else f"{args} {joined}"
        cell = cells.add(
            "A3",
            f"pairwise src={row['src']} found={row['found']} "
            f"out={'+'.join(out) or 'plain'} top={row['top'] or '-'} "
            f"thr={row['thr'] or '-'} pop={row['pop'] or '-'} pos={row['pos']}",
            f"{pre}{licenseid(f'detect {body}')}",
            kind="detect",
            outflags=frozenset(out),
            exp_exit=_pairwise_exit(row, out),
            top=int(row["top"]) if row["top"] not in ("", "0", "-1") else None,
        )
        cell.tags.add(f"src:{tag}")


def _pairwise_options(row: dict[str, Any], out: tuple[str, ...]) -> str:
    """The options of an A3 row: its output flags, ``--top`` and
    ``--threshold`` as the row writes them, and its popularity flag."""
    opts = [f"--{o}" for o in out]
    for name, val in (("top", row["top"]), ("threshold", row["thr"])):
        if val:
            opts.append(f"--{name}={val}" if row["pos"] == "eq" else f"--{name} {val}")
    if row["pop"]:
        opts.append(row["pop"])
    return " ".join(opts)


def _pairwise_exit(row: dict[str, Any], out: tuple[str, ...]) -> int | None:
    """The exit an A3 row must give: 2 for a value or flags refused, else
    0 or 1 when every value is a default, else unspecified."""
    if row["thr"] in BAD_THRS or row["top"] in BAD_TOPS or conflicting(out):
        return 2
    if not row["top"] and not row["thr"]:
        return 0 if row["found"] else 1
    return None


def _add_syntax(cells: CellSet) -> None:
    """A4: adversarial option syntax, run from the fixture directory."""
    for desc, args, exit_code in SYNTAX:
        # When the flag is consumed as a value or comes after ``--`` it is
        # input, not an output flag, so the output contract does not apply.
        real = not (
            args.startswith("-- ")
            or "--text --json" in args
            or "--id --verbose" in args
        )
        cells.add(
            "A4",
            f"detect syntax: {desc}",
            f"cd $F && {licenseid(f'detect {args}')}",
            kind="detect",
            exp_exit=exit_code,
            outflags=frozenset(
                x for x in ("json", "verbose") if real and f"--{x}" in args
            ),
        )
