# Contributing to DCMI

Thank you for your interest in contributing to DCMI! We welcome contributions of all kinds, including bug reports, feature requests, and code improvements.

Before you begin, please read our [Code of Conduct](CODE_OF_CONDUCT.md) to ensure a welcoming and inclusive environment for everyone.

## Table of Contents

* [1. Getting Started](#1-getting-started)
    * [1.1 Development Setup](#11-development-setup)
    * [1.2 Running Tests](#12-running-tests)
* [2. How to Contribute](#2-how-to-contribute)
    * [2.1 Bug Reports & Feature Requests](#21-bug-reports--feature-requests)
    * [2.2 Code Contributions](#22-code-contributions)
    * [2.3 Documentation](#23-documentation)
* [3. Understanding the Codebase](#3-understanding-the-codebase)
    * [3.1 Quick Architecture Overview](#31-quick-architecture-overview)
    * [3.2 Where to Make Changes?](#32-where-to-make-changes)
* [4. License Agreement](#4-license-agreement)
* [5. Getting Help](#5-getting-help)

---

**⚠️ NOTE:** Linux is highly recommended for contributing to DCMI, as the make commands are designed for Linux.

## 1. Getting Started

### 1.1 Development Setup

To set up your development environment:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/olympus-tools/DCMI.git dcmi
   cd dcmi
   ```

2. **Set up a Python virtual environment:**
   ```bash
   make setup-venv
   ```
   This command creates a virtual environment in `.venv/` and installs all required dependencies from `pyproject.toml`.

3. **Activate the virtual environment:**
   ```bash
   source .venv/bin/activate  # Linux/macOS
   # or
   .venv\Scripts\activate     # Windows
   ```

4. **Verify the installation:**
   ```bash
   python -c "from dcmi.core.dcmi import DCMI"
   ```

### 1.2 Running Tests

Create the virtual environment with `make setup-venv` (see above). Before
submitting your changes, ensure all tests pass:

```bash
# Run all unit tests
make test-requirements

# Only a few files changed: run the affected test files directly with pytest
# (without "uv run" if the virtual environment is activated)
uv run pytest test/test_version.py

# Run tests with coverage report
make test-coverage
```

Coverage is configured in `.coveragerc` with branch coverage for `dcmi`. There is
no minimum coverage yet, because reading and writing DCM files is not tested so
far. CI runs the unit tests with the minimum and the newest supported Python
version. See [AGENTS.md](AGENTS.md#testing) for the full testing conventions.

**Where to place tests:**
- Unit tests go in `test/` directory, mirroring the structure of `dcmi/`
- Example: Tests for `dcmi/core/dcmi.py` → `test/core/test_dcmi.py`

**Test requirements:**
- All new features must include tests
- Bug fixes should include a test that catches the bug
- Keep overall coverage stable or improving; aim for high coverage on
  critical code paths

---

## 2. How to Contribute

We encourage you to submit pull requests to fix bugs, add new features, or improve documentation.

### 2.1 Bug Reports & Feature Requests

Before you start coding, please create a new issue for your planned work. This helps us track the problem and coordinate contributions.

* For **Bug Reports**, please use our [Bug Report Template](https://github.com/olympus-tools/DCMI/issues/new?template=bug_report.md).
* For **Feature Requests**, please use our [Feature Request Template](https://github.com/olympus-tools/DCMI/issues/new?template=feature_request.md).

### 2.2 Code Contributions

**Before submitting a pull request:**

1.  **Fork the repository** and create a new branch from `master`. The branch name should be linked to your issue (e.g., `fix-issue-123` or `feature-124`).
2.  **Make your changes.** Ensure your code is well-commented and follows the conventions in [AGENTS.md](AGENTS.md) and the [Python license header](#python-license-header).
3.  **Format your code** using `make format`. Verify formatting compliance with `make format-check` before committing, and run `make lint` and `make type-check`.
4.  **Test your changes.** Verify that your code works as expected and doesn't introduce any new bugs.
5.  **Check third-party licenses.** If you added or modified runtime dependencies in `pyproject.toml`, run:
    ```bash
    make thirdpartycheck
    ```
    This checks the runtime dependencies in the locked environment against an
    allowlist of permissive licenses and fails on GPL, LGPL, AGPL, and SSPL
    licenses. CI runs the same check on Linux. The policy and the reviewed exceptions are
    defined in `[tool.pip-licenses]` in `pyproject.toml`; add an exception to
    `ignore-packages` only after reviewing the license and document the reason
    there. `make release-licenses` creates
    `dist/THIRD_PARTY_LICENSES.txt` for the release archive.
6.  **Sign your commits.** All commits must be signed using GPG or SSH keys to verify authorship. See [GitHub's guide on commit signing](https://docs.github.com/en/authentication/managing-commit-signature-verification/signing-commits) for setup instructions.
7.  **Write clear and structured commit messages.** We use the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) specification.

**In your pull request, please:**

* Reference the related issue by number (e.g., `Closes #123`).
* Provide a detailed description of your changes.
* Explain the motivation behind the change.
* Add at least one required PR label: `documentation`, `feature`, `bugfix`,
  or `test`.

### 2.3 Documentation

Improving our documentation is a great way to contribute, especially if you're new to the project. You can help by:

* Correcting typos and grammatical errors.
* Improving the clarity of existing documentation.
* Adding new examples or tutorials.

---

## 3. Understanding the Codebase

The public class `DCMI` in `dcmi/core/dcmi.py` reads and writes DCM files. The
[README](README.md#usage) describes how to use it.

### 3.1 Quick Architecture Overview

- `dcmi/core/dcmi.py`: `DCMI` parses the file on creation (`_load`) into the
  dictionary `parameter`, and `write` creates a new DCM file.
- `dcmi/utils/decorators.py`: `typechecked_dev` applies `typeguard` at runtime.
  It is inactive in frozen executables and with `ARES_DISABLE_TYPEGUARD=1`.

### 3.2 Where to Make Changes?

- **Changing how files are read?** → `_load` and `_parse_mixed_values`
- **Changing how files are written?** → `write`, `_dcm_array1d_str`, and
  `_dcm_array2d_str`
- **Supporting another DCM keyword?** → `keywords` in `_load` and the `match`
  statement in `write`

---

## 4. License Agreement

By contributing to DCMI, you agree that your contributions will be licensed under the **Apache License 2.0**.

Your submissions are understood to be under the same [Apache 2.0 License](LICENSE) that covers the project.

For more details, see the [License section in the README](README.md#license).

### Python license header

Every Python file except `__init__.py` must start with the following license
header docstring:

```python
r"""
________________________________________________________________________
|                                                                      |
|               $$$$$$$\   $$$$$$\  $$\      $$\ $$$$$$\               |
|               $$  __$$\ $$  __$$\ $$$\    $$$ |\_$$  _|              |
|               $$ |  $$ |$$ /  \__|$$$$\  $$$$ |  $$ |                |
|               $$ |  $$ |$$ |      $$\$$\$$ $$ |  $$ |                |
|               $$ |  $$ |$$ |      $$ \$$$  $$ |  $$ |                |
|               $$ |  $$ |$$ |  $$\ $$ |\$  /$$ |  $$ |                |
|               $$$$$$$  |\$$$$$$  |$$ | \_/ $$ |$$$$$$\               |
|               \_______/  \______/ \__|     \__|\______|              |
|                                                                      |
|                     DCMI (*.dcm file interface) (c)                  |
|______________________________________________________________________|

Copyright 2026 olympus-tools contributors. Third-party licenses are
listed in THIRD_PARTY_LICENSES.txt, shipped with every release archive.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License:

    https://github.com/olympus-tools/DCMI/blob/master/LICENSE
"""
```

### Third-party license obligations at release

`make thirdpartycheck` only reads package metadata and is not legal advice. DCMI is released as Python packages that do not bundle their dependencies. Before each release:

- **Changed dependencies:** Review `dist/THIRD_PARTY_LICENSES.txt` for new packages or changed license texts.

---

## 5. Getting Help

If you need help or have questions about contributing:

* **GitHub Issues:** For bug reports, feature requests, or technical questions, create an [issue](https://github.com/olympus-tools/DCMI/issues)
* **Support Requests:** Use our [Support Request Template](https://github.com/olympus-tools/DCMI/issues/new?template=support_request.md)
* **Pull Request Discussions:** Ask questions directly in your PR

**Review Process:**
- Pull requests are typically reviewed within 1-2 weeks
- Maintainers may request changes or ask clarifying questions
- Once approved, your PR will be merged into the main branch

---

Thank you for your valuable contribution!
