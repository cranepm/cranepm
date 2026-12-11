<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/cranepm/cranepm/main/brand/svg/horizontal-dark.svg">
    <img alt="CranePM" src="https://raw.githubusercontent.com/cranepm/cranepm/main/brand/svg/horizontal-light.svg" width="387">
  </picture>
</h1>

*Clarity by design. Freedom in motion.*

[![PyPI](https://img.shields.io/pypi/v/cranepm)](https://pypi.org/project/cranepm/)
[![Python](https://img.shields.io/pypi/pyversions/cranepm)](https://pypi.org/project/cranepm/)
[![Licence: BSD 3-Clause](https://img.shields.io/badge/licence-BSD%203--Clause-blue)](https://github.com/cranepm/cranepm/blob/main/LICENSE)
[![Checks](https://github.com/cranepm/cranepm/actions/workflows/checks.yml/badge.svg)](https://github.com/cranepm/cranepm/actions/workflows/checks.yml)
[![Docs](https://readthedocs.org/projects/cranepm/badge/?version=stable)](https://docs.cranepm.org)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24761366-blue)](https://doi.org/10.5281/zenodo.24761366)

*Purpose-driven project management and execution.*

<!-- Shared introduction: start -->
The value of work lies in what it accomplishes. As you entrust more work to AI, the question becomes how to carry your intent into the finished work while directing more of it with the judgment and attention you have.

CranePM operationalizes your decision-making framework in the work itself. You express what your projects exist to accomplish, the principles by which you pursue them and the objectives that show them succeeding. Agents reason from this governance through a shared decision method. Every task names an objective it serves. The ability to make a decision and the authority to make it are distinct. You retain authority over the purposes, principles and judgments that direct the work; agents exercise the judgment those grounds support and bring you the choices that need yours.

CranePM connects that decision architecture to a planning and execution system. It schedules work across projects against human availability, agent capacity, dependencies and deadlines, and tracks budget use. Working hours, holidays, recurring commitments and exceptions bring work and life into one planning model.

The plan, governance and project histories carry the state of the work across sessions. In the configured Claude Code integration, agents can take up ready tasks and work within guarded boundaries; commits in onboarded repositories report task progress. Structured Git commits connect traced decisions to the work they produce, preserving their grounds and how human judgment shapes them. The history of the work becomes a record of its reasoning, available for review, evaluation and subsequent execution. Each settled judgment can inform more than the choice that prompted it. As the grounds for decisions accumulate in the work, CranePM is designed to extend what agents can do on your behalf and increase the value of the attention you give it.

CranePM is built so that what you intend carries through to the finished work, and your attention can return to what the work exists to accomplish.
<!-- Shared introduction: end -->

## Working with CranePM

CranePM runs locally: the plan and its history live in files you own. Its Claude Code plugin provides the current agent execution integration; other agent tools can use the CLI and method, but do not automatically receive the plugin's guards.

CranePM is used by its maintainer to conduct research and direct its own development. Establish the governance with your agent, turn its objectives into a plan, entrust ready work to agents, and exercise your judgment when the decision method calls for it. The history of that work informs the next decisions. The scheduler's quality and speed are measured on benchmark problems and a real plan; the [evaluation](https://docs.cranepm.org/en/stable/claims.html) describes the broader research questions.

- [Understand](https://docs.cranepm.org/en/stable/why.html): how purpose, authority, resources and continuity make one system.
- [Govern](https://docs.cranepm.org/en/stable/governance.html): establish the why and the grounds for decisions.
- [Plan and execute](https://docs.cranepm.org/en/stable/plan.html): plan work, schedule it and [delegate execution](https://docs.cranepm.org/en/stable/onboard.html#sessions-start-from-the-project).
- [Use](https://docs.cranepm.org/en/stable/install.html): install, [try the example](https://docs.cranepm.org/en/stable/example.html) and start your own plan.
- [Evaluate](https://docs.cranepm.org/en/stable/claims.html): explore the research questions and evidence; see the [scheduling validation](https://docs.cranepm.org/en/stable/validation.html).

The manual is at [docs.cranepm.org](https://docs.cranepm.org).

## Install

<!-- The manual includes the install text from here to its end (manual/install.md). -->
Git is a prerequisite. CranePM uses it to preserve the history of your plan and projects, record
the grounds for decisions, associate work with tasks and integrate delegated work across branches.
Version history also supports a clean working surface: keep the files the current work uses in
the working tree, and recover superseded versions from Git when needed. Agents can then work
from the active files rather than reason over parallel drafts and obsolete copies. CranePM's
full governed execution uses a versioned data home and onboarded Git repositories; the example
plan can be explored before initializing its history.

CranePM runs on Python 3.12, 3.13 or 3.14. Python 3.15
waits on OR-Tools, the solver CranePM schedules with, which has no release for it yet. CranePM
supports macOS, where it is developed, used day to day and checked in CI. CI also checks it on
Ubuntu, for information only: Ubuntu is not supported, though its checks passed for releases 2026.12.11.1 and
2026.12.11.2. No check
runs on Windows.

Install it with [uv](https://docs.astral.sh/uv/), which gives CranePM an environment of its own,
with a supported Python, and puts `cranepm` on your `PATH`. Get uv with its installer, or another way
[uv's installation guide](https://docs.astral.sh/uv/getting-started/installation/) gives, then install
CranePM:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install cranepm                  # or name a supported Python: uv tool install --python 3.14 cranepm
```

When the Python uv chooses is not 3.12 to 3.14, `--python` names one that is, and uv fetches it if you
have none. `uv tool upgrade cranepm` installs a newer release.

Or, without uv, install it with pip into an environment of its own:

```sh
python3 -m venv ~/venvs/cranepm          # python3 --version says 3.12 to 3.14; or name one, such as python3.14
source ~/venvs/cranepm/bin/activate      # in each new shell, before running cranepm
pip install cranepm
```

`pip install --upgrade cranepm` in the venv installs a newer release. The package carries the dashboard
already built, so you need no Node.js, npm or conda. `cranepm --help` lists the commands.
<!-- The install text the manual includes ends here. -->

## Run it on the example

CranePM ships an example plan: six projects beneath one root, from a one-task errand to a program
of projects, that together use every input CranePM reads. The manual's "Try the example" page
describes it.

1. Write it into a new folder:

   ```sh
   cranepm example ~/cranepm-example
   ```

   - It writes the example's data and its projects' `GOVERNANCE.md` files.
   - If you have no CranePM settings yet, it writes them to `~/.config/cranepm/config.toml`, pointing
     at the example. If you have some, it leaves them and prints the three lines to add.
   - Its dates move to the week you write it. Two tasks are late on purpose: "Send the outline to
     co-authors" and "Fix the unit bug a user reported".

2. Open the plan in the dashboard:

   ```sh
   cranepm dashboard
   ```

   - It schedules the plan and opens the dashboard in your browser.
   - It says each step as it starts, since the first schedule may take time to solve, then
     prints the dashboard's address. Ctrl-C stops it.
   - It warns that the example's data home is not a git repository, so its inputs have no history.
     Run `git init` in `~/cranepm-example/data` to keep one.

3. Try a few commands, after Ctrl-C or in another shell (activate the venv there first, if you use
   one):

   ```sh
   cd ~/cranepm-example/seminar && cranepm brief --here   # what this folder is part of, and the work ready now
   cranepm brief e8k8447m                             # one task: why, when, and what it waits on
   cranepm health                                     # what is late, will miss its deadline, or is at risk
   cranepm find gauge                                 # the nodes whose words match
   ```

`cranepm example --small <folder>` writes the small example the tests use: two projects with fixed
dates, under a root.

## Your own plan

Run `cranepm init` in the folder your projects live under. It shows where your plan will live, your
projects folder and your time zone, saves them as your settings once you say yes, and offers to let
your agents run CranePM's commands in Claude Code without asking you each time.

Then start Claude Code there and type `/cranepm:governance` (the plugin, below). Your agent reads
your projects' READMEs, asks you in chat what all your work is for, and, once you settle it, makes:

- the data home, a folder named `cranepm-data`, kept in git with a hook that checks every commit
- its root, the project above all your others, whose `GOVERNANCE.md` states the why of all your
  work
- `user.toml`: who works and when (you and the agents, with weekly hours, holidays and fixed
  blocks), and the categories and task types you use
- `nodes.jsonl`: every project, group and task, one per line, each project beneath the root

Then it brings in your first project.

On another machine, clone your data home to the same place under your home folder and run
`cranepm init` on the clone. It changes nothing in the data home, sets up that machine to use it,
and is safe to run again.

The manual's "Start your plan" page covers all of this, and how an agent tool other than Claude Code
hands its settled draft to CranePM.

Then build the plan. Each of these commands checks `nodes.jsonl` before it writes it:

- `cranepm add` adds projects and tasks.
- `cranepm edit` changes them.
- `cranepm status` records progress.
- `cranepm onboard <folder> --project <id>` makes a folder a place of a project, so a session started
  there knows which project it is in.

## The method, and its Claude Code plugin

CranePM's work runs from governance down by the decision method (`method/decision-method.md`), which
traces each choice against the working principles (`method/working-principles.md`). Both are plain
text, for any agent tool or none, and the [decision method guide](https://docs.cranepm.org/en/stable/decision-method.html) explains how to apply them to a choice.

The current Claude Code plugin provides session-start briefs, `/cranepm:governance`, which drafts a project's governance with you, `/cranepm:trace-decision`, which traces a choice and records it in the commit that makes it, lead and worker roles, and guarded execution in onboarded places. The form of a recorded decision is checked by the commit hook `cranepm onboard` installs, in any agent tool. The [execution guide](https://docs.cranepm.org/en/stable/onboard.html#sessions-start-from-the-project) describes what the plugin checks, what it instructs agents to do, and what requires configuration. The macOS shell write boundary requires the shell-prefix setting; other agent tools do not automatically inherit these controls.

Install it from the CranePM organization's marketplace, which lists the plugin as this repository's latest
release holds it, the release uv and pip install:

```sh
claude plugin marketplace add cranepm/marketplace
claude plugin install cranepm@cranepm
```

The next session starts with it.

## Cite CranePM

<!-- The manual includes the citation text from here to its end (manual/index.md). -->
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24761366-blue)](https://doi.org/10.5281/zenodo.24761366)

If you use CranePM in your work, cite it by its DOI,
[10.5281/zenodo.24761366](https://doi.org/10.5281/zenodo.24761366), and give the version you
used. The DOI names each release of CranePM that Zenodo archives and resolves to the newest; each
archived release also has a DOI of its own, on its page at Zenodo.
[CITATION.cff](https://github.com/cranepm/cranepm/blob/main/CITATION.cff) gives the citation, and on
GitHub, "Cite this repository" in the repository's sidebar gives it as APA or BibTeX.
<!-- The citation text the manual includes ends here. -->

## Contributing

To develop CranePM, or to build it from a clone, start with [CONTRIBUTING.md](https://github.com/cranepm/cranepm/blob/main/CONTRIBUTING.md).
Report a vulnerability as [SECURITY.md](https://github.com/cranepm/cranepm/blob/main/SECURITY.md) says.

CranePM is maintained by B. L. Alterman. Write to hello@cranepm.org.

## Trademark

CranePM™ and the crane logo are trademarks of B. L. Alterman, outside the code's licence. Using
the name and logo is in [brand/README.md](https://github.com/cranepm/cranepm/blob/main/brand/README.md#trademark).
