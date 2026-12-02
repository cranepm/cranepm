# The decision method

How a choice in the work is decided, by the principles and guards of the working principles
(`working-principles.md`, beside this file). Judgment
under the principles settles a composition, and a guard holds a seam. The seams the guards
hold are who decides and when the work is done.

Every session runs these steps, in order, for each choice the work raises. The governance a choice
derives from is the nearest layer that states one: the project's `GOVERNANCE.md`, or, where the
project has none yet, the governance of the project above it in the plan, up to the root's, which
states the why of all the user's work.

- **The human** and **the agent:** the person who holds the work and the model that works with
  them, as the working principles' context names them.

- **Seam:** where two parties or layers meet, such as the human and the work, or one flow and
  another. The guards hold the choices made there.
- **Open question:** a choice with no grounds yet. It is recorded once, at the place it
  concerns, and waits for its grounds. Setting a question aside is a scope-of-work decision, and
  so the human's.

## The flow
The chart is the order every session runs; each numbered section below states what its step holds.

```mermaid
flowchart TD
    S1["1 choice-arises<br/>Which flow raised this choice?"] --> S2["2 serves-governance<br/>Which purpose or objective does it serve?"]
    S2 -->|serves none| OUT["Outside the work"]
    S2 --> S3["3 governing-principles<br/>Which principles govern it?"]
    S3 --> FIT{"Do the principles<br/>fit this choice?"}
    FIT -->|yes, nearly always| S4["4 grounded<br/>What does it rest on?"]
    FIT -->|no: a principle looks wrong or incomplete| STOP["Stop and bring it to the human:<br/>the principle, the choice that showed it,<br/>proposed wording. The principles untouched"]
    STOP --> HD{"The human decides"}
    HD -->|change it| CHG["The principle's wording is edited<br/>in the working principles;<br/>the commit names the choice that showed the need<br/>and the human's call"]
    HD -->|keep it| KEEP["Nothing changes"]
    CHG --> S3
    KEEP --> S3
    S4 -->|no grounds yet| OQ["Open question,<br/>recorded where it belongs"]
    S4 --> S5["5 evidence-before-ruling<br/>Write the expected answer, then read the evidence"]
    S5 --> S6["6 weigh<br/>Alternatives against the principles, existing home first"]
    S6 --> S7{"7 who-decides<br/>Is it one of human-holds-the-why's kinds?"}
    S7 -->|no| CL["The agent takes the alternative<br/>the principles favor"]
    S7 -->|yes, the principles settle it| REV["Take it, marked for the human's review<br/>with its kind and its trace"]
    S7 -->|yes, left open or cannot be undone| ASK["Ask the human:<br/>alternatives and a recommendation"]
    REV -.->|the human revises it at review| RT
    ASK --> RT["Re-trace the answer<br/>from the governance down"]
    RT --> AG{"Do the trace and<br/>the answer agree?"}
    AG -->|yes| CON["The answer becomes the content<br/>of what it concerns"]
    AG -->|no| CF["Raise the conflict to the human,<br/>naming the statement or principle it strains"]
    CF -->|human revises the answer| RT
    CF -->|human revises the governance| GV["GOVERNANCE.md revised"]
    GV --> RT
    CL --> S8["8 carried<br/>Into the structure, procedure last"]
    REV --> S8
    CON --> S8
    S8 --> S9["9 checked<br/>Do the checks show it holding?"]
    S9 -->|content does not hold| S6
    S9 --> S10{"10 is-it-done<br/>Criteria, closed loop, or judgment"}
    S10 -->|not yet| S8
    S10 -->|done| S11["11 the-decision<br/>Objective, principles, grounds, alternatives, reason<br/>in the commit message; the principles untouched"]
    RT -.->|needed a step the governance does not state| HUM["Governance gap:<br/>to the human to settle"]
```

## 1. choice-arises
A choice arises in a flow of the work, such as design, implementation, writing or analysis. The
decision returns to the flow that raised it.
- Asks: Which flow raised this choice?
- Principles: each-layer-predicts-the-next

## 2. serves-governance
A choice serves a purpose, intent or objective of the project's governance. A choice that serves
none belongs outside the work.
- Asks: Which purpose or objective of `GOVERNANCE.md` does this choice serve?
- Check: the decision's commit message names the objective it serves.
- Principles: human-holds-the-why

## 3. governing-principles
The principles that govern a choice are named before it is settled, and each is asked whether it
fits this choice. Nearly always they do, and the work goes on. When a principle looks wrong or
incomplete for the choice, the work stops and goes to the human with the principle, the choice
that showed it, and proposed wording; the working principles are not touched. The human decides. When the
human changes the principle, its wording is edited in the working principles, or in the principles brief
the project names, by a commit that names the choice that showed the need and the human's call.
When the human keeps it, nothing changes. Either way the choice is traced again from here, under
the principle as it now stands.
- Asks: Which principles of the brief govern this choice, and do they fit it?
- Check: the decision's commit message names the principles that govern it; each change to a
  principle's wording is in a commit that names the choice that showed the need and the human's
  call.
- Principles: human-holds-the-why, claims-carry-their-check

## 4. grounded
A choice rests on evidence for its content: the project's own state and what its history shows
happened, its committed outputs and sources, or what its governance or a settled decision
holds, in the home that content lives in. The record of the human's answers, wherever the
project keeps it, is history: it holds when and why each answer was given. A choice reads it to
find what was decided and where that content lives, and rests on the content in its home. An
outside source, such as a published method or a tool's documentation, frames a choice and is
provenance, never a ground: the decision names it as provenance, and the work states its
content in the project's own terms. A choice with no grounds yet is recorded as an open
question where it belongs, or set aside, which is a scope-of-work decision.
- Asks: What does this choice rest on?
- Check: the decision's commit message names its grounds. A fresh review reports a choice that
  names none, or that names an outside source or the record of the human's answers as a
  ground.
- Principles: claims-carry-their-check

## 5. evidence-before-ruling
Where a question is what is true or how the work runs, the expected answer is written first.
Then the evidence is read, from the project's repository, history, transcripts, outputs and
sources, and what was found is recorded. The reading is a read-only pass whose searches each
report a positive control. An investigation that must stay blind to the expected answer runs as
a fresh agent, since a fork inherits the conversation that holds it.
- Asks: Does the evidence already answer this?
- Check: the decision's record, and any question put to the human, cites the expected answer,
  what the evidence pass found, and its controls, as a fresh review of the record reports.
- Principles: each-layer-predicts-the-next, claims-carry-their-check

## 6. weigh
The alternatives a reader would weigh are laid out, the existing home first. Each is weighed
against the governing principles: which it follows, which it strains, and the check that would
show it holding. The guards rule alternatives in or out: search for an existing home, check a
name against its siblings and its readers, name the form mirrored, hold what the layer is for.
- Asks: Which alternative do the governing principles favor?
- Check: the decision's commit message lists each alternative with the principles it follows and
  strains, its check, and the reason for the choice.
- Principles: one-home-per-idea, names-predict-their-content, expose-what-the-layer-above-needs,
  mirror-an-existing-form, claims-carry-their-check

## 7. who-decides
The guard of human-holds-the-why holds this seam. The human who holds the project
decides the kinds human-holds-the-why names, and the agent decides every other choice, taking the alternative the governing principles
favor. Whether a choice is one of those kinds is derived from the governance and the brief, as
every choice is.

A choice of those kinds reaches the human in one of two forms, as human-holds-the-why's guard states:
- Where the governing principles settle it, the agent takes it, marked for the human's review.
  The report that hands the work back names it with its kind and its trace, and nothing of
  those kinds is presented as settled until the human accepts or revises it at review. An
  acceptance leaves it as the content of what it concerns. A revision is an answer, re-traced
  as below.
- Where the principles leave it open, it is asked. An action that cannot be undone is asked
  before it is taken, since review can revise only what can be restored.

A question to the human carries the weighed alternatives and a recommendation. The human's
answer is then re-traced from the governance down, as every choice is: which purpose or
objective it serves, and which principles favor it. The decision records that trace, never the
human as its ground, so each answer shows how the governance flows down to choices of its kind.
- Where the trace reaches the answer, the answer becomes the content of what it concerns: the
  work's claims, voice or results, a work order's scope, a user-facing name or format. A later
  decision cites that content.
- Where the answer conflicts with the flow-down, the conflict goes back to the human, naming the
  governance statement or principle it strains. The human settles it by revising the answer or
  by revising the governance, which is the human's to change. The work acts on neither until
  the trace and the answer agree.

A human answer whose re-trace needed a step the governance does not state shows a gap in the
governance, which goes to the human to settle by revising `GOVERNANCE.md` with their agent. The governance and the
principles are the human's to change.

Setting a question aside is a scope-of-work decision.

The trace is the warrant to act: a choice is acted on once its decision is recorded from the
steps above. The human's agreement, a check's output, a reviewer's finding and a subagent's
report are grounds the trace weighs, never a warrant in its place.
- Check: each choice taken for review is marked for the human's review in the report that
  hands the work back, with its kind and its trace. Each question to the human names its
  human-holds-the-why kind and what the principles leave open, or that the action cannot be undone,
  and carries the weighed alternatives and a recommendation. A question whose answer the
  governing principles already give is a finding, and its repair is the choice taken and
  marked for review. Each recorded answer names the governance statement and the principles
  its re-trace reached.
- Principles: human-holds-the-why

## 8. carried
A decision is carried into the work's structure first: the principles, then the contracts at
their seams, then the parts, with procedure last inside that structure. A subagent builds
structure from a recorded decision. What a part holds is derived through the principles, and
reaches the human only where it is one of human-holds-the-why's kinds.
- Asks: What structure does it sit inside?
- Check: each piece of content follows the settled contract it sits inside.
- Principles: each-layer-predicts-the-next, expose-what-the-layer-above-needs

## 9. checked
The checks show the content holding as it stands: a check that flags an open question stays
while the question is open. Where a check conflicts with content, the content is taken as wrong
unless the evidence shows the check wrong. Revising a check is then a decision traced like any
other, and it reaches the human only where it touches one of human-holds-the-why's kinds. A check counts
once it has caught a planted error and stayed quiet on text that holds none. A fresh review, by a reviewer that wrote nothing it checks,
counts once it has caught errors planted in a copy of the work, one of them in its source. A
finding that sends a decision to the wrong party stops the work. A statement in prohibition form
names the positive it protects, as the tentative guard of state-what-holds says.
- Asks: Do the checks show it holding?
- Check: each check that counts names the plant it caught.
- Principles: human-holds-the-why, claims-carry-their-check, state-what-holds

## 10. is-it-done
The seam is held by done-when-it-fits. Explicit acceptance criteria settle it where they exist. A loop
across an interface closes when a pass brings nothing new across it, as the side supplying the
input judges. Otherwise judgment settles it. Work that its criteria or a closed loop settle is
done when they do. Whether the whole fits is harmony, as the brief's section 2 states: the
human's judgment, made at any time.
- Check: each finished piece of work names what ended it: its criteria, its closed loop, or the
  judgment.
- Principles: done-when-it-fits, human-holds-the-why

## 11. the-decision
The decision carries what it follows from in the commit message rather than the file: its
objective, its principles, its grounds, the alternatives weighed and the reason for the choice.
The working principles are not touched. It returns to the flow that raised the choice.
- Check: the commit message that makes the decision names its objective, its principles, its
  grounds, each alternative weighed, and the reason for the choice.
- Principles: one-home-per-idea, expose-what-the-layer-above-needs, claims-carry-their-check

## Moving a choice across the seam
A choice can move across the who-decides seam as the work learns. An answer's content, read with
the principles, settles later choices of its kind, so they are taken and marked for review
rather than asked again; content stated as a rule carries a check that settles later cases.
A guard that misfires returns its seam to judgment. Moving a choice off human-holds-the-why's kinds is the human's decision.
