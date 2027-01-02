# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The per-call state of ``LicenseDetector.detect()``: built once from the
input and its file name, read by every tier."""

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final

from licenseid.acceptedlicenses import without_accepted_licenses
from licenseid.classify import is_pure_license_text, names_a_licence_file
from licenseid.gplheaders import header_grants
from licenseid.grantsubject import grants, onlys
from licenseid.manifest import extension, license_value_groups
from licenseid.normalize import normalize_text
from licenseid.shorttext import SHORT_TEXT_WORDS
from licenseid.types import DetectOptions

# The headings of a GNU licence's own text (GPL, LGPL, AGPL, GFDL) that stand
# before any "or later" wording in it: its dated version line ("Version 2,
# June 1991"), "Preamble" (a copy may run it into one line), the start of the
# terms, the section on later versions, the "How to Apply" appendix. A copy
# cut to a part keeps the heading of that part. Capitals where a notice may
# use the words: "under the terms and conditions of the GNU GPL".
_RE_TERMS_HEADING: Final = re.compile(
    r"Version \d+(?:\.\d+)?,\s+(?:\d{1,2}\s+)?[A-Z][a-z]+\s+\d{4}"
    r"|\b(?:Preamble|PREAMBLE)\b|TERMS AND CONDITIONS|APPLICABILITY AND DEFINITIONS"
    r"|(?i:revised versions of this license|future revisions of this license"
    r"|how to apply these terms|how to use this license for your documents)"
)


@dataclass(frozen=True)
class MatchContext:
    """Immutable per-call state threaded through detect()'s tiers. Built
    once after file/text resolution; read-only afterward. Not part of
    the public API. marker_candidates/marker_boosts live outside this
    context as explicit parameters instead, since they're a tier's
    *output* (Tier 0.5's) rather than a fixed, request-scoped input."""

    target_text: str
    file_path: str | None
    request: DetectOptions
    is_pure: bool
    norm_input: str
    word_count: int
    manifest: list[list[str]]  # license_value_groups(): parsed once per call


def match_context(
    target_text: str, file_path: str | None, options: DetectOptions
) -> MatchContext:
    """Classify the content, by its file name too (a ``LICENSE`` file is a
    licence text, an extension names a manifest), and build the immutable
    per-call state the tiers share. The licences a project accepts in its
    dependencies are no text to match (``acceptedlicenses``); the input is as
    long with them as without."""
    suffix, licence_file = name_says(file_path)
    manifest = license_value_groups(target_text, suffix)
    norm_input = normalize_text(target_text)
    word_count = len(norm_input.split())
    if (kept := without_accepted_licenses(target_text)) != target_text:
        target_text, norm_input = kept, normalize_text(kept)
    return MatchContext(
        target_text=target_text,
        file_path=file_path,
        request=options,
        is_pure=_is_pure(licence_file, target_text),
        norm_input=norm_input,
        word_count=word_count,
        manifest=manifest,
    )


def without_tags(ctx: MatchContext, strip: Callable[[str], str]) -> MatchContext:
    """A short *ctx* without its SPDX-License-Identifier tags, which
    *strip* takes out (``MarkerDetector.without_spdx_tags``). Tier 0.5
    read them, so one left named no license, and is neither a name nor
    text to match: "SPDX-License-Identifier: LicenseRef-MIT+" is not MIT.
    A long input keeps them: its tags are a small part of its text."""
    if ctx.word_count >= SHORT_TEXT_WORDS:
        return ctx
    text = strip(ctx.target_text)
    if text == ctx.target_text:
        return ctx
    norm_input = normalize_text(text)
    return replace(
        ctx,
        target_text=text,
        norm_input=norm_input,
        word_count=len(norm_input.split()),
    )


def name_says(file_path: str | None) -> tuple[str, bool]:
    """All that the match of a text reads from its file's name: the
    extension, and whether it names a licence file. A kept answer is keyed by
    this (``licenseid.answercache``): a new use of the name joins it."""
    return extension(file_path), names_a_licence_file(file_path)


def _is_pure(licence_file: bool, text: str) -> bool:
    """Whether *text* is read as a whole licence text: by its content, or by
    a *licence_file*'s name (``LICENSE``, ``COPYING``) where the text states no
    grant of its own. A ``LICENSE`` file that holds a GNU notice ("version
    3", "or (at your option) any later version", "v1.0 only") is a notice:
    read as a licence text, its grant and "only" would go unread (roadmap
    item 78). Content first, so a full licence text, whose appendix shows a
    sample notice, is never read for one."""
    if is_pure_license_text(None, text):
        return True
    if not licence_file:
        return False
    head = _above_terms(text)
    return not (grants(head) or onlys(head) or any(header_grants(head)))


def _above_terms(text: str) -> str:
    """*text* above the first heading of a GNU licence's own text: its terms
    and the "How to Apply" appendix speak of "any later version" and show a
    sample notice, neither the file's grant. A notice stands above them. A
    copy the content check misses (Markdown, a lost section number) still
    has its headings."""
    found = _RE_TERMS_HEADING.search(text)
    return text[: found.start()] if found else text
