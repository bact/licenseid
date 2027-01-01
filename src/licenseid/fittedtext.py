# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A List text without the optional parts that one input leaves out.

A copy may leave out each optional part of a licence on its own (SPDX
matching guidelines B.3.4). The whole text holds them all and the core
(``licenseid.coretext``) none, so a copy that keeps one and leaves out
another fits neither: CC-BY-NC-ND-4.0 without the notice of Creative Commons
at its end, but with the one at its start, read as CC-BY-ND-4.0. Such a copy
is compared with the text less the parts it lacks as well.

Only a part whose words the input does not hold is left out: no term of the
licence, and no part that the input has in other words. An input that holds
every part, or none, needs no text of its own here.
"""

from collections.abc import Container
from typing import Final

from licenseid.textcorpus import CodedText, RunChars, Span, VarRegion, critical_counts
from licenseid.textgrams import split_words

#: Words per n-gram of a part looked up in the input.
N_GRAM: Final = 5
#: A shorter part stays. It is most often a title, and another title in its
#: place names another licence (NBPL-1.0 has the terms of OLDAP-1.1). Parts of
#: the List that are a title alone have 8 to 22 words, nearly all under 17.
MIN_PART_WORDS: Final = 20
#: The input holds a part when it holds this share of its n-grams.
HELD_SHARE: Final = 0.5


def grams_of(codes: str) -> set[str]:
    """The distinct n-grams of *codes*."""
    return {codes[at : at + N_GRAM] for at in range(len(codes) - N_GRAM + 1)}


def parts_left_out(coded: CodedText, held: Container[str]) -> list[Span]:
    """The optional parts of *coded* that an input whose n-grams are *held*
    lacks; none when it lacks all of them, as the core is the text then."""
    parts = [s for s in coded.optional or () if s[1] - s[0] >= MIN_PART_WORDS]
    absent = []
    for start, end in parts:
        grams = grams_of(coded.codes[start:end])
        if sum(gram in held for gram in grams) < HELD_SHARE * len(grams):
            absent.append((start, end))
    return absent if len(absent) < len(coded.optional or ()) else []


def without_parts(coded: CodedText, parts: list[Span]) -> CodedText | None:
    """*coded* without the token ranges *parts* (sorted, apart); None when
    nothing is left."""
    kept: list[Span] = []
    at = 0
    for start, end in [*parts, (len(coded.codes), len(coded.codes))]:
        if start > at:
            kept.append((at, start))
        at = end
    if not kept:
        return None
    chars = RunChars(coded.text)
    pieces = [slice(*chars.bounds(*run)) for run in kept]
    text = " ".join(coded.text[piece] for piece in pieces)
    regions: list[VarRegion] = []
    shift = 0
    for index, (start, end) in enumerate(kept):
        shift += start - (kept[index - 1][1] if index else 0)
        regions += [
            VarRegion(region.start - shift, region.end - shift, region.pattern)
            for region in coded.regions
            if start <= region.start and region.end <= end
        ]
    return CodedText(
        row_id=coded.row_id,
        is_core=False,
        text=text,
        codes="".join(coded.codes[start:end] for start, end in kept),
        critical=critical_counts(split_words(text)),
        regions=tuple(regions),
        is_fitted=True,
    )


def fitted_text(coded: CodedText, held: Container[str]) -> CodedText | None:
    """*coded* as an input whose n-grams are *held* would hold it: without
    the optional parts it lacks; None where that is the whole text or the
    core."""
    absent = parts_left_out(coded, held)
    return without_parts(coded, absent) if absent else None
