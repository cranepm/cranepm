```{include} ../method/governance.md
```

## CranePM's governance

```{important}
These sections are here so you can orient yourself and understand the principles above. To draft governance with an agent, point it at the principles above, as `/cranepm:governance` does. CranePM's own walk-throughs found that an agent drafting from examples like these copies what they show and misses what they don't.
```

Names in code type, such as `work-reports-itself`, are **slugs**: the short name of one statement, which tasks cite. In these sections they refer to CranePM's own governance, quoted in full below.

CranePM is run by its own governance: one file for CranePM, the root, and one for each of two projects beneath it: the project tree and the schedule. Each is quoted whole below, as it stands in [CranePM's repository](https://github.com/cranepm/cranepm).

How the three connect, at a glance. Rounded boxes are purposes, square boxes intents, and the number is how many objectives show that intent working. The picture is drawn by hand to illustrate the flow; the files below are the source, and this picture may lag them.

```mermaid
flowchart TD
  subgraph cranepm["CranePM, the root"]
    ic(["intent-carries"])
    af(["ai-friction-falls"])
    ic --> t1["tasks-link-to-the-why · 1"]
    ic --> t2["work-is-tied-to-its-task · 1"]
    ic --> t3["work-flows-from-governance · 1"]
    ic --> t8["grow-from-running · 1"]
    af --> t8
    af --> t4["agents-work-where-it-lives · 3"]
    af --> t5["files-are-the-handoff · 1"]
    af --> t6["cranepm-is-one-designed-whole · 3"]
    af --> t7["agents-develop-cranepm · 1"]
  end
  subgraph tree["The project tree"]
    ws(["work-has-one-structure"]) --> a1["cranepm-holds-the-project-tree · 2"]
    ws --> a2["places-know-their-project · 1"]
    ws --> a3["sessions-start-from-the-project-tree · 1"]
  end
  subgraph sched["The schedule"]
    wf(["work-fits-real-limits"]) --> s1["schedule-from-real-availability · 3"]
  end
  tree -. part of .-> cranepm
  sched -. part of .-> cranepm
```

Each file is followed by its **trace** (see [How the levels connect](#how-the-levels-connect)). Follow its lines up from any objective to reach its purpose.

### CranePM

```markdown
# Governance of CranePM

## Purpose
- intent-carries. What the user intends to do, and why, carries through to the finished work, whether the user or an agent does it.
- ai-friction-falls. Working with AI costs the user the attention their decisions need and no more, at every point where work passes between them, the agents and the sessions.

## Intent
- tasks-link-to-the-why. CranePM links every task to the goal it serves.
- work-is-tied-to-its-task. Each piece of an agent's work is tied to its task.
- work-flows-from-governance. Each project's work flows from its governance down: purpose, then requirements, then specification, then execution, so each cause is fixed at the level where it lives.
- agents-work-where-it-lives. Agents do the work in the places where it lives.
- files-are-the-handoff. Each session starts with no memory and rebuilds its understanding from the files it finds, so the files are the handoff between sessions: what the work still uses stays and stays true, and what it no longer uses leaves for git history.
- cranepm-is-one-designed-whole. CranePM is designed as one cohesive whole, so using it takes the user and the agents only the attention the work needs.
- agents-develop-cranepm. Agents develop CranePM, so the maintainer uses it and decides only what is theirs.
- grow-from-running. CranePM grows from what running it shows.

## Objectives
- tasks-name-goals. Every task names the goal it serves. Check: no task in CranePM lacks a goal.
- work-reports-itself. Work an agent finishes reaches CranePM on its own, tied to its task. Check: finished work shows as done with nothing relayed by the user.
- work-lands-in-its-place. An agent's work on a task is committed in a place of that task's project. Check: every commit that names a task is in one of the places of that task's project.
- any-session-uses-cranepm. A session in any project works with CranePM without learning how CranePM works. Check: a session new to CranePM, in an onboarded project, adds a task and reads its brief with nothing relayed by the user.
- work-starts-itself. Agents start ready work without a human in the loop, choosing what to start and when from the schedule. Check: a ready agent task starts with nothing relayed by the user, and it is the ready task the schedule puts first.
- sessions-resume. A fresh session resumes from the project's state without re-deriving what earlier sessions settled. Check: a session new to a task, given its brief and the project's files, takes the task's next step and asks nothing the files already answer.
- decisions-reproduce. Two sessions given the same governance and the same state reach the same decision. Check: two fresh sessions, each tracing the same recorded choice from the same governance and state by the decision method (`method/decision-method.md`), reach the same outcome.
- views-serve-the-plan. The user reads their plan and changes it where they look at it, on any screen. Check: the user's review finds each view quick to read and to act from.
- cranepm-answers-at-once. Every command, hook and check that the user or an agent runs answers while their attention is still on it. Check: the scale benchmark reports each command's answer time on a real project tree, and the user's review finds none breaks their attention.
- others-can-use-cranepm. Someone new to CranePM sets it up and runs their own work with it. Check: a person new to CranePM sets it up and runs a project from its documentation alone.
- failures-fixed-at-their-root-cause. Each failure running CranePM shows is fixed where its root cause lives, so one fix closes every case of it. Check: a fresh review of the fix commits reports no failure showing again once fixed, and no rule that answers a single case.
- agents-carry-the-work. Agents take each piece of CranePM's development from its task to its merged commit. Check: a fresh review of the development sessions finds each of the maintainer's messages an ask or a decision.

## Scope
- CranePM holds each project's plan: its tasks, their dependencies and the goals they serve.
- CranePM schedules the plan on the time the user and the agents can actually work.
- CranePM gives each task's work its brief, and records the task's state from the commits that name it.
- Each project's own tools do that project's work; CranePM points to them and holds no copy of their logic.
```

Its trace, as the commit message carries it:

```text
- Intent tasks-link-to-the-why pursues intent-carries.
- Intent work-is-tied-to-its-task pursues intent-carries.
- Intent work-flows-from-governance pursues intent-carries.
- Intent agents-work-where-it-lives pursues ai-friction-falls.
- Intent files-are-the-handoff pursues ai-friction-falls.
- Intent cranepm-is-one-designed-whole pursues ai-friction-falls.
- Intent agents-develop-cranepm pursues ai-friction-falls.
- Intent grow-from-running pursues intent-carries and ai-friction-falls.
- Objective tasks-name-goals shows tasks-link-to-the-why.
- Objective work-reports-itself shows work-is-tied-to-its-task.
- Objective work-lands-in-its-place shows agents-work-where-it-lives.
- Objective any-session-uses-cranepm shows agents-work-where-it-lives.
- Objective work-starts-itself shows agents-work-where-it-lives.
- Objective sessions-resume shows files-are-the-handoff.
- Objective decisions-reproduce shows work-flows-from-governance.
- Objective views-serve-the-plan shows cranepm-is-one-designed-whole.
- Objective cranepm-answers-at-once shows cranepm-is-one-designed-whole.
- Objective others-can-use-cranepm shows cranepm-is-one-designed-whole.
- Objective failures-fixed-at-their-root-cause shows grow-from-running.
- Objective agents-carry-the-work shows agents-develop-cranepm.
```

- Neither purpose names a feature. Each says what holds for the user.
- `grow-from-running` pursues both purposes, as any intent may (see [How the levels connect](#how-the-levels-connect)).
- `cranepm-is-one-designed-whole` is shown working by three objectives, each with its own check.
- The Scope section is optional. It says what the project holds, and what it leaves to others.

### The project tree and the schedule

These two are projects beneath CranePM in its plan. Each states only its own part of the why (see [Governance through the project tree](#governance-through-the-project-tree)).

```markdown
# Governance of CranePM project tree

## Purpose
- work-has-one-structure. Every idea in the user's work, how it connects to the others, and where its work lives are known in one place, to the user and to every session.

## Intent
- cranepm-holds-the-project-tree. CranePM holds the ideas and how they connect; everything else stays where it lives, and CranePM points to it.
- places-know-their-project. Each place knows the project it belongs to, and CranePM and the places never silently disagree.
- sessions-start-from-the-project-tree. A session starting in any place learns from CranePM what that place is part of and what it serves.

## Objectives
- project-tree-is-true. The project tree matches the disk. Check: CranePM's reconcile check reports nothing.
- project-tree-is-complete. Every idea the user works on is in the project tree, with its parents and its places. Check: judged by the user at review.
- sessions-know-where-they-are. A session started in any place knows, before its first prompt, which project it is in and what that serves. Check: a session started in a marked place shows that project's chain, from the place up to the system's why.
- cranepm-points-to-the-why. Each project's why has one home, its own, and CranePM reaches it without holding a copy. Check: every project's pointer resolves to a GOVERNANCE.md in one of its own places.
```

Its trace, as the commit message carries it:

```text
- Intent cranepm-holds-the-project-tree pursues work-has-one-structure.
- Intent places-know-their-project pursues work-has-one-structure.
- Intent sessions-start-from-the-project-tree pursues work-has-one-structure.
- Objective project-tree-is-true shows places-know-their-project.
- Objective project-tree-is-complete shows cranepm-holds-the-project-tree.
- Objective sessions-know-where-they-are shows sessions-start-from-the-project-tree.
- Objective cranepm-points-to-the-why shows cranepm-holds-the-project-tree.
```

```markdown
# Governance of CranePM schedule

## Purpose
- work-fits-real-limits. The user's work fits the resources that actually limit it, their attention, agent sessions and model usage, on one timeline that holds both their work and their life.

## Intent
- schedule-from-real-availability. The schedule is built from when the user and the agents can actually work, with work and life on one calendar.

## Objectives
- dates-hold. The user can trust the schedule's dates without re-checking them. Check: the engine's date-math tests pass (`make check` and the engine's mutation run).
- today-shows-now. The Today view shows what to work on now, given deadlines, category targets and real availability. Check: on a small example worked out by hand, Today's order matches the hand-worked order.
- known-shapes-plan-themselves. Work of a known shape, whose tasks and deadlines follow from a few dates, enters the schedule with all of them once the user enters those dates. Check: on a small example worked out by hand, a template and its anchor dates give the hand-worked tasks and deadlines.
```

Its trace, as the commit message carries it:

```text
- Intent schedule-from-real-availability pursues work-fits-real-limits.
- Objective dates-hold shows schedule-from-real-availability.
- Objective today-shows-now shows schedule-from-real-availability.
- Objective known-shapes-plan-themselves shows schedule-from-real-availability.
```

- Each file holds one purpose, so every intent serves it without naming it (see [How the levels connect](#how-the-levels-connect)), and the trace still prints the link.
- The schedule holds one intent too, so each of its objectives shows that one.

### The principles at work

- [Principles, not procedures](#principles-not-procedures): a step and the condition behind it.
  - **A step:** "When an agent finishes a task, it marks the task done."
  - **The condition behind it:** "Work an agent finishes reaches CranePM on its own, tied to its task." This is CranePM's objective `work-reports-itself`.
- [Make each objective checkable](#make-each-objective-checkable): checks come in a few kinds, and CranePM's own show each.
  - **Mechanical**, a command anyone can run: `project-tree-is-true`, `dates-hold`.
  - **Worked by hand**, the result matches a small example worked out by hand: `today-shows-now`.
  - **Trial**, a fresh session, or a person new to the project, does the work with nothing relayed: `any-session-uses-cranepm`, `others-can-use-cranepm`.
  - **Judged**, a named reader's judgment is the standard: `views-serve-the-plan`, `project-tree-is-complete`.
  - **Observed**, something anyone can see happen: `work-reports-itself`.

## Common mistakes and their fixes

**At the wrong level**

- **A purpose that names the means.**
  - Example: "Build a dashboard for the lab's data."
  - Fix: state what holds in the world because the project exists, and move the dashboard to Intent. See [Governance flows down](#governance-flows-down).
- **An intent that states an outcome.**
  - Example: "Readers trust the results." That is a purpose.
  - Fix: state the act that earns the trust. See [Governance flows down](#governance-flows-down).
- **A task written as an objective.**
  - Example: "Draft chapter 2."
  - Fix: state the condition the chapter brings about as the objective, and let the task serve it. See [Governance flows down](#governance-flows-down).

**In a check**

- **A check nobody can run.**
  - Example: "Check: the paper is good."
  - Fix: name what is looked at, and the result that counts. See [Make each objective checkable](#make-each-objective-checkable).
- **A check that moves.**
  - Example: "Check: faster than the last release."
  - Fix: set a fixed standard. See [Make each objective checkable](#make-each-objective-checkable).

**In the wording**

- **A prohibition.**
  - Example: "No task without a goal."
  - Fix: state what holds: "Every task names the goal it serves." See [Write each statement](#write-each-statement).
- **A slug that names a position.**
  - Example: `objective-1`, which misleads once the list changes.
  - Fix: name the statement's idea. See [Write each statement](#write-each-statement).

**Across files**

- **The governance copied elsewhere.** A purpose restated in a README or in agent instructions drifts from the file.
  - Fix: point to `GOVERNANCE.md`; onboarding imports it into the agent instructions. See [the opening of this page](#write-your-governance).

### From CranePM's own history

CranePM's governance has been revised sixteen times. These are real mistakes it made, and how each was fixed.

- **An objective with no check.**
  - Before: "Every task names the project goal it serves."
  - After: "`tasks-name-goals`. Every task names the goal it serves. Check: no task in CranePM lacks one."
  - Why: an objective with no check shows nothing. The interview now refuses one. See [Governance flows down](#governance-flows-down).
- **Trace links written into a statement.**
  - Before: "tasks-link-to-the-why. CranePM links every task to the goal it serves. Pursues: intent-carries."
  - After: the same statement without "Pursues: intent-carries." The link now lives in the trace, in the commit that records the file.
  - Why: the labels were claims nothing re-checked after drafting, and one had drifted into an objective's check. See [How the levels connect](#how-the-levels-connect).
- **A procedure inside a statement.**
  - Before: "The work grows in small, running increments. A running system shows what needs constraining, and a constraint is added when an observed failure calls for it."
  - After: "`grow-from-running`. CranePM grows from what running it shows."
  - Why: "small increments" is a working practice, with its home in the commit rules; the root-cause clause already lived in another statement. See [Principles, not procedures](#principles-not-procedures).
- **An intent naming its mechanism.**
  - Before: "Each place holds a marker naming its own project, CranePM holds the places each project expects, and a check reconciles the two and reports where they disagree."
  - After: "`places-know-their-project`. Each place knows the project it belongs to, and CranePM and the places never silently disagree."
  - Why: the mechanism is the spec's to state. When the marker file was later renamed, the governance didn't have to change. See [Principles, not procedures](#principles-not-procedures).
- **Examples in a statement.**
  - Before: "CranePM holds the ideas and their connections: projects, each a why with its parents and its places, and the tasks that carry them out. Everything else, from each why's words to the science data, stays where it lives, and CranePM points to it."
  - After: "`cranepm-holds-the-project-tree`. CranePM holds the ideas and how they connect; everything else stays where it lives, and CranePM points to it."
  - Why: examples anchor every reader to the cases they name. See [Write each statement](#write-each-statement).
- **Two ideas in one statement.**
  - Before: "Each project's why lives in its own GOVERNANCE.md; CranePM links every task to the goal it serves."
  - After: "`tasks-link-to-the-why`. CranePM links every task to the goal it serves."
  - Why: the first clause repeated another statement. Without it, the intent pairs cleanly with its one objective. See [Write each statement](#write-each-statement).
- **A check nothing ran.**
  - Before: "Check: each commit that fixes an observed failure names its root cause and the level it fixed, and the maintainer's review finds no rule that answers a single case."
  - After: "Check: a fresh review of the fix commits reports no failure showing again once fixed, and no rule that answers a single case."
  - Why: nothing ever ran the first half, and a check that asks the maintainer to review everything spends the attention the purpose protects. See [Make each objective checkable](#make-each-objective-checkable).
- **A check pointing at something no reader can find.**
  - Before: "...by the decision method, reach the same outcome."
  - After: "...by the decision method (`method/decision-method.md`), reach the same outcome."
  - Why: a check has to name where its method lives. See [Make each objective checkable](#make-each-objective-checkable).
- **A slug that was a metaphor.**
  - Before: "`map-is-true`. The map matches the disk."
  - After: "`project-tree-is-true`. The project tree matches the disk."
  - Why: a metaphor makes the reader translate and is more easily misinterpreted; "project tree" says what it is with a known term. See [Write each statement](#write-each-statement).

## Revise it

When running your work shows something the governance doesn't cover, revise GOVERNANCE.md with your agent: type `/cranepm:governance` in the project's folder. The commit that records the revision carries the trace of each changed statement.
