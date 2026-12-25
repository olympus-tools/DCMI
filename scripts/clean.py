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

import shutil
from pathlib import Path

# Installed packages must stay intact, only project files are cleaned.
VENV_DIRECTORIES = {".venv", ".venv-licenses"}


def remove_path(path: Path) -> bool:
    """Remove a file, directory, or symbolic link if it exists.

    Args:
        path (Path): Path to remove.

    Returns:
        bool: True if the path was removed, False if it did not exist.
    """
    if not path.exists() and not path.is_symlink():
        return False
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()
    return True


def remove_matching(root: Path, pattern: str) -> int:
    """Remove files and directories below root, except in virtual environments.

    Args:
        root (Path): Directory to search recursively.
        pattern (str): Glob pattern of the file or directory name.

    Returns:
        int: Number of removed paths.
    """
    paths = [
        path
        for path in root.rglob(pattern)
        if VENV_DIRECTORIES.isdisjoint(path.relative_to(root).parts)
    ]
    return sum(remove_path(path) for path in paths)


def clean_generated_files(root: Path) -> int:
    """Remove generated project files.

    Args:
        root (Path): Repository root.

    Returns:
        int: Number of removed paths.
    """
    removed = 0
    for relative_path in (
        "logs",
        "build",
        "dist",
        "examples/output",
        "docs/sphinx/_build",
        "cov_annotate",
        "htmlcov",
        ".coverage",
    ):
        removed += int(remove_path(root / relative_path))

    for pattern in ("*.egg-info", ".coverage.*"):
        removed += sum(remove_path(path) for path in list(root.glob(pattern)))

    for pattern in ("*.pyc", "__pycache__", ".pytest_cache", ".ruff_cache"):
        removed += remove_matching(root, pattern)
    return removed


def main() -> int:
    """Remove generated project files.

    Returns:
        int: Process exit code.
    """
    removed = clean_generated_files(Path(__file__).resolve().parents[1])
    print(f"Project cleaned successfully. Removed {removed} paths.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
