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

.PHONY: help env setup hooks fast full full-unlocked commits frontend e2e dashboard package clean-install check test test-affected deep example-days lint types mutate models screenshots validation manual brandfixture example demo-setup demo-verify benchmark-quality benchmark-scale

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

# make full's limits, in seconds: how long a caller waits while another's make full runs on this machine before it
# gives up, and how long one may run before it is stopped.
FULL_WAIT ?= 7200
FULL_LIMIT ?= 3600

# The workers make test (pytest-xdist), make frontend (vitest) and make e2e (Playwright) run, so a check leaves the
# machine's other work its cores: half of CORES, at least 2. TEST_WORKERS= another count, 1 for a quiet machine, or
# auto for each runner's own, pytest's every core, vitest's every core but one and Playwright's half, as CI runs them
# (tests/test_make_workers.py).
CORES ?= $(shell getconf _NPROCESSORS_ONLN)
TEST_WORKERS ?= $(shell n=$$(( $(CORES) / 2 )); echo $$(( n > 2 ? n : 2 )))

full: ## The full tier, once for each piece of work, where it lands (cranepm merge, a pull request's checks), one at a time on this machine: a caller waits up to FULL_WAIT seconds while another's runs, and a run stops past FULL_LIMIT (tests/machine_lock.py)
	@exec "$$($(RUN) python -c 'import sys; print(sys.executable)')" tests/machine_lock.py \
	  --wait $(FULL_WAIT) --limit $(FULL_LIMIT) -- $(MAKE) --no-print-directory full-unlocked

# TESTMON_MAP= a file: make full's run of every test also records, by pytest-testmon, the lines each test runs, in a
# fresh FULL_RECORD, and once every step passes saves it there whole, by a rename, as a map of the tree it checked: a
# new worktree given a copy as its .testmondata starts make test-affected from it. Unset, make full records nothing.
TESTMON_MAP ?=
FULL_RECORD := .testmondata-full

full-unlocked: ## The full tier without make full's lock: lint, types and the fixture side by side, then each test suite alone, the frontend's and the browser tests last, where the work can reach them (tests/frontend_reach.py); once all pass, the result is recorded on HEAD for `cranepm report` (a clone git cannot record in still passes), and with TESTMON_MAP, the tests' record saved there
	@$(MAKE) --no-print-directory -j lint types fixture
	@$(MAKE) --no-print-directory test TESTS= $(if $(TESTMON_MAP),TESTMON_RECORD=$(FULL_RECORD))
	@if [ "$$($(PY) python tests/frontend_reach.py)" != skip ]; then \
	  $(MAKE) --no-print-directory frontend && $(MAKE) --no-print-directory e2e; fi
	-@$(if $(TESTMON_MAP),cp $(FULL_RECORD) $(TESTMON_MAP).new && mv $(TESTMON_MAP).new $(TESTMON_MAP))
	-@$(PY) python -m cranepm record-check "make full"

RANGE ?= main..HEAD

commits: ## Check each commit in RANGE (main..HEAD by default) as a pull request's checks do: the commit convention's form, an id of a task id's form, and the author's DCO sign-off (tests/check_commits.py)
	$(PY) python tests/check_commits.py $(RANGE)

# vitest takes the count as VITEST_MAX_WORKERS, which reaches each of its projects; its --maxWorkers sets the root
# config's alone, which the story tests' browser pool does not read (vitest 4.0.18), so they would keep every core but one.
frontend: ## The frontend's type check and tests, the unit tests and the story tests in Chromium, on TEST_WORKERS workers (vitest)
	cd frontend && $(NPX) tsc && $(if $(filter auto,$(TEST_WORKERS)),,VITEST_MAX_WORKERS=$(TEST_WORKERS) )$(NPM) test --silent

# A free port for the browser tests' dev server, which the system picks and lets go of at once.
FREE_PORT := $(NODE) -e 'const s = require("net").createServer().listen(0, "127.0.0.1", () => { console.log(s.address().port); s.close(); })'

e2e: ## The browser tests (frontend/tests/e2e, Playwright), in the full tier: the views in Chromium on TEST_WORKERS workers, on a dev server they start on a free port with the contract fixture
	cd frontend && E2E_PORT=$$($(FREE_PORT)) $(NPX) playwright test --reporter=dot $(if $(filter auto,$(TEST_WORKERS)),,--workers=$(TEST_WORKERS))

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

# make test holds pytest-testmon off, so a run of every test, make full's, never reads or narrows by a worktree's record;
# given TESTMON_RECORD, a file, it removes it and records there afresh, selecting no test (--testmon-noselect).
test: ## Run the test suite on TEST_WORKERS workers (pytest-xdist), by default half the machine's cores, at least 2, an idle one taking tests still queued on another; TESTS= the test files or folders to run, by default all
	$(if $(TESTMON_RECORD),rm -f $(TESTMON_RECORD) $(TESTMON_RECORD)-wal $(TESTMON_RECORD)-shm && TESTMON_DATAFILE=$(TESTMON_RECORD) )$(PY) pytest -n $(TEST_WORKERS) --dist worksteal $(if $(TESTMON_RECORD),--testmon-noselect,-p no:pytest-testmon) $(TESTS)

test-affected: ## Run the tests a change reaches, as pytest-testmon selects them from the lines each test ran the last time, on TEST_WORKERS workers; a run in a worktree that holds no record yet runs every test and records them in its .testmondata, the worktree's own; a test that reaches a change only through a file other than Python, or a program it starts, runs by make test TESTS= (CONTRIBUTING.md, Checks)
	$(PY) pytest -n $(TEST_WORKERS) --testmon

deep: ## Run the property tests with the deep Hypothesis profile (many more random networks; slow), each in parts (tests/property/parts.py), on TEST_WORKERS workers, an idle one taking parts still queued on another
	HYPOTHESIS_PROFILE=deep $(PY) pytest -n $(TEST_WORKERS) --dist worksteal tests/property

example-days: ## Run the example plan's date tests on all 35 days, 5 weeks of 7, on TEST_WORKERS workers; every run of make test checks each kind of day of each week (slow)
	EXAMPLE_PLAN_DAYS=all $(PY) pytest -n $(TEST_WORKERS) tests/cli/test_example_plan_dates.py

lint: ## Check the import contracts: the layers, an engine and domain that read no files, network or clock, and no pickle in CranePM
	$(PY) lint-imports

types: ## Strict type checking on domain and engine
	$(PY) mypy

mutate: ## Mutation testing on engine, every mutant afresh from an empty mutants/; prints the surviving mutants, and fails when mutmut run fails
	rm -rf mutants && OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES $(RUN) mutmut run && $(RUN) mutmut results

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

manual: ## Build the manual (manual/, published on Read the Docs) afresh into manual/_build, failing on any warning, on a picture of a view that differs from what `make screenshots` draws now, or, in Chromium, on a chart's click line that draws no link or whose link does not navigate, a chart not drawn at the one text size or wider than the column, or a fullscreen view that opens no chart (frontend/tests/manual)
	$(call SCREENSHOTS,none)
	$(PY) sphinx-build -E -W -q -b html manual manual/_build/html
	cd frontend && E2E_PORT=$$($(FREE_PORT)) $(NPX) playwright test -c playwright.manual.config.ts --reporter=dot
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

example: ## Build the views, then run manual/example.md's commands as a reader would, in a scratch home, and compare the output the page prints (tests/check_example.py)
	cd frontend && $(NPM) run build --silent
	$(PY) python tests/check_example.py

# DEMO= the folder the demonstration of governance-driven execution is set up in (demo/execution.py); KEEP= a folder
# demo-verify writes the run's evidence in, and TRANSCRIPT= the session's transcript when it is not the latest the place has.
DEMO ?= $(HOME)/cranepm-demo
KEEP ?=
TRANSCRIPT ?=
demo-setup: ## Set the example plan up in DEMO as an evaluator's, its toolkit's place onboarded with a check and dispatch on, and print the live step (demo/execution.py)
	$(PY) python demo/execution.py setup $(DEMO)

demo-verify: ## After the live step, show each step of the run in DEMO from git, the data home and the session's transcript (demo/execution.py)
	$(PY) python demo/execution.py verify $(DEMO) $(if $(KEEP),--keep $(KEEP)) $(if $(TRANSCRIPT),--transcript $(TRANSCRIPT))

benchmark-quality: ## PSPLIB j30, j60 and j120 with CranePM's solver parameters, j120 1 in 5; a metric outside check; report in ~/.local/share/cranepm/psplib/reports/
	$(PY) python benchmarks/rcpsp_benchmark.py --every j120=5

benchmark-scale: ## CranePM's own model on generated networks of 100, 200 and 400 tasks with the showcase's calendars and targets, never the user's; a metric outside check; report in ~/.local/share/cranepm/scale/reports/ (benchmarks/scale_benchmark.py --own-plan: a private run on your own plan)
	$(PY) python benchmarks/scale_benchmark.py

# Further targets, read only where their file is present; a clone without it has none.
-include local.mk
