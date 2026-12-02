# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Family D: the ``update`` subcommand, through the offline launcher.

``D1`` every failure mode against every starting cache state, ``D2`` the
option space, ``D3`` an all-pairs sweep over both, ``D4`` the real requests
stack against a dead proxy, ``D5`` signals mid-download, ``D6`` two updates
racing, ``D7`` what the database is like afterwards, ``D8`` the record as
JSON (``--json``).

Every cell here runs ``$LU``, the offline launcher, except family D4, which
deliberately uses the real stack to prove that a blocked network fails the
documented way.
"""

from __future__ import annotations

import itertools

from tools.cli_matrix.model import RESET_SIGINT, CellSet, WithBundle, licenseid
from tools.cli_matrix.pairwise import pairwise

#: ``FAKE_NET`` modes the launcher understands; see ``launcher``.
NETS = [
    "ok",
    "down",
    "http503",
    "garbage_json",
    "bad_version",
    "pop_down",
    "pop_garbage",
    "tar_down",
    "tar_corrupt",
    "tar_truncated",
]

#: Shell fragments that put the cache into a given state before the update.
STATES = {
    "fresh": "",
    "same_version": "$LU --db $W/x/licenses.db update >/dev/null 2>&1; ",
    "older_version": (
        "FAKE_VER=9.98 $LU --db $W/x/licenses.db update >/dev/null 2>&1; "
    ),
    "stale_cache": (
        "$LU --db $W/x/licenses.db update >/dev/null 2>&1;"
        " touch -t 202001010000 $W/x/licenses.json $W/x/popularity.csv; "
    ),
    "corrupt_cache": (
        "$LU --db $W/x/licenses.db update >/dev/null 2>&1;"
        " printf 'garbage' > $W/x/licenses.json;"
        " printf 'garbage' > $W/x/popularity.csv; "
    ),
    "cache_only": (
        "$LU --db $W/x/licenses.db update >/dev/null 2>&1; rm $W/x/licenses.db; "
    ),
}

#: The ``--list spdx-license-list@<version>`` axis: "" is no ``--list``,
#: "latest" the list named with no version (formerly ``update --version``).
VERSIONS = ["", "9.99", "9.98", "''", "../x", "abc", "3.28.0", "9.99 ", "1", "latest"]
FORCES = ["", "--force"]
CACHES = ["", "--cache", "--no-cache"]

_DEAD_PROXY = "HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9"

#: A failed download under a licenseid that ships the packaged bundle (a
#: wheel): ``update`` falls back to it, warns ``using packaged data``, exits 0.
_PACKAGED_ERR = r"WARNING: .*; using packaged data v"


def add_cells(cells: CellSet) -> None:
    """Add families D1 to D7 to *cells*."""
    for net in NETS:
        for state in STATES:
            _add_update(cells, "D1", net, state)
    for version, force, cache in itertools.product(VERSIONS, FORCES, CACHES):
        _add_update(cells, "D2", "ok", "fresh", (version, force, cache))
    factors = {
        "net": NETS,
        "state": list(STATES),
        "ver": VERSIONS,
        "force": FORCES,
        "cache": CACHES,
    }
    for row in pairwise(factors, seed=11):
        _add_update(
            cells,
            "D3",
            row["net"],
            row["state"],
            (row["ver"], row["force"], row["cache"]),
        )
    _add_real_stack(cells)
    _add_signals(cells)
    _add_race(cells)
    _add_afterwards(cells)
    _add_json(cells)


def _add_json(cells: CellSet) -> None:
    """D8: ``update --json``, updated, unchanged and failed."""
    for desc, state, net, rc, out in (
        ("updated", "fresh", "ok", 0, '"status":"updated"'),
        ("unchanged", "same_version", "ok", 0, '"status":"unchanged"'),
        ("failed", "fresh", "down", 1, None),
    ):
        packaged = (
            WithBundle(
                exp_exit=0,
                exp_out=r'\{"list":"spdx-license-list","path":"[^"]+",'
                r'"status":"updated","version":"[0-9.]+"\}\n',
                exp_err=_PACKAGED_ERR,
            )
            if out is None
            else None
        )
        cells.add(
            "D8",
            f"update --json {desc}",
            f"mkdir -p $W/x && {STATES[state]}FAKE_NET={net}"
            " $LU --db $W/x/licenses.db update --json",
            kind="update",
            progress=True,
            exp_exit=rc,
            exp_out=(
                ""
                if out is None
                else r'\{"list":"spdx-license-list","path":"[^"]+",'
                + out
                + r',"version":"9\.99"\}\n'
            ),
            with_bundle=packaged,
        )


def _add_update(
    cells: CellSet,
    fam: str,
    net: str,
    state: str,
    options: tuple[str, str, str] = ("", "", ""),
) -> None:
    """One ``update`` cell: put the cache in *state*, then update under *net*.

    *options* are the version, force and cache values of the axes.

    The trailing marker lists what the cache directory holds afterwards, so
    the judge can see leftover temporary files.
    """
    version, force, cache = options
    args = " ".join(x for x in (_list_option(version), force, cache) if x)
    cmd = (
        f"mkdir -p $W/x && {STATES[state]}FAKE_NET={net}"
        f" $LU --db $W/x/licenses.db update {args};"
        " rc=$?; echo \"[files: $(ls $W/x 2>/dev/null | tr '\\n' ' ')]\" >&2;"
        " exit $rc"
    )
    cells.add(
        fam,
        f"update net={net} state={state} version={version or '-'}"
        f" {force or '-'} {cache or '-'}",
        cmd,
        kind="update",
        progress=True,
    )


def _list_option(version: str) -> str:
    """The ``--list`` option for one value of the version axis."""
    if not version:
        return ""
    if version == "latest":
        return "--list spdx-license-list"
    return f"--list spdx-license-list@{version}"


def _add_real_stack(cells: CellSet) -> None:
    """D4: the real requests stack, with every proxy pointing nowhere."""
    variants = (
        ("update via the REAL requests stack against a dead proxy (no fake)", ""),
        ("update via the REAL requests stack, --no-cache, dead proxy", " --no-cache"),
    )
    for desc, extra in variants:
        cells.add(
            "D4",
            desc,
            f"mkdir -p $W/x && {_DEAD_PROXY} $L --db $W/x/licenses.db update{extra}",
            kind="update",
            progress=True,
            exp_exit=1,
            with_bundle=WithBundle(
                exp_exit=0,
                exp_out=r"LIST=spdx-license-list\tVERSION=[0-9.]+\tSTATUS=updated"
                r"\tPATH=[^\t\n]+\n",
                exp_err=_PACKAGED_ERR,
            ),
        )


def _add_signals(cells: CellSet) -> None:
    """D5: a signal during a download that never finishes."""
    for sig in ("INT", "TERM"):
        cells.add(
            "D5",
            f"update interrupted by SIG{sig} during a slow download",
            f"mkdir -p $W/x && (FAKE_NET=slow {RESET_SIGINT} $LU"
            " --db $W/x/licenses.db update &"
            f' p=$!; sleep 2; kill -{sig} $p; wait $p; echo "rc=$?";'
            " echo \"[files: $(ls $W/x | tr '\\n' ' ')]\")",
            kind="update",
            progress=True,
            xenv=False,
        )


def _add_race(cells: CellSet) -> None:
    """D6: two updates writing the same cache directory at once."""
    cells.add(
        "D6",
        "two updates racing in one directory",
        "mkdir -p $W/x && ($LU --db $W/x/licenses.db update >/dev/null 2>$W/e1 &"
        " $LU --db $W/x/licenses.db update >/dev/null 2>$W/e2 & wait);"
        " cat $W/e1 $W/e2 | grep -E '^(ERROR|WARNING)' ;"
        ' $L --db $W/x/licenses.db is-osi MIT; echo "rc=$?"; ls $W/x',
        kind="other",
        # The cell prints the two captured stderr streams on stdout, so the
        # streams cannot be told apart here: observation only, never a FLAG.
        merged=True,
        progress=True,
        xenv=False,
    )


def _add_afterwards(cells: CellSet) -> None:
    """D7: the database an update leaves behind is usable."""
    cells.add(
        "D7",
        "update then detect uses the new database",
        "mkdir -p $W/x && $LU --db $W/x/licenses.db update >/dev/null 2>&1"
        " && $L --db $W/x/licenses.db detect MIT",
        kind="detect",
        exp_exit=0,
        exp_out=r"MIT\n",
    )
    cells.add(
        "D7",
        "update --force rebuilds, detect still works",
        "mkdir -p $W/x && $LU --db $W/x/licenses.db update >/dev/null 2>&1"
        " && $LU --db $W/x/licenses.db update --force >/dev/null 2>&1"
        " && $L --db $W/x/licenses.db is-osi Apache-2.0",
        kind="predicate",
        exp_exit=0,
    )
    cells.add(
        "D7",
        "update on top of a real (46 MB) database copy: same-version skip",
        "cp $DB $W/real.db && FAKE_NET=down $LU --db $W/real.db update;"
        f" echo rc=$?; {licenseid('is-osi MIT', db='$W/real.db')}",
        kind="other",
        progress=True,
    )
