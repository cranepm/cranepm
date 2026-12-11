# Configure

CranePM reads two kinds of configuration: your settings, which say where things are on this machine,
and `user.toml` in your data home, which says who works when and which categories and task types
your plan uses.

## Settings

`~/.config/cranepm/config.toml` (under `$XDG_CONFIG_HOME` when that is set) holds three settings, each
optional; `cranepm init` writes them:

```toml
cranepm_data = "~/work/cranepm-data" # the data home: user.toml and nodes.jsonl
workspace = "~/work"                 # the folder your projects' places are recorded relative to
display_zone = "Europe/Berlin"       # the time zone dates are shown in
```

With no `cranepm_data`, give `--data-home` to the commands that read the plan. With no `workspace`, CranePM
checks no places and `cranepm onboard` asks you to set one. With no `display_zone`, dates show in your
machine's time zone.

Keep the data home outside every repository you share: it is your plan, and CranePM refuses one inside
its own source tree. Keep it in git, and every change to your plan has a history: `cranepm add`, `cranepm edit`,
`cranepm status`, `cranepm onboard`, `cranepm register`, `cranepm fmt` and `cranepm baseline save` each commit
their change there, and only it, so a change you are making by hand stays yours to commit.

## user.toml

`user.toml` holds the resources and their availability, the registries of categories and task
types, and the settings of `cranepm health`. Times of day are `"HH:MM"`; instants are TOML date-times in
UTC, such as `2026-11-16T14:00:00Z`.

### Resources and availability

Enter working hours, holidays, exceptions and recurring commitments in the configuration below. External calendars are entered through these availability inputs; automatic calendar import is not available in this release.

Two resources are roles that do work: `human`, you, and `agents`, your AI agents. Every task is
owned by one of them.

```toml
[[resources]]
id = "human"
name = "Ada"                       # shown in the dashboard wherever it names the human
kind = "renewable"
unit = "hours"
capacity = 1
attended_share = 0.5               # the human only: 0.25, 0.5, 0.75 or 1

[resources.availability]
timezone = "Europe/Berlin"
holidays = "us-federal"            # or "none"
weekly = { mon = [["09:00", "17:00"]], tue = [["09:00", "12:00"], ["13:00", "17:00"]] }
exceptions = [{ day = 2026-12-24, ranges = [] }]
fixed_blocks = [{ title = "Seminar", start = 2026-11-18T13:00:00Z, end = 2026-11-18T14:00:00Z,
                  rrule = "FREQ=WEEKLY;BYDAY=WE" }]

[[resources]]
id = "agents"
name = "Agents"
kind = "renewable"
unit = "hours"
capacity = 3                       # example; init defaults to 5
found_task_max_hours = 2           # the agents only: the most hours of a found task the lead starts without you
session_gap_hours = 1              # a longer gap between a task's commits ends a work session

[resources.availability]
timezone = "Europe/Berlin"
holidays = "none"
weekly = { mon = [["07:00", "23:00"]], tue = [["07:00", "23:00"]] }
```

- `weekly` gives each day's working ranges; a day left out has no hours. A range may end at `"24:00"`,
  the day's end, so `[["00:00", "24:00"]]` is the whole day; it cannot start there.
- `exceptions` change one date's ranges; an empty list makes it a day off.
- `fixed_blocks` take time out of a role's availability, such as meetings or travel; `rrule` repeats
  a block, in the iCalendar recurrence form.
- `holidays = "us-federal"` takes the U.S. federal holidays off, as observed.

A task owned by the agents can be attended: it needs you while it runs, so it is scheduled only
where you are available too, and it takes `attended_share` of your capacity. Mark such a task with
`attended=true`.

A task a worker finds along the way and files is started by the lead without you only when its hours
are within `found_task_max_hours`, among the other checks
[Sessions start from the project](onboard.md#sessions-start-from-the-project) names; with none set, every found
task waits for you.

A task's brief shows its time on task once a commit names it: its effort, the work sessions its commits
show, kept apart from the wall-clock time it took and the working time of its calendar inside that span. A gap between two
commits longer than its owner's `session_gap_hours`, 2 hours when unset, ends one session. A task `cranepm merge` landed
shows its landing apart, the time from its last work commit to the merge, which is the machine's, running the check
before it lands; its effort omits the landing.

A resource of `kind = "budget"` is a fixed quantity, such as money or compute, in its `unit`; tasks
state what they use of it with `usage`, and `cranepm health` reports any overrun. Budget usage is tracked, not a constraint in the scheduler.

### Categories and task types

Every project has a category and every task a type, each from a registry in `user.toml`:

```toml
[[categories]]
name = "research"
weekly_target_hours = 15

[[categories]]
name = "service"
one_at_a_time = true               # its tasks never run at the same time

[[task_types]]
name = "code"
```

Add to a registry with `cranepm register category <name>` or `cranepm register type <name>`; adding a
project or a task never registers a new value. `cranepm register` commits its entry in your data home.

A weekly target counts your hours in the calendar week, Monday to Sunday, your attended share of
attended agent work included. When a category falls behind its target in the current week, the
scheduler favours its tasks; `cranepm health` reports every week's hours against each target, and the
hours you have left free.

### Health

```toml
[health]
at_risk_float_hours = 8            # an open task with less total float, in working hours, is at risk
```

### Estimator

```toml
[estimator]
half_life_days = 28                # a done task counts half as much in `cranepm estimate` every this many days
```
