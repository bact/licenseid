# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
A licence named in prose: under a licence heading, in a sentence ("licensed
under the MIT License"), or on the first line.

Each reader gives the licence the name looks up; ``markers`` makes the
candidates and their scores.
"""

import re
from collections.abc import Iterator

from licenseid.database import LicenseDatabase
from licenseid.denied import denied
from licenseid.questions import questioned
from licenseid.types import LicenseDetails

# "Apache License, Version 2.0" → "Apache License 2.0". A run of white
# space is tried from its first character only: ",?\s*Version" retries
# it from every one and is quadratic (3 s at 40,000 spaces).
_RE_VERSION_WORD = re.compile(
    r"(?:,\s*|(?<![\s,])\s+)?\b(?a:Version)\s+", re.IGNORECASE
)

# Heading patterns — allow optional words after "License/Licensing"
# so "## License Agreement" and "## Licensing Information" both match.
_RE_MD_HEADING = re.compile(
    r"^#+\s*(?a:Licens(?:e|ing))(?:\s+\w+)*\s*$", re.MULTILINE | re.IGNORECASE
)
_RE_LINE_HEADING = re.compile(
    r"^\s*(?a:Licens(?:e|ing))(?:\s+\w+)*\s*$", re.MULTILINE | re.IGNORECASE
)

# License mention patterns: "licensed under the MIT License",
# "released under Apache License, Version 2.0", etc.
# `\s+` (not `[ \t]+`) intentionally spans newlines so "licensed \nunder" matches.
# Not "unlicensed under"; "relicensed" and "redistributed" are grants too.
# Capture stops at end-of-line, opening paren, or sentence-terminating punctuation.
_RE_LICENSE_MENTION = re.compile(
    r"(?<!un)(?a:licens(?:ed?|ing)|released?|distributed?)\s+under"
    r"(?:\s+the)?(?:\s+(?a:project'?s?))?"
    r"\s+([^\n;(]{2,100})",
    re.IGNORECASE,
)
# What is cut from a mentioned name: "project's", a trailing "License".
_RE_PROJECT_WORD = re.compile(r"\b(?a:project'?s?)\s+", re.IGNORECASE)
_RE_LICENSE_TAIL = re.compile(r"\s+(?a:Licen[sc]e[s]?)\s*$", re.IGNORECASE)
# "GPL License version 3.0 or any version later" is GPL-3.0-or-later.
_RE_GPL_NAME = re.compile(
    r"\b(GPL|LGPL|AGPL)\s+(?:(?a:License)\s+)?(?:(?a:version)\s+)?"
    r"v?(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def under_headings(db: LicenseDatabase, text: str) -> list[LicenseDetails]:
    """Detect license headings and extract the license name from nearby lines."""
    found: list[LicenseDetails] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _is_heading(line):
            search_lines = lines[i + 1 : min(i + 6, len(lines))]
            details = _license_in_lines(db, search_lines)
            if details:
                found.append(details)
    return found


def _license_in_lines(db: LicenseDatabase, lines: list[str]) -> LicenseDetails | None:
    """Try to identify a license from a block of lines near a heading."""
    cleaned = [line.strip() for line in lines]

    def _try(text: str, before: str) -> LicenseDetails | None:
        # Skip decorative separator lines (all "=", "-", "*", "#", or space)
        if not text or re.match(r"^[=\-*#\s]+$", text):
            return None
        if denied(before, len(before)):  # "It is not under the" / "MIT License"
            return None
        # 1. Direct lookup + name variants (the first variant is the
        # text as it is).
        details = _look_up(db, text)
        if details:
            return details
        # 2. Extract "under X License" mention from the line
        mention = _mentioned_name(text)
        if mention:
            return _look_up(db, mention)
        return None

    for i, line in enumerate(cleaned):
        result = _try(line, _before(cleaned, i))
        if result:
            return result

    # Also try adjacent-line pairs (handles wrapped "licensed \\nunder" sentences)
    for i in range(len(cleaned) - 1):
        joined = cleaned[i] + " " + cleaned[i + 1]
        result = _try(joined, _before(cleaned, i))
        if result:
            return result

    return None


def _before(lines: list[str], at: int) -> str:
    """The lines before line *at*: a sentence may run on into it."""
    return "".join(f"{line}\n" for line in lines[:at])


def _grants(text: str) -> Iterator[re.Match[str]]:
    """Each mention of a licence in *text* that it does not deny, nor ask
    about in brackets (``MIT (?)``). One it denies may run on into the next
    sentence, which is read again."""
    at = 0
    while found := _RE_LICENSE_MENTION.search(text, at):
        if denied(text, found.start()):
            at = found.start() + 1
            continue
        at = found.end()
        if not questioned(text, at):
            yield found


def _mentioned_name(text: str) -> str | None:
    """Extract and clean a license name/ID from 'under the X License' pattern."""
    m = next(_grants(text), None)
    if not m:
        return None
    # Truncate at sentence boundary then clean
    candidate = re.split(r"\.\s", m.group(1), maxsplit=1)[0].strip().rstrip(".,; ")
    candidate = _RE_PROJECT_WORD.sub("", candidate)
    candidate = _RE_LICENSE_TAIL.sub("", candidate)
    return candidate.strip() if candidate.strip() else None


def _look_up(db: LicenseDatabase, name: str) -> LicenseDetails | None:
    """Try multiple name/ID variants to resolve a license mention."""
    for candidate in _name_variants(name):
        details = db.get_license_details(candidate) or db.get_license_by_name(candidate)
        if details:
            return details
    return None


def _name_variants(name: str) -> list[str]:
    """Generate lookup variants for a captured license name/ID."""
    variants = [name, name + " License", name + " Licence"]
    # "The FreeBSD Documentation License" → "FreeBSD Documentation License"
    if name.lower().startswith("the "):
        rest = name[4:]
        variants += [rest, rest + " License"]
        if rest.lower().endswith(" license"):
            variants.append(rest[:-8].strip())
    no_version_word = _RE_VERSION_WORD.sub(" ", name).strip()
    if no_version_word != name:
        variants += [no_version_word, no_version_word + " License"]
    # "Mozilla Public License v2.0" → "Mozilla Public License 2.0"
    stripped_v = re.sub(r"\bv(\d)", r"\1", name, flags=re.IGNORECASE)
    if stripped_v != name:
        variants += [stripped_v, stripped_v + " License"]
        no_v_no_ver = _RE_VERSION_WORD.sub(" ", stripped_v).strip()
        if no_v_no_ver != stripped_v:
            variants += [no_v_no_ver, no_v_no_ver + " License"]
    # "MIT License" → also try bare "MIT"
    if name.lower().endswith(" license"):
        variants.append(name[:-8].strip())
    # "GPL License version 3.0 or any version later" → "GPL-3.0-or-later"
    gpl_m = _RE_GPL_NAME.search(name)
    if gpl_m and not denied(name, gpl_m.start()):
        family = gpl_m.group(1).upper()
        ver = gpl_m.group(2)
        if "." not in ver:
            ver += ".0"
        or_later = bool(
            re.search(
                r"(?<![^\W\d_])or\s+(?:\w+\s+){0,2}(?:later|newer)\b",
                name,
                re.IGNORECASE,
            )
        )
        gpl_id = f"{family}-{ver}-{'or-later' if or_later else 'only'}"
        variants.append(gpl_id)
    return variants


def in_sentences(db: LicenseDatabase, text: str) -> list[LicenseDetails]:
    """Detect 'licensed under X License' style mentions in plain text.

    Joins soft-wrapped lines (single \\n → space) first so "licensed \\nunder"
    and "Mozilla\\nPublic License" are treated as one phrase.
    """
    # Soft line-join: replace single newlines (not paragraph breaks) with a space
    joined = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    found: list[LicenseDetails] = []
    seen: set[str] = set()
    for m in _grants(joined):
        # Truncate at sentence boundary (". " ends the license name phrase)
        raw = re.split(r"\.\s", m.group(1), maxsplit=1)[0].strip().rstrip(".,; ")
        raw = _RE_PROJECT_WORD.sub("", raw)
        # Try with and without trailing "License" word
        core = _RE_LICENSE_TAIL.sub("", raw).strip()
        details = _look_up(db, core) or _look_up(db, raw)
        if details and details["license_id"] not in seen:
            found.append(details)
            seen.add(details["license_id"])
    return found


def _is_heading(line: str) -> bool:
    """Whether *line* is a licence heading."""
    return bool(_RE_MD_HEADING.match(line) or _RE_LINE_HEADING.match(line))


def on_first_line(db: LicenseDatabase, text: str) -> LicenseDetails | None:
    """Check if the first non-empty line is a known license ID or name."""
    for line in text.splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue
        # Its first variant is the line as it is: a direct lookup too.
        details = _look_up(db, clean_line)
        if details:
            return details
        break
    return None
