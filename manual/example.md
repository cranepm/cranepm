# Try the example

CranePM ships an example plan to try before writing your own: six projects, from a one-task errand to a
program of projects, that together use every input CranePM reads, beneath one root.

```sh
cranepm example ~/cranepm-example
cranepm dashboard
```

The root, **Wave research**, states the why of all of Alex's work; its `GOVERNANCE.md` sits in the
data home, which is its place, a folder where a project's work lives. Beneath it, the six projects:

- **Renew the cluster account**: an errand of one task with a soft deadline.
- **Department seminar**: a talk whose figures wait on the paper's analysis, with the seminar's day
  as a milestone with a hard deadline.
- **Wave-tank program**: the parent of the next three projects, with its own annual report to a funder.
- **Breaking-wave paper**: nested groups, agent work Alex attends (work that needs Alex while it runs),
  work done, in progress and set aside, and maths in its task titles.
- **Tank toolkit 2.0**: a software release, agents writing the code and Alex reviewing it, with an
  archived group of old work the views hide.
- **Field trial**: work that waits on the toolkit's release and cannot start before set dates.

The plan belongs to one person, Alex, working with AI agents. Its `user.toml` holds Alex's working
hours with a lunch break, holidays, a weekly group meeting, a short day and a day off, the agents'
hours, a budget for model usage, and categories with weekly targets, one of them worked one task at
a time.

`cranepm example` writes the plan into a new folder:

```text
~/cranepm-example/
  data/                    the data home: user.toml, nodes.jsonl, a saved baseline, and the root's
                           GOVERNANCE.md, its marker and an AGENTS.md
  errand/                  each project's place, holding its GOVERNANCE.md, its marker and an AGENTS.md
  seminar/
  wave-tank/               the program's place, with its three projects' places inside it
    paper/
    toolkit/
    field-trial/
```

A place's marker, `.cranepm`, names the project the folder belongs to. `cranepm onboard` writes two
lines in each place's `AGENTS.md`. One imports the place's governance. The other gives an agent the steps
of working a task, from `cranepm brief <id>` to `cranepm report <id>`.
[Onboard the folder](onboard.md#onboard-the-folder) quotes both. So an agent session started in a
place, Claude Code's or another tool's, knows to ask CranePM what that place is part of and what its
tasks are for.

When you have no settings yet, it writes them, pointing CranePM at the example: `cranepm_data`,
`workspace` (the example folder, which its places are relative to) and `display_zone` (your machine's time zone).
When you have settings, it leaves them as they are and prints the three lines to use instead.
[Start your plan](start.md#set-up-your-machine) removes the settings it wrote before you make your own plan.

`cranepm dashboard` warns that the example's data folder is not a git repository. A data home in
git keeps the history of every change to your plan; run `git init` in `~/cranepm-example/data` to
give the example one.

## Its dates are this week's

The example's dates are written around one Monday, and `cranepm example` moves every one of them by
whole weeks, so that Monday is the Monday of the week you run it; a time of day stays as it is.
Holidays stay on their own dates. So the plan is current, and two tasks are late on purpose:

- **Send the outline to co-authors**, in the paper, whose soft deadline was last week's Thursday;
- **Fix the unit bug a user reported**, in the toolkit, in progress, whose hard deadline was last
  week's Friday.

Every other deadline falls 18 days or more after this week's Monday. The saved baseline,
`first-plan`, is the plan as it stood the night before this week, when two estimates were smaller,
so `cranepm health` also lists the tasks that have slipped since. `cranepm example` solves that plan
on your machine when it writes the example, so it takes a while, and says so before it
starts.

`cranepm dashboard` solves the plan afresh each time it runs. The first of `cranepm health` and `cranepm find` that day waits while CranePM solves it, and the commands after it that day reuse that schedule unless the plan changes. A `cranepm brief` does not wait for the full solve: before it ends, the brief shows provisional schedule figures and says so in its first line. See [Validation](validation.md) for measured timings.

## Things to try

```sh
cd ~/cranepm-example/seminar
cranepm brief --here       # the project this folder belongs to, its governance and the work ready now
cranepm brief e8k8447m     # one task: why it exists, when it runs, what it waits on
cranepm health             # what is late, will miss its deadline, is at risk or has slipped
cranepm find gauge         # the nodes whose words match
cranepm what-if edit 80vbjc90 hours=16    # what would move if a task took longer; nothing is stored
```

`cranepm brief e8k8447m` shows a task of the seminar waiting on one of the paper's:

```text
e8k8447m  Make the figures for the talk
Status     : not_started
Owner      : agents
Est. Hours : 4
Project    : f0tvwqt4  Department seminar
Serves     : talk-given
Type       : code
Remaining  : none
To start   : cranepm status e8k8447m in_progress

WHY
Show the fitted spectra at a size a room can read.

DONE WHEN
- Figures build from the talk's repository.

GOAL
Tell the department what the wave tank shows about breaking waves.
...
WAITS ON
- 60gbxx8e  Fit the $f^{-4}$ tail of each spectrum  [in_progress]  ...
- e61rfdde  Outline the talk  [not_started]  ...
```

## What the schedule promises

The schedule CranePM gives holds to these:

- each task is placed only in hours its owner can work, pausing across nights, weekends, holidays and
  fixed blocks;
- missing a hard deadline weighs before anything else, then a soft deadline, then a weekly target, then
  finishing early;
- with the same software versions, the same plan at the same data date, the moment the schedule counts as now, gives the same schedule;
- a deadline the schedule will miss is reported, with the hours it lands past it, never hidden.

It does not promise that a hard deadline is met: when none of the schedules CranePM finds meets it,
it still gives one and reports the miss. Nor does it promise the best schedule: the solver stops after
a fixed amount of work and gives the best it found. The contract is the spec's
[scheduling behavior](https://github.com/cranepm/cranepm/blob/main/docs/SPEC.md#5-scheduling-behavior).

### When a deadline will be missed

`cranepm health` lists such a task under WILL MISS, and under LATE once its deadline has passed. The
example's outline is both:

```sh
cranepm health                                 # WILL MISS: each task and the hours past its deadline
cranepm brief azmc30n5                         # what it waits on, what waits on it, the deadline that binds it
cranepm what-if edit azmc30n5 hours=1          # what would move if it took less work
cranepm what-if edit azmc30n5 owner=agents     # or if the agents took it
cranepm edit azmc30n5 owner=agents             # the change you choose, made
```

A new deadline is tried and made the same way, `what-if edit` and then `edit` with `deadline=`, in the
form [Your plan](plan.md#adding-and-changing-nodes) shows.

## The small example

`cranepm example --small <folder>` writes instead the small example the tests use: two projects under a root, a paper
and a talk, with thirteen tasks and fixed dates in November 2026.
