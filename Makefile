RUN := conda run --no-capture-output -n cranepm
# The environment's editable install points at main's src, so a worktree's checks run their
# own tree's code only through PYTHONPATH.
PY := PYTHONPATH=$(CURDIR)/src $(RUN)
# The Python that builds the package and makes the clean install's environment: the cranepm environment's
# here, and the release workflow gives its own (PYTHON=python).
PYTHON ?= $(RUN) python
# Node.js, npm and npx: the environment's too, so no shell needs it activated; the release
# workflow gives its own (NPM=npm).
NPM ?= $(RUN) npm
NPX ?= $(RUN) npx
NODE ?= $(RUN) node
MODELS_OUT := src/cranepm/export/contract_models.py
NODE_MODELS_OUT := src/cranepm/cli/node_models.py
CODEGEN := datamodel-codegen --input-file-type jsonschema \
  --output-model-type pydantic_v2.BaseModel --target-python-version 3.12 --disable-timestamp \
  --use-annotated --field-constraints --use-standard-collections --use-union-operator --formatters black isort

.PHONY: help env setup hooks fast full commits frontend e2e dashboard package clean-install check test deep lint types mutate models screenshots validation manual brandfixture showcase-baseline example benchmark-quality benchmark-scale

help: ## List the commands
	@grep -hE '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/'

env: ## Create or update the cranepm conda environment from environment.yml
	conda env update -n cranepm -f environment.yml --prune

setup: hooks ## Set up a clone after its environment: the frontend's packages, the browser its story and browser tests run in, and the pre-commit hook
	cd frontend && $(NPM) ci && $(NPX) playwright install chromium

hooks: ## Install the repository's git hooks: pre-commit runs the fast tier (hooks/pre-commit)
	@hook=$$(git rev-parse --git-path hooks)/pre-commit; \
	if [ -e "$$hook" ] && ! grep -q '^# cranepm fast tier' "$$hook"; then \
	  echo "$$hook exists and is not the fast tier; move it aside first" >&2; exit 1; fi; \
	mkdir -p "$$(dirname "$$hook")" && ln -sf "$(CURDIR)/hooks/pre-commit" "$$hook" && \
	echo "installed $$hook -> $(CURDIR)/hooks/pre-commit"

fast: ## The fast tier, on the staged files: layer contracts, types, scans, and the repository's own checks in hooks/local (the pre-commit hook)
	@sh hooks/pre-commit

full: ## The full tier, before a piece of work's report: lint, types and the fixture side by side, then each test suite alone, the browser tests last
	@$(MAKE) --no-print-directory -j lint types fixture
	@$(MAKE) --no-print-directory test
	@$(MAKE) --no-print-directory frontend
	@$(MAKE) --no-print-directory e2e

RANGE ?= main..HEAD

commits: ## Check each commit in RANGE (main..HEAD by default) as a pull request's checks do: the commit convention's form, an id of a task id's form, and the author's DCO sign-off (tests/check_commits.py)
	$(PY) python tests/check_commits.py $(RANGE)

frontend: ## The frontend's type check and tests
	cd frontend && $(NPX) tsc && $(NPM) test --silent

# A free port for the browser tests' dev server, which the system picks and lets go of at once.
FREE_PORT := $(NODE) -e 'const s = require("net").createServer().listen(0, "127.0.0.1", () => { console.log(s.address().port); s.close(); })'

e2e: ## The browser tests (frontend/tests/e2e, Playwright), in the full tier: the views in Chromium, on a dev server they start on a free port with the contract fixture
	cd frontend && E2E_PORT=$$($(FREE_PORT)) $(NPX) playwright test --reporter=dot

DASHBOARD_DATA ?= $(HOME)/.local/share/cranepm/dashboard-data.json

dashboard: ## Your plan in the dashboard: load your data, build the views, and open them on it with `cranepm dashboard`
	$(PY) cranepm load
	cd frontend && $(NPM) run build --silent
	$(PY) cranepm dashboard --out $(DASHBOARD_DATA)

package: ## Build the package with the views inside it: the frontend's build into src/cranepm/dashboard, then the sdist and, from it, the wheel, into dist/ (needs the frontend's packages: make setup)
	cd frontend && $(NPM) run build --silent
	rm -rf dist && $(PYTHON) -m build --outdir dist

clean-install: ## Install the package into a fresh virtual environment with Python alone and run init, load, export and the dashboard there (tests/check_install.py); WHEEL= the wheel, by default the one in dist/
	$(PYTHON) tests/check_install.py $(or $(WHEEL),$(wildcard dist/cranepm-*.whl))

check: lint types test ## Run every check except mutation testing

test: ## Run the test suite on every core (pytest-xdist)
	$(PY) pytest -n auto

deep: ## Run the property tests with the deep Hypothesis profile (many more random networks; slow)
	HYPOTHESIS_PROFILE=deep $(PY) pytest tests/property

lint: ## Check the import contracts: the layers, an engine and domain that read no files, network or clock, and no pickle in CranePM
	$(PY) lint-imports

types: ## Strict type checking on domain and engine
	$(PY) mypy

mutate: ## Mutation testing on engine; prints the surviving mutants
	OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES $(RUN) mutmut run; $(RUN) mutmut results

models: ## Generate the models: the export's Pydantic models and the frontend's types from contract/dashboard-data.schema.json, the readers' from contract/nodes.schema.json
	$(RUN) $(CODEGEN) --input contract/dashboard-data.schema.json \
	  --custom-file-header-path src/cranepm/export/contract_models.header --output $(MODELS_OUT)
	$(RUN) $(CODEGEN) --input contract/nodes.schema.json \
	  --custom-file-header-path src/cranepm/cli/node_models.header --output $(NODE_MODELS_OUT)
	cd frontend && $(NPM) run --silent types

validation: ## Write the manual's Validation page (manual/validation.md) from the benchmark reports where the benchmarks write them, right after a milestone's runs (benchmarks/validation_page.py)
	$(PY) python benchmarks/validation_page.py

# The manual's pictures of the views (frontend/tests/screenshots, Playwright), drawn from `cranepm example`'s plan at
# pinned dates in a scratch home (tests/screenshot_data.py), on a dev server on a free port as the browser tests'
# is. $(1) is Playwright's --update-snapshots: all writes every picture into manual/screenshots, none compares
# each with the picture there and fails on any pixel that differs.
SCREENSHOTS = dir=$$(mktemp -d) && data=$$($(PY) python tests/screenshot_data.py $$dir) && \
	cd frontend && SCREENSHOT_DATA=$$data E2E_PORT=$$($(FREE_PORT)) \
	$(NPX) playwright test -c playwright.screenshots.config.ts --update-snapshots=$(1) --reporter=dot

screenshots: ## Draw the manual's pictures of the views afresh into manual/screenshots, from `cranepm example`'s plan at pinned dates
	$(call SCREENSHOTS,all)

manual: ## Build the manual (manual/, published on Read the Docs) afresh into manual/_build, failing on any warning or on a picture of a view that differs from what `make screenshots` draws now
	$(call SCREENSHOTS,none)
	$(PY) sphinx-build -E -W -q -b html manual manual/_build/html
	@echo "built manual/_build/html/index.html"

brand: ## Outline the wordmark from brand/wordmark.py's FACE into every lockup, then render the social preview from the lockup
	$(RUN) python brand/wordmark.py
	cd frontend && $(NODE) scripts/social-preview.mjs

fixture: ## Write the small example data home (cranepm example --small) in a scratch folder, with scratch settings, load it into a temporary store, export at its data date, diff with contract/fixtures/minimal.json
	@dir=$$(mktemp -d) && export XDG_CONFIG_HOME=$$dir/config && \
	$(PY) cranepm example --small $$dir/example >/dev/null && \
	$(PY) cranepm load --data-home $$dir/example/data --db $$dir/store.db && \
	$(PY) cranepm export --db $$dir/store.db --data-date 2026-11-16T14:00:00Z --out $$dir/dashboard-data.json && \
	diff contract/fixtures/minimal.json $$dir/dashboard-data.json && \
	echo "fixture reproduced: $$dir/dashboard-data.json equals contract/fixtures/minimal.json"

showcase-baseline: ## Write the showcase's saved baseline again from its recipe (tests/showcase_baseline.py), after a change to the showcase's hours, dependencies or dates
	$(PY) python tests/showcase_baseline.py

example: ## Build the views, then run manual/example.md's commands as a reader would, in a scratch home, and compare the output the page prints (tests/check_example.py)
	cd frontend && $(NPM) run build --silent
	$(PY) python tests/check_example.py

benchmark-quality: ## PSPLIB j30, j60 and j120 with CranePM's solver parameters, j120 1 in 5; a metric outside check; report in ~/.local/share/cranepm/psplib/reports/
	$(PY) python benchmarks/rcpsp_benchmark.py --every j120=5

benchmark-scale: ## CranePM's own model on generated networks of 100, 200 and 400 tasks with the showcase's calendars and targets, never the user's; a metric outside check; report in ~/.local/share/cranepm/scale/reports/ (benchmarks/scale_benchmark.py --own-plan: a private run on your own plan)
	$(PY) python benchmarks/scale_benchmark.py

# Further targets, read only where their file is present; a clone without it has none.
-include local.mk
