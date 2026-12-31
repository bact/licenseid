# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Check that licenseid read the licence text when the SBOM was made.

Pitloom's build hook matches ``LICENSE`` with licenseid, which needs its
licence database. Without one the build succeeds and the licence still comes
out right, from the project's metadata: only the provenance in the SBOM tells.
So this asks for the claim that licenseid matched ``LICENSE`` to the expected
licence, not for the absence of a failure: a claim in another form fails too.

Usage: ``python scripts/check_sbom_license_text.py --license ID SBOM``
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _is_text_match(claim: Any) -> bool:
    return (
        isinstance(claim, dict)
        and claim.get("source") == "LICENSE"
        and claim.get("technique") == "license-text"
        and str(claim.get("tool", "")).startswith("licenseid ")
    )


def _license_claims(element: Any) -> list[Any]:
    """The licence claims of a provenance Annotation, else none."""
    if not isinstance(element, dict) or element.get("type") != "Annotation":
        return []
    try:
        claims = json.loads(element["statement"])["field"]["license"]
    except (KeyError, TypeError, ValueError):
        return []
    return claims if isinstance(claims, list) else [claims]


def text_was_read(graph: list[Any], license_id: str) -> bool:
    """Whether a claim in *graph* says that licenseid matched ``LICENSE`` to
    *license_id*: a claim of its own, or one that ``agrees`` with another."""
    return any(
        _is_text_match(said)
        for element in graph
        for claim in _license_claims(element)
        if isinstance(claim, dict) and claim.get("value") == license_id
        for said in [claim, *(claim.get("agrees") or [])]
    )


def main(argv: list[str] | None = None) -> int:
    """Check the SBOM named on the command line; return the exit status."""
    parser = argparse.ArgumentParser(
        description="Check that licenseid read the licence text for an SBOM."
    )
    parser.add_argument("--license", required=True, help="expected licence, exact")
    parser.add_argument("sbom", type=Path, help="SBOM JSON")
    args = parser.parse_args(argv)
    try:
        graph = json.loads(args.sbom.read_text(encoding="utf-8"))["@graph"]
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(f"ERROR: FILE={args.sbom}: not an SBOM: {exc}", file=sys.stderr)
        return 1
    if not isinstance(graph, list) or not text_was_read(graph, args.license):
        print(
            f"ERROR: FILE={args.sbom}: licenseid did not match LICENSE to "
            f"{args.license}: no usable licence database in the build?",
            file=sys.stderr,
        )
        return 1
    print(f"FILE={args.sbom} LICENSE_TEXT={args.license}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
