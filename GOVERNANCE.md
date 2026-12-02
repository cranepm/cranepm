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
