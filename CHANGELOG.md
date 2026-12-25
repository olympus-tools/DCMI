# Changelog

All notable changes to DCMI are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Sphinx documentation.
- Release process with a release archive.

### Changed

- Migrated development and CI dependency management to uv.
- Added Python 3.14 support while retaining Python 3.13.7 compatibility.
- Third-party licenses are listed in `THIRD_PARTY_LICENSES.txt` in every release
  archive instead of the `NOTICE` file.
- The version is defined in `pyproject.toml` instead of being derived from Git
  tags.
- `write` expects two-dimensional values as `value[x][y]`, the same order as
  returned when reading, instead of `value[y][x]`.
- Errors while reading and writing are raised as `OSError` or `ValueError` instead
  of being printed.
- Files are written in DCM format 2.0, with one line per row of values and without
  decimal point for whole numbers.
- Parameters whose number of values does not match the declared size raise a
  `ValueError`.

### Fixed

- Reading: keywords in comments and other sections are ignored, and files encoded
  as Windows-1252 are supported.
- Writing: dictionaries returned when reading are accepted, maps include their
  y-axis, texts use `TEXT` and `ST_TX`, and missing fields are omitted instead of
  written as `None`.
- Reading: axis names with a module, as written by ASCET, are supported.
- Writing: an existing file stays unchanged if a parameter is invalid.
- `DCMI` can be created without a file.

## [0.1.0]

Initial documented release. The release tag is `v0.1.0`.
