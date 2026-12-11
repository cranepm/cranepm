# Governance of CranePM

## Purpose
- user-intent-carries. What the user intends to do, and why, carries through to the finished work, whether the user or an agent does it.
- ai-friction-falls. Working with AI costs the user less of their attention over time, and never more than their decisions need.

## Intent
- tasks-link-to-the-why. CranePM links every task to the goal it serves.
- work-is-tied-to-its-task. Each piece of an agent's work is tied to its task.
- work-flows-from-governance. CranePM derives each project's work from its governance.
- agents-work-where-the-work-lives. Agents do the work in the places where it lives.
- files-are-the-handoff. The files are the handoff between sessions, holding only what the work still uses, all of it true.
- cranepm-is-one-designed-whole. CranePM is designed as one cohesive whole.
- agents-develop-cranepm. Agents do all of CranePM's development except the decisions that are the maintainer's.
- grow-from-running. CranePM grows from what running it shows.
- design-is-evaluable. The consequences of CranePM's architectural choices are discernible through its operation.
- limits-are-enforced. The limits on agents' work, what they may do, how much, and when they stop, are enforced by CranePM's commands and hooks, never only asked of an agent in its instructions, so they hold the same whoever runs the work.
- user-chooses-work-in-cranepm. The user chooses what to work on across all their projects in CranePM.

## Objectives
- tasks-name-goals. Every task names the goal it serves. Check: every task in CranePM names a goal.
- work-reports-itself. Work an agent finishes reaches CranePM on its own, tied to its task. Check: finished work shows as done with nothing relayed by the user.
- work-lands-in-its-place. An agent's work on a task is committed in a place of that task's project. Check: every commit that names a task is in one of the places of that task's project.
- any-session-uses-cranepm. A session in any project works with CranePM without learning how CranePM works. Check: a session new to CranePM, in an onboarded project, adds a task and reads its brief with nothing relayed by the user.
- work-starts-itself. Agents start ready work without a human in the loop, choosing what to start and when from the schedule. Check: a ready agent task starts with nothing relayed by the user, and it is the ready task the schedule puts first.
- sessions-resume. A fresh session resumes from the project's state without re-deriving what earlier sessions settled. Check: a session new to a task, given its brief and the project's files, takes the task's next step and asks nothing the files already answer.
- decisions-reproduce. Two sessions given the same governance and the same state reach the same decision. Check: two fresh sessions, each tracing the same recorded choice from the same governance and state by the decision method (`method/decision-method.md`), reach the same outcome.
- views-serve-the-plan. The user reads their plan and changes it where they look at it, on any screen. Check: the user's review finds each view, on each screen they use, quick to read and to change the plan from.
- cranepm-answers-at-once. Every command, hook and check that the user or an agent runs answers while their attention is still on it. Check: the scale benchmark reports each command's answer time on a real project tree, and the user's review finds none breaks their attention.
- others-can-use-cranepm. Someone new to CranePM sets it up and runs their own work with it. Check: a person new to CranePM sets it up and runs a project from its documentation alone.
- failures-fixed-at-their-root-cause. Each failure CranePM shows is fixed once, at its root cause. Check: a fresh agent's review of the fix commits finds one fix for each failure and its cases.
- agents-carry-the-work. Agents take each piece of CranePM's development from its task to its merged commit. Check: a fresh agent's review of the development sessions finds each of the maintainer's messages an ask or a decision.
- the-day-is-decided-from-cranepm. The user decides the day's work across their projects from CranePM alone. Check: the user's review finds the day's work decided from CranePM, with no project opened to learn what it needs.
- every-limit-refuses. Every limit on agents' work refuses what it forbids. Check: each limit the agents' instructions state has a planted case that its command or hook refuses, and a review of the instructions finds no limit that is only asked.

## Scope
- CranePM holds each project's plan: its tasks, their dependencies and the goals they serve.
- CranePM schedules the plan on the time the user and the agents can actually work.
- CranePM gives each task's work its brief, and records the task's state from the commits that name it.
- Each project's own tools do that project's work; CranePM points to them and holds no copy of their logic.
