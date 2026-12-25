# DCMI

DCMI is a standalone Python interface for reading and writing DAMOS `*.dcm` parameter files.

## Installation

The recommended way to use DCMI is within a Python virtual environment.

### Prerequisites

Before setting up DCMI, ensure your system meets the following requirements:

*   **Operating System**: Linux, Windows
*   **Python**: 3.13.7 or higher, lower than 3.15
*   **Build Tools**: `make` (only required for **Option A: Automated Setup**)
*   **uv**: [uv package manager](https://docs.astral.sh/uv/) (only required for **Option A** and **Option B**)
*   **Repository**: Clone DCMI:
    ```bash
    git clone https://github.com/olympus-tools/DCMI.git dcmi
    cd dcmi
    ```

### Installation in Virtual Environment (Recommended)

Using a virtual environment is recommended to avoid conflicts with system packages. You can set this up automatically or manually.

Choose one of the following setup options from the repository root:

#### Option A: Via Makefile

```bash
make setup-venv
```

#### Option B: Via uv

```bash
uv sync --all-extras
```

#### Option C: Via Python

Create and activate a virtual environment:

```bash
# Create
python -m venv .venv

# Activate on Linux/macOS
source .venv/bin/activate

# Activate in Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Activate in Windows Command Prompt
.\.venv\Scripts\activate.bat
```

Then install DCMI and its development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

The command depends on how you set up the environment. If you used the Makefile or
`uv`, run Python with `uv run` (for example, `uv run python your_script.py`). If you
created and activated the virtual environment manually, run `python` directly.

### Reading a DCM file

```python
from pathlib import Path

from dcmi.core.dcmi import DCMI

dcm = DCMI(file_path=Path("parameters.dcm"))
for name, parameter in dcm.parameter.items():
    print(name, parameter["dcm_keyword"], parameter["value"])
```

`parameter` is a dictionary with one entry per parameter name. Each entry is a
dictionary with these keys:

| Key                  | Description                                            |
| :------------------- | :----------------------------------------------------- |
| `dcm_keyword`        | DCM keyword, for example `FESTWERT`                    |
| `description`        | Text of `LANGNAME`, or `None`                          |
| `value`              | Number, text, list, or nested list (`value[x][y]`)     |
| `unit`               | Unit of the values, not available for `TEXTSTRING`     |
| `name_breakpoints_1` | Name of the x-axis parameter, only for curves and maps |
| `name_breakpoints_2` | Name of the y-axis parameter, only for maps            |

The axes of `KENNLINIE`, `FESTKENNLINIE`, `KENNFELD`, and `FESTKENNFELD` are
added as separate parameters named `<name>_static_breakpoints_1` and
`<name>_static_breakpoints_2`.

If a file cannot be read, DCMI raises an `OSError`, for example `FileNotFoundError`.
An invalid parameter raises a `ValueError` that names it.

### Writing a DCM file

`write` accepts the dictionaries returned when reading, or objects with the same
fields as attributes:

```python
dcm.write(
    output_path=Path("output.dcm"),
    meta_data={"version": "0.1.0", "username": "your name"},
)
```

An invalid parameter raises a `ValueError`, and an existing file stays unchanged. If
the file cannot be written, DCMI raises an `OSError`.

Files are written in DCM format 2.0. Missing descriptions and units are written as
empty texts, and quotes in them are replaced by apostrophes. `NaN` and infinite values
raise a `ValueError`, because the format does not support them.

## Supported Keywords

DCMI follows the ETAS technical note "DCM File Formats" for format 2.x:

- **Values:** `FESTWERT`, `TEXTSTRING`, `FESTWERTEBLOCK`
- **Curves:** `KENNLINIE`, `FESTKENNLINIE`, `GRUPPENKENNLINIE`
- **Maps:** `KENNFELD`, `FESTKENNFELD`, `GRUPPENKENNFELD`
- **Axes:** `STUETZSTELLENVERTEILUNG`

`TEXTSTRING` and the axis keywords `ST_TX/X` and `ST_TX/Y` for texts are not part of
the technical note.

> [!WARNING]
> Function definitions, module headers, variant coding, and the lines `FUNKTION`,
> `DISPLAYNAME`, and `VAR` are ignored when reading and therefore missing after
> writing. If a file contains several variants of a parameter, only the last one is
> kept.

## Releases

The version is defined in `pyproject.toml`. See the
[release checklist](https://github.com/olympus-tools/DCMI/blob/master/docs/prj/release_checklist.md)
for the release process.

## Get in touch with us

- [Support Request](https://github.com/olympus-tools/DCMI/issues/new?template=support_request.md)
- [Bug Report](https://github.com/olympus-tools/DCMI/issues/new?template=bug_report.md)
- [Feature Request](https://github.com/olympus-tools/DCMI/issues/new?template=feature_request.md)

## Contribution to the DCMI project

We are committed to a welcoming and inclusive community. To contribute to the DCMI project, please see the [CONTRIBUTING.md](https://github.com/olympus-tools/DCMI/blob/master/CONTRIBUTING.md) file for details.

## License

This project is licensed under the Apache License 2.0 — see the [LICENSE](https://github.com/olympus-tools/DCMI/blob/master/LICENSE) file for details.

### Third-Party Dependencies

This project includes or depends on third-party software components. The licenses of all runtime dependencies are listed in `THIRD_PARTY_LICENSES.txt`, which is part of every release archive.
