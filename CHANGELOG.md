# Changelog

Every release of CranePM is listed here, newest first, in the form of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). A release is named by its date, `YYYY.M.D.N`,
the Nth release of that day, as [SECURITY.md](SECURITY.md) says. The section of each release is its
GitHub Release's notes.

## [2026.12.2.4] - 2026-12-02

### Added

- **A Validation page.** The manual shows how good and how fast CranePM's schedules are: its solver
  against the best known answers on the PSPLIB problems, its speed on plans of 100 to 400 tasks, and
  the maintainer's own plan, with the machine and limits each ran under.

### Fixed

- **The schedule cache holds data only.** The day's schedule, `cranepm.db.schedule` beside the store,
  is a SQLite file holding the schedule as JSON text, where it was a Python pickle, which runs code
  when it is read: whoever could write that file could run code as you the next time CranePM read it.
  A cache CranePM cannot read as its form is solved again and replaced. The first command after the
  upgrade solves the plan once.
- **The checks pass in any time zone.** The tests run in a scratch home and a fixed time zone, so they
  pass on any machine and never read your own settings; the checks' first runs failed on GitHub's UTC
  machines.
- **The dashboard's not-built message.** In a clone, `cranepm dashboard` with no built views names a
  build command that runs without activating the environment.

## [2026.12.2.3] - 2026-12-02

### Added

- **A DOI to cite.** Zenodo archives each release of CranePM from now on, under one DOI that names
  them all. The README and the manual cite CranePM by it, with its badge, and CITATION.cff gives it,
  so GitHub's "Cite this repository" does too.
- **Pictures of the views.** The manual's page on the dashboard's views shows a picture of each of the
  five, drawn from `cranepm example`'s plan, the Tasks view with one task's detail open.

### Fixed

- **The checks on every Python and on Ubuntu.** The checks give each Python they name, 3.12, 3.13 and
  3.14, an environment that installs, and run on Ubuntu 24.04, where the browser the tests use
  installs. Their first run, on 2026.12.2.2, failed on both.
- **The manual's footer.** Every page of the manual ends in its copyright, with the holder and year
  the LICENSE gives, where it ended "© Copyright .".
- **What the schedule promises for hard deadlines.** The README and the spec say what holds: the
  scheduler puts meeting hard deadlines first and searches within a fixed amount of work, and when it
  finds no schedule that meets them all, it still gives one and reports each miss. They no longer say
  that a deadline it misses cannot be met.

## [2026.12.2.2] - 2026-12-02

### Changed

- **Installs with uv.** The README and the manual give uv as the way to install CranePM,
  `uv tool install cranepm`, and `uv tool upgrade cranepm` for a newer release: uv brings a supported
  Python, so you need not find one first. pip into an environment of its own stays the alternative.

### Fixed

- **The README's badges.** The Python badge names each Python the checks run, 3.12, 3.13 and 3.14; the
  checks badge shows the checks of the latest release, which now run on each push to main; and the docs
  badge reports the manual's stable version and links to https://docs.cranepm.org.

## [2026.12.2.1] - 2026-12-02

The first public release.

### Added

- **Governance per project.** Each project states its purpose, intent and objectives in a
  `GOVERNANCE.md`, and every project sits beneath one root that states the why of all your work.
- **Tasks that carry their why.** Each task names the objective it serves. `cranepm brief` gives a
  task's why, when and what it waits on, and `cranepm brief --here` tells a session what its folder
  is part of. Commits that name a task report its progress on their own.
- **Scheduling on real availability.** The schedule places each task only in hours when whoever does
  it can work, around holidays, days off, meetings, travel and other fixed blocks. It reports a
  deadline it cannot meet, with the hours it lands past it, and comes out the same from the same plan
  and the same moment.
- **The dashboard.** The plan in five views on your own machine: Projects, Today, Calendar, Gantt and
  Tasks (`cranepm dashboard`).
- **The Claude Code plugin.** It loads the working principles and the project's brief at the start of
  every session in an onboarded project, and adds `/cranepm:governance` and
  `/cranepm:trace-decision`.
- **Agent-drafted governance.** `/cranepm:governance` drafts a project's `GOVERNANCE.md` with you in
  chat, from what you say the work is for, and with no plan yet, makes your data home and its root.
- **An example plan.** `cranepm example` writes six projects beneath one root that use every input
  CranePM reads.
