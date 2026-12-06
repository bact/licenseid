# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A GNU notice without "or later" clears the answer bar (roadmap item 73):
its candidate scores 0.90, floored to 0.855 against the text match; at 0.88
each of these scored 0.836 to 0.841 and gave no answer.

On the long-text fixtures' database (every licence of the List), so the
"or later" texts and the other GNU versions are there to win."""
# pylint: disable=missing-function-docstring

import pytest
from conftest import GivenWarnings
from long_text_db import long_text_detector

# The List's GPL-3.0-only header.
GPL3 = """Copyright (C) <year> <name of author>
This program is free software: you can redistribute it and/or modify it under \
the terms of the GNU General Public License as published by the Free Software \
Foundation, version 3.

This program is distributed in the hope that it will be useful, but WITHOUT ANY \
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A \
PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with \
this program. If not, see <https://www.gnu.org/licenses/>."""
# Linux's include/linux/edd.h, its description cut.
KERNEL = """/*
 * linux/include/linux/edd.h
 *  Copyright (C) 2002, 2003, 2004 Dell Inc.
 *  by Matt Domsch <Matt_Domsch@dell.com>
 *
 * structures and definitions for the int 13h, ax={41,48}h
 * BIOS Enhanced Disk Drive Services
 * This is based on the T13 group document D1572 Revision 0 (August 14 2002)
 * available at http://www.t13.org/docs2002/d1572r0.pdf.  It is
 * very similar to D1484 Revision 3 http://www.t13.org/docs2002/d1484r3.pdf
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License v2.0 as published by
 * the Free Software Foundation
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 */"""
LGPL_V3 = """This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Lesser General Public License V3 as published by
the Free Software Foundation.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>."""
# Cairo's dual notice, its credits cut. BUG: half of the answer; the MPL
# reader of item 69 is to see the MPL grant and refuse it.
CAIRO = """/*
 * This library is free software; you can redistribute it and/or
 * modify it either under the terms of the GNU Lesser General Public
 * License version 2.1 as published by the Free Software Foundation
 * (the "LGPL") or, at your option, under the terms of the Mozilla
 * Public License Version 1.1 (the "MPL"). If you do not alter this
 * notice, a recipient may use your version of this file under either
 * the MPL or the LGPL.
 *
 * The contents of this file are subject to the Mozilla Public License
 * Version 1.1 (the "License"); you may not use this file except in
 * compliance with the License. You may obtain a copy of the License at
 * http://www.mozilla.org/MPL/
 *
 * This software is distributed on an "AS IS" basis, WITHOUT WARRANTY
 * OF ANY KIND, either express or implied. See the LGPL or the MPL for
 * the specific language governing rights and limitations.
 */"""


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        (GPL3, "GPL-3.0-only"),
        (GPL3.replace("General", "Affero General"), "AGPL-3.0-only"),
        (KERNEL, "GPL-2.0-only"),
        (LGPL_V3, "LGPL-3.0-only"),
        (CAIRO, "LGPL-2.1-only"),
    ],
    ids=["gpl-3", "agpl-3", "kernel", "lgpl-v3", "cairo"],
)
def test_an_only_notice_answers(text: str, answer: str, given: GivenWarnings) -> None:
    top = long_text_detector().detect(text=text)[0]
    assert (top["expression"], top["score"]) == (answer, 0.855)
    assert given.conditions() == {"variant not stated"}
