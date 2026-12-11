# Install

```{include} ../README.md
:start-after: <!-- The manual includes the install text from here to its end (manual/install.md). -->
:end-before: <!-- The install text the manual includes ends here. -->
```

Keep CranePM's environment where it is: the commit hooks CranePM installs in each project's repository
run CranePM by that environment's Python (see [Onboard a project](onboard.md)). uv keeps it in one place
across upgrades.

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

The store is rebuilt by `cranepm load`, and by `cranepm brief`, `cranepm roadmap` and `cranepm dashboard`
whenever a file it was built from changes, in the data home or a project's GOVERNANCE.md; other commands,
such as `cranepm health` and `cranepm find`, read it as last built. The schedule cache is solved again
when the plan in the store changes, and `cranepm dashboard` writes the export afresh each time; you
never edit them, and deleting them loses nothing.
