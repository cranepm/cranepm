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

CranePM plans your work so that every task carries the reason it exists:

- Each project states its purpose, intent and objectives in a `GOVERNANCE.md`.
- Each task names the objective it serves.

It schedules the tasks around your time and the hours your AI agents can work:

- your holidays and days off
- your meetings and travel
- any other fixed blocks you enter

Every schedule:

- places each task only in hours when whoever does it is available
- puts meeting hard deadlines first, in a search that stops after a fixed amount of work
- is given even when that search finds none that meets every hard deadline
- reports each deadline it misses, with the hours it lands past it
- comes out the same from the same plan and the same moment

You read the plan in a dashboard on your own machine, in five views: Projects, Today, Calendar,
Gantt and Tasks.

CranePM is for a person who runs many projects at once, with AI agents doing part of the work, and
wants each agent session to start knowing what its work is for:

- You hold the why and decide.
- The agents work in their own tool, such as Claude Code.
- CranePM holds the plan. An agent runs `cranepm brief --here` to learn what its folder is part of,
  and its commits name their task and report its progress to CranePM on their own.

CranePM runs locally: your plan lives in plain files in a folder of your own, and nothing is sent
anywhere. The manual is at [docs.cranepm.org](https://docs.cranepm.org).

## Install

<!-- The manual includes the install text from here to its end (manual/install.md). -->
You need git, which keeps your plan's history. CranePM runs on Python 3.12, 3.13 or 3.14. Python 3.15
waits on OR-Tools, the solver CranePM schedules with, which has no release for it yet. CranePM is
developed and used day to day on macOS. CI checks it on macOS and Ubuntu. No check runs on Windows.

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
   - It says each step as it starts, since the first schedule takes up to about 15 seconds, then
     prints the dashboard's address. Ctrl-C stops it.
   - It warns that the example's data home is not a git repository, so its inputs have no history.
     Run `git init` in `~/cranepm-example/data` to keep one.

3. Try a few commands, after Ctrl-C or in another shell (activate the venv there first, if you use
   one):

   ```sh
   cd ~/cranepm-example/seminar && cranepm brief --here   # what this folder is part of, and its open tasks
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
text, for any agent tool or none, and the manual carries them.

For Claude Code, the plugin in `method/`:

- loads the working principles at the start of every session in an onboarded project, unless a
  `CLAUDE.md` the session loads already imports them
- starts every such session with the project's brief, `cranepm brief --here`, or says so when
  `cranepm` is not on PATH
- adds `/cranepm:governance`, which drafts a project's `GOVERNANCE.md` with you in chat, and with no
  plan yet, makes your data home and its root
- adds `/cranepm:trace-decision`, which traces a choice by the method and records it in the commit
  that makes it

Install it from this repository's marketplace, which holds the latest release, the one uv and pip install:

```sh
claude plugin marketplace add cranepm/cranepm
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
