# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The per-call state of ``LicenseDetector.detect()``: built once from the
input and its file name, read by every tier."""

from dataclasses import dataclass

from licenseid.classify import is_pure_license_text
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
        is_pure=is_pure_license_text(file_path, target_text),
        norm_input=norm_input,
        word_count=len(norm_input.split()),
        manifest=license_value_groups(target_text, extension(file_path)),
    )
