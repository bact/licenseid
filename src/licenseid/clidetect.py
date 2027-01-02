# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``licenseid detect`` and the predicates ``is-osi``, ``is-fsf`` and
``is-spdx``: the commands that read the database through
:class:`licenseid.detector.LicenseDetector`.

``detect --verbose`` prints one record per line, the answer first: a line per
result, or one line with every field empty when there is none (exit 1);
a predicate the licence it judged and the flag.
Without ``--verbose`` ``detect`` prints the expression alone, a line per
result (an empty line for none).
"""

import contextlib
import sys
from collections.abc import Callable, Iterator
from typing import Any, TypeAlias

import click

from licenseid import console
from licenseid.addedclause import held_clauses, names_added_clause
from licenseid.clicommon import (
    LicenseIdCommand,
    echo_record,
    exit_usage_error,
    json_option,
    verbose_option,
)
from licenseid.cliinput import (
    check_db_staleness,
    checked_inputs,
    exit_no_input,
    get_input_content,
)
from licenseid.dbreads import snapshot
from licenseid.detector import LicenseDetector
from licenseid.errors import one_line
from licenseid.exceptiontexts import exception_beside, read_exceptions
from licenseid.output import echo, echo_json
from licenseid.result import (
    NoAnswerReason,
    detect_json,
    no_detection_json,
    no_detection_line,
    text_line,
)
from licenseid.retrieval import text_candidates
from licenseid.textdiff import diff_pair
from licenseid.textnames import skipped
from licenseid.textties import noted
from licenseid.types import Detection, Variant
from licenseid.variants import VARIANTS, output_bar


def _no_answer_reason(
    candidates: list[Detection],
    threshold: float,
    texts: list[str] | None,
    beside: Callable[[], bool],
    tied: bool = False,
) -> NoAnswerReason:
    """Why *candidates* gave no answer: none, where the first text the input
    holds has an exception text right *beside* it (``exceptiontexts.beside``,
    asked only where it holds a text), or where it holds *texts* and no
    candidate stands: those of several licences (``licenseid.firsttext``),
    or one beside another licence's notice or a choice, every candidate
    held back (``licenseid.markerfloor``, ``gplheaders.leaves_no_answer``,
    ``choicematch.choice_result`` for half a choice);
    those of several licences that fit the input equally (*tied*,
    ``licenseid.textties``); none at all; none at *threshold*; or (so
    ``--exact`` removed them) none exact."""
    if not candidates:
        if texts and beside():
            return "exception text"
        if texts:
            return "several texts"
        return "several licenses fit" if tied else "no match"
    if all(r["score"] < threshold for r in candidates):
        return "below threshold"
    return "not exact"


_Searches: TypeAlias = tuple[
    Callable[[], list[str] | None],
    Callable[[], list[str] | None],
    Callable[[], bool],
    list[str],
    bool,
    Callable[[], list[str] | None],
]


@contextlib.contextmanager
def _ties(record: bool) -> Iterator[list[str]]:
    """The ties of licences noted in the block (``textties.noted``). TEXTS
    is printed in a *record* only: without one, no text is named."""
    with contextlib.nullcontext() if record else skipped(), noted() as ties:
        yield ties


def _exception_beside(detector: LicenseDetector, text: str) -> bool:
    """Whether the first List text *text* holds has an exception text right
    beside it, as ``firsttext.settle_texts`` refuses it."""
    with snapshot(detector.db):
        texts = text_candidates(detector.db, text)
        found = texts.found("")
        return found is not None and exception_beside(
            detector.db, found, found.first, texts.norm_input
        )


def _input_searches(
    detector: LicenseDetector, text: str, variant: Variant, ties: list[str]
) -> _Searches:
    """The searches of a record of no answer of the input *text* (none for
    a declared ID, ""): its List texts, its exception texts, and whether one
    of these lies right beside the first of those; then the *ties* noted
    when it was matched (``textties.noted``), and whether it names a clause
    added to its licence, and the clauses it holds whole."""
    return (
        lambda: detector.texts(text, variant=variant) if text else None,
        lambda: read_exceptions(detector.db, text) if text else None,
        lambda: bool(text) and _exception_beside(detector, text),
        ties,
        names_added_clause(text),
        lambda: held_clauses(text),
    )


def _echo_no_answer(
    candidates: list[Detection],
    threshold: float,
    searches: _Searches,
    verbose: bool,
    json_output: bool,
) -> None:
    """Print what ``detect`` prints for no answer: an empty line, or with
    ``--verbose`` or ``--json`` the record, whose ``TEXTS``, ``EXCEPTIONS``
    and ``CLAUSES`` are the first candidate's, else the input's (*searches*,
    of the List texts and of the exception texts, each made only for a
    record: ``LicenseDetector.texts`` and ``exceptiontexts.read_exceptions``,
    and whether one lies beside the other, made only for a reason; the ties
    of licences; whether an added clause is named)."""
    if not (verbose or json_output):
        echo("")  # the expression alone: an empty line for none
        return
    if candidates:
        texts, exceptions = candidates[0]["texts"], candidates[0]["exceptions"]
        clauses = candidates[0]["clauses"]
    else:
        texts, exceptions = searches[0](), searches[1]()
        clauses = searches[5]()
    reason: NoAnswerReason = "added clause"
    if candidates or not searches[4]:
        reason = _no_answer_reason(
            candidates,
            threshold,
            texts,
            lambda: bool(exceptions) and searches[2](),
            bool(searches[3]),
        )
    if json_output:
        echo_json(no_detection_json(reason, texts, exceptions, clauses))
    else:
        echo(no_detection_line(reason, texts, exceptions, clauses))


def show_diff(norm_input: str, best_window: str) -> None:
    """Show word-by-word diff between the normalised input and the window
    of the license text it matched."""
    import difflib  # pylint: disable=import-outside-toplevel

    input_words = norm_input.split()
    window_words = best_window.split()

    diff_lines = list(
        difflib.unified_diff(
            window_words, input_words, fromfile="DATABASE", tofile="INPUT", lineterm=""
        )
    )
    if not diff_lines:
        return
    # On standard error, as progress is: standard output holds only result
    # lines. Coloured only on a terminal.
    colour = _is_terminal(sys.stderr)
    console.status("\nWORD DIFF:")
    for line in diff_lines:
        fg = {"+": "green", "-": "red"}.get(line[:1])
        console.status(click.style(line, fg=fg) if colour and fg else line)
    console.status("")


def _is_terminal(stream: Any) -> bool:
    try:
        return stream is not None and bool(stream.isatty())
    except (AttributeError, OSError, ValueError):  # no stream, or closed
        return False


def detect_license_record(
    ctx: click.Context,
    input_val: str | None,
    text: str | None,
    id_val: str | None = None,
) -> Detection | None:
    """The top match of the input of a predicate command, or None."""
    # Before input handling: report the database first (its one verdict).
    detector = LicenseDetector(ctx.obj["db_path"])
    checked_inputs(ctx, input_val, text, id_val)
    check_db_staleness(detector.db)
    if id_val:
        # pylint: disable-next=protected-access
        return detector._resolve_record(license_id=id_val)
    content, file_name = get_input_content(ctx, input_val, text, detector.db)
    if not content:
        exit_no_input(ctx)
    # A lone expression is read as an ID by the detector, whatever brings it.
    # pylint: disable-next=protected-access
    return detector._resolve_record(content, file_name=file_name)


def _reject_conflicts(
    ctx: click.Context, threshold: float, top: int, outputs: dict[str, bool]
) -> None:
    """Exit 2 for an option out of range or two outputs that cannot both be
    printed (``--json`` with ``--diff``)."""
    # A score is 0-1: a threshold outside it means nothing (above 1, or
    # nan, would keep nothing).
    if not 0.0 <= threshold <= 1.0:
        exit_usage_error(
            ctx, f"option: invalid: --threshold: {threshold}; pass a value from 0 to 1"
        )
    if top < 1:
        exit_usage_error(ctx, f"option: invalid: --top: {top}; pass 1 or more")
    if outputs["--json"] and outputs["--diff"]:
        exit_usage_error(ctx, "option: invalid: --diff: with --json; pass one of them")


def _checked_variant(ctx: click.Context, variant: str) -> Variant:
    """*variant* as a :data:`licenseid.types.Variant`, or exit 2."""
    if variant not in VARIANTS:
        exit_usage_error(
            ctx,
            (
                f"option: invalid: --variant: {one_line(variant)}"
                if variant
                else "option: empty: --variant"
            )
            + f"; use one of {', '.join(VARIANTS)}",
        )
    return variant


@click.command(name="detect", cls=LicenseIdCommand)
@click.argument("input_val", required=False)
@click.option("--text", help="License text to match, taken as written.")
@click.option("--id", "id_val", help="Explicit SPDX License ID to lookup.")
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Output results as JSON Lines, one RFC 8785 object per result.",
)
@click.option(
    "--threshold", type=float, default=0.85, help="Minimum score, from 0 to 1."
)
@click.option(
    "--exact",
    "exact_only",
    is_flag=True,
    help="Keep only exact matches: declared, an exact ID or name, a whole text.",
)
@click.option(
    "--top",
    type=int,
    default=3,
    help="Maximum number of results to return (1 or more).",
)
@click.option(
    "--pop/--no-pop",
    "enable_popularity",
    default=False,
    help="Enable/disable popularity score weighting.",
)
@click.option(
    "--diff",
    is_flag=True,
    help="Show a word diff for the top match when it is a close text match, "
    "on standard error.",
)
@click.option(
    "--variant",
    default="auto",
    show_default=True,
    help="Where a licence has -only and -or-later forms and the input does "
    "not say which: auto keeps a declared ID as written and, for a text, "
    "answers -or-later where it grants later versions, else -only; "
    "as-written never decides, only and or-later always decide. "
    "Words that state it win.",
)
@verbose_option
@click.pass_context
def detect_command(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    ctx: click.Context,
    input_val: str | None,
    text: str | None,
    id_val: str | None,
    json_output: bool,
    threshold: float,
    exact_only: bool,
    top: int,
    enable_popularity: bool,
    diff: bool,
    variant: str,
    verbose: bool,
) -> None:
    """Identify license text and return the closest matched SPDX License ID.

    INPUT_VAL is a file, a value, or - for standard input. Prints the
    expression of each result, one per line (an empty line for none); with
    --verbose, the full record of each. One tab separates the fields of a
    verbose line: read them with cut -f or awk -F'\\t'.
    """
    # Before input handling: report the database first (its one verdict).
    detector = LicenseDetector(ctx.obj["db_path"], enable_popularity=enable_popularity)
    checked_inputs(ctx, input_val, text, id_val)
    _reject_conflicts(
        ctx,
        threshold,
        top,
        {"--json": json_output, "--diff": diff},
    )

    chosen = _checked_variant(ctx, variant)
    check_db_staleness(detector.db)

    # A warning of the detector is for the result this command prints.
    with output_bar(threshold, exact_only, top), _ties(verbose or json_output) as ties:
        if id_val:
            results = detector.detect(license_id=id_val, variant=chosen)
            license_text = ""
        else:
            license_text, file_name = get_input_content(
                ctx, input_val, text, detector.db
            )
            if not license_text:
                exit_no_input(ctx)

            # A lone expression is read as an ID by the detector, whatever
            # brings it; a file's name says what a name says (a LICENSE file).
            if file_name is None:
                results = detector.detect(text=license_text, variant=chosen)
            else:
                # pylint: disable-next=protected-access
                results = detector._detect_file(license_text, file_name, chosen)

    # Filter by threshold (and exactness), then limit to top N
    candidates = results
    results = [
        r for r in results if r["score"] >= threshold and (r["exact"] or not exact_only)
    ][:top]
    if not results:  # "no" is an answer: a record, or an empty line
        _echo_no_answer(
            candidates,
            threshold,
            _input_searches(detector, license_text, chosen, ties),
            verbose,
            json_output,
        )
    else:
        _echo_results(results, verbose, json_output)
    if diff:
        _show_top_diff(detector, results, license_text)

    ctx.exit(0 if results else 1)


def _echo_results(results: list[Detection], verbose: bool, json_output: bool) -> None:
    """Print *results*: with *json_output* JSON Lines, one canonical (RFC
    8785) object per result; else the expression of each, or with *verbose*
    its line-delimited KEY=VALUE record."""
    for r in results:
        if json_output:
            echo_json(detect_json(r))
        else:
            echo(text_line(r) if verbose else r["expression"])


def _show_top_diff(
    detector: LicenseDetector, results: list[Detection], license_text: str
) -> None:
    """A word diff for the top match, if it is a close text match: on
    standard error, so beside the terse output too (--json refuses it)."""
    if results and results[0]["method"] == "text" and not results[0]["exact"]:
        show_diff(*diff_pair(detector.markers, license_text, results[0]["expression"]))


def _predicate_command(
    name: str, key: str, summary: str, holds: Callable[[Detection], bool | None]
) -> click.Command:
    """The command *name*: one record, ``EXPRESSION=<id judged>`` and
    ``<key>=true|false``, exit 0 for true and 1 for false. The flag is
    empty (``null``), exit 1, when there is nothing to judge: no licence
    found (EXPRESSION is empty too, ``detector._resolve_record``), or an
    operand of the expression that cannot be judged and decides the answer
    (``licenseid.exprflags``). Never a false "no"."""

    @click.command(
        name=name,
        help=f"{summary}\n\nINPUT_VAL is a file, a value, or - for standard input.",
        cls=LicenseIdCommand,
    )
    @click.argument("input_val", required=False)
    @click.option("--text", help="License text to check, taken as written.")
    @click.option("--id", "id_val", help="Explicit SPDX License ID to check.")
    @json_option
    @click.pass_context
    def command(
        ctx: click.Context,
        input_val: str | None,
        text: str | None,
        id_val: str | None,
        json_output: bool,
    ) -> None:
        record = detect_license_record(ctx, input_val, text, id_val)
        answer = None if record is None else holds(record)
        expression = None if record is None else record["expression"]
        echo_record(json_output, EXPRESSION=expression, **{key: answer})
        ctx.exit(0 if answer is True else 1)

    return command


# Each flag is named as detect's JSON names it (is_osi_approved), by the
# organisation that certifies it; OSI-or-FSF is `is-osi X || is-fsf X`.
PREDICATE_COMMANDS: tuple[click.Command, ...] = (
    _predicate_command(
        "is-osi",
        "IS_OSI_APPROVED",
        "True if the license is OSI-approved: every operand of an AND, any of "
        "an OR. Empty, exit 1, when no license is found or an operand cannot "
        "be judged.",
        lambda record: record["is_osi_approved"],
    ),
    _predicate_command(
        "is-fsf",
        "IS_FSF_LIBRE",
        "True if the license is FSF-libre, judged as is-osi judges.",
        lambda record: record["is_fsf_libre"],
    ),
    _predicate_command(
        "is-spdx",
        "IS_SPDX",
        "True if every licence and exception ID is on the SPDX License List "
        "(a LicenseRef-* is not).",
        lambda record: record["is_spdx"],
    ),
)

# What `licenseid.clicommands` loads when one of these names is asked for.
COMMANDS: tuple[click.Command, ...] = (detect_command, *PREDICATE_COMMANDS)
