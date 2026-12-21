# SPDX-FileCopyrightText: 2026 Art
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Prototype: line numbers for the texts ``TEXTS`` finds (design note
``working-docs/design/line-numbers-for-texts.md``).

The search (``licenseid.wholetexts.found_texts``) gives token spans of the
normalised input. This maps each token back to a line of the original by
normalising line by line: if the tokens of the lines, joined, equal the
tokens of the whole input, the map is exact; else there is no map (refuse).

Run: ``python -m tools.line_span_prototype <dir of <SPDX-ID>.txt files>``.
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path

from licenseid.normalize import normalize_text
from licenseid.textcorpus import TextCorpus, input_tokens
from licenseid.wholetexts import found_texts

LIMIT = 50_000
# The test of ``normalize_text`` for HTML (a closing tag), copied: it is private.
_HTML_LIKE = re.compile(r"</[a-z][a-z0-9]*\s*>", re.IGNORECASE)


def tokens(text: str) -> list[str]:
    """The tokens of normalised *text*, as the search reads them."""
    return input_tokens(text, LIMIT)[0]


def line_map(text: str) -> list[int] | None:
    """The 1-based line of each token of ``normalize_text(text)``, or None.

    None when normalising the lines one by one does not give the tokens of
    normalising the whole (a rule that reads across lines: HTML, a phrase
    split over a line break).
    """
    if _HTML_LIKE.search(text):
        return None  # HTML to text keeps no line structure
    whole = tokens(normalize_text(text))
    lines: list[int] = []
    joined: list[str] = []
    # Only "\n" ends a line: the rules of normalize_text anchor on it, and
    # str.splitlines would also break on form feed, U+2028 and others.
    for number, line in enumerate(text.split("\n"), start=1):
        found = tokens(normalize_text(line))
        joined.extend(found)
        lines.extend([number] * len(found))
    return lines if joined == whole else None


def lines_of(text: str, texts: dict[str, str]) -> list[tuple[str, int, int]]:
    """The ``(ID, first line, last line)`` of each text found in *text*.

    Raises ValueError when the line map is not exact.
    """
    mapped = line_map(text)
    if mapped is None:
        raise ValueError("no exact line map")
    corpus = TextCorpus.of_texts(
        (license_id, normalize_text(raw)) for license_id, raw in sorted(texts.items())
    )
    found = found_texts(normalize_text(text), corpus, "")
    if found is None:
        return []
    return [(s.row, mapped[s.start], mapped[s.end - 1]) for s in found.spans]


def comment(text: str, prefix: str) -> str:
    """*text* with *prefix* before every line, as in a source comment."""
    return "".join(prefix + line for line in text.splitlines(keepends=True))


def build(
    parts: list[tuple[str, str]], prefix: str
) -> tuple[str, dict[str, tuple[int, int]]]:
    """The input of *parts* (``(ID, text)``) and the true line range of each."""
    out: list[str] = []
    truth: dict[str, tuple[int, int]] = {}
    line = 1
    for license_id, raw in parts:
        block = comment(raw.strip("\n") + "\n", prefix)
        count = block.count("\n")
        truth[license_id] = (line, line + count - 1)
        out.append(block)
        gap = "\n"
        out.append(gap)
        line += count + gap.count("\n")
    return "".join(out), truth


def mixed_trials(
    texts: dict[str, str], prefixes: list[str], trials: int
) -> dict[str, int]:
    """Find 3 joined texts in *trials* random inputs; count the lines right."""
    pool = [
        "MIT",
        "Apache-2.0",
        "BSD-3-Clause",
        "BSD-2-Clause",
        "ISC",
        "GPL-2.0-only",
        "MPL-2.0",
    ]
    pool = [i for i in pool if i in texts]
    rng = random.Random(1)
    right = wrong = missed = refused = 0
    for _ in range(trials):
        chosen = rng.sample(pool, 3)
        prefix = rng.choice(prefixes)
        text, truth = build([(i, texts[i]) for i in chosen], prefix)
        try:
            got = lines_of(text, {i: texts[i] for i in pool})
        except ValueError:
            refused += 1
            continue
        found = {i: (a, b) for i, a, b in got}
        for license_id, span in truth.items():
            if license_id not in found:
                missed += 1
            elif found[license_id] == span:
                right += 1
            else:
                wrong += 1
    return {
        "trials": trials,
        "refused_no_map": refused,
        "lines_exact": right,
        "lines_off": wrong,
        "text_not_found": missed,
    }


def main() -> int:
    """Measure the map on whole texts and on mixed inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texts", type=Path)
    parser.add_argument("--trials", type=int, default=40)
    args = parser.parse_args()
    texts = {
        p.stem: p.read_text(encoding="utf-8") for p in sorted(args.texts.glob("*.txt"))
    }
    prefixes = ["", "# ", " * ", "// "]
    report: dict[str, dict[str, int]] = {}
    for prefix in prefixes:
        exact = 0
        for raw in texts.values():
            exact += line_map(comment(raw, prefix)) is not None
        report[f"map exact, prefix {prefix!r}"] = {"of": len(texts), "exact": exact}
    report["mixed inputs (3 texts)"] = mixed_trials(texts, prefixes, args.trials)
    sys.stdout.write(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
