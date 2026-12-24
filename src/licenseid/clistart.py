# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
The console script's entry point: Ctrl-C while the CLI loads exits 130 quietly.
"""

import sys


def main() -> None:
    """Load the CLI and run it (``licenseid.cli.main``).

    An interrupt in the first ~30 ms, while the CLI's modules and click load,
    comes before ``licenseid.cli.main`` can handle it: Python would print a
    ``KeyboardInterrupt`` traceback. It exits 130 (128 + SIGINT) with no
    message, as an interrupt does once the CLI runs.
    """
    try:
        # Imported here, not at module level, so that an interrupt during the
        # import is caught.
        from licenseid.cli import main as run
    except KeyboardInterrupt:
        sys.exit(130)
    run()
