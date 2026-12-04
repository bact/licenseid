# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Names vulture reports as unused but which are used where it cannot see.

Read by vulture only ([tool.vulture] in pyproject.toml); never imported. A
name goes here only with its reason: one nothing uses is deleted instead.
"""
# ruff: noqa

# TypedDict fields: read as keys (match["score"]) or written as JSON.
variant_stated  # types.Detection
norm_license_id  # types, records: database rows
norm_name
licenseId  # types: the SPDX List's JSON
isOsiApproved
isFsfLibre
isDeprecatedLicenseId
seeAlso
licenseExceptionId
license_list_version  # types, listlookup: database metadata
last_check_datetime
last_update_datetime
normalization_version
build_version
purl  # resolvertypes: the resolve() JSON
trust
provides
id_authority
schema
input
resolver
components

# NamedTuple field compared by sort order, never read by name.
negative_key  # wholetexts._Item

# Called by Python or click, not by name.
__getattr__  # __init__: lazy public names
__dir__
command_class  # cli: click.Group attribute
format_commands  # cli: click.Group method
callback  # output: click option attribute
commands  # cli: click.Group attribute
row_factory  # sqlite3.Connection attribute, set per query

# Held only to keep an in-memory database alive.
_keep_alive  # database.LicenseDatabase

# Public API: for users, tools and tests (docs/python-api.md and friends).
get_all_names_and_ids  # database.LicenseDatabase
read_text_field  # result
NO_ANSWER_REASONS  # result; tools/cli_matrix
to_bundle  # spdxdata; tools/build_bundle.py
reset_choice  # listsource: test hook
reset_once  # warning: test hook
found_rows  # wholetexts: the search alone, for tests
