# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A value read as the ID a table of names gives it: the one reader of the
title table (:mod:`licenseid.resolvetitle`) and the alias table
(:mod:`licenseid.resolvealias`), and of an ID another reader chose
(:func:`read_as`)."""

from collections.abc import Mapping

from licenseid.listlookup import ListLookup, fold_case
from licenseid.resolvefound import Found
from licenseid.resolveleaf import read_leaf
from licenseid.resolvertypes import Step, step
from licenseid.resolvetrove import copy_reading


def read_by_table(
    db: ListLookup, text: str, table: Mapping[str, str], kind: str, found: Found
) -> bool:
    """Read *text* as the ID *table* gives its folded form (each run of white
    space one space, a line break too, and
    :func:`licenseid.listlookup.fold_case`, ASCII only) into *found*: a step
    of *kind* to that ID, then the steps of the ID read alone (a bare
    deprecated ID stays ``assumed_only``). False if *table* lacks *text* or
    the list lacks its ID."""
    # str.split() splits on exprtokens.WHITE_SPACE and on U+001C to U+001F,
    # which resolve() refused before any reader.
    license_id = table.get(fold_case(" ".join(text.split())))
    if license_id is None:
        return False
    return read_as(db, step(kind, True, text, license_id), found)


def read_as(db: ListLookup, lead: Step, found: Found) -> bool:
    """Read the value of *lead*, a step from the value to an ID (its
    ``from`` and ``to``), as that ID into *found*: *lead*, then the steps of
    the ID read alone, so a rename is followed and a bare deprecated ID
    stays ``assumed_only``. False if the list lacks the ID. The URL reader
    (:mod:`licenseid.resolveurl`) reads through it too."""
    reading = Found()
    if not read_leaf(db, lead["to"], reading):
        return False  # the list read lacks the ID
    found.steps = [lead, *reading.steps]
    copy_reading(found, reading)
    return True
