```{include} ../method/governance.md
```

## CranePM's governance

```{important}
These sections are here so you can orient yourself and understand the principles above. To draft governance with an agent, point it at the principles above, as `/cranepm:governance` does. An agent drafting from examples like these tends to copy what they show and miss what they don't.
```

Names in code type, such as `work-reports-itself`, are **slugs**: the short name of one statement, which tasks cite. In these sections they refer to CranePM's own governance, shown in full below.

CranePM is run by its own governance: one file for CranePM, the root, and one for each of two projects beneath it: the project tree and the schedule. Each is shown whole below, included from the file itself as it stands in [CranePM's repository](https://github.com/cranepm/cranepm).

How the three connect, at a glance. Rounded boxes are purposes, square boxes intents, and the number is how many objectives show that intent working; click a box to read the section below that holds it. The picture is drawn by hand to illustrate the flow; the files below are the source, and this picture may lag them.

```mermaid
flowchart TD
  subgraph cranepm["CranePM, the root"]
    ic(["user-intent-carries"])
    af(["ai-friction-falls"])
    ic --> t1["tasks-link-to-the-why · 1"]
    ic --> t2["work-is-tied-to-its-task · 1"]
    ic --> t3["work-flows-from-governance · 1"]
    ic --> t8["grow-from-running · 1"]
    af --> t8
    af --> t4["agents-work-where-the-work-lives · 3"]
    af --> t5["files-are-the-handoff · 1"]
    af --> t6["cranepm-is-one-designed-whole · 3"]
    af --> t7["agents-develop-cranepm · 1"]
    af --> t10["limits-are-enforced · 1"]
    ic --> t11["design-is-evaluable · 0"]
    af --> t11
    af --> t9["user-chooses-work-in-cranepm · 1"]
  end
  subgraph tree["The project tree"]
    ws(["work-has-one-structure"]) --> a1["cranepm-holds-the-project-tree · 2"]
    ws --> a2["places-know-their-project · 1"]
    ws --> a3["sessions-start-from-the-project-tree · 1"]
  end
  subgraph sched["The schedule"]
    wf(["work-fits-real-limits"]) --> s1["schedule-from-real-availability · 3"]
  end
  tree ~~~ sched
  tree -. part of .-> cranepm
  sched -. part of .-> cranepm
  click ic href "#purpose" "user-intent-carries"
  click af href "#purpose" "ai-friction-falls"
  click t1 href "#intent" "tasks-link-to-the-why · 1"
  click t2 href "#intent" "work-is-tied-to-its-task · 1"
  click t3 href "#intent" "work-flows-from-governance · 1"
  click t4 href "#intent" "agents-work-where-the-work-lives · 3"
  click t5 href "#intent" "files-are-the-handoff · 1"
  click t6 href "#intent" "cranepm-is-one-designed-whole · 3"
  click t7 href "#intent" "agents-develop-cranepm · 1"
  click t8 href "#intent" "grow-from-running · 1"
  click t9 href "#intent" "user-chooses-work-in-cranepm · 1"
  click t10 href "#intent" "limits-are-enforced · 1"
  click t11 href "#intent" "design-is-evaluable · 0"
  click ws href "#project-tree" "work-has-one-structure"
  click a1 href "#project-tree" "cranepm-holds-the-project-tree · 2"
  click a2 href "#project-tree" "places-know-their-project · 1"
  click a3 href "#project-tree" "sessions-start-from-the-project-tree · 1"
  click wf href "#schedule" "work-fits-real-limits"
  click s1 href "#schedule" "schedule-from-real-availability · 3"
```

Each file holds its statements alone. The links from each statement to the ones it serves, its **trace**, are not part of the file (see [How the levels connect](#how-the-levels-connect)).

### CranePM

[Governance source file](https://github.com/cranepm/cranepm/blob/main/GOVERNANCE.md)

```{include} ../GOVERNANCE.md
:start-after: Governance of CranePM
:heading-offset: 2
```

#### What the file shows

- Neither purpose names a feature. Each says what holds for the user.
- `grow-from-running` pursues both purposes, as any intent may (see [How the levels connect](#how-the-levels-connect)).
- `cranepm-is-one-designed-whole` is shown working by three objectives, each with its own check.
- The Scope section is optional. It says what the project holds, and what it leaves to others.

### The project tree and the schedule

These two are projects beneath CranePM in its plan. Each states only its own part of the why (see [Governance through the project tree](#governance-through-the-project-tree)).

#### Project tree

[Governance source file](https://github.com/cranepm/cranepm/blob/main/governance/project-tree/GOVERNANCE.md)

```{include} ../governance/project-tree/GOVERNANCE.md
:start-after: Governance of CranePM project tree
:heading-offset: 3
```

#### Schedule

[Governance source file](https://github.com/cranepm/cranepm/blob/main/governance/schedule/GOVERNANCE.md)

```{include} ../governance/schedule/GOVERNANCE.md
:start-after: Governance of CranePM schedule
:heading-offset: 3
```

#### What the two files show

- Each file holds one purpose, so every intent serves it without naming it (see [How the levels connect](#how-the-levels-connect)), and the trace the interview prints still writes the link.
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

CranePM's governance has been revised as its development has exposed problems. These are real mistakes it made, and how each was fixed.

- **An objective with no check.**
  - Before: "Every task names the project goal it serves."
  - After: "`tasks-name-goals`. Every task names the goal it serves. Check: every task in CranePM names a goal."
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
  - Why (a later revision changed the check again, to the one in the file above): nothing ever ran the first half, and a check that asks the maintainer to review everything spends the attention the purpose protects. See [Make each objective checkable](#make-each-objective-checkable).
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
