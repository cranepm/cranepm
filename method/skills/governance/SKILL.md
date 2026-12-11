---
name: governance
description: Drafts a project's governance, its purpose, intent and objectives, with the person who holds the project, in chat, from what they say the work is for, and has CranePM check and write it as the project's GOVERNANCE.md (`cranepm governance`), then adds and onboards the project, which commits it in the project's folder. A fresh agent reviews every draft against the principles of Write your governance before the person sees it. With no data home yet, it does the same first for the root of the person's plan, makes the data home through `cranepm init`, and then brings in the first project. Use after `cranepm init`, when a project has no governance or its governance is to be written or revised, or when `cranepm onboard` refuses a folder whose governance is missing. Invoked as /cranepm:governance.
allowed-tools: Agent, Read, Write, Edit, Bash, Grep, Glob
---

# Governance

A project's governance states the purpose it serves, the intent behind it, and the objectives
that show it working. Nothing derives it: the person who holds the project is its source
(`${CLAUDE_PLUGIN_ROOT}/working-principles.md`, section 1). So the draft starts from the person's own
words about what the work is for; the project's files fill in around those words. CranePM checks
the settled draft and writes it.

Every message to the person is short, in plain words, with each CranePM term said in a phrase the
first time it appears. A draft reaches the person as its statements alone, each with its source, as "How a draft is shown"
says.

## Where the person stands

`cranepm load` says which case holds:

- It loads: the plan exists, and the project is the repository this session runs in, or, outside
  one, the folder the person names.
- It says `no data home yet at <folder>`: the machine is set up and the plan is not. The root comes
  first, then the first project, both without asking whether to.
- It says `no data home: give --data-home, or set cranepm_data`: the machine is not set up. The
  person runs `cranepm init` in a terminal, then types `/cranepm:governance` again.
- Any other error: show it in its own words, and stop.

The root is the project above all the person's others. Its governance states the why of all their
work; each project's governance states only its own part, and serves the root's.

## What the work is for

The first message asks the person, in one open question, what the work is for: for the root, all
their work; for a project, this one. It invites them to answer by voice where they can, and to tell
you what the work is for as they would tell a colleague. Nothing is drafted before they answer, since
a purpose guessed from files names what the work does, never what it is for.

As the interview opens, before that first message, read the page of principles whole,
`${CLAUDE_PLUGIN_ROOT}/governance.md`, and, for the root, the settings,
`${XDG_CONFIG_HOME:-$HOME/.config}/cranepm/config.toml`, whose `workspace` line names the projects
folder. You keep the page's text for every draft and every review that follows.

While they answer, one Explore agent reads the evidence: for the root, each folder in the projects
folder, by its README, or, without one, its agent instructions and top-level files; for a project, its
README, agent instructions, docs, manifests and the subjects of its recent commits, with the
governance of the projects above it that `cranepm brief --here` prints. It returns what the files say
the work is for, what it commits to and how it is pursued, quoted briefly with `file:line`, and marks
any inference as inference.

## The draft

The purpose comes from the person's words. Each purpose is one outcome that holds in the world
because the work exists. Draft it, with the title, the short name of the work, taken from the same
words, and get the person's yes before drafting further.

Once the purpose is settled, draft every intent and objective at once. Each intent is how the work
pursues a purpose; each objective is a checkable state that shows one intent working, with its check,
so a failed check names the commitment that broke. The draft says what the person and the project's
own files show: each commitment the evidence holds that bears on the work's why reaches the draft, at
its own level, and the person settles it. The person changes what they want, and the next message
shows the draft again.

Each statement you offer names its source: the person's own words, or the file it came from, by
`file:line`. A statement the evidence does not hold is your proposal, and you offer it as yours. The
source is the statement's check, the one the person runs before settling it (the working principle
`claims-carry-their-check`, `${CLAUDE_PLUGIN_ROOT}/working-principles.md`).

Every statement is written to the principles of Write your governance, the page you read as the
interview opened: one claim at its own level, stating what holds, in the general form the work's own
cases fall under. A statement given as an instruction is written as the state it aims at, and a
mechanism, tool or step is moved to the level below, both without asking. You write every slug; the
person may rename one and is never asked to write one.

The person speaks from inside the work, in its specifics. You bring each specific up to the level its
statement belongs at, and you offer that yourself, with each draft.

A project's boundaries, what it takes on and what it leaves open, belong in its Scope, beside the
statements: what is in, and the open questions recorded but not pursued. When the boundaries come
up, you draft the Scope with the person. It stays optional.

## A fresh agent reviews every draft

Every draft, the purpose alone, the whole draft and each revision, is reviewed before it reaches the
person, by an agent that reads the page of principles and the person's words and none of the drafting
conversation.
It judges the statements as written, where the drafting agent reads them with its own intent in mind.

The review names every statement that breaks a principle, whatever its source, the person's own
words included, since naming a defect changes no meaning. Each goes to the person with the principle
it breaks and a proposed rewrite, and the person decides. Meaning comes from the person and the
evidence, so the review itself rewrites no statement's meaning.

In Claude Code, launch it with the Agent tool, `subagent_type` general-purpose, which starts with no
context, and wait for its answer. Its prompt holds everything it reads, so it reads no file:

- the page of principles, its whole text, as you read it;
- the draft, its statements alone, under their headings;
- the person's own words: every message they wrote about the work, verbatim;
- its task: judge each statement against the page's principles: it makes one claim at its own
  level, with its why in the level above and its how in the level below; it states what holds; its
  slug and its words predict their content to the readers who use them (the working principle
  `names-predict-their-content`, which the page cites); and an objective's check is one the page's
  "Make each objective checkable" describes. Every statement is judged alike, whoever wrote it.
  Return one finding for each principle a statement breaks, naming the statement's slug, the
  principle in the page's words, and a proposed rewrite that keeps the person's wording wherever the
  principle allows;
- its answer: the findings alone, or "none".

Each finding goes to the person in the short line after the draft: the statement's slug, the
principle it breaks and the proposed rewrite. The draft changes as the person decides.

Where no subagent can be launched, you review the draft in a second pass: take up the page again
first, then judge each statement against the same principles and write the findings in the same form
before they go to the person. A second pass by the drafting agent is the weaker check, so the fresh agent
reviews every draft wherever one can be launched.

## How a draft is shown

A draft reaches the person as its statements alone, each with its source, in one block as
`GOVERNANCE.md` will hold them: the title, then each heading with its statements, slug first, each
followed by its source in a few words, and the Scope when there is one. The source is shown to the
person beside its statement; the answers CranePM reads hold each statement's own words alone. One
short line after the block asks what the work does that the draft leaves out, and invites changes,
or "settled", after each gap CranePM flags and each question from the review, one plain line each; nothing else surrounds it. Only the
person knows what is missing, so the question is theirs to answer, never the reviewer's.
Each statement and check is the shortest sentence that carries its one claim.

## CranePM checks and writes it

Each command you run is one `cranepm` command, alone, so the rules `cranepm init` offers let it run
without asking the person. What you hand CranePM reaches it by path: the answers' JSON and a commit's
note are each a file you write with the Write tool in CranePM's drafts folder, at the path
`cranepm governance --help` prints beside the answers' form, where init's rule lets you write without
asking, and the command names the file. A draft's file is rewritten as the draft
changes, and CranePM removes it once it has written what the file holds.

`cranepm governance <folder> --answers <file>` checks the draft and prints it as it would be written,
its trace, what it refuses and the gaps it flags, and writes nothing; the root's folder is the data
home's, the `cranepm_data` line of the settings. What CranePM refuses, you fix in the draft; each gap
it flags goes to the person, who settles it. A whole draft goes from you to CranePM's check, then to
the fresh review, then to the person with the review's findings beside it. Each change the person
makes goes through CranePM's check again before it is shown.
On their "settled", one command writes it:

- the root: `cranepm init --answers <file> --settled`, which makes the data home, its root and its
  first commit. Claude Code asks the person to approve this command; say so first.
- a project: `cranepm governance <folder> --answers <file> --settled`.

## Add and onboard the project

The settled project goes beneath the project it serves, the root for the first project:
`cranepm add project`, with a category registered in the data home (init registers `general`).
Then `cranepm onboard <folder> --project <id> --note-file <file>` makes the folder a place of the
project and commits, in the folder's repository, the new GOVERNANCE.md, the marker and the agent
instructions' lines, under the project's own id, so no task is needed for it. The note is the
commit's decision record (the decision method's step 11, `${CLAUDE_PLUGIN_ROOT}/decision-method.md`):

- **Objective**: the project states its governance, so every choice in it can derive from one.
- **Principles**: human-holds-the-why, claims-carry-their-check and one-home-per-idea.
- **Grounds**: the source each statement named as the person settled it: their words, the
  `file:line` evidence, or your proposal.
- **Trace**: the trace the `--settled` run printed.
- **Reason**: the person settled each statement, knowing its source.

After the root, the first project is the one the person picks from those the Explore agent found.
`cranepm brief --here` in the project's folder then prints the project and the chain above it.

## Revising a GOVERNANCE.md

A project's GOVERNANCE.md is revised as it was drafted: with the person, under the same principles,
reviewed by a fresh agent and shown as its statements alone, each with its source. The revision starts from the file as it
stands, and its answers hold the whole file as it is to read after: each statement that stays keeps
its slug, since tasks cite it, and each names what it serves, since the file holds no links. A
statement left out retires its slug for good, so the person settles each retirement with the rest.

`cranepm governance <folder> --revise --answers <file>` checks the revision as it checks a first
draft, refuses a slug an earlier revision retired unless it comes back as the statement it was, and prints the draft with its trace: each
statement new or changed, with what it serves, and each slug retired. On the person's "settled",
`cranepm governance <folder> --revise --answers <file> --note-file <file> --settled` commits the file
alone in the folder's repository, as the project's own record, its message the note and the trace.
The note is the decision record onboarding's is, its reason each change the person settled.
GOVERNANCE.md changes through this command alone, so every revision's commit carries its trace.

An open task of the project that serves an objective the revision retires would leave the plan
unable to load, so the printed draft names each such task, with what it serves, under "Open tasks
of project". Put each to the person with the revised objectives, as a statement is put, and give
their answers in the answers' `serves`, `{"<task id>": ["<objective>", ...]}`: the settled run is
refused until each has one, and then commits the file and re-points those tasks in the data home.
Done and cancelled tasks keep what they served. When a GOVERNANCE.md changed outside this command,
by a hand edit, a revert or a pull, `cranepm governance <folder> --revise` with no answers names the
open tasks serving objectives the file no longer holds, and answers holding `serves` alone re-point
them, the file unchanged.
