# Your plan

Your plan is `nodes.jsonl` in your data home: one node per line, each a project, a group or a task.
CranePM checks every line against its schema whenever it reads or writes the file, and writes it in one
canonical form, so a diff of the file shows only what changed.

## Projects, groups and tasks

A **project** is a why. It names its category, points to its `GOVERNANCE.md` (see
[Onboard a project](onboard.md)), and records the folders its work lives in (`places`).

Projects form a tree:

- The **root** is the project at the top. It has no parent, and its `GOVERNANCE.md` states the why
  of all your work (see [Start your plan](start.md)).
- Every other project is a sub-project: it sits under exactly one parent project, named in its
  `parent` field, so every project leads up to the root.
- Projects link through dependencies between their tasks. Work several projects share is a project
  of its own, under the lowest project above all of them, and their tasks depend on its tasks.

A **group** gathers tasks under a project or another group. Its status, dates and totals roll up from
the tasks beneath it.

A **task** is a step of doing. It has one parent, a project or a group, and carries:

| Field | Meaning |
| --- | --- |
| `title` | What the task is. |
| `purpose` | Why it exists. |
| `acceptance_criteria` | How to tell it is done: a fixed standard the work can meet, never a target that moves with your data. |
| `serves` | The objectives of its project it serves, by their slugs. |
| `owner` | `human` or `agents`. |
| `attended` | For an agents task: it needs you while it runs. |
| `type` | A registered task type. |
| `hours` | The estimate, in working hours; zero makes a milestone. |
| `status` | `not_started`, `in_progress`, `done` or `cancelled`. |
| `remaining_hours` | For a task in progress, the work left. |
| `dependencies` | Tasks or groups it waits on, finish to start, each with an optional lag. |
| `deadline` | An instant, hard or soft. |
| `start_no_earlier_than` | An instant before which it cannot start. |
| `usage` | What it uses of budget resources. |
| `archived` | Hidden from the views. Archiving a project or a group archives every node beneath it, so the views hide the whole subtree; `cranepm brief` and `cranepm health` leave it out too, each saying how many archived items it left out, and show it with `--archived`; move work that should stay live to another parent first, with `cranepm edit <id> parent=<id>`. Nothing is ever deleted. |

Every node has an id of eight characters, drawn once and never changed; commands and commit
messages name a node by it.

## Adding and changing nodes

```sh
cranepm add project title="Thesis" governance=~/work/thesis/GOVERNANCE.md category=research parent=<root id>
cranepm add task parent=k7qdm3vx title="Draft chapter 2" purpose="..." acceptance_criteria="..." \
    owner=human type=writing hours=12 serves=chapters-hold
cranepm edit rym2k4c0 hours=16 dependencies=k7qdm3vx,p2v9c0xq:4
cranepm edit rym2k4c0 'deadline={"at": "2026-12-15T17:00:00Z", "kind": "hard"}'
cranepm edit rym2k4c0 deadline=            # an empty value removes the field
```

Fields are given as `field=value` words. Lists take commas (`serves=a,b`); a dependency takes an
optional lag in working hours after a colon; `deadline` and `usage` take JSON. Every change is
checked before it is written: a mistake leaves the file as it was and says what is wrong. When your plan
does not load, say after a GOVERNANCE.md lost an objective its open tasks serve, a change that mends one
of the broken nodes is written and names what is still broken, so you mend them one at a time. Each change
is committed in the data home, with `--note` as the commit's body. Two changes made at once take
turns: the second waits for the first, up to thirty seconds, then stops with nothing written. `cranepm add`
prints the new node's id. `cranepm edit` can change a node's kind, so a group that grows a why of its own
becomes a project, keeping its id and its children.

Dependencies say what waits on what, not what comes first: among ready tasks, the schedule
chooses by deadlines, category targets and availability. To put a piece of work first, give it a
deadline: the deadline reaches back through every task it waits on, so the whole chain comes first.

## Recording progress

```sh
cranepm status rym2k4c0 in_progress
cranepm status rym2k4c0 remaining=6
cranepm status rym2k4c0 done --note "submitted to the advisor"
```

`cranepm status` sets the actual start and finish from the clock (or `--at`), and commits the change in
the data home. A done task keeps the objectives it served; when you reopen one whose objectives your
`GOVERNANCE.md` no longer holds, it names the ones it holds now, and you give them with the status:
`cranepm status rym2k4c0 in_progress serves=chapters-hold`. In a repository onboarded to CranePM,
commits report progress on their own: see [Commits report progress](onboard.md#commits-report-progress).

## Reading the plan

| Command | Answers |
| --- | --- |
| `cranepm brief <id>` | Why a task exists, when it runs, what it waits on and what waits on it. |
| `cranepm brief <project id>` | A project's governance, places, state and open tasks. |
| `cranepm find <words>` | The nodes whose words contain every word given. |
| `cranepm health` | What is late, will miss its deadline, is at risk or has slipped; budgets; each week's hours. |
| `cranepm what-if <changes>` | What would move if you made a change; nothing is stored. |
| `cranepm estimate [type=… owner=… hours=…]` | How long done work took against its estimate, by task type and owner, recent work counting more, with the time a landing by `cranepm merge` took apart, and the estimate a new task's hours suggest, close to its hours until your done work earns a correction; nothing is stored. Beta: it suggests and never changes your plan's dates, and its ratios are under test; observed on the maintainer's own plan only, at three cut-offs in 2026-11 and 2026-12 and not reproducible by others, ratios from the work done before a cut-off put the total hours of the work done after it within 5 to 35% of the time it took, where the estimates as written ran three to four times over, though a single task's suggestion is still typically off by a factor of two. |
| `cranepm diff <before> <after>` | What changed between two git revisions of your data home. |
| `cranepm baseline save <name>` | Freezes today's schedule, to compare against later. |

For `cranepm brief`, `cranepm health` and `cranepm find`, the schedule is solved once a day and reused; a change to your plan solves it again. A brief given no `--data-date` never waits for that solve: until it ends, a brief shows the plan as it stands with
provisional schedule figures, the solver's starting placement, and says so in its first line, while the
solve runs in the background. `cranepm health` and `cranepm find` wait for it.
