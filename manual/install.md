# Install

You need Python 3.12, 3.13 or 3.14, and git, which keeps your plan's history. Python 3.15 waits on
OR-Tools, the solver CranePM schedules with, which has no release for it yet. CranePM is developed and
used day to day on macOS. CI checks it on macOS and Ubuntu. No check runs on Windows.

Install it with [pipx](https://pipx.pypa.io), which gives it an environment of its own and puts
`cranepm` on your `PATH`:

```sh
pipx install cranepm                     # or name a supported Python: pipx install --python python3.14 cranepm
```

pipx installs with its own default Python; when that is not 3.12 to 3.14, `--python` names one that is.
Without pipx, install it with pip into an environment of its own:

```sh
python3 -m venv ~/venvs/cranepm          # python3 --version says 3.12 to 3.14; or name one, such as python3.14
source ~/venvs/cranepm/bin/activate      # in each new shell, before running cranepm
pip install cranepm
```

The dashboard comes built inside the package, so nothing else is needed: no Node.js, npm or conda.
`pipx upgrade cranepm` installs a newer release, or `pip install --upgrade cranepm` in the venv. Keep
the environment where it is: the commit hooks CranePM installs in each project's repository run it by
this Python (see [Onboard a project](onboard.md)); pipx keeps its environment in one place across upgrades. Check the
install:

```sh
cranepm --help
```

To build CranePM from a clone instead, see [Contribute](contribute.md).

## The dashboard

The dashboard is a web page served on your own machine; it reads one file, the export CranePM writes.
`cranepm dashboard` does the whole round: it loads your plan when it has changed, schedules it,
writes the export and opens the dashboard in your browser, saying each step before it takes it, since
scheduling a large plan takes a while:

```text
$ cranepm dashboard
reading your plan from the data home ~/work/cranepm-data...
scheduling 214 tasks...
writing the dashboard's data to ~/.local/share/cranepm/dashboard-data.json, at data date 2026-11-30 14:00 UTC...
opening the dashboard in your browser...

the dashboard is running; open it at
http://127.0.0.1:53117/
Ctrl-C stops it
^C
stopped the dashboard
```

A step that fails is named before its error, such as `cranepm: scheduling your plan failed:`.

The export is written to `dashboard-data.json` beside CranePM's store, by default
`~/.local/share/cranepm/dashboard-data.json`; `--out` writes it elsewhere. `--no-browser` prints the
dashboard's address without opening it, and `--port` serves it at a port of your choice.

## Where CranePM keeps things

| What | Where |
| --- | --- |
| Your settings | `~/.config/cranepm/config.toml` (or under `$XDG_CONFIG_HOME`) |
| Your plan, the data home | a folder you choose, named in the settings |
| CranePM's store, a cache of the plan | `~/.local/share/cranepm/cranepm.db` (or under `$XDG_DATA_HOME`) |
| The day's schedule, a cache | beside the store, `cranepm.db.schedule` |
| The lock one solve at a time holds | beside the store, `cranepm.db.schedule.lock` |
| The dashboard's export | beside the store, `dashboard-data.json` |

The store and the schedule cache are rebuilt whenever a file they were built from changes, in the data
home or a project's GOVERNANCE.md, and `cranepm dashboard` writes the export afresh each time; you
never edit them, and deleting them loses nothing.
