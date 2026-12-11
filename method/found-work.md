# Found work

How work a worker finds along the way enters the plan, and what of it the lead starts without the
human. The lead decides from the plan's data, never from a worker's word, so a tier a worker declares
starts nothing. The lead and the worker each keep their own steps of this flow and point here.

## The flow
The chart is the whole flow; the sections below state when a found task is in scope, and what the run's
record holds.

```mermaid
flowchart TD
    F["A worker finds work beyond its next step"] --> T{"Within its own task's done-when,<br/>or a trivial fix?"}
    T -->|yes| D["The worker does it on its branch,<br/>with no new task"]
    T -->|no| A["The worker files it with cranepm add task, in the project it serves,<br/>the note carrying its trace,<br/>and lists it in its report: Added: id"]
    A --> C{"The lead runs the found-task check:<br/>cranepm check-found id --by finder --since run's start"}
    C -->|"START: every check holds"| S["The lead starts it once it is READY,<br/>as any task of its own"]
    C -->|"HELD, or any other exit"| H["It waits on the run's record,<br/>one human-owned task for the run"]
    U["A task added since the run's start<br/>that no worker's report lists"] --> H
    H --> M{"The human decides each held task"}
    M -->|"Reject: cranepm status id cancelled"| X["Cancelled"]
    M -->|"Modify: cranepm edit id"| R["The human closes the record"]
    M -->|Accept| R
    R --> S
```

## In scope
`cranepm check-found <task> --by <finder> --since <revision>` checks a task found by the worker of
`<finder>`, in a run that started at the data home's `<revision>`, against an anchor: the finder, or,
when the task fixes or continues an earlier task of the finder's project and says so by waiting on it,
that earlier task, so a fix to work done before is in scope wherever in the project that work sits.
Every anchor is read from the plan at the run's start, so neither a task found in the same run nor an
objective given to the finder during it vouches for a found task. The task is in scope when four checks
hold:
- project and parent: it lies in the anchor's project, under the anchor's parent;
- objectives: it serves only objectives the anchor served: the finder's own, never its parent's other
  tasks', since a release-wide parent serves nearly every objective and so would fence nothing;
- owner: the agents own it;
- hours: its hours are within `found_task_max_hours`, a setting of the `agents` resource in `user.toml`
  the human sets; with none set, every found task is held.

It prints each check and exits 0 when all four hold, 1 otherwise, an error included, so a lead that
cannot run it holds the task.

## The run's record
At the first task it holds, the lead adds one human-owned task for the run, "Accept, reject or modify
the work the run of <date> found", and makes each held task, of any project, wait on it, so the
schedule leaves it out of READY. Closing the record accepts what the run found, cancelling a held task
(`cranepm status <id> cancelled`) rejects it, and `cranepm edit` modifies it; the lead starts a held
task only once the record is closed.
