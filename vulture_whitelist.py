# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Names vulture reports as unused but which are used where it cannot see.

Read by vulture only ([tool.vulture] in pyproject.toml); never imported. A
name goes here only with its reason: one nothing uses is deleted instead.
vulture matches a name anywhere in src/, so each line names the modules that
define it (then a colon and its reason): tests/test_vulture_whitelist.py
fails when the name is defined elsewhere (a dead namesake would hide) or
nowhere (the line is stale).
"""
# ruff: noqa

# TypedDict fields: read as keys (match["score"]), written as JSON, or
# database rows and the SPDX List's JSON.
variant_stated  # types
norm_license_id  # records, types
norm_name  # records, types
licenseId  # types
isOsiApproved  # types
isFsfLibre  # types
isDeprecatedLicenseId  # types
seeAlso  # types
licenseExceptionId  # types
license_list_version  # listlookup, types
last_check_datetime  # types
last_update_datetime  # types
normalization_version  # types
build_version  # types
purl  # resolvertypes
trust  # resolvertypes
provides  # resolvertypes
id_authority  # resolvertypes
schema  # resolvertypes
input  # resolvertypes
resolver  # resolvertypes
components  # resolvertypes
file_text  # comparetypes
file_words  # comparetypes
copyright  # comparetypes

# NamedTuple field compared by sort order, never read by name.
negative_key  # wholetexts

# NamedTuple fields read by tools.lists_page and tests/test_familyrows.py.
steward  # familyrows
by_steward  # familyrows

# Called by Python, click or sqlite3, not by name.
__getattr__  # __init__: lazy public names
__dir__  # __init__
command_class  # cli: click.Group attribute
format_commands  # cli: click.Group method
callback  # output: click option attribute
commands  # cli: click.Group attribute
row_factory  # database, dbcache, dbconnection, dbreads: set per query

# Held only to keep an in-memory database alive.
_keep_alive  # database

# Public API, tools and test hooks.
get_all_names_and_ids  # database: docs/python-api.md
read_text_field  # result: reads a record field back
compare  # detector: LicenseDetector.compare, API only
NO_ANSWER_REASONS  # result: tools/cli_matrix
to_bundle  # spdxdata: tools/build_bundle.py
reset_choice  # listsource: test hook
reset_once  # warning: test hook
found_rows  # wholetexts: the search alone, for tests
