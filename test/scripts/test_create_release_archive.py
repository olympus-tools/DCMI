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

import hashlib
import runpy
import zipfile
from pathlib import Path

import pytest

_SCRIPT = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "scripts" / "create_release_archive.py")
)
create_release_archive = _SCRIPT["create_release_archive"]
get_release_files = _SCRIPT["get_release_files"]


@pytest.fixture
def release_root(tmp_path: Path) -> Path:
    """Provide a directory with all files required for a release.

    Args:
        tmp_path (Path): Temporary directory.

    Returns:
        Path: Directory containing `dist`, `docs`, and `LICENSE`.
    """
    (tmp_path / "dist").mkdir()
    (tmp_path / "docs").mkdir()
    for name in (
        "dist/dcmi-0.1.0-py3-none-any.whl",
        "dist/dcmi-0.1.0.tar.gz",
        "dist/THIRD_PARTY_LICENSES.txt",
        "docs/index.html",
        "LICENSE",
    ):
        (tmp_path / name).write_bytes(name.encode())
    return tmp_path


# TEST: create_release_archive
def test_create_release_archive_contains_files_and_checksums(release_root: Path):
    """The archive contains all release files and their checksums.

    Args:
        release_root (Path): Directory with all release files.
    """
    archive_path = create_release_archive(
        release_root / "dist", release_root / "docs", "0.1.0", release_root
    )

    assert archive_path.name == "dcmi-0.1.0-release.zip"
    with zipfile.ZipFile(archive_path) as archive:
        assert set(archive.namelist()) == {
            "dcmi-0.1.0-py3-none-any.whl",
            "dcmi-0.1.0.tar.gz",
            "docs/index.html",
            "LICENSE",
            "THIRD_PARTY_LICENSES.txt",
            "SHA256SUMS.txt",
        }
        checksums = archive.read("SHA256SUMS.txt").decode()
    assert f"{hashlib.sha256(b'LICENSE').hexdigest()}  LICENSE\n" in checksums


# TEST: get_release_files
@pytest.mark.parametrize(
    "missing_file, message",
    [
        ("dist/dcmi-0.1.0-py3-none-any.whl", "whl"),
        ("dist/dcmi-0.1.0.tar.gz", "tar.gz"),
        ("dist/THIRD_PARTY_LICENSES.txt", "THIRD_PARTY_LICENSES"),
        ("LICENSE", "LICENSE"),
    ],
)
def test_get_release_files_requires_file(
    release_root: Path, missing_file: str, message: str
):
    """A release cannot be created if a required file is missing.

    Args:
        release_root (Path): Directory with all release files.
        missing_file (str): Required file that is removed.
        message (str): Expected part of the error message.
    """
    (release_root / missing_file).unlink()
    with pytest.raises(FileNotFoundError, match=message):
        get_release_files(release_root / "dist", release_root / "docs", release_root)


def test_get_release_files_requires_docs(release_root: Path):
    """A release cannot be created without the built documentation.

    Args:
        release_root (Path): Directory with all release files.
    """
    with pytest.raises(FileNotFoundError, match="Documentation"):
        get_release_files(release_root / "dist", release_root / "missing", release_root)
