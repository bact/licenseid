# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The per-call state of ``LicenseDetector.detect()``: built once from the
input and its file name, read by every tier."""

from dataclasses import dataclass

from licenseid.classify import is_pure_license_text, names_a_licence_file
from licenseid.gplheaders import header_grants
from licenseid.grantsubject import grants, onlys
from licenseid.manifest import extension, license_value_groups
from licenseid.normalize import normalize_text
from licenseid.types import DetectOptions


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
    """Phase 2 (cont.): classify content, by its file name too (a
    ``LICENSE`` file is a licence text, an extension names a manifest), and
    build the immutable per-call state shared by the remaining tiers."""
    norm_input = normalize_text(target_text)
    return MatchContext(
        target_text=target_text,
        file_path=file_path,
        request=options,
        is_pure=_is_pure(file_path, target_text),
        norm_input=norm_input,
        word_count=len(norm_input.split()),
        manifest=license_value_groups(target_text, extension(file_path)),
    )


def _is_pure(file_path: str | None, text: str) -> bool:
    """Whether *text* is read as a whole licence text: by its content, or by
    a licence file's name (``LICENSE``, ``COPYING``) where the text states no
    grant of its own. A ``LICENSE`` file that holds a GNU notice ("version
    3", "or (at your option) any later version", "v1.0 only") is a notice:
    read as a licence text, its grant and "only" would go unread (roadmap
    item 78). Content first, so a full licence text, whose appendix shows a
    sample notice, is never read for one."""
    if is_pure_license_text(None, text):
        return True
    if not names_a_licence_file(file_path):
        return False
    return not (grants(text) or onlys(text) or any(header_grants(text)))
