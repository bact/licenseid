# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Test files that depend on the operating system, not only on the logic.

They get the platform marker (conftest.pytest_collection_modifyitems).
CI runs the whole suite on Linux (Python 3.10, 3.14 and 3.15) and only these
files on Windows: pytest -m platform. A file that touches the file system,
streams, signals, processes, encodings or the packaging belongs here;
tests/test_platform_files.py fails when a file that does is missing.
"""

from typing import Final

PLATFORM_FILES: Final[frozenset[str]] = frozenset(
    {
        "test_answer_cache.py",  # the stamp of a file, replaced in place
        "test_answer_paths.py",
        "test_older_database.py",
        "test_added_clause.py",  # a file read, another home directory
        "test_build_bundle.py",
        "test_bundle_source.py",
        "test_clear_cache.py",
        "test_cli_errors.py",
        "test_cli_input.py",
        "test_cli_matrix.py",
        "test_cli_matrix_bundle.py",
        "test_cli_matrix_fifo.py",
        "test_cli_matrix_judge.py",
        "test_cli_output.py",
        "test_cli_resolve.py",
        "test_cli_resolve_corpus.py",
        "test_cli_smart.py",
        "test_cli_staleness.py",
        "test_cli_streams.py",
        "test_cli_terse.py",
        "test_cli_usage.py",
        "test_cli_version.py",
        "test_console.py",
        "test_database.py",
        "test_database_handle.py",
        "test_database_handle_locks.py",
        "test_database_read_api.py",
        "test_database_update.py",
        "test_database_write_checks.py",
        "test_db_connection.py",
        "test_db_lookup.py",
        "test_db_path_loops.py",
        "test_db_ready.py",
        "test_db_ready_adversarial.py",
        "test_dbcheck_uri.py",
        "test_dbcheck_windows.py",
        "test_decided_limits.py",
        "test_declared_channels.py",  # manifests written in text mode (CRLF)
        "test_default_db_path.py",
        "test_deprecated_names.py",
        "test_detect_function.py",
        "test_detect_options_paths.py",
        "test_detection_lists.py",
        "test_diagnostic_edges.py",  # a closed standard error
        "test_docs_dates.py",  # git in a child process, a file:// clone
        "test_docs_examples.py",
        "test_fingerprint.py",
        "test_gram_candidates.py",  # a child process per hash seed
        "test_gramstore.py",  # byte order of the stored blobs
        "test_gramstore_db.py",  # database files, threads
        "test_harness_golden_cli.py",
        "test_hatch_build.py",
        "test_helper_edges.py",  # a database file written and read back
        "test_housekeeping_home.py",
        "test_library_warnings.py",
        "test_license_urls_db.py",
        "test_listindex.py",
        "test_listlookup.py",
        "test_lookup_database_errors.py",
        "test_lookup_database_hardening.py",
        "test_lookup_database_pins.py",
        "test_looseid.py",
        "test_manifest_field_one_line.py",  # manifests written in text mode
        "test_markers.py",
        "test_matcher_coverage.py",
        "test_module_layout.py",
        "test_newer_database.py",
        "test_one_build.py",
        "test_option_matrix.py",
        "test_option_matrix_resolve.py",
        "test_option_matrix_variant.py",
        "test_output_encoding.py",
        "test_output_pattern.py",
        "test_overlong_id.py",
        "test_path_argument.py",
        "test_public_surface.py",
        "test_pypi_licence_files.py",  # files written and read back
        "test_releasebuild_dist.py",
        "test_releasebuild_pin.py",
        "test_replaced_database.py",
        "test_resolver.py",
        "test_resolver_choice_cache.py",
        "test_resolver_choice_states.py",
        "test_resolver_compounds.py",
        "test_resolver_packaged.py",
        "test_resolver_source.py",
        "test_sdist_contents.py",
        "test_shown_path.py",
        "test_slash_cli.py",
        "test_spdx_source.py",
        "test_spdx_source_cache.py",
        "test_spdxdata.py",
        "test_spdxdata_templates.py",
        "test_speedgate_child.py",
        "test_speedgate_headers.py",
        "test_speedgate_warmup.py",
        "test_public_types.py",
        "test_startup.py",
        "test_stray_plus_paths.py",
        "test_template_texts.py",
        "test_text_codes_db.py",
        "test_text_parts.py",
        "test_text_flags.py",  # database files edited, then rebuilt
        "test_text_table.py",  # database files edited as bytes, file times
        "test_textinput.py",
        "test_texts_per_candidate.py",  # threads, a writer process, file locks
        "test_unread_database.py",  # WAL files, journals, what SQLite opens
        "test_update_characterization.py",
        "test_update_check_time.py",
        "test_update_fallbacks.py",
        "test_update_matrix.py",
        "test_update_sources.py",
        "test_update_transaction.py",
        "test_warning_filters.py",
        "test_first_text_declared.py",  # as test_first_text_floor.py
        "test_first_text_floor.py",  # a database built by update in a home of its own
        "test_whole_text_alone.py",  # a database built by update in a home of its own
        "test_whole_text_first.py",  # a database built by update in a home of its own
        "test_word_region_detect.py",  # a database file with damaged codes
        "test_zero_width.py",
    }
)
