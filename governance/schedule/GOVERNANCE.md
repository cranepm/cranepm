# Governance of CranePM schedule

## Purpose
- work-fits-real-limits. The user's work fits the resources that actually limit it, their attention, agent sessions, model usage and the machine it runs on, on one timeline that holds both their work and their life.

## Intent
- schedule-from-real-availability. The schedule is built from when the user and the agents can actually work, with work and life on one calendar.

## Objectives
- dates-hold. The user can trust the schedule's dates without re-checking them. Check: the engine's date-math tests pass (`make check` and the engine's mutation run).
- today-shows-now. The Today view shows what to work on now, given deadlines, category targets and real availability. Check: on a small example worked out by hand, Today's order matches the hand-worked order.
- known-shapes-plan-themselves. Work of a known shape, whose tasks and deadlines follow from a few dates, enters the schedule with all of them once the user enters those dates. Check: on a small example worked out by hand, a template and its anchor dates give the hand-worked tasks and deadlines.
