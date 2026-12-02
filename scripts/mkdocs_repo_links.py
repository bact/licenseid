# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""MkDocs hook: point links to files outside ``docs/`` at GitHub.

The pages link to source and test files (``../src/licenseid/quotes.py``) and
to the README. Those are not in the site, so a strict build would fail on
them. Each becomes a link to the file on the ``main`` branch.
"""

from __future__ import annotations

import re
from typing import Any

BLOB = "https://github.com/bact/licenseid/blob/main/"
# "](../path)" or "](../path#anchor)": one or more "../", then the path.
_LINK = re.compile(r"\]\((?:\.\./)+([^)\s#]+)(#[^)\s]*)?\)")


def on_page_markdown(markdown: str, **_kwargs: Any) -> str:
    """Rewrite links that leave ``docs/`` to GitHub blob URLs."""
    return _LINK.sub(lambda m: f"]({BLOB}{m[1]}{m[2] or ''})", markdown)
