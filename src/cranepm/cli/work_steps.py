"""The work steps: how an agent or a person works one task, the one source every surface that gives them
renders or quotes.

Each step is one exact form, a command with `{id}` where the task's id goes, filled with ID_PLACEHOLDER
(`step`) where a surface names the step for any task, and with the task's id where a brief names it for one:
- read the brief, BRIEF_COMMAND, the task's whole work order;
- start it, START_COMMAND, before the work's first edit (docs/SPEC.md section 7);
- commit in the convention, the subject form the commit convention holds (cranepm/cli/commits.py SUBJECT_FORM);
- file work found along the way, FOUND_WORK_COMMAND, under the goal it serves, not done in the task
  (FOUND_WORK_CLAUSE);
- correct a task, CORRECT_COMMAND;
- report, REPORT_COMMAND, its line for each task the work added, ADDED_LINE.
PLACE_FILES is the one list of a place's instruction files, which a brief points to.

The surfaces: AGENT_LINE, the line `cranepm onboard` writes in a place's agent instructions (cranepm/cli/onboard.py),
the steps' one written home, which every session and subagent there reads; a task brief's rows
(cranepm/cli/brief.py); and the plugin's subagents, the skills, the manual, CONTRIBUTING.md and AGENTS.md, which
quote each form whole (tests/test_forms.py).
"""

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import SUBJECT_FORM
from cranepm.domain.model import Status

ID_PLACEHOLDER = "<id>"
BRIEF_COMMAND = TECHNICAL_NAME + " brief {id}"
START_COMMAND = TECHNICAL_NAME + " status {id} " + Status.IN_PROGRESS.value
FOUND_WORK_COMMAND = TECHNICAL_NAME + " add task"
FOUND_WORK_CLAUSE = "under the goal it serves, not done in the task"
CORRECT_COMMAND = TECHNICAL_NAME + " edit {id}"
REPORT_COMMAND = TECHNICAL_NAME + " report {id}"
ADDED_LINE = "Added: " + ID_PLACEHOLDER  # the report's line for each task the work added
PLACE_FILES = ("CLAUDE.md", "AGENTS.md", "CONTRIBUTING.md")  # a place's instructions for those who work there


def step(command: str, ident: str = ID_PLACEHOLDER) -> str:
    """A step's command for the task `ident`, by default for any task, as `<id>`."""
    return command.format(id=ident)


AGENT_LINE = (f"Before working on a task, run `{step(BRIEF_COMMAND)}` and start it with `{step(START_COMMAND)}` "
              f"before your first edit; commit as `{SUBJECT_FORM}`; add work found along the way with "
              f"`{FOUND_WORK_COMMAND}` {FOUND_WORK_CLAUSE}; correct a task with `{step(CORRECT_COMMAND)}`; "
              f"and report the work with `{step(REPORT_COMMAND)}`.")
