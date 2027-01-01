# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
Aggregated license matching logic using hybrid search.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial

from typing_extensions import Unpack

from licenseid.addedclause import names_added_clause, with_clauses
from licenseid.answercache import AnswerCache, TextMatch
from licenseid.candidates import as_matches
from licenseid.choicematch import (
    choice_result,
    held_round_alternative,
    short_choice,
)
from licenseid.comparetypes import TextComparison
from licenseid.database import judged_database
from licenseid.datadir import get_default_db_path
from licenseid.dbcheck import check_database_ready, reject_blank_path, require_path
from licenseid.dbreads import own_fingerprints, snapshot, text_parts
from licenseid.detectrequest import PathInput, check_request, target_text_of
from licenseid.errors import invalid_id_error
from licenseid.exceptiontexts import with_exceptions
from licenseid.exprflags import set_flags
from licenseid.firsttext import Stated, settle_texts, with_floor
from licenseid.gplheaders import declares_a_choice, leaves_no_answer
from licenseid.identifiers import is_qualified_plus, is_simple_expression
from licenseid.idoptions import (
    free_text_hits,
    upgraded_options,
    word_for_word,
)
from licenseid.looseid import (
    decide_ids,
    disambiguate_whole,
    loose_with,
    mark_guessed,
)
from licenseid.markerfloor import doubt_floors, notice_beside_texts
from licenseid.markers import MarkerDetector
from licenseid.matchcontext import MatchContext, match_context, without_tags
from licenseid.namehits import refusal_answer
from licenseid.normalize import normalize_text
from licenseid.noticegrants import held_off_denied, held_to_notice, short_notice
from licenseid.onebuild import one_build
from licenseid.ranking import apply_version_suffix_tiebreaker, ranking_key, under_found
from licenseid.resolvefirst import as_resolved, match_of, too_short, unread_url
from licenseid.resolvereason import is_plus_refusal, no_text_answer, refuses_text_match
from licenseid.resolverinfo import list_info
from licenseid.resolvertypes import Resolution
from licenseid.resolveurl import urls_as_ids
from licenseid.result import public_result
from licenseid.retrieval import (
    add_free_text,
    get_candidates,
    name_filter,
    text_candidates,
)
from licenseid.ruleread import as_declared, asks_about, declared_values, detect_read
from licenseid.shorttext import (
    EXACT_MATCH_SCORE,
    SHORT_TEXT_WORDS,
    match_name_tier,
    match_version_key,
    read_id_match,
)
from licenseid.similarity import (
    boost_by_fingerprint,
    query_of,
    score_candidates,
    with_core,
)
from licenseid.textcandidates import TextCandidates
from licenseid.textcompare import compare_text
from licenseid.textnames import held_texts, input_texts, skipped, with_texts
from licenseid.types import (
    CandidateMatch,
    Detection,
    DetectOptions,
    InternalMatch,
    RawMatch,
    Variant,
)
from licenseid.variants import DEFAULT, read_as, read_from
from licenseid.variantsettle import settle_free_text
from licenseid.wordregion import WordRegions


class LicenseDetector:
    """The detection pipeline: the whole input through ``resolve()``, then
    markers (Tier 0.5), IDs and names (Tier 0), word-gram recall (Tier 1) and
    RapidFuzz ranking (Tier 2).

    *db_path* is the database to read (a str or an os.PathLike of one; None: the default
    path), *enable_popularity* the default of the option of that name of :meth:`detect`,
    *keep_answers* how many answers to keep for texts met again (0: none; see
    ``licenseid.answercache``). Raises licenseid.errors.DatabaseNotReadyError for a
    database that cannot be read (its docstring lists the conditions),
    :class:`TypeError` for a *db_path* or *keep_answers* of another type, and
    licenseid.errors.InvalidInputError for a blank *db_path* or a negative
    *keep_answers*."""

    def __init__(
        self,
        db_path: PathInput | None = None,
        *,
        enable_popularity: bool = False,
        keep_answers: int = 0,
    ):
        self._answers = AnswerCache(keep_answers)  # none for 0
        if db_path is not None:
            require_path(db_path, "db_path")
        else:
            db_path = get_default_db_path()
        reject_blank_path(db_path, "db_path")
        # The one verdict on the file, before the handle opens it (it must be
        # there, and a lookup never makes one).
        check_database_ready(db_path)
        self.db = judged_database(db_path)  # judged once, just above
        self.markers = MarkerDetector(self.db)
        self.enable_popularity = enable_popularity

    def _try_explicit_id_match(self, license_id: str) -> list[RawMatch]:
        """Resolve an explicit license_id argument to a match.

        A declaration names one license, so a compound expression, a license
        name and an SPDX URL are all a mistake to declare, not a value to
        resolve; a file's tag may still hold any of them. What is left goes
        through the resolver every other source of a license value uses, so
        an ID, a tag and a JSON field cannot answer differently.
        """
        if not license_id.strip():
            return []  # as for an empty license_id: nothing is declared
        if not is_simple_expression(license_id):
            raise invalid_id_error("license_id", license_id)
        # `--id` answers as the same argument does: an ID written loosely
        # ("GPL2"), then what only resolve() reads (the title ``CC0``).
        declared = (
            self._resolve_declared(license_id)
            or self._resolve_loose_with(license_id)
            or self._as_resolve_reads(license_id)
        )
        found = declared or self._with_flags(match_version_key(self.db, license_id))
        return as_declared(self.db, license_id, found)  # resolve()'s characters

    def _with_flags(self, matches: list[RawMatch]) -> list[RawMatch]:
        """*matches*, each given the flags of its expression if it has none
        (an ID hit that answers another ID, see shorttext)."""
        for match in matches:
            if "is_spdx" not in match:
                set_flags(match, self.markers.license_flags(match["license_id"]))
        return matches

    def _resolve_declared(self, val: str, *, resolved: bool = False) -> list[RawMatch]:
        """The answer to a declared license value: certain, or none."""
        found = self.markers.resolve_license_value(val, 1.0, resolved=resolved)
        return as_matches(found, method="id")

    def _resolve_loose_with(self, text: str) -> list[RawMatch]:
        """*text*, a license written loosely WITH an exception, answered as
        the expression of its ID (see looseid.loose_with); a decided variant
        is not exact, and is said once the expression resolves."""
        found = loose_with(self.db, text)
        if found is None:
            return []
        expression, loose = found
        declared = read_from(self._resolve_declared(expression), text)
        if declared and loose is not None:
            for match in declared:
                match["exact"] = False
                mark_guessed(match, text)
        return declared

    def _try_tier0_5_markers(
        self, ctx: MatchContext
    ) -> tuple[list[CandidateMatch], dict[str, float], list[RawMatch] | None]:
        """Tier 0.5: the markers of the input.

        What it declares for certain (score 1.0: an SPDX-License-Identifier
        tag, a manifest's licence field) is the final answer, the third
        element; a long file whose tags are of bundled parts has none. The
        other markers (name fields, headings, the first line) join the pool and
        lift their licence in the ranking. A short input (SHORT_TEXT_WORDS) is
        read only for what it declares and for a GNU notice it is alone (item
        47): Tier 0 handles the rest, and a small package.json or a header line
        would otherwise be matched by name, and wrongly."""
        if ctx.word_count >= SHORT_TEXT_WORDS:
            marker_candidates = self.markers.detect(
                ctx.target_text, file_path=ctx.file_path, manifest=ctx.manifest
            )
        else:
            marker_candidates = self.markers.detect_short(ctx.target_text, ctx.manifest)
        spdx_exact = [c for c in marker_candidates if c.get("score", 0) == 1.0]
        if spdx_exact:
            return marker_candidates, {}, as_matches(spdx_exact)
        if self.markers.tags_of_parts(ctx.target_text):
            # No answer: a name or a notice in it may be of a part as well.
            return marker_candidates, {}, []

        # The confidence of each licence a marker names, for the ranking.
        marker_boosts = {
            c["license_id"]: c.get("score", 0.0) for c in marker_candidates
        }
        return marker_candidates, marker_boosts, None

    def _try_tier0_short_text(
        self, ctx: MatchContext, read: Resolution | None = None
    ) -> list[RawMatch] | None:
        """Tier 0: Short-Text Shortcut (Names/IDs).

        Inputs under SHORT_TEXT_WORDS words (~200 chars) are likely bare IDs
        or short names: exact/fuzzy name matching answers them without Tiers
        1 and 2. A low threshold keeps ~50-word licence preambles away from
        the name matcher, which returns the generic parent of variant
        licences (MIT-STK, MIT-enna). A lone SPDX expression answers as
        license_id would. None (fall through to Tier 1) for inputs at or
        above the threshold, or below it with no confident match. *read* is
        what resolve() made of ``ctx.target_text`` in this call, if the
        caller has it: the value is not resolved a second time."""
        if ctx.word_count >= SHORT_TEXT_WORDS:  # matched whatever its "+" (C++)
            return None
        # What resolve() reads is the answer, whatever wraps it ("GPL-2.0+,",
        # a quoted field, a license written loosely WITH an exception).
        resolution = detect_read(self.db, ctx.target_text) if read is None else read
        if resolution["expression"] is not None:
            return self._answer_of(resolution)
        return self._short_text_refused(ctx, resolution["reason"])

    def _short_text_refused(
        self, ctx: MatchContext, reason: str | None
    ) -> list[RawMatch] | None:
        """Tier 0 for a short value resolve() refused, for *reason*. A "+"
        that is no operator gets no text match: normalize_text() drops it,
        so one would answer the licence round it, exact (item 44; from 10
        words on, Tier 1 matches the rest). A bare deprecated ID and its
        prose ("GPL-2.0 or later version") is read in the raw text, whose
        marks the readers judge. The rest is matched as ID or name unless
        normalize_text() would drop what it was refused for: a mark, an
        unpaired bracket, or a "+" ending a word (item 48), or a name hit
        that :mod:`licenseid.namehits` doubts (item 47)."""
        if is_plus_refusal(reason):
            return None
        disambiguated = disambiguate_whole(ctx.target_text, self.db)
        if disambiguated == "":
            return []  # resolve() refuses it ("GPL-2.0; or later"): no reading
        if disambiguated:
            match = read_from([read_id_match(disambiguated)], ctx.target_text)[0]
            set_flags(match, self.markers.license_flags(disambiguated))
            return [match]
        if refuses_text_match(reason, ctx.target_text):
            return no_text_answer(self.db, ctx.target_text, ctx.word_count)
        found, refused = match_name_tier(self.db, ctx.norm_input, ctx.target_text)
        # A rule or a question mark doubts a name hit that would have answered.
        if refused or asks_about(self.db, ctx.target_text, found):
            return refusal_answer(ctx.word_count)
        # A confident ID or name hit scores above 1; an expression has no flags.
        return self._with_flags(found) if found and found[0]["score"] > 1.0 else None

    def _try_manifest_value(self, ctx: MatchContext) -> list[RawMatch] | None:
        """Tier 0 on a manifest's license value that did not resolve as an ID,
        name or expression (Tier 0.5): "Apache 2.0" names Apache-2.0.

        A small manifest is not license text, so it is never matched by name
        as a whole (that answered Apache-1.0 for "Apache 2.0"): if it has no
        value, or its value names no license, there is no answer. A larger
        one goes on to Tiers 1 and 2.
        """
        if not ctx.manifest:
            return None  # no manifest
        for value in declared_values(self.db, ctx.manifest):  # as Tier 0.5 reads
            norm_value = normalize_text(value)
            result = self._try_tier0_short_text(
                replace(
                    ctx,
                    target_text=value,
                    norm_input=norm_value,
                    word_count=len(norm_value.split()),
                )
            )
            # Only an exact ID or name, or a declared reading ("GPL-2.0+,",
            # a name resolve() reads): "BSD" is a fuzzy match for 0BSD.
            if result and (
                result[0]["score"] >= EXACT_MATCH_SCORE
                or result[0]["method"] == "id"
                or result[0]["similarity"] is None  # resolve() read it
            ):
                # The field declares the exact hit, or the ID it names
                # loosely, so nothing is measured (as for a field Tier 0.5
                # resolved); a look-alike name after it was only found by
                # name.
                for match in result:
                    # (a reading by a rule is no exact one, but is the field's)
                    if (
                        match["exact"]
                        or match["method"] == "id"
                        or match["similarity"] is None
                    ):
                        match.update({"method": "field", "similarity": None})
                        read_from([match], value)  # a declared value
                return result
        return [] if ctx.word_count < SHORT_TEXT_WORDS else None

    def _run_tier1_and_tier2(
        self,
        ctx: MatchContext,
        marker_candidates: list[CandidateMatch],
        marker_boosts: dict[str, float],
    ) -> tuple[list[InternalMatch], TextCandidates]:
        """Tier 1 (Broad Recall) retrieval + augmentation, then Tier 2
        (Precision Ranking), and the whole-text search of the input, which
        every reader of ``TEXTS`` shares. Never short-circuits detect()."""
        # The postings, the ids and the coded texts in one transaction.
        with snapshot(self.db):
            texts = text_candidates(self.db, ctx.target_text, ctx.norm_input)
            found = get_candidates(self.db, ctx.request, ctx.target_text, texts)
            candidates = found.found

            # Merge the marker candidates, then the hinted ones, not already
            # among the gram candidates, also when there are none. A prose
            # marker is free text: exclude drops it as it drops a Tier 1
            # candidate (a declaration never gets here).
            add_free_text(self.db, ctx.request, candidates, marker_candidates)
            if candidates:  # no candidate, no result to search the texts for
                texts.prepare([c["license_id"] for c in candidates])

        # Pass marker boosts and purity context so ranking can weight signals
        # appropriately: small additive bonus for pure text (similarity leads),
        # confidence floor for mixed content (marker is primary signal).
        ranked = self._rank_candidates(
            candidates,
            texts,
            ctx.request,
            marker_boosts=marker_boosts,
            is_pure=ctx.is_pure,
        )
        if found.narrowed is not None:  # a runner-up nothing names: no result
            named = [c["license_id"] for c in marker_candidates]
            named += ctx.request.get("hint", [])
            ranked = under_found(
                ranked, found.narrowed.group, found.narrowed.runner_ups, named
            )
        return ranked, texts

    def detect(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
        **options: Unpack[DetectOptions],
    ) -> list[Detection]:
        """Identify license text and return ranked matches, each with the
        same keys (see licenseid.types.Detection).

        Give exactly one of text, license_id or file_path. The *options*
        (licenseid.types.DetectOptions) are checked for every input but act
        only where licence text is matched, so an input answered whole
        ignores them (except ``variant``, which reads every input):
        exclude, hint, only_spdx and only_common on the candidates of
        Tier 1, on the hinted ones and on a short text's name hits (exclude
        alone also on markers),
        enable_popularity on the Tier 2 scores. Raises
        :class:`TypeError` for a text or license_id that is no str, a
        file_path that is neither a str nor an os.PathLike of one, or an
        option of the wrong type (a flag that is no bool, an exclude or hint
        that is no list of str);
        licenseid.errors.InvalidInputError for none or two of the three, an
        unknown option, a text with a lone surrogate, a license_id that names
        no single license (an AND/OR expression, a license name, an SPDX URL,
        prose), or a file_path that is binary, missing or no readable file.
        An overlong licence ID, as license_id or in a text, is no match, not
        DatabaseNotReadyError, which means only that the database itself
        cannot be read."""
        # The one exit: every tier ranks on its raw score, and only here does
        # a result take its public form. One connection serves the call's
        # lookups, about five for each tag value, of one build (one_build).
        return self._answers.one_build(
            self.db,
            self._public,
            self._match_raw(
                text, license_id=license_id, file_path=file_path, **options
            ),
        )

    def _detect_file(
        self, text: str, file_path: str, variant: Variant = DEFAULT
    ) -> list[Detection]:
        """:meth:`detect` of a file its caller (the CLI) has read already:
        its *text*, with its name for what a name says (a ``LICENSE`` file is
        a licence text, an extension names a manifest), so that the file is
        not read twice nor its warnings given twice (roadmap item 78)."""
        check_request(text, None, None, {"variant": variant})
        target_text = target_text_of(text, None)  # a lone surrogate: refused
        options = DetectOptions(variant=variant)
        match = TextMatch(self._match_target, target_text, file_path, options)
        return one_build(self.db, self._public, match)

    def _public(self, raw: Sequence[RawMatch | InternalMatch]) -> list[Detection]:
        """The public form of *raw*, made inside a ``reading()`` block."""
        lists = [list_info(self.db, "database")]  # resolve()'s builder
        twins = {i: p.same_text for i, p in text_parts(self.db).items()}
        return [public_result(r, lists, twins) for r in raw]

    def _match_raw(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
        **options: Unpack[DetectOptions],
    ) -> Callable[[], Sequence[RawMatch | InternalMatch]]:
        """detect() before the public form, to be run: each tier's own
        records, read as the variant in force says. The input is checked
        and a file read here, once, so that a second run (``one_build``)
        matches the same text and gives its warnings once."""
        file_path = check_request(text, license_id, file_path, options)
        if license_id is not None:
            explicit = partial(self._try_explicit_id_match, license_id)
            return partial(read_as, options.get("variant", DEFAULT), explicit)
        target_text = target_text_of(text, file_path)
        read = (target_text, file_path, options, self.enable_popularity)
        return TextMatch(self._match_target, *read)

    def _match_target(
        self, target_text: str, file_path: str | None, options: DetectOptions
    ) -> Sequence[RawMatch | InternalMatch]:
        """:meth:`detect` of a text already read (*file_path* names it)."""
        if not target_text:
            return []
        # The whole input as one declared value first, so detect() and
        # resolve() answer it alike (resolvefirst).
        whole = detect_read(self.db, target_text)
        if unread_url(whole, target_text):  # a page is no text to match
            return []
        if whole["expression"] is not None:
            found: Sequence[RawMatch | InternalMatch] = self._answer_of(whole)
        else:
            context = match_context(target_text, file_path, options)
            found = self._match_text(context, whole)
        return with_exceptions(self.db, target_text, with_clauses(target_text, found))

    def _as_resolve_reads(self, value: str) -> list[RawMatch]:
        """*value* as resolve() reads it, or nothing if it refuses it."""
        resolution = detect_read(self.db, value)
        return self._answer_of(resolution) if resolution["expression"] else []

    def _answer_of(self, resolution: Resolution) -> list[RawMatch]:
        """The results of *resolution*'s expression, made what the resolution
        says (resolvefirst)."""
        expression = resolution["expression"] or ""
        text = urls_as_ids(self.db, resolution["input"])  # as a tag's value is
        found = read_from(self._resolve_declared(expression, resolved=True), text)
        if not found:  # no marker reader takes it: "MIT WITH AdditionRef-x"
            decided = decide_ids(self.db, expression)
            found = [match_of(decided, self.markers.license_flags(decided))]
            read_from(found, text)
            if decided != expression:  # a guess, said and not exact
                found[0]["exact"] = False
                mark_guessed(found[0], expression)
        return as_resolved(resolution, found)

    def _match_text(
        self, ctx: MatchContext, whole: Resolution
    ) -> Sequence[RawMatch | InternalMatch]:
        """The tiers of an input resolve() did not read as a whole (*whole*):
        its markers, a manifest's field, Tier 0's names, then Tiers 1 and 2."""
        target_text = ctx.target_text

        # Tier 0.5: what a marker declares for certain is the answer.
        marker_candidates, marker_boosts, spdx_exact = self._try_tier0_5_markers(ctx)
        if spdx_exact is not None:
            return spdx_exact

        # A manifest field that names its license loosely ("Apache 2.0").
        early: Sequence[RawMatch | InternalMatch] | None
        early = self._try_manifest_value(ctx)
        if early is not None:
            return early

        # Tier 0, for a short input, without its tags (read above): one left
        # named no licence, and is no text to match.
        ctx = without_tags(ctx, self.markers.without_spdx_tags)
        # Free text from here: upgrade the options' deprecated IDs, once.
        ctx = replace(ctx, request=upgraded_options(ctx.request))
        early = self._no_name_nor_text(ctx, whole, target_text)
        if early is not None:
            return early
        # *whole* is the resolution of the input, unless a tag was taken out.
        short_text_result = named = self._try_tier0_short_text(
            ctx, whole if ctx.target_text == target_text else None
        )
        if short_text_result:  # a name hit is free text: the filters drop it
            dropped = name_filter(self.db, ctx.request)
            short_text_result = free_text_hits(short_text_result, dropped) or None
        if short_text_result and declares_a_choice(ctx.target_text):
            short_text_result = []  # one half of a choice: none, as in Tier 2
        if short_text_result is not None:
            return settle_free_text(
                short_text_result, ctx.target_text, ctx.is_pure, ctx.request
            )

        # Tier 1: Broad Recall, then Tier 2: Precision Ranking; not for a
        # short input resolve() refused (resolvefirst), but its GNU notice.
        notice = short_notice(marker_candidates, ctx.norm_input)
        alone = ctx.target_text == target_text
        if not notice and too_short(whole, ctx.norm_input, whole=alone):
            return []
        ranked, texts = self._run_tier1_and_tier2(ctx, marker_candidates, marker_boosts)
        ranked = held_to_notice(ranked, ctx.target_text, ctx.is_pure, notice)
        ranked = held_off_denied(ranked, ctx.target_text, marker_candidates)
        ranked = notice_beside_texts(ranked, texts, ctx.target_text, self.db)
        # One half of a choice, or a grant of "version 3 or greater": none.
        if ranked and leaves_no_answer(ctx.target_text, ranked[0]["license_id"]):
            ranked = []
        stated = Stated(marker_candidates, ctx.target_text)
        ranked = with_floor(ranked, texts, self.markers, stated)
        # Tiebreaker: -only vs -or-later when scores are identical
        ranked = apply_version_suffix_tiebreaker(ranked, ctx.target_text, ctx.is_pure)
        settled = settle_free_text(ranked, ctx.target_text, ctx.is_pure, ctx.request)
        if named:  # a filter removed the name: a near text is a nearer miss
            settled = word_for_word(settled)
        # A text answer of a file of several licence texts stands only when its
        # text comes first (firsttext); its search gives TEXTS (none past the bound).
        settled, found = settle_texts(settled, texts, self.db, ctx.request, stated)
        chosen = choice_result(  # a choice of licences the input states
            self.db,
            self.markers.license_flags,
            ctx,
            lambda variant: (
                held_texts(self.db, settled, variant, found)
                or input_texts(self.db, texts, variant)
                or held_round_alternative(self.db, ctx.target_text, variant)
            ),
        )
        return (
            chosen if chosen is not None else with_texts(self.db, settled, ctx, found)
        )

    def _no_name_nor_text(
        self, ctx: MatchContext, whole: Resolution, target_text: str
    ) -> "list[RawMatch | InternalMatch] | None":
        """The answer of an input that no name or text match may judge, or
        None: a "+" that is no operator, the Commons Clause, a short choice."""
        barred = is_plus_refusal(whole["reason"]) or names_added_clause(target_text)
        if barred or is_qualified_plus(ctx.target_text):
            # "GPL-2.0-only+", "MIT +": no license, nor a near one; say why
            too_short(whole, ctx.norm_input, whole=ctx.target_text == target_text)
            return []
        # A choice of two licences by name is no text and no one name.
        chosen = short_choice(self.db, self.markers.license_flags, ctx)
        if chosen == []:
            too_short(whole, ctx.norm_input, whole=ctx.target_text == target_text)
        return chosen

    def texts(
        self,
        text: str | None = None,
        *,
        file_path: PathInput | None = None,
        variant: Variant = DEFAULT,
    ) -> list[str] | None:
        """The List IDs whose whole text (or core) the input holds, one per
        text, in the order the input gives them: ``TEXTS`` of a record of no
        answer. A group of licences with one text is named as ``detect()``
        names a text whose variant is not stated under *variant*. None when no
        text is found, the input has under 40 tokens, or it is too large to
        search. Give one of *text* and *file_path*; raises what
        :meth:`detect` raises for them."""
        file_path = check_request(text, None, file_path, {"variant": variant})
        target_text = target_text_of(text, file_path)
        with snapshot(self.db):
            texts = text_candidates(self.db, target_text)
            return input_texts(self.db, texts, variant)

    def compare(self, text: str, license_id: str) -> TextComparison:
        """Every difference in words between *text* and the List text of
        *license_id*, as facts with no verdict (see
        licenseid.comparetypes.TextComparison). Raises what
        :func:`licenseid.textcompare.compare_text` lists."""
        return compare_text(self.db, text, license_id)

    def _resolve_record(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
        file_name: str | None = None,
    ) -> Detection | None:
        """The top match of the input (score 0.85 or more), or None. The
        is_*() predicates and the CLI's is-* commands both answer from this,
        so they cannot disagree with detect(), and raise what it raises. The
        bar reads the public score, as --threshold does: rounded to 4 places,
        so a raw 0.84995 passes. *file_name* names the file *text* was read
        from (:meth:`_detect_file`)."""
        with skipped():  # is-* never prints TEXTS
            if text is not None and file_name is not None:
                results = self._detect_file(text, file_name)
            else:
                results = self.detect(text, license_id=license_id, file_path=file_path)
        if not results or results[0]["score"] < 0.85:
            return None
        return results[0]

    def is_spdx(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
    ) -> bool | None:
        """True if every licence and exception of the license is on the SPDX
        License List (a ``LicenseRef-*`` is not); None when no license is
        found, as for every flag: not found is no "no". Takes and raises what
        detect() takes and raises, without its options."""
        record = self._resolve_record(text, license_id=license_id, file_path=file_path)
        return None if record is None else record["is_spdx"]

    def is_osi(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
    ) -> bool | None:
        """True if the license is OSI-approved; for an expression, every
        operand of an AND, any of an OR. None for no license, or when an
        operand not judged decides it (``MIT AND LicenseRef-x``, not ``MIT
        OR LicenseRef-x``). Takes and raises what :meth:`is_spdx` does."""
        record = self._resolve_record(text, license_id=license_id, file_path=file_path)
        return None if record is None else record["is_osi_approved"]

    def is_fsf(
        self,
        text: str | None = None,
        *,
        license_id: str | None = None,
        file_path: PathInput | None = None,
    ) -> bool | None:
        """True if the license is FSF-libre, judged as :meth:`is_osi` is.
        Takes and raises what :meth:`is_spdx` does."""
        record = self._resolve_record(text, license_id=license_id, file_path=file_path)
        return None if record is None else record["is_fsf_libre"]

    def _rank_candidates(
        self,
        candidates: list[CandidateMatch],
        texts: TextCandidates,
        data: DetectOptions,
        marker_boosts: dict[str, float] | None = None,
        is_pure: bool = True,
    ) -> list[InternalMatch]:
        """Rank candidates by similarity and the boosts of their markers;
        *texts* is the whole-text search of the normalised input."""
        norm_input = texts.norm_input
        enable_popularity = data.get("enable_popularity", self.enable_popularity)
        parts = text_parts(self.db)
        # The candidates' texts, read at the first a word region is asked of
        # (already read where the caller prepared them).
        ids = [c["license_id"] for c in candidates]
        regions = WordRegions(norm_input, lambda: texts.scored(ids))
        ranked = score_candidates(
            [with_core(c, parts.get(c["license_id"])) for c in candidates],
            query_of(norm_input, regions),
            marker_boosts or {},
            is_pure,
            enable_popularity,
        )
        ranked = doubt_floors(ranked, texts, self.db)
        hits = self.db.find_fingerprint_hits(norm_input)
        boost_by_fingerprint(ranked, hits, candidates, own_fingerprints(self.db))
        ranked.sort(key=ranking_key())
        return ranked
