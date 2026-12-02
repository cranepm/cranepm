# Contract fixtures

`minimal.json` is a hand-checked data file that validates against `../dashboard-data.schema.json`. It is the positive control for the contract checks: two projects under a root, the project above all the others, which holds no task of its own, so each of the two carries the root as its one parent and the root none; fourteen tasks; and one dependency between the two projects, as the export writes them (CPM on availability; no resource conflict arises, so the leveled dates are the CPM dates). No baseline is saved and no block is fixed, so `baseline` is null, `fixedBlocks` empty, and every `slipped` false and `baselineFinish` null; `availability` holds each role's working hours over the week (The schedule's span and availability, below).

The fixture satisfies both critical-path invariants that `tests/oracle/test_k9_invariants.py` checks.

## Ids

Every node's id is eight characters of Crockford's base32 alphabet (`0123456789abcdefghjkmnpqrstvwxyz`), drawn once, opaque, and unique across projects and tasks. The fixture's ids were drawn at random when the one id form replaced the project-prefixed slugs, and handed out in the old ids' order, so the export lists the fixture in the order it did before and every hand-derived value below stands as it was. Tasks and dependencies are listed in the export's order: projects by id, tasks by their nearest project and then id, comparing each hyphen-separated part as a number when it is all digits and as text otherwise. In the derivation below, fx names the paper and tk the talk. The root's id, added with the root, was drawn at random among the ids that sort after both projects', so the root is listed last and the views' first project stays the paper.

| Node | Title | Id |
| --- | --- | --- |
| fx | Fixture paper (project) | `0ga8bnxh` |
| fx task 1 | Gather sources | `d370knsv` |
| fx task 2 | Analysis (group) | `hnc9x8q1` |
| fx task 3 | Run analysis | `j8x8j1cf` |
| fx task 4 | Review analysis | `kvksfbxw` |
| fx task 5 | Alternative analysis | `jn5w539n` |
| fx task 6 | Write draft | `s45tvwmk` |
| fx task 7 | Draft submitted to co-authors | `e3vnz0s7` |
| fx task 8 | Collect conference dates | `f84kdjss` |
| fx task 9 | Order poster tube | `qm4gpp99` |
| fx task 10 | Archive analysis data | `24z3375t` |
| tk | Fixture talk (project) | `ta3jcmwy` |
| tk task 1 | Draft talk outline | `wv0fmx0q` |
| tk task 2 | Make slides | `vzqq7f7r` |
| tk task 3 | Rehearse talk | `z4h6m1d6` |
| tk task 4 | Talk at group meeting | `yqkddq13` |
| root | Fixture work (project, the parent of fx and tk) | `xbsm4k8p` |

## Assumptions

- Data date: `2026-11-16T14:00:00Z`, Monday 09:00 America/New_York (EST, UTC-5).
- The human role's display name is "Alex" (`humanName`), from the name of the `human` resource in the inputs.
- The human's availability (role `human`, display name Alex in the inputs): Monday to Friday, 09:00 to 17:00 New York, which is 14:00 to 22:00Z in November. No holidays fall between 16 and 25 November 2026 (Veterans Day is 11 November, Thanksgiving 26 November).
- Agents' availability: the same weekly hours, 8 h a day, 5 sessions at a time.
- No fixed blocks.
- No resource conflict arises: the human's tasks (wv0fmx0q, kvksfbxw, s45tvwmk, z4h6m1d6) do not overlap, and at most two agent tasks run at once. The CPM dates are therefore also the leveled dates.

## Conventions used in the hand computation

These are the scheduling conventions the fixture's values follow; the engine's tests check the engine against them.

- **Working hours.** A task's `hours` is its duration. Durations and lags count working hours on the owner's availability. Hour `h` counts working hours from the data date: Monday 16 November is h0 to h8, Tuesday h8 to h16, Wednesday h16 to h24, Thursday h24 to h32, Friday h32 to h40. A start at `h` is written at the beginning of that working hour; a finish at `h` is written at the end of the working hour before it, so a finish at the end of a day is that day's 22:00Z, never the next day's 14:00Z. A milestone's start and finish are the same instant, written as a finish.
- **Instants as working hours.** A deadline or start-no-earlier-than instant is read as the number of working hours from the data date to it.
- **Done** tasks keep their actual dates and are not scheduled: `lateFinish` null, `critical` false.
- **In progress**: the actual start is kept; the finish is the data date plus `remainingHours`.
- **Cancelled** tasks are excluded from scheduling: `start`, `finish` and `lateFinish` are null. Dependencies pass through them: in the forward pass a cancelled task sits at zero duration at its predecessors' finish, and in the backward pass at its successors' late start.
- **Backward pass.** Total float is computed over the whole network, across both projects and through the dependency between them. A final task, one with no successor in either project, takes as late finish its own project's finish, or its own deadline when that is earlier. Any other task takes the earliest of its successors' late starts (less lag), and its own deadline when that is earlier. A project's finish is the latest finish among its tasks.
- **Binding deadline.** `bindingDeadline` names the task whose own deadline sets a task's late finish, directly or carried back from a successor (through cancelled tasks too); null when the project's finish sets it, for done and cancelled tasks, and for groups. Among candidates for the late finish the earliest wins; on equal instants a deadline wins over the project's finish, and between deadlines the id first in natural order wins.
- **Total float** is the working hours from `finish` to `lateFinish`; it is negative when `lateFinish` is before `finish`. A task is critical when its total float is zero or less.
- **Groups** are summaries: start is the earliest child start, finish the latest child finish, `lateFinish` the latest child late finish, and `critical` is true when a child is critical. A group carries no hours of its own: its `hours` is the sum of its children's hours, cancelled children excluded, so hnc9x8q1 has 16. A group's status is derived from the tasks beneath it: cancelled when every task is cancelled, done when every task is done or cancelled and at least one is done, in progress when any task has started or is done, otherwise not started. hnc9x8q1 is in progress because j8x8j1cf has started; it carries no remaining hours or actual dates, so its `remainingHours` is null and its `start` is the rollup of its children. hnc9x8q1 is the fixture's one group (`kind` "group"): a group carries no type, owner or acceptance criteria, so its `type`, `owner` and `acceptanceCriteria` are null; every other task's `kind` is "task". A milestone has zero duration, so its `hours` is 0.
- **`ready`**: the task is not started, every predecessor (passing through cancelled ones) is done, and its start-no-earlier-than date is at or before the data date.
- **`percentComplete`**: work done over the estimate, in hours. A done task is 100; a task in progress is (estimate minus remaining) over estimate; not started, cancelled and milestones are 0. Groups and projects weight the tasks beneath them that are not cancelled by estimate hours.

## The network

| Task | Title | Status | Owner | Hours | Predecessors | Other |
| --- | --- | --- | --- | --- | --- | --- |
| d370knsv | Gather sources | done | human | 8 | | actual 2026-11-12 14:00Z to 22:00Z |
| hnc9x8q1 | Analysis | in_progress | human | parent of j8x8j1cf, kvksfbxw | | |
| j8x8j1cf | Run analysis | in_progress | agents | 8, remaining 4 | d370knsv | actual start 2026-11-13 14:00Z |
| kvksfbxw | Review analysis | not_started | human | 8 | j8x8j1cf, lag 2 h | |
| jn5w539n | Alternative analysis | cancelled | human | 6 | kvksfbxw | |
| s45tvwmk | Write draft | not_started | human | 8 | jn5w539n | |
| e3vnz0s7 | Draft submitted to co-authors | not_started | human | 0 (milestone) | s45tvwmk | hard deadline 2026-11-20 22:00Z |
| f84kdjss | Collect conference dates | not_started | agents | 3 | | start no earlier than 2026-11-16 20:00Z; soft deadline 2026-11-16 22:00Z |
| qm4gpp99 | Order poster tube | not_started | agents | 1 | | |
| 24z3375t | Archive analysis data | not_started | agents | 12 | kvksfbxw | |
| wv0fmx0q | Draft talk outline | not_started | human | 4 | | |
| vzqq7f7r | Make slides | not_started | agents | 6 | wv0fmx0q, **s45tvwmk (other project)** | |
| z4h6m1d6 | Rehearse talk | not_started | human | 3 | vzqq7f7r | |
| yqkddq13 | Talk at group meeting | not_started | human | 0 (milestone) | z4h6m1d6 | hard deadline 2026-11-20 22:00Z |

e3vnz0s7 and yqkddq13 are named deadlines: milestones whose titles name them.

## Forward pass

- d370knsv: done; 2026-11-12T14:00:00Z to 2026-11-12T22:00:00Z (actual).
- j8x8j1cf: in progress; start 2026-11-13T14:00:00Z (actual). 4 h remaining from h0: finish h4, 2026-11-16T18:00:00Z.
- kvksfbxw: j8x8j1cf's finish h4 plus 2 h lag: start h6, 2026-11-16T20:00:00Z. 8 h: finish h14, 2026-11-17T20:00:00Z.
- jn5w539n: cancelled; passes through at kvksfbxw's finish, h14.
- s45tvwmk: start h14, 2026-11-17T20:00:00Z. 8 h: finish h22, 2026-11-18T20:00:00Z.
- e3vnz0s7: milestone at s45tvwmk's finish, h22: 2026-11-18T20:00:00Z.
- f84kdjss: start no earlier than 2026-11-16T20:00:00Z, h6. 3 h: finish h9, 2026-11-17T15:00:00Z.
- qm4gpp99: start h0, 2026-11-16T14:00:00Z. 1 h: finish h1, 2026-11-16T15:00:00Z.
- 24z3375t: after kvksfbxw, start h14, 2026-11-17T20:00:00Z. 12 h: finish h26, 2026-11-19T16:00:00Z.
- wv0fmx0q: start h0, 2026-11-16T14:00:00Z. 4 h: finish h4, 2026-11-16T18:00:00Z.
- vzqq7f7r: after wv0fmx0q (h4) and s45tvwmk (h22): start h22, 2026-11-18T20:00:00Z. 6 h: finish h28, 2026-11-19T18:00:00Z.
- z4h6m1d6: start h28, 2026-11-19T18:00:00Z. 3 h: finish h31, 2026-11-19T21:00:00Z.
- yqkddq13: milestone at h31, 2026-11-19T21:00:00Z.
- hnc9x8q1 (parent): start = j8x8j1cf's 2026-11-13T14:00:00Z; finish = kvksfbxw's 2026-11-17T20:00:00Z.

Project finishes: fx at h26 (24z3375t), 2026-11-19T16:00:00Z; tk at h31 (yqkddq13), 2026-11-19T21:00:00Z.

## Backward pass and float

Final tasks (no successor in either project): e3vnz0s7, f84kdjss, qm4gpp99, 24z3375t in fx; yqkddq13 in tk. s45tvwmk is not final: it has e3vnz0s7 in its own project and vzqq7f7r in the other.

- yqkddq13: final; tk's finish h31, its hard deadline h40 is later. Late finish h31, 2026-11-19T21:00:00Z. Float 0. Critical.
- z4h6m1d6: late finish = yqkddq13's late start, h31. Float 0. Critical. Late start h28.
- vzqq7f7r: late finish = z4h6m1d6's late start, h28, 2026-11-19T18:00:00Z. Float 0. Critical. Late start h22.
- wv0fmx0q: late finish = vzqq7f7r's late start, h22, 2026-11-18T20:00:00Z. Float from h4 to h22: 18 h. Not critical.
- 24z3375t: final; fx's finish h26. Late finish 2026-11-19T16:00:00Z. Float 0. Critical. Late start h14.
- qm4gpp99: final; fx's finish h26, 2026-11-19T16:00:00Z. Float from h1 to h26: 25 h. Not critical.
- f84kdjss: final; fx's finish h26, but its soft deadline 2026-11-16T22:00:00Z is h8, earlier. Late finish h8, 2026-11-16T22:00:00Z. Float from h9 to h8: -1 h. Critical: the deadline cannot be met, and it is reported, not hidden.
- e3vnz0s7: final; fx's finish h26, its hard deadline h40 is later. Late finish h26, 2026-11-19T16:00:00Z. Float from h22 to h26: 4 h. Not critical.
- s45tvwmk: successors e3vnz0s7 (late start h26) and vzqq7f7r (late start h22). Late finish h22, 2026-11-18T20:00:00Z. Float 0. Critical, through the dependency into tk: e3vnz0s7 alone would give it 4 h. Late start h14.
- jn5w539n: cancelled; passes through at s45tvwmk's late start, h14.
- kvksfbxw: successors jn5w539n (passing through to h14) and 24z3375t (late start h14). Late finish h14, 2026-11-17T20:00:00Z. Float 0. Critical. Late start h6.
- j8x8j1cf: late finish = kvksfbxw's late start h6 less the 2 h lag = h4, 2026-11-16T18:00:00Z. Float 0. Critical.
- hnc9x8q1 (parent): late finish = latest child late finish, kvksfbxw's 2026-11-17T20:00:00Z. Critical, since j8x8j1cf and kvksfbxw are.
- d370knsv (done) and jn5w539n (cancelled): `lateFinish` null, not critical.

Critical: hnc9x8q1, j8x8j1cf, kvksfbxw, s45tvwmk, f84kdjss, 24z3375t, vzqq7f7r, z4h6m1d6, yqkddq13. Each project's own longest chain sits at float 0: j8x8j1cf, kvksfbxw, 24z3375t in fx, and s45tvwmk, vzqq7f7r, z4h6m1d6, yqkddq13 into tk's finish. f84kdjss is critical at -1 h because its deadline is earlier than its project's finish. Anchoring each project at its own finish matters here: anchored at the network's latest finish (h31), 24z3375t would show 5 h of float instead of 0.

Binding deadlines: only f84kdjss's own soft deadline (h8) sets a late finish, so f84kdjss's `bindingDeadline` is "f84kdjss". e3vnz0s7's hard deadline (h40) is later than fx's finish (h26) and yqkddq13's (h40) later than tk's finish (h31), so neither binds; every other task's late finish comes from its project's finish through its successors, and f84kdjss has no predecessor to carry its deadline back to. Every other task's `bindingDeadline` is null: d370knsv (done), jn5w539n (cancelled) and hnc9x8q1 (a group) by rule, the rest because no deadline sets their late finish.

## The task that held each task up

`heldUpBy` names as its `task` the predecessor whose finish plus lag set an open task's start, through a cancelled predecessor to the task that set its finish, with `kind` `dependency`; null when the data date or the start-no-earlier-than date sets the start. No task here waits for a resource, so every `kind` here is `dependency` and no hold carries a `resource`, which a hold carries exactly when its `kind` is `resource` (the engine's tests and `../../tests/contract/test_export_contract.py` cover that case).

- j8x8j1cf: resumes at the data date, h0; d370knsv finished on 12 November. Null.
- kvksfbxw: j8x8j1cf's finish h4 plus 2 h lag, h6, later than the data date. j8x8j1cf.
- s45tvwmk: its one dependency, jn5w539n, is cancelled and passes through at kvksfbxw's finish, h14. kvksfbxw, which is not in s45tvwmk's own `dependencies`.
- e3vnz0s7: s45tvwmk. 24z3375t: kvksfbxw. vzqq7f7r: s45tvwmk (h22), later than wv0fmx0q (h4). z4h6m1d6: vzqq7f7r. yqkddq13: z4h6m1d6.
- f84kdjss: its start-no-earlier-than date, h6. Null. qm4gpp99 and wv0fmx0q: the data date. Null.
- d370knsv (done), jn5w539n (cancelled), hnc9x8q1 (a group): null by rule.

## Late, slipped and attended

- `late`: an open task whose deadline is before the data date. f84kdjss's soft deadline, 2026-11-16T22:00:00Z, and the hard deadlines of e3vnz0s7 and yqkddq13, 2026-11-20T22:00:00Z, are all after the data date, 2026-11-16T14:00:00Z, so every `late` is false.
- `lateHours`: the calendar hours an open task's scheduled finish lands past its deadline, 0 when it meets it. f84kdjss finishes Tuesday 17 November 15:00Z, 17 calendar hours after its soft deadline, Monday 16 November 22:00Z: 17, so it will miss its deadline. e3vnz0s7 finishes Wednesday 18 November 20:00Z and yqkddq13 Thursday 19 November 21:00Z, both before their hard deadline, Friday 20 November 22:00Z: 0. Every other task has no deadline, and the group none by rule: null.
- `slipped` false and `baselineFinish` null throughout, and `baseline` null: no baseline is saved.
- `attended`: no node is attended agent work, so every `attended` is false, the group's by rule.

## Segments and today

A segment is a run of an open task's working slots from its start (its resume, for a task in progress) to its finish; working time is 14:00 to 22:00Z each weekday.

- j8x8j1cf: h0 to h4, 2026-11-16 14:00 to 18:00Z.
- kvksfbxw: h6 to h14: Monday 20:00 to 22:00Z and Tuesday 14:00 to 20:00Z.
- s45tvwmk: h14 to h22: Tuesday 20:00 to 22:00Z and Wednesday 14:00 to 20:00Z.
- f84kdjss: h6 to h9: Monday 20:00 to 22:00Z and Tuesday 14:00 to 15:00Z.
- qm4gpp99: Monday 14:00 to 15:00Z. wv0fmx0q: Monday 14:00 to 18:00Z.
- 24z3375t: h14 to h26: Tuesday 20:00 to 22:00Z, Wednesday 14:00 to 22:00Z, Thursday 14:00 to 16:00Z.
- vzqq7f7r: h22 to h28: Wednesday 20:00 to 22:00Z and Thursday 14:00 to 18:00Z.
- z4h6m1d6: Thursday 18:00 to 21:00Z.
- None for the milestones e3vnz0s7 and yqkddq13, the done d370knsv, the cancelled jn5w539n and the group hnc9x8q1.

`today` holds the tasks with a segment on Monday 16 November in New York, in the order their first segment starts, then natural id order: at 14:00Z j8x8j1cf, qm4gpp99 and wv0fmx0q; at 20:00Z f84kdjss and kvksfbxw.

## The schedule's span and availability

`scheduleSpan` runs from the Monday that begins the data date's week, Monday 16 November 00:00 in New York, 05:00Z, to the Monday after the week of the latest finish. The latest finish is yqkddq13's, Thursday 19 November 21:00Z, so the span ends on Monday 23 November 00:00 in New York, 05:00Z, and it holds one week: `scheduleSpan` is `2026-11-16T05:00:00Z` to `2026-11-23T05:00:00Z`. `fixedBlocks` and `availability` cover the same span.

Each role works Monday to Friday, 09:00 to 17:00 New York, 14:00 to 22:00Z; no holiday or exception falls in the week and no block is fixed, so each weekday holds one interval per role, 14:00 to 22:00Z, and Saturday and Sunday hold none. Five days and two roles give ten entries, in start order, then role: at each start `agents` before `human`.

| Day | agents | human |
| --- | --- | --- |
| Mon 16 | 14:00 to 22:00Z | 14:00 to 22:00Z |
| Tue 17 | 14:00 to 22:00Z | 14:00 to 22:00Z |
| Wed 18 | 14:00 to 22:00Z | 14:00 to 22:00Z |
| Thu 19 | 14:00 to 22:00Z | 14:00 to 22:00Z |
| Fri 20 | 14:00 to 22:00Z | 14:00 to 22:00Z |

## Readiness

qm4gpp99 and wv0fmx0q are ready: not started, no predecessors, no start-no-earlier-than date. f84kdjss waits for its start-no-earlier-than date (h6, after the data date). kvksfbxw, s45tvwmk, e3vnz0s7, 24z3375t, vzqq7f7r, z4h6m1d6 and yqkddq13 wait for predecessors that are not done. d370knsv, hnc9x8q1, j8x8j1cf and jn5w539n are not "not started".

## Percent complete

- d370knsv 100; j8x8j1cf (8 - 4) / 8 = 50; every other task 0.
- hnc9x8q1: children j8x8j1cf (8 h, 4 done) and kvksfbxw (8 h, 0 done): 4 / 16 = 25.
- Project fx: tasks that are not cancelled, d370knsv (8, 8 done), j8x8j1cf (8, 4 done), kvksfbxw (8), s45tvwmk (8), e3vnz0s7 (0), f84kdjss (3), qm4gpp99 (1), 24z3375t (12): 12 / 48 = 25.
- Project tk: nothing done: 0.
- The root: every task beneath it that is not cancelled, fx's eight (48 h, 12 done) and tk's four, wv0fmx0q (4), vzqq7f7r (6), z4h6m1d6 (3), yqkddq13 (0): 12 / 61 = 19.672131147540984.

## Project rollups

- fx: start d370knsv's 2026-11-12T14:00:00Z; finish 24z3375t's 2026-11-19T16:00:00Z; complete false.
- tk: start 2026-11-16T14:00:00Z (wv0fmx0q); finish yqkddq13's 2026-11-19T21:00:00Z; complete false.
- The root: start fx's 2026-11-12T14:00:00Z; finish tk's 2026-11-19T21:00:00Z; complete false. Its goal is its purpose statement. Every task's nearest project is fx or tk, so a final task's late finish is anchored at fx's or tk's finish, and no float moves.
