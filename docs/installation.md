---
Created: 2026-11-09
Last-Modified: 2027-01-02
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Installation

LicenseID needs Python 3.10 or later (tested up to 3.15). Install
it as a command line tool with `pipx`:

```bash
pipx install licenseid
```

Or using `uv`:

```bash
uv tool install licenseid
```

For the [Python API](python-api.md), install it into the environment of
your project: `pip install licenseid`.

Then build the licence database with `licenseid update`, and build it again
after each upgrade of LicenseID: a lookup refuses a database an older build
made, with `database: build vN outdated` (exit 2), until then. The database
is the file `~/.local/share/licenseid/licenses.db`, on every platform, unless
`--db` names another. See [the command line reference](cli.md).

## Two versions on one machine

Every install of LicenseID for one user (a `pipx` tool, a project's virtual
environment, a tool that depends on it) reads the same default database.
The version that ran `licenseid update` last decides its shape:

- a newer LicenseID rebuilds an older database with `licenseid update`;
- an older LicenseID reads a database a newer one built in a shape it can
  read, with the warning `database: build vN newer`, and its `licenseid
  update` leaves the file as it is;
- an older LicenseID refuses a database a newer one built in a shape it
  cannot read, as `database: build vN newer` (exit 2), or may call it
  `database: invalid`. Where it says `invalid`, its own `licenseid
  update`, `licenseid update --force` and `licenseid clear-cache` refuse
  the file too: they never write or delete a file they take for another
  program's.

Upgrade the older install (`pipx upgrade licenseid`), or give each version
its own file with `--db`. To go back to the older version, run `licenseid
clear-cache` with the newer one (it also deletes the downloaded data, so
the older version's `licenseid update` needs the network), or delete the
database file, then run `licenseid update` with the older one.

## Verify a release

This step is optional. It shows that a GitHub workflow of `bact/licenseid`
signed the file and that the file has not changed since. It does not check
which workflow or tag signed it, or that the code is safe.

For a file from PyPI, use
[`pypi-attestations`](https://pypi.org/project/pypi-attestations/):

```bash
pip download --no-deps licenseid
pipx run pypi-attestations verify pypi \
    --repository https://github.com/bact/licenseid licenseid-*.whl
```

Each [GitHub release](https://github.com/bact/licenseid/releases) holds the
wheel, the source archive and a software bill of materials (SBOM,
`*.spdx3.json`), which lists the files of the wheel and the packages it
depends on. For each of the three, the file of the same name plus
`.sigstore.json` is its signature, not another SBOM. It was made with
[Sigstore](https://www.sigstore.dev/), so there is no public key to fetch.
Download a file and its signature into one directory, and use
[`sigstore`](https://pypi.org/project/sigstore/):

```bash
pipx run sigstore verify github --repository bact/licenseid licenseid-*.whl
pipx run sigstore verify github --repository bact/licenseid *.spdx3.json
```

Each prints `OK:` and the file name. For a changed file, or one that another
repository signed, each prints an error and exits 1. Where the shell does not
expand `*`, write the file name.

## Non-UTF-8 locales

A dependency, `py-spdx-license` 0.0.1, reads its bundled licence data with
the locale's encoding. Under a multibyte locale that is not UTF-8, such as
`ja_JP.eucJP`, a command that reads an expression joined by `AND` or `OR`
(`MIT OR Apache-2.0`, as a value or in a tag) then fails with a
`UnicodeDecodeError`; one licence ID, a name or a licence text is read. The
fix is merged upstream in
[JPEWdev/py-spdx-license#5](https://github.com/JPEWdev/py-spdx-license/pull/5)
but no release holds it yet. Until one does, set `PYTHONUTF8=1` to run
Python in UTF-8 mode:

```bash
export PYTHONUTF8=1
```

On Windows, use `set PYTHONUTF8=1` in Command Prompt or
`$env:PYTHONUTF8 = "1"` in PowerShell. UTF-8 locales and Python 3.15 or
later need no setting.
