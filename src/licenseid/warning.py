# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The warnings licenseid gives, through Python's :mod:`warnings`.

A library warns and lets its caller decide: record, silence, raise or show.
Every warning licenseid gives is a :class:`LicenseIdWarning` given by
:func:`warn`, the one emitter; no library code writes a warning to standard
error itself. The CLI prints each one as its ``WARNING: ...`` line
(``licenseid.clicommon.printed_warnings``).

Standard library only, so any module can import it.
"""

import contextlib
import contextvars
import inspect
import re
import threading
import warnings
from collections.abc import Iterator, Sequence
from types import FrameType
from typing import Any


class LicenseIdWarning(UserWarning):
    """A warning of licenseid: a fallback taken or a guess made, after which
    the call goes on.

    Its text is ``SUBJECT: CONDITION[: DETAIL][; ACTION]``, the grammar of
    every licenseid diagnostic, and the CLI prints it after ``WARNING: ``.
    The parts are attributes: ``subject`` (``database``, ``input``, a cache
    file's name), ``condition`` (``build v2 outdated``,
    ``variant not stated``), ``detail`` and ``action`` (None when not
    stated).
    """

    subject: str
    condition: str
    detail: str | None
    action: str | None

    def __init__(
        self,
        subject: str,
        condition: str,
        detail: str | None = None,
        action: str | None = None,
    ) -> None:
        text = f"{subject}: {condition}"
        if detail is not None:
            text += f": {detail}"
        if action is not None:
            text += f"; {action}"
        super().__init__(text)
        self.subject = subject
        self.condition = condition
        self.detail = detail
        self.action = action

    def __reduce__(
        self,
    ) -> tuple[type["LicenseIdWarning"], tuple[str, str, str | None, str | None]]:
        # BaseException would rebuild it from its text alone.
        return type(self), (self.subject, self.condition, self.detail, self.action)


def parts(text: str) -> tuple[str, str, str | None]:
    """*text*, worded ``SUBJECT: CONDITION[: DETAIL]`` (the message of a
    ``licenseid.errors.LicenseIdError`` a fallback follows), as its subject,
    condition and detail (None when there is none). A subject is a word or
    a file name and a condition a short phrase, neither with ``": "`` in it,
    so the detail is all that follows the second one."""
    subject, _, rest = text.partition(": ")
    condition, separator, detail = rest.partition(": ")
    return subject, condition, detail if separator else None


# Within once(): the texts given in this process, each given only once.
_ONCE: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "licenseid_warn_once", default=False
)
#: The parts of a warning (:func:`warn`'s arguments), as :func:`kept` keeps
#: them.
Said = tuple[str, str, "str | None", "str | None"]
# Within kept(): the warnings of once() blocks, for the result kept.
_KEPT: contextvars.ContextVar["list[Said] | None"] = contextvars.ContextVar(
    "licenseid_warn_kept", default=None
)
# Within held(): the warnings held back, each with whether once() was on.
_HELD: contextvars.ContextVar["list[tuple[Said, bool]] | None"] = (
    contextvars.ContextVar("licenseid_warn_held", default=None)
)
_LOCK = threading.Lock()
_given: set[str] = set()
# The filter actions that ask for every warning ("all": Python 3.14).
_EVERY = ("always", "all")

# A frame of licenseid's own code, by the name of its module: a file name
# would not match in a frozen or sourceless install, where co_filename is
# the path the bytecode was compiled at.
_PACKAGE = "licenseid"


@contextlib.contextmanager
def once() -> Iterator[None]:
    """Within the block, a warning this process gave in such a block before
    (the same text) is not given again: what ``resolve()`` and ``detect()``
    say about a database they open (the one at the default path, or a path
    given as ``db``), which they open again when its file changes, and
    ``resolve()``'s fallback to the packaged list. A warning the caller's
    filter turned into an error, or ignored, was not given: it is given at
    the next call, as Python's own registry marks only a warning shown.

    A caller whose filter asks for every warning (the action ``always``:
    ``warnings.simplefilter("always", LicenseIdWarning)``) gets it at every
    call: its filter is the switch, so a call with no warning had none to
    give. A result kept between calls keeps its warnings for that
    (:func:`kept`, :func:`again`)."""
    token = _ONCE.set(True)
    try:
        yield
    finally:
        _ONCE.reset(token)


@contextlib.contextmanager
def kept() -> Iterator["list[Said]"]:
    """Within the block, the warnings of :func:`once` blocks are noted in
    the list given, shown or not: for a result that is kept between calls
    (a database opened, a list chosen), whose later calls open nothing and
    so would have nothing to say. :func:`again` gives them at such a call."""
    said: list[Said] = []
    token = _KEPT.set(said)
    try:
        yield said
    finally:
        _KEPT.reset(token)


def again(said: Sequence[Said]) -> None:
    """Give the warnings *said* (:func:`kept`) for a call answered from a
    kept result, as :func:`once` gives them: to a caller whose filter asks
    for every warning, and to one who was not given them yet."""
    with once():
        for noted in said:
            warn(*noted)


@contextlib.contextmanager
def held() -> Iterator["list[tuple[Said, bool]]"]:
    """Within the block, a warning is held back, not given: for a run whose
    result may be dropped (``licenseid.onebuild.one_build`` runs a call
    again when an ``update`` landed during it), whose warnings then belong
    to the run that answers. :func:`give` gives them, as they would have
    been given; a block left by an exception gives them before it goes on.
    A :func:`kept` block still notes what it would note."""
    said: list[tuple[Said, bool]] = []
    token = _HELD.set(said)
    try:
        yield said
    except BaseException:
        _HELD.reset(token)
        give(said)
        raise
    _HELD.reset(token)


def give(said: Sequence[tuple[Said, bool]]) -> None:
    """Give the warnings :func:`held` held back, in order."""
    for noted, in_once in said:
        if not in_once:
            warn(*noted)
            continue
        with once():
            kept_token = _KEPT.set(None)  # noted when it was held
            try:
                warn(*noted)
            finally:
                _KEPT.reset(kept_token)


def reset_once() -> None:
    """Forget the warnings :func:`once` gave, for a test that expects one."""
    with _LOCK:
        _given.clear()


def warn(
    subject: str,
    condition: str,
    detail: str | None = None,
    action: str | None = None,
) -> None:
    """Give the :class:`LicenseIdWarning` of these parts, attributed to the
    code that called into licenseid. Python's default filter shows a
    warning once per text and place (file and line): a warning with another
    detail, from the same line, is shown again."""
    action_text = action
    holding = _HELD.get()
    if holding is not None:
        noted = _KEPT.get() if _ONCE.get() else None
        if noted is not None:
            noted.append((subject, condition, detail, action_text))
        holding.append(((subject, condition, detail, action_text), _ONCE.get()))
        return
    warning = LicenseIdWarning(subject, condition, detail, action_text)
    text = str(warning)
    level, caller = _caller()
    filtered = _action(warning, caller)
    if _ONCE.get():
        noted = _KEPT.get()
        if noted is not None:
            noted.append((subject, condition, detail, action_text))
        with _LOCK:
            if text in _given and filtered not in _EVERY:
                return
    warnings.warn(warning, stacklevel=level)  # raises under an "error" filter
    if _ONCE.get() and filtered != "ignore":
        with _LOCK:
            _given.add(text)


def _action(warning: LicenseIdWarning, caller: FrameType | None) -> str:
    """The action of the filters in force for *warning* given at *caller*
    (``ignore``, ``always``, ``error``, ``default``, ...): the
    first filter that matches decides, as ``warnings.warn_explicit`` reads
    the list (category a subclass; message from the start, case folded;
    module name from the start; line 0 for any), else the default
    action. The category is tested first, and a field only when the ones
    before it matched, as CPython does."""
    module = "sys" if caller is None else caller.f_globals.get("__name__", "")
    lineno = 0 if caller is None else caller.f_lineno
    text = str(warning)
    for action, message, category, name, line in _filters():
        if (
            issubclass(LicenseIdWarning, category)
            and _matches(message, text)
            and _matches(name, module)
            and line in (0, lineno)
        ):
            return action
    # Not in typeshed; "default" in CPython, where nothing changed it.
    return str(getattr(warnings, "defaultaction", "default"))


def _filters() -> Sequence[tuple[str, Any, Any, Any, int]]:
    """The filters in force here: under context-aware warnings (3.14, the
    default of a free-threaded build) ``catch_warnings`` keeps them in the
    context, and ``warnings.filters`` is only the global list. Python 3.14
    reads them with ``warnings._get_filters``, which 3.10 to 3.13 lack."""
    get = vars(warnings).get("_get_filters")  # not in typeshed
    if get is None:
        return warnings.filters
    in_force: Sequence[tuple[str, Any, Any, Any, int]] = get()
    return in_force


def _matches(pattern: re.Pattern[str] | str | None, value: str) -> bool:
    """Whether a filter's message or module field *pattern* matches *value*,
    as CPython's ``check_matched`` reads it: None matches any value, a plain
    ``str`` only an equal one (the module of the built-in default filter,
    ``('default', None, DeprecationWarning, '__main__', 0)``), and a
    compiled pattern (``filterwarnings``, ``-W``) from the start."""
    if pattern is None:
        return True
    if isinstance(pattern, str):
        return pattern == value
    return pattern.match(value) is not None


def _ours(frame: FrameType) -> bool:
    name = frame.f_globals.get("__name__", "")
    return isinstance(name, str) and (
        name == _PACKAGE or name.startswith(f"{_PACKAGE}.")
    )


def _caller() -> tuple[int, FrameType | None]:
    """The ``stacklevel`` of the frame that called the outermost licenseid
    frame (the caller's code, not licenseid's), and that frame.
    ``warnings.warn`` counts the frame that calls it (:func:`warn`) as 1. A
    frame between two of licenseid's (``functools.cached_property``) does
    not end the walk."""
    frame = inspect.currentframe()
    if frame is None or frame.f_back is None:  # an interpreter without frames
        return 2, None
    frames: list[FrameType] = []
    frame = frame.f_back.f_back  # warn()'s caller: level 2
    while frame is not None:
        frames.append(frame)
        frame = frame.f_back
    outermost = max((i for i, f in enumerate(frames) if _ours(f)), default=-1)
    index = outermost + 1  # the frame after the outermost of ours
    return index + 2, frames[index] if index < len(frames) else None
