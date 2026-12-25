# DCMI

DCMI is a standalone Python interface for reading and writing DAMOS `*.dcm` parameter files.

## Installation

DCMI is distributed as a source package. The recommended way to use DCMI is within a Python virtual environment.

### Prerequisites

Before setting up DCMI, ensure your system meets the following requirements:

*   **Operating System**: Linux, Windows
*   **Python**: Version equal to 3.13.7 or higher and lower than 3.15
*   **Build Tools**: `make` (only required for **Option A: Automated Setup**)
*   **uv**: `uv` package manager alternative to pip, further information see [here](https://docs.astral.sh/uv/)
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

If a file is missing or cannot be parsed, DCMI prints a message and `parameter`
is empty.

### Writing a DCM file

`write` expects parameters whose fields are available as attributes, not the
dictionaries returned when reading:

```python
from types import SimpleNamespace

dcm.parameter = {
    name: SimpleNamespace(**parameter) for name, parameter in dcm.parameter.items()
}
dcm.write(
    output_path=Path("output.dcm"),
    meta_data={"version": "0.1.0", "username": "your name"},
)
```

> [!WARNING]
> Two-dimensional parameters are currently not written correctly: `KENNFELD`
> and `FESTKENNFELD` are written without their y-axis. For `GRUPPENKENNFELD` and
> two-dimensional `FESTWERTEBLOCK`, `write` expects `value[y][x]` instead of the
> `value[x][y]` returned when reading. Errors while writing are printed, not
> raised.

## Supported Keywords

- **Values:** `FESTWERT`, `TEXTSTRING`, `FESTWERTEBLOCK`
- **Curves:** `KENNLINIE`, `FESTKENNLINIE`, `GRUPPENKENNLINIE`
- **Maps:** `KENNFELD`, `FESTKENNFELD`, `GRUPPENKENNFELD`
- **Axes:** `STUETZSTELLENVERTEILUNG`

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

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
