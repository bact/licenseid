# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The golden detect() answers moved when a fragment that another
licence's text fits as well gives no answer (``textties``, roadmap items
7 and 72), for harness_changes.DETECT_CHANGES: {case: (new value, reason)}.

Only ``short`` moves: each case answered one of the texts that hold it
word for word at 1.0, picked by the sort (44 another licence, 23 its own)."""

_REASON = "another licence's text fits the fragment as well: no answer"

TIES_CHANGES: dict[str, tuple[str, str]] = {
    f"short/{case}": ("-\t-\t-\t-", _REASON)
    for case in (
        "AFL-2.1/tail_800",
        "AGPL-1.0-only/tail_900",
        "Artistic-1.0-cl8/head_1500",
        "BSD-2-Clause-Darwin/tail_500",
        "BSD-3-Clause-acpica/tail_700",
        "BSD-3-Clause/tail_800",
        "BSD-4-Clause-UC/tail_900",
        "BSD-Source-beginning-file/tail_500",
        "BSD-Systemics/tail_700",
        "CC-BY-2.0/tail_1500",
        "CC-BY-2.5/tail_2000",
        "CC-BY-3.0-AT/head_300",
        "CC-BY-3.0-AU/tail_300",
        "CC-BY-3.0-IGO/tail_500",
        "CC-BY-3.0-US/tail_700",
        "CC-BY-4.0/tail_800",
        "CC-BY-NC-2.0/tail_900",
        "CC-BY-NC-3.0-DE/tail_1000",
        "CC-BY-NC-4.0/tail_1500",
        "CC-BY-NC-ND-2.0/tail_2000",
        "CC-BY-NC-ND-3.0-DE/tail_300",
        "CC-BY-NC-ND-3.0/tail_500",
        "CC-BY-NC-SA-1.0/tail_700",
        "CC-BY-NC-SA-2.0/tail_900",
        "CC-BY-NC-SA-3.0-DE/tail_1000",
        "CC-BY-NC-SA-3.0/tail_1500",
        "CC-BY-ND-1.0/tail_2000",
        "CC-BY-ND-2.5/tail_300",
        "CC-BY-ND-3.0/tail_500",
        "CC-BY-SA-1.0/tail_700",
        "CC-BY-SA-2.0/tail_800",
        "CC-BY-SA-2.5/tail_900",
        "CC-BY-SA-3.0-AT/head_1000",
        "CC-BY-SA-3.0-DE/tail_1000",
        "CC-BY-SA-3.0/tail_1500",
        "CC-SA-1.0/tail_300",
        "CDDL-1.0/tail_500",
        "CECILL-B/tail_1500",
        "CERN-OHL-W-2.0/tail_500",
        "CNRI-Python/tail_900",
        "DRL-1.0/tail_300",
        "EUDatagrid/tail_500",
        "FSL-1.1-ALv2/tail_500",
        "GFDL-1.2-invariants-or-later/tail_700",
        "GFDL-1.2-no-invariants-or-later/tail_800",
        "MIT-STK/tail_300",
        "MS-RL/tail_500",
        "NBPL-1.0/tail_500",
        "ODbL-1.0/tail_500",
        "OFL-1.0-RFN/tail_700",
        "OGTSL/tail_300",
        "OLDAP-1.2/tail_500",
        "OLDAP-2.0/tail_800",
        "OLDAP-2.2.1/tail_900",
        "OLDAP-2.2/tail_1000",
        "OSL-2.0/tail_1000",
        "OSL-3.0/tail_1500",
        "OpenSSL-standalone/tail_300",
        "Pixar/tail_1500",
        "PolyForm-Noncommercial-1.0.0/tail_2000",
        "SGI-B-1.0/tail_500",
        "SSPL-1.0/tail_800",
        "YPL-1.0/tail_300",
        "ZPL-1.1/tail_500",
        "ZPL-2.1/tail_700",
        "copyleft-next-0.3.0/tail_500",
        "libpng-1.6.35/tail_700",
    )
}
