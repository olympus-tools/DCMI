# makefile to manage project
# commands:
#   - make setup-venv
#   - make test-requirements
#   - make test-coverage
#   - make format
#   - make format-check
#   - make lint
#   - make type-check
#   - make build-package
#   - make release-checklist
#   - make release-changelog
#   - make thirdpartycheck
#   - make release-licenses
#   - make release
#   - make docs
#   - make clean

UPGRADE ?= true
LOCKED ?= false
REINSTALL_PACKAGE ?=
LICENSE_ENV := .venv-licenses

# Run targets in order, even with `make -j`. Otherwise `make release` could build
# before the checks are finished.
.NOTPARALLEL:

.PHONY: setup-venv
setup-venv:
	@command -v uv >/dev/null 2>&1 || { echo "Error: uv is required. Install it from https://docs.astral.sh/uv/."; exit 1; }
	echo "Syncing project dependencies:"
	@if [ "$(LOCKED)" = "true" ] || [ "$(LOCKED)" = "TRUE" ] || [ "$(LOCKED)" = "1" ]; then \
		uv sync --all-extras --locked $(if $(REINSTALL_PACKAGE),--reinstall-package $(REINSTALL_PACKAGE),); \
	elif [ "$(UPGRADE)" = "true" ] || [ "$(UPGRADE)" = "TRUE" ] || [ "$(UPGRADE)" = "1" ]; then \
		uv sync --all-extras --upgrade $(if $(REINSTALL_PACKAGE),--reinstall-package $(REINSTALL_PACKAGE),); \
	else \
		uv sync --all-extras $(if $(REINSTALL_PACKAGE),--reinstall-package $(REINSTALL_PACKAGE),); \
	fi

.PHONY: test-requirements
test-requirements: setup-venv
	uv run pytest

.PHONY: test-coverage
test-coverage: setup-venv
	uv run pytest --cov --cov-report=html --cov-report=term-missing

.PHONY: format
format: setup-venv
	uv run ruff format .

.PHONY: format-check
format-check: setup-venv
	uv run ruff format --check .

.PHONY: lint
lint: setup-venv
	uv run ruff check .

.PHONY: type-check
type-check: setup-venv
	uv run pyright

.PHONY: build-package
build-package: setup-venv
	rm -rf dist
	uv build
	uv run twine check dist/*.whl dist/*.tar.gz

.PHONY: release-checklist
release-checklist: setup-venv
	uv run python scripts/release_check.py

.PHONY: release-changelog
release-changelog: setup-venv
	uv run python scripts/release_check.py --changelog-only

.PHONY: thirdpartycheck
thirdpartycheck: UPGRADE=false
thirdpartycheck: LOCKED=true
thirdpartycheck: setup-venv
	@echo ""
	@echo "Checking licenses of runtime dependencies..."
	@UV_PROJECT_ENVIRONMENT=$(LICENSE_ENV) uv sync --locked --no-dev --quiet
	@uv run --locked --no-sync pip-licenses --python $(LICENSE_ENV)/bin/python --format=plain
	@echo "Third-party license check complete."

.PHONY: release-licenses
release-licenses: thirdpartycheck
	@mkdir -p dist
	@cd dist && uv run --project .. --locked --no-sync pip-licenses \
		--python ../$(LICENSE_ENV)/bin/python --ignore-packages dcmi \
		--with-license-files --with-notice-files --no-license-path \
		--format=plain-vertical \
		--output-file THIRD_PARTY_LICENSES.txt
	@echo "Created dist/THIRD_PARTY_LICENSES.txt."

.PHONY: release
# build-package clears dist, so the license file has to be created afterwards.
release: release-checklist release-changelog thirdpartycheck build-package release-licenses
	@echo "Release checks and artifacts completed. Tagging and uploading remain manual."

.PHONY: docs
docs: setup-venv
	uv run sphinx-build -M html docs/sphinx docs/sphinx/_build
	@echo ""
	@echo "Open docs/sphinx/_build/html/index.html in your browser."

.PHONY: clean
clean:
	uv run python scripts/clean.py
