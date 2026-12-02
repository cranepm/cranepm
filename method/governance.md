# Write your governance

Your project's `GOVERNANCE.md` says what the project is for and how to think about the work in it. It orients anyone new to the project, a collaborator or an agent, before they explore the project, shaping how they understand its content.

It is the one home of the project's why. Every agent session started in the project reads it first, each task cites the objectives it serves, and every other file that needs the why points to it.

The governance interview, which your agent runs with you in chat when you type `/cranepm:governance` in Claude Code, drafts the file with you and gives the file its shape (see [The governance interview](../manual/start.md#the-governance-interview)). This page is about making each statement useful.

## Governance flows down

In engineering, requirements flow down: each one leads to the ones beneath it, and each one beneath traces back up to the one it serves. Governance is the same flow-down, for the decisions in your work. A single governance file has three levels:

- **Purpose**: what the project is for.
  - An outcome in the world: what holds because the project exists.
  - Its statements together are the project's goal.
- **Intent**: how the purpose is pursued.
  - The commitments the project makes to bring its purpose about. The methods, tools and formats that carry them out live in the spec and the work.
  - The spec is the project's own statement of how it does the work, in whichever document the project keeps it.
  - Each statement is something the project does.
- **Objectives**: what shows the project working.
  - Each carries its check: how anyone, given the project's state, can tell whether it holds.

Tasks come beneath the objectives. Every choice in the work traces back up the same chain: the task to its objective, the objective to its intent, the intent to its purpose.

## How the levels connect

Each level links to the one above it.

- Every purpose has an intent that pursues it.
- Every intent has an objective that shows it working.
- An intent pursues one purpose or more.
- An objective shows one intent working, so a failed check names the one commitment that broke.
- Where the level above holds several statements, each statement names the ones it serves.
- Where the level above holds one statement, everything beneath it serves that one without naming it.

The **trace** is these links written out, one line per link, as the interview prints them. It lives in the message of the commit that records the file, so `GOVERNANCE.md` holds the statements alone. The commit ties each link to the version of the file it describes, and the file's history keeps every version.

## Principles, not procedures

Governance states what must hold, and why, because it frames how we understand the work and the decision process. It never states the steps that get there: steps live in the work, in its tasks, briefs and guides.

Write what should be true, not how to make it true. A step is one way to get there. The condition behind it lets anyone, person or agent, judge any way to get there, including ways nobody wrote down.

Stating things this way leaves room for an agent to choose the means while achieving your intention.

**A procedural governance fails with an AI.** An agent given steps follows the steps instead of judging each choice against the purpose. When a step stops serving the purpose, the agent keeps executing it, and its decisions stop tracing to the why.

Means and mechanisms live in the spec and the work. The governance states what holds, and the spec states how the project makes it hold, so a new mechanism leaves the governance as it stands.

## Write each statement

**Each statement makes one claim, at its own level.**

Slugs cite statements, traces link them, and checks test them, one claim at a time.

Every part of a statement narrows what a word in it means. Why the statement matters lives in the level above it. How it is done lives in the level below. Each further claim is a statement of its own.

A statement that makes one claim reads as a plain sentence.

Each statement states what holds, in the general form the work's own cases fall under.

Each statement starts with its **slug**, the name tasks cite it by:

- A slug names its statement's idea, so it predicts the statement to anyone who meets it alone: CranePM's working principle `names-predict-their-content` ([The working principles](../manual/working-principles.md)).
- A slug stays with its statement, as written, while tasks may cite it, and a removed statement retires its slug for good. A number or a line position moves whenever a statement is added, removed or reordered, so only a slug keeps every citation pointing at its statement.

## Make each objective checkable

The check turns an objective into a test anyone can run on the project's state. It names what is looked at and the result that counts as holding. That result is a fixed standard, since a target that moves with the work never settles. Where a person's judgment is the standard, the check names whose; when and how they judge belongs to the work. Where the check follows a written method, it names where that method lives.

## Governance through the project tree

Your projects form a tree under one root, and governance flows down the tree as it flows down the levels of one file.

- The root's governance states the why of all your work. Each project beneath it states only its own part.
- Each task serves one objective or more of its nearest project, the first project above it in the tree. When a task's work serves an objective higher up the tree, it has two homes to choose from:
  - the task moves under that higher project; or
  - its nearest project gains an objective that serves the higher one, and the task serves that.

The layers also keep an agent's context small. It reads the levels a choice needs, starting from the task, and goes further up, a level or a project at a time, only when the one it holds leaves the choice open.

How deep the tree goes is set by the control you need over the work: each layer adds the specificity an agent needs to carry the work out as you intend. CranePM expects that, as models mature, fewer layers will be needed.
