# Contributing to CranePM

This guide is for anyone who develops CranePM, whether a person or an agent. It covers what to read
first, how to set up, check and commit, and what happens to a pull request. How to use CranePM is in
the manual: `manual/`, published at https://docs.cranepm.org.

## Read first

- `GOVERNANCE.md` and `governance/*/GOVERNANCE.md`: why CranePM exists, what it intends, and the
  objectives that show it working. Every choice in the work derives from them.
- `docs/PRINCIPLES.md`: the principles that judge the design, each with its guard. It also gives the
  closed list of the maintainer's decisions.
- `docs/SPEC.md`: the spec, what CranePM must do now.
- `method/working-principles.md`: the working principles every choice is judged by.
- `method/decision-method.md`: the decision method, which traces a choice from the governance down.

## Set up

You need git, `make` and [conda](https://conda-forge.org/download/).

```sh
git clone https://github.com/cranepm/cranepm.git cranepm    # or your fork
cd cranepm
conda env create -f environment.yml   # Python, Node.js, and CranePM installed editable from this clone
make setup                            # the frontend's packages, the browser its tests run in, and the pre-commit hook
make full                             # every check; it passes on a fresh clone
```

You never need to activate the environment: the make targets run through it. After `environment.yml`
changes, `make env` updates it.

### Platform notes

- **macOS.** Supported, developed and used day to day; its cells of the `full` job of
  `.github/workflows/checks.yml` gate every pull request.
- **Linux.** Not supported. The same job runs on Ubuntu for information only, and its checks there passed
  for releases 2026.12.11.1 and 2026.12.11.2. The tests' browser needs its system libraries:
  `cd frontend && conda run -n cranepm npx playwright install-deps chromium`.
- **Windows.** Not checked. The make targets and the hooks need a POSIX shell, and WSL 2 is untried.

## Checks

Checks run in three tiers. `make help` lists every target.

- **Fast**, on every commit. The pre-commit hook runs `make fast` on the staged files and refuses the
  commit if it fails. Among its checks, it runs the drift check of `tests/test_shared_helpers.py` on the
  test files and the modules beside them that the commit stages, since that check reads them as text and so
  `make test-affected` never selects it for them. Before you report a piece of work or open a pull request,
  also run the tests of what you changed: `make test-affected`, the tests your change reaches, which
  pytest-testmon selects from the lines each test ran the last time, every test while the worktree holds no
  record of them;
  `make test TESTS=<their files or folders>` for the tests that reach your change only through a file
  that is not Python, such as a document, the Makefile or a schema, or through a program they start, such
  as cranepm or a git hook, since testmon follows neither; and `make frontend` for a change to
  `frontend/`. The landing's `make full` runs every Python test, so what this misses is caught there.
- **Full**, `make full`. It runs once for each piece of work, where the work lands: on every pull
  request, and, when your clone is a place in your own CranePM plan, in `cranepm merge`, before a branch
  lands on main. It also runs on each push to main, which is a release. It runs one at a time on a
  machine, so parallel worktrees do not starve each other: a second `make full` waits for the first and
  names it while it waits. On a branch, it runs the frontend's tests and the browser tests only when the
  work since main can reach them, and says which it chose and why: `tests/frontend_reach.py` names what
  reaches them. On main and in CI it runs them all.
- **Milestone**, at a milestone's close: `make mutate`, `make deep`, `make example-days`, `make example`,
  `make benchmark-quality` and `make benchmark-scale`, then `make validation`, which writes the
  manual's Validation page from the reports they just wrote, and two fresh reviews of the work since the
  previous milestone:
  - the fix commits, for a failure showing again once fixed and for a rule that answers a single case;
  - the development sessions, for each of the maintainer's messages being an ask or a decision.

`make commits` checks your branch's commits as a pull request's checks do (see Commits).

`make package` builds the package into `dist/`, with the dashboard built inside it. `make clean-install`
installs that package into a fresh virtual environment, with Python alone, and runs it there. The
release workflow, `.github/workflows/release.yml`, does both before it publishes a release.

How the tests are written:

- Tests run on scratch repositories and data homes. They use real things, not mocks.
- Each job the tests share has one home, and every test uses it: a test calls cranepm in its own process with
  `cli` (`tests/conftest.py`), and starts it as a program only when that is its subject, marked `as_program`.
  `tests/test_shared_helpers.py` names the homes and fails a test file, or a module beside it, that does
  their job again or writes their value out.
- The Python tests run with a scratch home folder and the time zone Asia/Kathmandu (`tests/conftest.py`), so
  no test reads your own settings or plan, and a test that checks times shown names their zone in its
  settings, with `zone_named`.
- A test reads a name from its defining constant.
- Plant a fault in what each new test checks, and see the test fail once.
- A flaky test is a bug. Fix it at its cause.
- When a check refuses your work, fix the cause.
- When the check itself is wrong, change it in a commit of its own that says why.
- Let every check see the work as it stands. An escape, an encoding, a split or joined line, or a
  rename that hides the work from a check answers nothing.
- Every check runs in one of the make tiers.

The rest is in `make help` and the test folders, `tests/` and `frontend/tests/`.

Keep your own plan in your data home, outside the clone. The scans refuse a commit that carries its
path or its node ids.

## Worktrees

The environment installs the clone editable. If you also run your own CranePM plan from it, the hooks
of every repository you onboard run the clone's working tree, so an unfinished change there would run
in all of them.

Build each change to `src/` and `frontend/` in a git worktree, on its own branch, and merge it once
`make full` passes there. The Makefile runs a worktree's own `src` through `PYTHONPATH`.

A worktree needs its own `frontend/node_modules`. Copy the clone's, since a symlink breaks the story
tests:

```sh
git worktree add -b <branch> ../worktrees.noindex/cranepm-<branch> main
cp -c -R frontend/node_modules ../worktrees.noindex/cranepm-<branch>/frontend/   # cp -R on Linux
```

On macOS, a folder whose name ends in `.noindex` keeps Spotlight out of the worktrees.

## Commits

- **One logical change per commit.** Each commit leaves the repository working, so any commit can be
  reverted on its own.
- **The subject** is `<type>(<id>): <summary>`. A breaking change uses `<type>(<id>)!: <summary>`.
  - The types and the optional trailer come from the commit convention, in
    `src/cranepm/cli/commits.py`.
  - The id takes the form `docs/SPEC.md` section 3 gives. Every commit of one change uses the same id.
  - When your clone is a place in your own CranePM plan, the id is your task's. The manual's
    [Commits report progress](manual/onboard.md#commits-report-progress) says how a task is started
    and closed.
- **Sign-off.** Every commit carries its author's sign-off under the
  [Developer Certificate of Origin](https://developercertificate.org/). The sign-off certifies that you
  have the right to submit the change under the project's licence. `git commit -s` adds it from your
  git name and email, as the line `Signed-off-by: Your Name <you@example.org>`; in a decision record's
  trailer block, pad its key as the others are.
- **The decision record.** The commit body traces the change's choice from the governance down, one
  traced decision per commit. After the prose that says what was chosen and why, labelled sections
  name:
  - `Objectives:` the objectives of `GOVERNANCE.md` the change serves, and `Principles:` the
    principles that govern it, each a line `- <slug> : <how it bears on this choice>` that relates the
    statement to the choice rather than restating it;
  - `Grounds:` the files, commands and checks that show them;
  - `Expected:` the answer written before the evidence was read;
  - `Alternatives:` each alternative weighed, with what it follows and what it strains, and the
    reason for the choice.

  Each check the record cites says what it covered and the planted fault it caught.

  The message ends with one block of trailers, its last paragraph, so git reads them, the keys
  padded so their colons align, each key one of the closed set in `src/cranepm/cli/commits.py`
  (`TRAILER_KEYS`), its free text holding no ` | `:
  - `Serves : workspace:<path>@<blob> | <slug>`: the statement served, by its `GOVERNANCE.md`'s path,
    its blob as committed (`git rev-parse HEAD:GOVERNANCE.md`) and its slug, one of the Objectives;
    `Settled-by : workspace:<path>@<blob> | <slug>` in the same form, only when the trace climbed to
    the governance above.
  - `Decision : <take|review> | <kind> | <the choice>`: the kind `agent` for a choice that is yours,
    or the token of a kind of choice that is the maintainer's, given beside it in
    `method/working-principles.md` (human-holds-the-why) and `docs/PRINCIPLES.md`.
  - `Revises : <commit> | <the choice>`, `Confirms : <commit> | <the choice>` and
    `Accepts : <commit> | <the choice>`: a decision that replaces an earlier one, a re-trace that
    reached the same outcome, and the maintainer keeping a choice taken for review, in a commit whose
    prose quotes the answer; each names a commit on the repository's main branch.
  - `Task-Status : done`, the commit convention's trailer, and the attribution and sign-off.

  `docs/PRINCIPLES.md` lists the kinds of choice that are the maintainer's. Where the governance and
  the principles settle such a choice, take it with `Decision : review | <kind> | <the choice>`, so
  review finds every one. Where they leave it open, ask first, in an issue that carries the
  alternatives weighed and a recommendation. A choice taken for review stands as taken unless the
  maintainer revises it. A decision that replaces an earlier one, such as that revision, is its own
  commit, traced, with `Revises` naming the commit that holds the decision it replaces. `make
  commits` checks the record's form, and refuses a `review` that lacks any of the five sections or Serves.

  The decision method, `method/decision-method.md`, gives the record its full form, traced against the
  working principles in `method/working-principles.md`. The plugin in `method/` runs the method in
  Claude Code; the README says how to install it.

## Beta

A feature can ship before its results are proven, marked beta. One line says it is beta and why, in each place a
reader meets the feature: its help, its manual row and its changelog entry. A later commit takes the mark off and
names the check that showed the results holding.

## Pull requests

Open a pull request from a branch of your fork against main. Its checks, in
`.github/workflows/checks.yml`, run `make commits` on its commits and `make full` on the result, with
each Python the README supports. `make full` runs on macOS, which gates, and on Ubuntu, for information.
The commit checks and the macOS checks pass before review; an Ubuntu check may fail without holding
the pull request back.

The maintainer reviews the pull request and takes the decisions that are the maintainer's. Keep the
branch free of merge commits: when main moves on, rebase onto it.

A pull request is not merged on GitHub. When it is accepted, a later release carries the change, and
the pull request is closed with a link to that release.

Report a vulnerability privately, as `SECURITY.md` says, rather than in an issue or a pull request.

## Agents

`AGENTS.md` points agents here. An agent follows this guide as a person does. It brings each decision
the maintainer holds to the maintainer, as the decision record above says.
