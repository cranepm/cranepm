# Contribute

To develop CranePM, or to run it from its source, build it from a clone of its repository. How to
set up a clone, check a change and send it is in
[CONTRIBUTING.md](https://github.com/cranepm/cranepm/blob/main/CONTRIBUTING.md).

In a clone set up that way, two things run from the clone rather than from the package:

- `make dashboard` builds the dashboard from the clone's `frontend/` and then opens it as
  `cranepm dashboard` does, so it shows the views as the clone holds them;
  `make dashboard DASHBOARD_DATA=/path/to/file.json` writes the export elsewhere. `make help` lists
  every target.
- The Claude Code plugin installs from the clone, so the plugin and the CLI are one version:

```sh
claude plugin marketplace add "$PWD"    # in the clone: its marketplace, read in place
claude plugin install cranepm@cranepm
```
