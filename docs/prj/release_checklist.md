## Release Checklist

### 1. Prepare

- [ ] Set the version in `pyproject.toml`, for example `0.1.0`.
- [ ] Add the matching `## [0.1.0]` section to `CHANGELOG.md`.
- [ ] Open a release PR, confirm that all checks pass, and merge it into
  `master`.
- [ ] Check out the updated `master` branch locally:

  ```bash
  git checkout master
  git pull origin master
  ```

- [ ] Create and push the matching tag **on `master`**:

  ```bash
  git tag -a v0.1.0 -m "Release v0.1.0"
  git push origin v0.1.0
  ```

### 2. Verify and build

- [ ] Run `make clean` to remove packages of previous versions from `dist/`.
- [ ] Run `make release` **from the tagged, clean `master` checkout**.
- [ ] Review `dist/THIRD_PARTY_LICENSES.txt`, see
  [CONTRIBUTING.md](../../CONTRIBUTING.md#third-party-license-obligations-at-release).
- [ ] Choose `test` in the upload prompt first, verify the TestPyPI package,
  then run `make release-upload` and choose `pypi` for the final upload.

The command creates these files in `dist/`:

- `dcmi-<version>-release.zip`: release bundle for GitHub
- `dcmi-<version>-py3-none-any.whl`: Python installation package
- `dcmi-<version>.tar.gz`: Python source package
- `THIRD_PARTY_LICENSES.txt`: licenses of all runtime dependencies
- `SHA256SUMS.txt`: checksums for the bundle contents

The ZIP is created locally by `make release`; it is not uploaded to the Git
repository. It contains the Python packages, documentation, licenses, and
checksums.

### 3. Create the GitHub release

1. Open **Releases** on GitHub and select **Draft a new release**.
2. Select the existing tag `v<version>`.
3. Use `v<version>` as the release title.
4. Add the relevant `CHANGELOG.md` entries as the release notes.
5. Upload `dist/dcmi-<version>-release.zip` under GitHub's **Assets** section.
6. Mark it as a pre-release if it is not stable yet.
7. Select **Publish release**.

GitHub creates source ZIP and tarball downloads automatically. The project
release ZIP is the curated bundle containing the built artefacts and checksums.
