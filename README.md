# DCMI

DCMI is a Python interface for reading and writing `*.dcm` parameter files.

## Requirements

- Linux or Windows
- Python 3.13.7 through Python 3.14
- [uv](https://docs.astral.sh/uv/)

## Development setup

Use the newest supported Python installed on the system:

```shell
make setup-venv
```

The single environment is `.venv`. Dependencies are resolved from `uv.lock`;
do not install project dependencies with pip. CI uses separate jobs to verify
the minimum and newest supported Python versions.

## Checks and builds

```shell
make format-check
make lint
make type-check
make test-requirements
make test-coverage
make build-package
```

`make clean` removes generated files after confirmation. CI uses
`make clean CLEAN_CONFIRM=true`.

## Releases

DCMI uses `setuptools-scm`. See [the release checklist](docs/prj/release_checklist.md)
for the manual tag and changelog process.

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
