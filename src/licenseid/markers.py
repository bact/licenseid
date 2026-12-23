# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Logic for detecting explicit license markers and headings in text."""

import re
from collections.abc import Iterator
from functools import partial
from typing import cast

from licenseid.bsdclauses import bsd_clause_id
from licenseid.candidates import (
    FIELD_LICENSES_KEPT,
    FIELD_VALUES_READ,
    first_distinct,
    first_per_license,
    found_by,
)
from licenseid.database import LicenseDatabase
from licenseid.dropguard import without_name_tail
from licenseid.errors import one_line
from licenseid.exprflags import (
    declared_flags,
    judged_details,
    judged_flags,
    with_judged_flags,
)
from licenseid.exprtokens import PLAIN_SPACES, cut_inside_word
from licenseid.gplheaders import (
    HeaderGrant,
    has_font_exception,
    licence_grants,
    sole_grant,
)
from licenseid.grantchain import chain_read
from licenseid.hiddenchars import space_out_hidden, strip_hidden
from licenseid.identifiers import (
    leading_expression,
    names_only_listed,
    qualify_trailing_grant,
    read_leading,
)
from licenseid.idnormalize import normalize_identifier
from licenseid.looseid import drops_words, mark_guessed, read_inexactly
from licenseid.manifest import extension, license_value_groups
from licenseid.mplheaders import MplNotice, mpl_notice
from licenseid.resolveslash import slash_expression
from licenseid.resolveurl import urls_as_ids
from licenseid.ruleread import declared_values, hidden_cut, tag_inexact
from licenseid.textinput import has_lone_surrogate
from licenseid.types import CandidateMatch, LicenseDetails, LicenseFlags
from licenseid.variants import notice_id as variant_notice_id
from licenseid.variants import only_by_name, qualify_trailing_only, read_from
from licenseid.warning import warn


def _cut_by_non_ascii(value: str) -> bool:
    """Whether *value* was refused for an ID cut at a non-ASCII letter."""
    expression, end = read_leading(value)
    return not expression and not value.isascii() and cut_inside_word(value, end)


def notice_id(grant: HeaderGrant, text: str) -> str:
    """The ID the *grant* of a GNU notice in *text* answers: an "-only" one
    as ``variants.notice_id`` reads it."""
    return (
        grant.license_id
        if grant.or_later
        else variant_notice_id(grant.license_id, text)
    )


def _header_score(grant: HeaderGrant) -> float:
    """The score of a GNU header's candidate: an "or later" grant is surer.
    An "-only" one answers only where a grant sentence ties the name to its
    version and no other words may grant more; else the reader paired a
    GNU name with a version near it, under the bar (roadmap item 89). A
    grant of a "dual licensed" input is doubted: under the bar too (item
    88); one whose sentence offers a choice gives no answer at all
    (``detector``, ``gplheaders.leaves_no_answer``)."""
    if grant.doubted:
        return 0.88
    if grant.or_later:
        return 0.92
    return 0.90 if grant.granted and not grant.doubted else 0.88


class MarkerDetector:
    """
    Detector for license markers like SPDX-License-Identifier,
    License metadata fields, and headings.
    """

    # SPDX-License-Identifier tag. Its value is the rest of the line ("[ \t]",
    # never "\s", so a tag cannot reach across a line break), up to the next
    # tag on it (_spdx_tag_values); identifiers.leading_expression decides
    # where the expression in it ends.
    # Every keyword here ignores case in ASCII only: re.ASCII where the
    # pattern has no \s or \w, "(?a:" around the word where it has (white
    # space and words stay Unicode's). Python's IGNORECASE alone folds
    # "\u0130", "\u0131", "\u017f" and the Kelvin sign into "i", "s", "k".
    _RE_SPDX = re.compile(
        r"SPDX-License-Identifier[ \t]*[:=][ \t]*['\"]?", re.IGNORECASE | re.ASCII
    )
    _RE_LINE_BREAK = re.compile(r"[\r\n]")

    # "Apache License, Version 2.0" → "Apache License 2.0". A run of white
    # space is tried from its first character only: ",?\s*Version" retries
    # it from every one and is quadratic (3 s at 40,000 spaces).
    _RE_VERSION_WORD = re.compile(
        r"(?:,\s*|(?<![\s,])\s+)?(?a:Version)\s+", re.IGNORECASE
    )

    # Include + to handle SPDX-legacy notation like GPL-2.0+
    # Use [ \t]* (not \s*) to prevent matching across line breaks.
    _RE_LICENSE_FIELD = re.compile(
        r"license[ \t]*[:=][ \t]*['\"]?([a-zA-Z0-9.+, \t-]+)['\"]?",
        re.IGNORECASE | re.ASCII,
    )

    # The key of a licence field in any spelling, for a reader that makes no
    # candidate (:meth:`field_values`): "Licence:", the "License-Expression:"
    # of a package's metadata, a quoted key of JSON, the key a word of its own
    # (no "sublicense:"). A run of "=" is a rule under a heading, no
    # separator. _RE_LICENSE_FIELD, whose values become
    # candidates, stays as narrow as it was.
    _RE_FIELD_KEY = re.compile(
        r"\blicen[sc]e(?:-expression)?['\"]?[ \t]*(?::|=(?!=))[ \t]*",
        re.IGNORECASE | re.ASCII,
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
    # Capture stops at end-of-line, opening paren, or sentence-terminating punctuation.
    _RE_LICENSE_MENTION = re.compile(
        r"(?a:licens(?:ed?|ing)|released?|distributed?)\s+under"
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

    def __init__(self, db: LicenseDatabase):
        self.db = db

    def detect(
        self,
        text: str,
        file_path: str | None = None,
        manifest: list[list[str]] | None = None,
    ) -> list[CandidateMatch]:
        """Detect license markers in the given text, deduplicating by
        license_id. *manifest* is license_value_groups() of the text, if the
        caller has it already."""
        if manifest is None:
            manifest = license_value_groups(text, extension(file_path))
        result = first_per_license(
            self._structured_candidates(manifest),
            # A manifest's own license field is read whole, above; the loose
            # field reader would read it again, and in part: the MIT of
            # "MIT/Apache-2.0".
            self._detect_explicit_identifiers(text, read_fields=not any(manifest)),
            *self._detect_notices(text),
            self._detect_bsd_headers(text),
            self._detect_headings(text),
            self._detect_license_mentions(text),
            self._detect_first_line(text),
        )

        # A license value's candidate has no search text yet: a bundle can
        # repeat one license in thousands of tags, and only the kept one
        # needs it.
        for c in result:
            if not c["search_text"]:
                c["search_text"] = self.db.get_search_text(c["license_id"])
        return result

    def detect_declared(
        self, text: str, manifest: list[list[str]]
    ) -> list[CandidateMatch]:
        """What *text* declares: a manifest's license field, from its
        license_value_groups() *manifest*, and its SPDX-License-Identifier
        tags. One candidate per license, each certain (score 1.0). Cheap
        enough to run on every input, however short: a small package.json or
        a header line is still a declaration. The loose License: reader stays
        out; it reads prose."""
        return first_per_license(
            self._structured_candidates(manifest),
            self._detect_explicit_identifiers(text, read_fields=False),
        )

    def detect_short(
        self, text: str, manifest: list[list[str]]
    ) -> list[CandidateMatch]:
        """What a short *text* declares (:meth:`detect_declared`) and, if it
        is one GNU notice and nothing else (``gplheaders.sole_grant``), its
        grant: "Licensed under the GNU Lesser General Public License v2.1"
        grants a licence as a whole header does."""
        notice: list[CandidateMatch] = []
        grant = sole_grant(text)
        candidate = grant and self._notice_candidate(grant, text)
        if candidate:
            notice.append(candidate)
        return first_per_license(self.detect_declared(text, manifest), notice)

    def _structured_candidates(self, groups: list[list[str]]) -> list[CandidateMatch]:
        """The first value of each format that resolves, one candidate per
        license; none if a value is of two lines (``ruleread.declared_values``)."""
        if not declared_values(self.db, groups):
            return []
        return first_per_license(*(self._first_resolved(group) for group in groups))

    def _first_resolved(self, values: list[str]) -> list[CandidateMatch]:
        """The candidates of the first manifest value that resolves. A field
        is machine-readable and deliberate, as an SPDX tag is, so it scores
        1.0."""
        for value in values:
            resolved = self.resolve_license_value(value, 1.0, whole=True)
            if resolved:
                return found_by("field", hidden_cut(value, resolved))
        return []

    def resolve_license_value(
        self, val: str, score: float, *, whole: bool = False, resolved: bool = False
    ) -> list[CandidateMatch]:
        """Resolve a license string (ID, name, or SPDX URL) to candidates.

        With *whole*, the expression must be the entire value, as in a
        manifest field, which holds nothing else: "MIT/Apache-2.0" there is
        not MIT with trailing prose, and answering MIT would drop a license.
        With *resolved*, *val* is an expression ``resolve()`` gave, so no
        rewrite rule is asked again whether it read it (``tag_inexact``)."""
        if has_lone_surrogate(val):  # SQLite cannot bind it; resolve() refuses it
            return []
        # As resolve() reads a value: hidden characters, then white space.
        val = space_out_hidden(strip_hidden(val)[0]).translate(PLAIN_SPACES)
        if whole:  # "MIT/Apache-2.0" is "MIT OR Apache-2.0" (resolveslash)
            val = slash_expression(val.strip(), self.db) or val
        # Each word that is a licence URL becomes the ID it names.
        val = urls_as_ids(self.db, val)
        # A value runs to the end of its line and can trail off into prose, so
        # only the expression it starts with is normalised: normalising the
        # whole line would let disambiguate_deprecated_id read an ID out of
        # the prose. The name lookup still sees the whole value ("BSD 3-Clause"
        # is a name, not an expression).
        leading = leading_expression(val)
        granted = qualify_trailing_grant(leading, val)
        expression = qualify_trailing_only(granted, val)
        # Words the reading would drop: refused in a field, which holds
        # nothing else, and after a "+" they contradict (looseid).
        refused = drops_words(leading, expression, val, whole=whole, db=self.db)
        lic_id = normalize_identifier(expression, self.db)
        # The name comes first: the expression can be a prefix of the value,
        # and "MIT No Attribution" is MIT-0, not MIT.
        named = self.db.get_license_by_name(without_name_tail(val))
        guessed = False
        if named and not named["is_deprecated"]:
            return read_from([self._candidate_without_text(named, score)], val)
        if named:
            # A deprecated ID keeps the name of the ID that replaced it.
            lic_id, guessed = only_by_name(
                named, normalize_identifier(named["license_id"], self.db)
            )
        elif refused or not leading:  # what follows a grant (grantchain)
            read = partial(self.resolve_license_value, score=score, resolved=True)
            return [] if whole else chain_read(self.db, leading, granted, val, read)
        found = self._candidates_of(lic_id, score)
        inexact = read_inexactly(self.db, expression, found, guessed)
        if inexact:  # a decided variant or an ambiguous "+": not exact
            if inexact == "decided":
                mark_guessed(found[0], expression)
            found[0]["decided"] = True
        elif found and tag_inexact(
            self.db, granted, expression, resolved=resolved, raw=val if whole else None
        ):
            found[0]["decided"] = True
        # Only words the readers took are stated, as for the argument
        return read_from(found, val if named or expression != leading else leading)

    def _candidates_of(self, lic_id: str, score: float) -> list[CandidateMatch]:
        """The candidate of the ID or expression *lic_id*: a row's, else one
        built for an expression of listed IDs, else none."""
        details = judged_details(self.db, lic_id) if lic_id else None
        if details:
            return [self._candidate_without_text(details, score)]
        if lic_id and names_only_listed(lic_id, self.db):
            # A word that is no listed ID (a typo, "later", the "Apache" of
            # "Apache 2.0") is no operand: it builds no candidate.
            return self._synthetic_candidate(lic_id, score)
        return []

    def license_flags(self, lic_id: str) -> LicenseFlags:
        """The SPDX, OSI and FSF flags of a license ID or expression: a
        database row's own, else those of the expression
        (``exprflags.judged_flags``); for anything else, not on the List and not
        judged (None), never a false "no"."""
        details = judged_details(self.db, lic_id)
        if details:
            return {
                "is_spdx": bool(details["is_spdx"]),
                "is_osi_approved": bool(details["is_osi_approved"]),
                "is_fsf_libre": bool(details["is_fsf_libre"]),
            }
        flags = judged_flags(lic_id, self.db)
        return flags or {
            "is_spdx": False,
            "is_osi_approved": None,
            "is_fsf_libre": None,
        }

    def _synthetic_candidate(self, lic_id: str, score: float) -> list[CandidateMatch]:
        """Build a candidate for an ID that is not in the DB, if its flags
        say it is evidence of a license (``exprflags.declared_flags``). Used for
        every source of an expression (SPDX tag, JSON, TOML, INI, and an
        explicit ``license_id``), so they all decide alike."""
        flags = declared_flags(lic_id, self.db)
        if flags is None:
            return []
        return [
            {
                "license_id": lic_id,
                "search_text": "",
                "score": score,
                "word_count": 0,
                "is_high_usage": False,
                "pop_score": 0,
                "is_spdx": flags["is_spdx"],
                "is_osi_approved": flags["is_osi_approved"],
                "is_fsf_libre": flags["is_fsf_libre"],
            }
        ]

    def _spdx_tag_values(self, text: str) -> list[str]:
        """The value of each SPDX-License-Identifier tag in *text*.

        A value ends at its line break or at the next tag, whichever comes
        first. The rest of the line would do for one tag, but on a minified
        line with thousands of tags every value would then be the whole line.
        """
        return [text[tag.end() : end] for tag, end in self._spdx_tags(text)]

    def without_spdx_tags(self, text: str) -> str:
        """*text* with each SPDX-License-Identifier tag and its value cut out:
        what is left to match by name once the tags have been read."""
        parts: list[str] = []
        start = 0
        for tag, end in self._spdx_tags(text):
            parts.append(text[start : tag.start()])
            start = end
        parts.append(text[start:])
        return "".join(parts)

    def _spdx_tags(self, text: str) -> list[tuple[re.Match[str], int]]:
        """Each SPDX-License-Identifier tag in *text*, with where its value
        ends (see _spdx_tag_values)."""
        tags = list(self._RE_SPDX.finditer(text))
        ends = [tag.start() for tag in tags[1:]] + [len(text)]
        spans = []
        for tag, end in zip(tags, ends):
            line_break = self._RE_LINE_BREAK.search(text, tag.end(), end)
            spans.append((tag, line_break.start() if line_break else end))
        return spans

    def _detect_explicit_identifiers(
        self, text: str, read_fields: bool = True
    ) -> list[CandidateMatch]:
        """Detect SPDX-License-Identifier tags and, if *read_fields*,
        License: metadata fields."""
        candidates: list[CandidateMatch] = []

        # 1. SPDX-License-Identifier
        # A bundle can repeat one tag thousands of times; one lookup does.
        for value in dict.fromkeys(self._spdx_tag_values(text)):
            if _cut_by_non_ascii(value):
                # Refused whole (no guess), but said: no match is not silence.
                warn("input", "invalid", one_line(value))
            found = hidden_cut(value, self.resolve_license_value(value, 1.0))
            candidates.extend(found_by("tag", found))

        # 2. License metadata field (e.g. in package.json / pyproject.toml)
        matches = self._RE_LICENSE_FIELD.finditer(text) if read_fields else ()
        kept: set[str] = set()
        for value in first_distinct(matches, FIELD_VALUES_READ):
            val = normalize_identifier(value, self.db)
            if not val:
                continue
            details = self.db.get_license_details(val) or self.db.get_license_by_name(
                val
            )
            if details:
                candidates.append(self.to_candidate(details, 0.95))
                kept.add(details["license_id"])
                if len(kept) >= FIELD_LICENSES_KEPT:
                    break
            # No fallback for a value that names no license: such a field can
            # be incidental ("ISC License: Copyright" captures "Copyright"),
            # and a candidate of it would be a phantom ID at a high score.

        return candidates

    def field_values(self, text: str) -> Iterator[tuple[str, str]]:
        """Each licence field of *text* (``License: MIT``, ``Licence = ...``,
        ``"license": "..."``): the field, from its key to the end of its
        value, and the value alone. A value is the rest of its line, up to
        the next field on it (as a tag's, :meth:`_spdx_tags`), not yet read:
        ``resolve()`` is its reader. The first ``FIELD_VALUES_READ`` distinct
        values, as for the fields that become candidates."""
        seen: set[str] = set()
        keys = self._RE_FIELD_KEY.finditer(text)
        key = next(keys, None)
        while key is not None and len(seen) < FIELD_VALUES_READ:
            following = next(keys, None)
            end = len(text) if following is None else following.start()
            line_break = self._RE_LINE_BREAK.search(text, key.end(), end)
            end = line_break.start() if line_break else end
            value = text[key.end() : end].strip()
            if value not in seen:
                seen.add(value)
                yield text[key.start() : end], value
            key = following

    def _build_font_exception_candidate(
        self, grant: HeaderGrant, text: str
    ) -> CandidateMatch | None:
        """Build a '... WITH Font-exception-2.0' candidate when the *grant*
        is of the GPL and *text* holds the font exception, DB-backed if
        available, otherwise a synthetic candidate. Returns None when the
        exception doesn't apply."""
        if grant.family != "GPL" or not has_font_exception(text):
            return None

        license_id = grant.license_id
        font_id = f"{notice_id(grant, text)} WITH Font-exception-2.0"
        score = _header_score(grant)
        font_details = self.db.get_license_details(font_id)
        if font_details:
            return self.to_candidate(font_details, score)

        # WITH expression not in DB — synthetic candidate; the marker floor in
        # similarity.calculate_final_score ranks it above plain GPL (no marker boost).
        # A version the List does not have ("version 4") is no licence.
        base_details = self.db.get_license_details(license_id)
        if base_details is None:
            return None
        candidate: CandidateMatch = {
            "license_id": font_id,
            "search_text": self.db.get_search_text(license_id),
            "score": score,
            "word_count": base_details.get("word_count", 0),
            "is_high_usage": False,
            "pop_score": 0,
        }
        # A WITH takes the flags of its licence (licenseid.exprflags).
        candidate.update(cast(CandidateMatch, self.license_flags(font_id)))
        return candidate

    def _detect_gpl_headers(self, text: str) -> list[CandidateMatch]:
        """Detect GPL/LGPL/AGPL standard copyright notice headers
        (:func:`licenseid.gplheaders.licence_grants`), one candidate a
        licence."""
        candidates: list[CandidateMatch] = []
        for grant in licence_grants(text):
            font_candidate = self._build_font_exception_candidate(grant, text)
            if font_candidate is not None:
                candidates.append(font_candidate)
                continue
            candidate = self._notice_candidate(grant, text)
            if candidate is not None:
                candidates.append(candidate)
        return candidates

    def _notice_candidate(self, grant: HeaderGrant, text: str) -> CandidateMatch | None:
        """The candidate of the *grant* of a GNU notice in *text*, by the ID
        :func:`notice_id` gives; a bare deprecated ID, which has no text,
        reads its ``-only`` twin's."""
        details = self.db.get_license_details(grant.license_id)
        if details is None:
            return None
        score = _header_score(grant)
        answer = notice_id(grant, text)
        shown = answer != grant.license_id and self.db.get_license_details(answer)
        if not shown:
            return self.to_candidate(details, score)
        candidate = self.to_candidate(shown, score)
        candidate["search_text"] = self.db.get_search_text(grant.license_id)
        return candidate

    def _detect_notices(self, text: str) -> list[list[CandidateMatch]]:
        """The GNU and MPL notices: an MPL notice with another licence beside
        it (a GNU notice, "Alternatively", "at your option") is half an
        answer, so neither answers."""
        mpl = mpl_notice(text)
        if mpl is None:
            return [self._detect_gpl_headers(text)]
        if mpl.shared:
            return []
        return [self._mpl_candidates(mpl)]

    def _mpl_candidates(self, notice: MplNotice) -> list[CandidateMatch]:
        """The candidate of an MPL notice alone: as sure as a GNU "or later"
        grant."""
        details = self.db.get_license_details(notice.license_id)
        return [self.to_candidate(details, 0.92)] if details else []

    def _detect_bsd_headers(self, text: str) -> list[CandidateMatch]:
        """Detect BSD-style licenses by their numbered conditions
        (`licenseid.bsdclauses.bsd_clause_id`).

        Score 0.95 (structural, high-confidence) so it triggers the marker
        floor even on is_pure files, overriding wrong candidates like
        BSD-2-Clause-Darwin whose text similarity may be higher.
        """
        lic_id = bsd_clause_id(text)
        details = self.db.get_license_details(lic_id) if lic_id else None
        return [self.to_candidate(details, 0.95)] if details else []

    def _detect_headings(self, text: str) -> list[CandidateMatch]:
        """Detect license headings and extract the license name from nearby lines."""
        candidates: list[CandidateMatch] = []
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if self._is_heading(line):
                search_lines = lines[i + 1 : min(i + 6, len(lines))]
                details = self._extract_license_from_lines(search_lines)
                if details:
                    candidates.append(self.to_candidate(details, 0.9))
        return candidates

    def _extract_license_from_lines(self, lines: list[str]) -> LicenseDetails | None:
        """Try to identify a license from a block of lines near a heading."""
        cleaned = [line.strip() for line in lines]

        def _try(text: str) -> LicenseDetails | None:
            # Skip decorative separator lines (all "=", "-", "*", "#", or space)
            if not text or re.match(r"^[=\-*#\s]+$", text):
                return None
            # 1. Direct lookup + name variants (the first variant is the
            # text as it is).
            details = self._try_license_lookup(text)
            if details:
                return details
            # 2. Extract "under X License" mention from the line
            mention = self._extract_mentioned_license(text)
            if mention:
                return self._try_license_lookup(mention)
            return None

        for line in cleaned:
            result = _try(line)
            if result:
                return result

        # Also try adjacent-line pairs (handles wrapped "licensed \\nunder" sentences)
        for i in range(len(cleaned) - 1):
            joined = cleaned[i] + " " + cleaned[i + 1]
            result = _try(joined)
            if result:
                return result

        return None

    def _extract_mentioned_license(self, text: str) -> str | None:
        """Extract and clean a license name/ID from 'under the X License' pattern."""
        m = self._RE_LICENSE_MENTION.search(text)
        if not m:
            return None
        # Truncate at sentence boundary then clean
        candidate = re.split(r"\.\s", m.group(1), maxsplit=1)[0].strip().rstrip(".,; ")
        candidate = self._RE_PROJECT_WORD.sub("", candidate)
        candidate = self._RE_LICENSE_TAIL.sub("", candidate)
        return candidate.strip() if candidate.strip() else None

    def _try_license_lookup(self, name: str) -> LicenseDetails | None:
        """Try multiple name/ID variants to resolve a license mention."""
        for candidate in self._name_variants(name):
            details = self.db.get_license_details(
                candidate
            ) or self.db.get_license_by_name(candidate)
            if details:
                return details
        return None

    def _name_variants(self, name: str) -> list[str]:
        """Generate lookup variants for a captured license name/ID."""
        variants = [name, name + " License", name + " Licence"]
        # "The FreeBSD Documentation License" → "FreeBSD Documentation License"
        if name.lower().startswith("the "):
            rest = name[4:]
            variants += [rest, rest + " License"]
            if rest.lower().endswith(" license"):
                variants.append(rest[:-8].strip())
        no_version_word = self._RE_VERSION_WORD.sub(" ", name).strip()
        if no_version_word != name:
            variants += [no_version_word, no_version_word + " License"]
        # "Mozilla Public License v2.0" → "Mozilla Public License 2.0"
        stripped_v = re.sub(r"\bv(\d)", r"\1", name, flags=re.IGNORECASE)
        if stripped_v != name:
            variants += [stripped_v, stripped_v + " License"]
            no_v_no_ver = self._RE_VERSION_WORD.sub(" ", stripped_v).strip()
            if no_v_no_ver != stripped_v:
                variants += [no_v_no_ver, no_v_no_ver + " License"]
        # "MIT License" → also try bare "MIT"
        if name.lower().endswith(" license"):
            variants.append(name[:-8].strip())
        # "GPL License version 3.0 or any version later" → "GPL-3.0-or-later"
        gpl_m = self._RE_GPL_NAME.search(name)
        if gpl_m:
            family = gpl_m.group(1).upper()
            ver = gpl_m.group(2)
            if "." not in ver:
                ver += ".0"
            or_later = bool(
                re.search(r"or\s+(?:\w+\s+){0,2}(?:later|newer)\b", name, re.IGNORECASE)
            )
            gpl_id = f"{family}-{ver}-{'or-later' if or_later else 'only'}"
            variants.append(gpl_id)
        return variants

    def _detect_license_mentions(self, text: str) -> list[CandidateMatch]:
        """Detect 'licensed under X License' style mentions in plain text.

        Joins soft-wrapped lines (single \\n → space) first so "licensed \\nunder"
        and "Mozilla\\nPublic License" are treated as one phrase.
        """
        # Soft line-join: replace single newlines (not paragraph breaks) with a space
        joined = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        candidates: list[CandidateMatch] = []
        seen: set[str] = set()
        for m in self._RE_LICENSE_MENTION.finditer(joined):
            # Truncate at sentence boundary (". " ends the license name phrase)
            raw = re.split(r"\.\s", m.group(1), maxsplit=1)[0].strip().rstrip(".,; ")
            raw = self._RE_PROJECT_WORD.sub("", raw)
            # Try with and without trailing "License" word
            core = self._RE_LICENSE_TAIL.sub("", raw).strip()
            details = self._try_license_lookup(core) or self._try_license_lookup(raw)
            if details and details["license_id"] not in seen:
                candidates.append(self.to_candidate(details, 0.92))
                seen.add(details["license_id"])
        return candidates

    def _is_heading(self, line: str) -> bool:
        """Whether *line* is a licence heading."""
        return bool(
            self._RE_MD_HEADING.match(line) or self._RE_LINE_HEADING.match(line)
        )

    def _detect_first_line(self, text: str) -> list[CandidateMatch]:
        """Check if the first non-empty line is a known license ID or name."""
        for line in text.splitlines():
            clean_line = line.strip()
            if not clean_line:
                continue
            # Its first variant is the line as it is: a direct lookup too.
            details = self._try_license_lookup(clean_line)
            if details:
                return [self.to_candidate(details, 0.85)]
            break
        return []

    def to_candidate(
        self, details: LicenseDetails, base_score: float
    ) -> CandidateMatch:
        """Convert LicenseDetails to CandidateMatch with search text from index."""
        details = with_judged_flags(details, self.db)
        candidate = self._candidate_without_text(details, base_score)
        candidate["search_text"] = self.db.get_search_text(details["license_id"])
        return candidate

    @staticmethod
    def _candidate_without_text(
        details: LicenseDetails, base_score: float
    ) -> CandidateMatch:
        """to_candidate without the search text, which detect() adds."""
        return {
            "license_id": details["license_id"],
            "search_text": "",
            "score": base_score,
            "is_spdx": details.get("is_spdx", False),
            "is_high_usage": details.get("is_high_usage", False),
            "is_osi_approved": details.get("is_osi_approved", False),
            "is_fsf_libre": details.get("is_fsf_libre", False),
            "pop_score": details.get("pop_score", 0),
            "word_count": details.get("word_count", 0),
        }
