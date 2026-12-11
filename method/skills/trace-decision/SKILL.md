---
name: trace-decision
description: 'Trace one choice in a project''s work down from the project''s governance, through CranePM''s decision method, and report the result in plain words. The outcome comes first, then the alternatives as a small table, then who decides and a recommendation. Finds the governance chain (the project''s GOVERNANCE.md and the projects above it, as `cranepm brief --here` prints them, and any principles brief or decision method the repository names) and says which files it read. Records the trace in the commit message that makes the change, or in the decision log the repository names. Use when the user says "trace this decision", "trace with the decision protocol", "trace from governance down", "run the decision method on this", or "does this serve our governance". Invoked as /cranepm:trace-decision.'
allowed-tools: Agent, AskUserQuestion, Read, Write, Edit, Bash, Grep, Glob
---

# Trace a decision

The decision method lives in `${CLAUDE_PLUGIN_ROOT}/decision-method.md`, and the working principles
it traces against in `${CLAUDE_PLUGIN_ROOT}/working-principles.md`, which this plugin loads at the
start of every session in an onboarded project. This skill runs that method on one choice and reports the result. The steps
live only in the method file: read it before section 3 and run its steps as written there. This
skill holds what the method leaves to whoever runs it: where the governance chain is, how the
result reads to the human, and where the record goes.

## 1. Name the choice

The choice is the one the user names in `$ARGUMENTS`. With no argument, it is the choice the
conversation is on. State it in one sentence. Ask the human which reading is meant only when
the sentence has two readings that would trace differently.

## 2. Find the governance chain

```bash
ROOT=$(git rev-parse --show-toplevel)
cranepm brief --here
grep -n -i -E 'brief|principle|decision (method|record|log)' "$ROOT/CLAUDE.md" "$ROOT/AGENTS.md"
grep -c -i -E 'brief|principle|decision (method|record|log)' "${CLAUDE_PLUGIN_ROOT}/decision-method.md"
```

The first command finds the repository. The second prints, in a place of a CranePM project, the
project, the chain of projects above it up to the root, and each one's `GOVERNANCE.md`; outside
every place it prints nothing, and the governance is `$ROOT/GOVERNANCE.md` alone. The third finds
the layers the repository names. The fourth is its positive control: it counts above zero, which
shows the pattern can match.

Read the root `CLAUDE.md` (or `AGENTS.md`) and the files it imports, then fill each layer:

| Layer | Read from | When the repository names none |
|---|---|---|
| Governance | the project's `GOVERNANCE.md`, as `cranepm brief --here` names it, else `$ROOT/GOVERNANCE.md` | The governance of the project above it, up the chain the brief prints. With none at all, name the missing governance in the report and point to `/cranepm:governance`. |
| Principles | the principles brief the repository names | `${CLAUDE_PLUGIN_ROOT}/working-principles.md` |
| Method | the decision method the repository names | `${CLAUDE_PLUGIN_ROOT}/decision-method.md` |
| Record | the decision log or record the repository names: where a trace finds what an earlier decision settled and the home of its content, which is the ground; and where this trace is written | `git log` read for earlier decisions; this trace goes in the commit message of the commit that makes the change |

The repository's own layer governs its work over the plugin's. When a `GOVERNANCE.md` lacks a
Purpose, an Intent or an Objectives statement, trace against what it states and name what it
lacks in the report.

## 3. Run the method

Run each step of the method from section 2 in order on the choice. Where the method ends a
trace early (a choice that serves no level of the governance or shows a governance gap, a choice
with no grounds, a choice the method puts to the human as a question), the trace ends there and
section 4 reports that outcome.

Keep for the record, step by step: the governance statement the choice serves, quoted; the
principles that govern it; its grounds, each with the command or file that shows it; the
expected answer written before the evidence, what the evidence showed, and each search's
positive control; the alternatives weighed, the existing home first.

Who decides is asked as the method's step 7 asks it: whether the choice expresses what the work
means, or cannot be undone, or only has to conform, where a principle's guard can check it, before
any kind is named. A choice of the human's reaches the human in the form step 7 gives it. A
question goes through `AskUserQuestion`, carrying the alternatives and a recommendation in
plain words. A choice taken for review is named in the report's "Who decides".

## 4. Report in plain words

The report is for a reader who has not seen the tool calls. Name each principle by its words
("one home per idea"), not its number, and leave out the method's step names. Say what any term
the report coins means. Use this order:

1. **Outcome**, one sentence: take this option, take this option for your review, outside the
   work, an open question, or yours to decide.
2. **What it serves**: the governance sentence, quoted.
3. **Why**, two to four lines: the principles that decided it and the evidence, each piece of
   evidence with the command or file that showed it.
4. **Options**, a table with at most five rows, the existing home first:

   | Option | Fits | Strains | Verdict |
   |---|---|---|---|

5. **Who decides**, last: the agent, with the action it takes next; the agent for the human's
   review, with the action, its human-holds-the-why kind and what the human reviews; or the human, with
   the decision named in plain words and a recommendation.

Name the files section 2 read in one line under the outcome.

## 5. Record

The record carries the objective, the principles (number and name), the grounds, each
alternative with what it fits and strains, and the reason for the choice. It goes where section
2 found:

- A decision log the repository names: append the record there, in the form the log already
  uses.
- Otherwise, the commit message of the commit that makes the change, in the repository's own
  commit practice (read `git log -10 --format=%B` for its subject form and trailers). In a place
  of a CranePM project the subject names the task, `<type>(<id>): <summary>`, and the commit-msg
  hook checks it with `cranepm check-commit`.

In a place of a CranePM project the record takes one form, in a commit's message and in the note a
data home writer (`cranepm add`, `cranepm edit`, `cranepm status`) is given alike, since the
commit-msg hook and the writers check it and `cranepm report` reads it; one traced decision per
commit, so every key concerns that decision:

```
<the prose: what was chosen and why, in plain words>

Objectives:
- <slug> : <how it bears on this choice>
Principles:
- <slug> : <how it bears on this choice>
Grounds: <each ground, with the command or file that shows it>
Expected: <the answer written before the evidence>
Alternatives: <each alternative, with what it follows and strains>

Serves         : workspace:<path>@<blob> | <slug>
Decision       : <take|review> | <kind> | <the choice>
Task-Status    : done
Co-Authored-By : <name> <email>
```

- Each line of Objectives and Principles relates its slug to this choice, never restating the
  statement; a section runs to the next label or blank line.
- The trailers are the message's last paragraph, one block, so git's own trailer parser reads
  them, the keys padded so their colons align. Each key is one of the closed set below, and its
  free text holds no ` | `:
  - `Serves : workspace:<path>@<blob> | <slug>`: the statement served in the task's own project,
    by its `GOVERNANCE.md`'s path in the workspace, the file's blob as committed
    (`git rev-parse HEAD:GOVERNANCE.md` in its repository) and the slug, one of the Objectives.
  - `Settled-by : workspace:<path>@<blob> | <slug>`, in the same form, only when the trace climbed
    to a project above.
  - `Decision : <take|review> | <kind> | <the choice>`: the kind `agent` for a choice the agent
    decides, else the token of one of human-holds-the-why's kinds, written beside it in the working
    principles, or of a kind the place's principles brief names; `review` for a choice taken for
    the human's review, which carries every section and its Serves, and is never of the kind `agent`.
  - `Revises : <commit> | <the choice>` for each earlier decision this one replaces, such as the
    human's revision of a choice taken for review.
  - `Confirms : <commit> | <the choice>` for an independent re-trace that reached the same outcome,
    which carries every section and its Serves, the trace it made.
  - `Accepts : <commit> | <the choice>` for the human keeping a choice taken for review, only in a
    commit whose prose quotes the human's answer, a line starting `> `.
  - `Task-Status : done` in the commit that meets the task's done-when, so the hooks close the task
    once that commit is on the place's main branch, as the merge that brings a worker's branch onto
    main does; `Task-Status : unchanged` in a commit that only records a decision about the task,
    which keeps its status.
  - `Co-Authored-By`, `Claude-Session` and `Signed-off-by`: the attribution and the sign-off.
- The hook and the writers refuse a key outside the set, a malformed value, a Serves slug not
  among the Objectives, a slug absent from the file its line names, a principle in neither the
  working principles nor the place's principles brief, a blob that is not the file as committed,
  a named file with uncommitted changes, a Settled-by with no Serves, a Revises, Confirms or
  Accepts naming no commit on the repository's main branch, and a `review` lacking any section
  or its Serves, or of the kind `agent`, a `Confirms` lacking any of them, and a task added marked
  `review | scope`, since a task serving an existing objective is the agent's to add; they note a file not on this machine. A message is checked for these when it
  holds a Decision, a Confirms, a Serves or a Settled-by, or, after the cutover, an Objectives or Principles
  section, so what it names is checked with or without a Decision; a message holding none of them is
  checked for none of these, so an untraced small choice costs nothing.
- A repository records in its place's marker its cutover, the first commit in this form; on a
  commit at or after it, an older line (`Marked-for-review:`, or a trailer outside the last
  paragraph) is refused, and `cranepm report` reads the commits before it in the older form.

A trace that ends outside the work or as an open question changes no file, so it has no commit.
A choice put to the human as a question is recorded after the human answers, with the answer
traced from the governance down as the method states. A choice taken for review is recorded
when it is taken and stands as taken; a revision at review is recorded as an answer, in a commit
of its own whose `Revises` trailer names the commit it replaces, and the human's keeping it, in a
commit whose `Accepts` trailer names the commit that took it. A record that changes no node of the
plan, such as an `Accepts` of a choice in the data home, goes in with `cranepm status <id> unchanged`.

## 6. What the trace teaches

A principle the trace applies is recorded in section 5's record, and the principles brief
stays as it stands. Where the trace shows a principle is wrong or incomplete, the outcome is
"yours to decide": the report names the principle, the decision that showed the need, and
proposed wording, and the brief section 2 found changes only after the human decides, as the
method's step 3 states. A governance gap, as the method's step 2 defines it, goes to the human
with its proof and proposed wording, and the governance changes only after the human decides.
