# The views

`cranepm dashboard` opens the dashboard on your plan, scheduled afresh ([Install](install.md#the-dashboard)). It has five views; the filter bar over
Projects, Gantt and Tasks narrows them by project, category, task type and status, and a search box
finds tasks by their words.

Every view draws a task the same way: its fill colour is its status, its border marks the critical
path or the selection, one icon shows its task type and another who does its work: a person for you,
a bot for unattended agents, a bot with a speech bubble for attended agents. Maths written between
`$…$` in titles and purposes is typeset.

## Projects

A card per project: its goal, its progress, its next task, and a warning for a deadline it will
miss. Choosing a project opens its tasks.

## Today

Your day, in your time zone. A timeline with a lane each for you, attended agents and unattended
agents sits above three agendas listing each one's tasks for the day. Counts of late, will-miss and
slipped tasks open their lists: late is an open task whose deadline has passed; will miss, one the
schedule finishes after its deadline, with the hours it lands past it; slipped, one finishing later
than in the saved baseline.

## Calendar

Fixed blocks and scheduled tasks on a grid, days across and hours down, over a day, three days, the
work week, a week or a month. The hours outside each role's availability are hatched, yours one way
and the agents' the other, so the calendar shows where work can and cannot go. A task's border marks
whose work it is: solid for yours, dashed for attended agents', dotted for unattended agents'.
Hovering a task shows its card; clicking it opens its detail.

## Gantt

Every task on a timeline, nested under its project and groups, with arrows for its dependencies. Each
project's row sits inside its parent project's row, as in the project tree, the root at the top; a project that holds sub-projects starts open. The float between a task's finish and its
late finish shows how far it can slip; a late finish before the finish is negative float, coloured by
the deadline that binds it.

The Gantt opens on today. A project's or group's bar spans the tasks beneath it that the filters
show, open work unless you show done work too, and the timeline reaches back only as far as those
bars. The Today button beside the date picker brings the chart back to today from wherever you have
scrolled or stepped.

## Tasks

The tasks as cards grouped by status, nested by their groups; on a wide enough screen the lists stand
side by side. Selecting a task opens its detail: its purpose, its acceptance criteria, what held it
up, its dates and its deadline.

## Health, on the command line

`cranepm health` prints, in order: late tasks; tasks that will miss their deadlines, hard ones first,
with the hours each lands past it; tasks at risk, critical ones and those with less float than your
threshold; tasks slipped against the baseline; budget overruns; and for every week of the schedule,
each category's hours against its weekly target and the hours you have left free.
