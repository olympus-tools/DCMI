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

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def get_release_files(
    dist_dir: Path, docs_dir: Path, license_dir: Path = Path(".")
) -> list[tuple[Path, str]]:
    """Collect release files and their paths inside the archive.

    Args:
        dist_dir (Path): Directory with the built packages and license report.
        docs_dir (Path): Directory with the built HTML documentation.
        license_dir (Path): Directory containing the project license.

    Returns:
        list[tuple[Path, str]]: Source paths and their archive names.
    """
    release_files = []
    for pattern in ("*.whl", "*.tar.gz"):
        packages = sorted(dist_dir.glob(pattern))
        if not packages:
            raise FileNotFoundError(f"No Python package {pattern} found in {dist_dir}.")
        release_files.extend((path, path.name) for path in packages)
    if not docs_dir.is_dir():
        raise FileNotFoundError(f"Documentation directory not found: {docs_dir}")

    for license_file in (
        license_dir / "LICENSE",
        dist_dir / "THIRD_PARTY_LICENSES.txt",
    ):
        if not license_file.is_file():
            raise FileNotFoundError(
                f"Required release license file not found: {license_file}"
            )
        release_files.append((license_file, license_file.name))
    release_files.extend(
        (path, (Path("docs") / path.relative_to(docs_dir)).as_posix())
        for path in sorted(docs_dir.rglob("*"))
        if path.is_file()
    )
    return release_files


def create_release_archive(
    dist_dir: Path, docs_dir: Path, version: str, license_dir: Path = Path(".")
) -> Path:
    """Create checksums and a ZIP archive for the release files.

    Args:
        dist_dir (Path): Directory with the built packages; receives the archive.
        docs_dir (Path): Directory with the built HTML documentation.
        version (str): Release version used in the archive name.
        license_dir (Path): Directory containing the project license.

    Returns:
        Path: Path to the created archive.
    """
    release_files = get_release_files(dist_dir, docs_dir, license_dir)
    checksum_file = dist_dir / "SHA256SUMS.txt"
    archive_file = dist_dir / f"dcmi-{version}-release.zip"

    with checksum_file.open("w", encoding="utf-8") as checksum_stream:
        for artifact, archive_name in release_files:
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            checksum_stream.write(f"{digest}  {archive_name}\n")

    archive_file.unlink(missing_ok=True)
    with ZipFile(archive_file, "w", compression=ZIP_DEFLATED) as archive:
        for artifact, archive_name in (
            *release_files,
            (checksum_file, checksum_file.name),
        ):
            archive.write(artifact, arcname=archive_name)

    return archive_file


def main() -> None:
    """Parse release options and create the release archive."""
    parser = argparse.ArgumentParser(description="Create the DCMI release archive.")
    parser.add_argument("--version", required=True)
    parser.add_argument(
        "--docs-dir", type=Path, default=Path("docs/sphinx/_build/html")
    )
    args = parser.parse_args()
    archive_file = create_release_archive(Path("dist"), args.docs_dir, args.version)
    print(f"Created {archive_file}")


if __name__ == "__main__":
    main()
