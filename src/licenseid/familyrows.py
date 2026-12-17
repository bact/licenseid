# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licence families, as data (read by :mod:`licenseid.trovefamilies`).

A family is a line of licences by name and steward, never by obligations:
``BSD License`` holds ``0BSD``, which asks for no attribution. A licence is a
member when its SPDX License List name, white space folded, starts with one
of the family's stems; a row with one steward may add a licence that steward
publishes. The members are typed by hand, each checked against its List name
(``tests/test_familyrows.py``); a package count is evidence, never the gate.
Standard library only.
"""

from collections.abc import Mapping
from typing import Final, Literal, NamedTuple


class Family(NamedTuple):
    """One family: its members and why they are in it."""

    members: tuple[str, ...]  # stems of SPDX IDs, as the List writes them
    stems: tuple[str, ...]  # List-name prefixes the members' names start with
    source: Literal["classifier", "list-prefix"] = "classifier"
    steward: str | None = None
    by_steward: tuple[str, ...] = ()  # members the steward adds
    line: bool = False  # a GNU classifier whose version widens to a line


# fmt: off
_BSD: Final = (
    "0BSD", "BSD-1-Clause", "BSD-2-Clause", "BSD-2-Clause-Darwin",
    "BSD-2-Clause-FreeBSD", "BSD-2-Clause-NetBSD", "BSD-2-Clause-Patent",
    "BSD-2-Clause-Views", "BSD-2-Clause-first-lines",
    "BSD-2-Clause-pkgconf-disclaimer", "BSD-2-Clause-pos-unchanged",
    "BSD-3-Clause", "BSD-3-Clause-Attribution", "BSD-3-Clause-Clear",
    "BSD-3-Clause-HP", "BSD-3-Clause-LBNL", "BSD-3-Clause-Modification",
    "BSD-3-Clause-No-Military-License", "BSD-3-Clause-No-Nuclear-License",
    "BSD-3-Clause-No-Nuclear-License-2014", "BSD-3-Clause-No-Nuclear-Warranty",
    "BSD-3-Clause-Open-MPI", "BSD-3-Clause-OpenWebUI", "BSD-3-Clause-Sun",
    "BSD-3-Clause-Tso", "BSD-3-Clause-acpica", "BSD-3-Clause-flex",
    "BSD-4-Clause", "BSD-4-Clause-Shortened", "BSD-4-Clause-UC",
    "BSD-4.3RENO", "BSD-4.3TAHOE", "BSD-Advertising-Acknowledgement",
    "BSD-Attribution-HPND-disclaimer", "BSD-Inferno-Nettverk",
    "BSD-Mark-Modifications", "BSD-Protection", "BSD-Source-Code",
    "BSD-Source-Code-no-disclaimer", "BSD-Source-alt-GPL",
    "BSD-Source-beginning-file", "BSD-Systemics", "BSD-Systemics-W3Works",
    "BSD-ask-to-endorse",
)
# The List names four BSD licences steward first: "<steward> BSD variant".
_BSD_STEMS: Final = (
    "BSD", "Hewlett-Packard BSD variant",
    "Lawrence Berkeley National Labs BSD variant", "Systemics BSD variant",
    "Systemics W3Works BSD variant",
)
_CREATIVE_COMMONS: Final = (
    "CC-BY-1.0", "CC-BY-2.0", "CC-BY-2.5", "CC-BY-2.5-AU", "CC-BY-3.0",
    "CC-BY-3.0-AT", "CC-BY-3.0-AU", "CC-BY-3.0-DE", "CC-BY-3.0-IGO",
    "CC-BY-3.0-NL", "CC-BY-3.0-US", "CC-BY-4.0", "CC-BY-NC-1.0",
    "CC-BY-NC-2.0", "CC-BY-NC-2.5", "CC-BY-NC-3.0", "CC-BY-NC-3.0-DE",
    "CC-BY-NC-3.0-IGO", "CC-BY-NC-4.0", "CC-BY-NC-ND-1.0", "CC-BY-NC-ND-2.0",
    "CC-BY-NC-ND-2.5", "CC-BY-NC-ND-3.0", "CC-BY-NC-ND-3.0-DE",
    "CC-BY-NC-ND-3.0-IGO", "CC-BY-NC-ND-4.0", "CC-BY-NC-SA-1.0",
    "CC-BY-NC-SA-2.0", "CC-BY-NC-SA-2.0-DE", "CC-BY-NC-SA-2.0-FR",
    "CC-BY-NC-SA-2.0-UK", "CC-BY-NC-SA-2.5", "CC-BY-NC-SA-3.0",
    "CC-BY-NC-SA-3.0-DE", "CC-BY-NC-SA-3.0-IGO", "CC-BY-NC-SA-4.0",
    "CC-BY-ND-1.0", "CC-BY-ND-2.0", "CC-BY-ND-2.5", "CC-BY-ND-3.0",
    "CC-BY-ND-3.0-DE", "CC-BY-ND-4.0", "CC-BY-SA-1.0", "CC-BY-SA-2.0",
    "CC-BY-SA-2.0-UK", "CC-BY-SA-2.1-JP", "CC-BY-SA-2.5", "CC-BY-SA-3.0",
    "CC-BY-SA-3.0-AT", "CC-BY-SA-3.0-DE", "CC-BY-SA-3.0-IGO", "CC-BY-SA-4.0",
    "CC-PDDC", "CC-PDM-1.0", "CC-SA-1.0", "CC0-1.0",
)
GFDL: Final = tuple(
    f"GFDL-1.{minor}{kind}"
    for minor in (1, 2, 3)
    for kind in ("", "-invariants", "-no-invariants")
)
_GPL: Final = "GNU General Public License"
_GPL_V2_UP: Final = (f"{_GPL} v2.0", f"{_GPL} v3.0")
_LGPL_V2: Final = (
    "GNU Library General Public License v2", "GNU Lesser General Public License v2.1",
)
_LGPL_V2_UP: Final = (*_LGPL_V2, "GNU Lesser General Public License v3.0")
# fmt: on

#: Each family by its name: a classifier of ``TROVE_NAMES`` that reads as no
#: licence, or as one version of a GNU line the classifier widens
#: (``v2 or later`` is 2 and 3; Lesser ``v2`` is 2.0 and 2.1), or a List
#: prefix no classifier names (``Creative Commons``). A row is added with its
#: evidence in ``tools/lists_page/evidence.py``.
FAMILIES: Final[Mapping[str, Family]] = {
    "Academic Free License (AFL)": Family(
        ("AFL-1.1", "AFL-1.2", "AFL-2.0", "AFL-2.1", "AFL-3.0"),
        ("Academic Free License",),
    ),
    "Apache Software License": Family(
        ("Apache-1.0", "Apache-1.1", "Apache-2.0"), ("Apache License",)
    ),
    "Apple Public Source License": Family(
        ("APSL-1.0", "APSL-1.1", "APSL-1.2", "APSL-2.0"),
        ("Apple Public Source License",),
    ),
    "Artistic License": Family(
        ("Artistic-1.0", "Artistic-1.0-Perl", "Artistic-1.0-cl8", "Artistic-2.0",
         "Artistic-dist"),
        ("Artistic License",),
    ),
    "BSD License": Family(_BSD, _BSD_STEMS),
    "Common Public License": Family(("CPL-1.0",), ("Common Public License",)),
    "Creative Commons": Family(
        _CREATIVE_COMMONS, ("Creative Commons",), source="list-prefix"
    ),
    "Eiffel Forum License": Family(("EFL-1.0", "EFL-2.0"), ("Eiffel Forum License",)),
    "Eiffel Forum License (EFL)": Family(
        ("EFL-1.0", "EFL-2.0"), ("Eiffel Forum License",)
    ),
    "GNU Free Documentation License (FDL)": Family(
        GFDL, ("GNU Free Documentation License",)
    ),
    "GNU General Public License (GPL)": Family(
        ("GPL-1.0", "GPL-2.0", "GPL-3.0"), (_GPL,)
    ),
    "GNU General Public License v2 or later (GPLv2+)": Family(
        ("GPL-2.0", "GPL-3.0"), _GPL_V2_UP, line=True
    ),
    "GNU Lesser General Public License v2 (LGPLv2)": Family(
        ("LGPL-2.0", "LGPL-2.1"), _LGPL_V2, line=True
    ),
    "GNU Lesser General Public License v2 or later (LGPLv2+)": Family(
        ("LGPL-2.0", "LGPL-2.1", "LGPL-3.0"), _LGPL_V2_UP, line=True
    ),
    "GNU Library or Lesser General Public License (LGPL)": Family(
        ("LGPL-2.0", "LGPL-2.1", "LGPL-3.0"),
        ("GNU Library General Public License", "GNU Lesser General Public License"),
    ),
    "IBM Public License": Family(("IPL-1.0",), ("IBM Public License",)),
    "Netscape Public License (NPL)": Family(
        ("NPL-1.0", "NPL-1.1"), ("Netscape Public License",)
    ),
    "Python License (CNRI Python License)": Family(
        ("CNRI-Python",), ("CNRI Python License",)
    ),
    "Python Software Foundation License": Family(
        ("PSF-2.0", "Python-2.0", "Python-2.0.1"),
        ("Python Software Foundation License",),
        steward="Python Software Foundation",
        by_steward=("Python-2.0", "Python-2.0.1"),
    ),
    "Qt Public License (QPL)": Family(
        ("QPL-1.0", "QPL-1.0-INRIA-2004"), ("Q Public License",)
    ),
    "Sun Public License": Family(("SPL-1.0",), ("Sun Public License",)),
    "W3C License": Family(("W3C", "W3C-19980720", "W3C-20150513"), ("W3C",)),
    "Zope Public License": Family(
        ("ZPL-1.1", "ZPL-2.0", "ZPL-2.1"), ("Zope Public License",)
    ),
    "zlib/libpng License": Family(("Zlib", "zlib-acknowledgement"), ("zlib",)),
}  # fmt: skip

#: The deprecated List IDs of a GNU licence with an exception, folded, and the
#: licence each is read as: a licence ``WITH`` an exception is in the
#: families of its licence part.
WITH_EXCEPTION: Final[Mapping[str, str]] = {
    "gpl-2.0-with-autoconf-exception": "GPL-2.0",
    "gpl-2.0-with-bison-exception": "GPL-2.0",
    "gpl-2.0-with-classpath-exception": "GPL-2.0",
    "gpl-2.0-with-font-exception": "GPL-2.0",
    "gpl-2.0-with-gcc-exception": "GPL-2.0",
    "gpl-3.0-with-autoconf-exception": "GPL-3.0",
    "gpl-3.0-with-gcc-exception": "GPL-3.0",
}

#: The List IDs that are variants of a licence, and that licence: the List
#: gives each the licence's text and its page (``spdx-see-also.json``, as
#: ``resolveurl.URL_ALIASES`` reads them), its copyright notice or name
#: telling them apart. A family of the licence neither holds nor refuses
#: them: the caller judges.
TEXT_VARIANTS: Final[Mapping[str, str]] = {
    "MPL-2.0-no-copyleft-exception": "MPL-2.0",
    "OFL-1.1-RFN": "OFL-1.1",
    "OFL-1.1-no-RFN": "OFL-1.1",
}
