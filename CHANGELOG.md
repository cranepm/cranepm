# Changelog

Every release of CranePM is listed here, newest first, in the form of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). A release is named by its date, `YYYY.M.D.N`,
the Nth release of that day, as [SECURITY.md](SECURITY.md) says. The section of each release is its
GitHub Release's notes.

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
