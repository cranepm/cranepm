# Start your plan

Your plan lives in a folder of your own, the data home. Its tree has one root: the project above all
your others, whose `GOVERNANCE.md` states the why of all your work. Every other project sits beneath
the root, so every task leads up, through its project, to that why.

You start in two steps: `cranepm init` sets up your machine, then your agent writes the root's
governance with you and makes the data home. You need CranePM ([Install](install.md)) and, for the
second step, Claude Code with CranePM's plugin:

```sh
claude plugin marketplace add cranepm/marketplace
claude plugin install cranepm@cranepm
```

Another agent tool works as well, as [From an agent](#from-an-agent) shows, without the plugin's guard, shell hold or dispatch.

## Set up your machine

If you tried [the example](example.md) and it wrote your settings, they point CranePM at the example.
Remove them first, so init offers the defaults below and your agent makes your own data home:

```sh
rm ~/.config/cranepm/config.toml     # the example's settings; under $XDG_CONFIG_HOME when that is set
```

Then run init:

```sh
cd ~/work            # the folder your projects' folders live under
cranepm init
```

Init shows its three defaults and asks once:

```text
Set up CranePM on this machine.

  data home        ~/work/cranepm-data  the folder for your plan
  projects folder  ~/work               where your projects live
  time zone        Europe/Berlin

Use these? [Y/n]
```

Press Enter to keep them. Answer `n` and it asks for each in turn, Enter keeping the one shown. The
data home is the folder you name, `cranepm init ~/plans/mine`, else the one your settings name, else
`cranepm-data` in the current folder. The projects folder is the one your settings name, else the data
home's folder; run in your home folder, init offers none, since every refresh searches the whole
projects folder for project markers, the files that name each folder's project.

Init saves these as your settings (see [Configure](configure.md)), offers to let your agents run
CranePM's commands without asking (see [Agents' permission](#agents-permission)), and ends with what
to do next. It makes no data home: your agent makes it once your root's governance is settled.

## Write your root's governance with your agent

Start Claude Code in your projects folder and type the plugin's command:

```sh
cd ~/work && claude
```

```text
/cranepm:governance
```

It sees you have no data home yet, so it starts with the root:

1. It asks what all your work is for, while it reads the README of each project in your projects
   folder. Answer by voice where your agent tool offers it, and tell it what the work is for as you
   would tell a colleague: your own words are what it drafts from.
2. It drafts the root's purpose from your answer. Once you settle the purpose, it shows you the whole
   draft at once: the intents, and the objectives each with its check (see
   [The governance interview](#the-governance-interview)).
3. When you say the draft is settled, it runs `cranepm init` with your answers; Claude Code asks you
   to approve that one command. Init makes the data home, its root and its first commit, whose
   message carries the trace: a line for each statement, naming those above it that it serves.
4. It asks which project to bring in first and what that one is for, writes its governance with you
   the same way, and adds and onboards it beneath the root. Onboarding commits the governance in the
   project's folder.

Run `/cranepm:governance` again in any project's folder to bring that project in.

Establishing the governance gives your agent grounds for decisions beyond the interview itself.
As you work, explain why you settle a choice as you do. If a choice reveals something missing
from the governance or principles, settle the gap with your agent. The resulting decision or
refinement becomes part of the work that later sessions can build on. See [the decision tracing
guide](decision-method.md#trace-a-decision-with-claude-code).

## The governance interview

The interview drafts a project's purpose, intent and objectives with you, top down.
[Write your governance](governance.md) says what each level is for and how to write it well, with
CranePM's own governance as the example.

Each statement is written `a-slug. The statement.`; the slug, lowercase words joined by hyphens,
names it, so tasks can cite it. Your agent writes every slug from the statement; you settle the
statement, and may rename its slug. Where a level above holds more than one statement, the draft names
which of them each new statement serves. What each statement serves is checked while drafting and
kept in the commit, never in the file: `GOVERNANCE.md` holds the statements alone, and CranePM prints
the trace, each intent with the purposes it pursues and each objective with the intents it shows
working, for the commit that records the governance to carry. Init's first commit carries the root's.
The purpose comes from what you say the work is for, and is settled first; then the whole draft is
shown at once, before anything is written. Your agent brings what you say up to the level each
statement belongs at, and when the project's boundaries come up it drafts a Scope with you, what is
in and the open questions, which is optional. Before any draft reaches you, a fresh agent that has not
seen your conversation reviews it against [Write your governance](governance.md). Each statement
that breaks one of its principles, your own words included, comes to you with the principle and a
proposed rewrite, and you decide; the review itself changes no statement's meaning. You see the draft as its statements alone, each naming where it came from, your words or a file, or saying it is your agent's proposal, with each gap CranePM flags, where a
statement does not yet trace to the level above, for you to settle. An objective shows one
intent working, so its check says which commitment broke: one that shows more than one is a gap.
Stop at any point and nothing is written.

## What the data home holds

```text
~/work/cranepm-data/
  GOVERNANCE.md     the root's purpose, intent and objectives
  nodes.jsonl       your plan: the root alone, with nothing beneath it yet
  user.toml         you and your agents, with default working hours, and the root's category
  .cranepm          the marker: the data home is the root's place
  AGENTS.md         the line that tells an agent session to ask CranePM
  .git/             the data home's history, with the hook that checks nodes.jsonl at every commit
```

The marker and `AGENTS.md` are there when the data home lies in the projects folder, as it does by
default; a data home elsewhere has neither, and the root has no place yet. The root's category is the
kind of work it is, from those `user.toml` registers (see [Configure](configure.md#categories-and-task-types)).
The data home's first commit holds all of it. The working hours in `user.toml` are defaults, Monday
to Friday 09:00 to 17:00 for you and every day for the agents, with US federal holidays for you, none for
the agents, and the agents' capacity of 5 at once: change them there. Your name in it is
the one git commits under. The root's `GOVERNANCE.md` is recorded by a path relative to the data home,
so every clone of the data home finds it.

Init writes your settings when you have none, or when they name this data home or none; settings
that name another data home stay as they are, and init prints the lines to set.

## On another machine

Keep the data home in git and clone it to each machine you plan from, in the place under your home
folder that suits that machine. Then run `cranepm init` on the clone:

```sh
git clone <remote> ~/work/cranepm-data     # your data home's remote
cranepm init ~/work/cranepm-data
```

It shows the same three defaults, the projects folder taken from where the data home's own place is
recorded, and changes nothing in the data home, neither its files nor its history. It sets up this
machine to use it:

- the settings, naming the data home, the projects folder and your time zone;
- the data home's pre-commit hook, which git does not clone;
- the agents' permission, offered as on a new machine.

Each step says what it did, or that it was already done, so running init again is safe. Init refuses
a folder holding files that are not a data home.

A data home whose root names its `GOVERNANCE.md` by a path under the home folder, as a data home made
by an earlier CranePM does, finds it only in the place it was made; init then names the one
`cranepm edit` that points to it relative to the data home, which every clone, the first one too,
reads alike once you push it.

Each project's governance is recorded relative to the projects folder, as its places are, such as
`workspace:code/thesis/GOVERNANCE.md`, so a machine whose projects folder lies elsewhere finds it
there. A data home made by an earlier CranePM names them by paths under the home folder; run
`cranepm fmt` once on a machine where it loads, and push, and every machine reads them alike, and
goes on reading them after you move the projects folder and set `workspace` to where it now lies.

A machine need not hold every project's repository. Where the folder a project's governance is recorded
in is absent from the projects folder, and no place in it is marked as the project's, `cranepm load` says
the project is not on this machine: its tasks still load from your data home and show in every view,
health and what-if, and only its governance is unread, so its goal is left out until you clone the
repository there. A repository you moved within the projects folder is no such project: its marker is
found where it lies now, and load stops naming the `cranepm onboard` that records the new place.

## Agents' permission

Claude Code asks before each command an agent runs. Init offers three rules for your Claude Code
settings, so an agent adds a task, reads its brief or records its status without asking you:

```text
  allow  Bash(cranepm *)
  ask    Bash(cranepm init *)
  allow  Edit(~/.cache/cranepm/drafts/**)
```

The first lets agents run every CranePM command; the second keeps Claude Code asking before
`cranepm init`, which grants these rules; the third lets agents write the drafts they hand CranePM,
such as your governance's answers, in CranePM's drafts folder, under `$XDG_CACHE_HOME` when that is
set. CranePM removes each draft once it has written it. The rules go to `~/.claude/settings.json`, or
`$CLAUDE_CONFIG_DIR/settings.json` when that is set. Init offers only the rules missing,
in one line saying what they do, and writes them when you answer yes or press Enter, so a machine
set up before a rule existed is offered that rule alone; it leaves the rest of the file as it was. Before it writes, it copies the
file as it was to `settings.json.before-cranepm` beside it. To undo, delete the three rules. Another
agent tool needs the same: let its agents run `cranepm` and its commands, other than `cranepm init`,
without asking, in whatever form that tool's settings take.

## Next

1. Register the categories and task types your plan uses: `cranepm register category research`,
   `cranepm register type writing`. Each commits its entry in the data home.
2. Bring in each further project, one you already work on or a new one: type `/cranepm:governance` in
   its folder. [Bring in a project](onboard.md#bring-in-a-project) gives the steps it takes, for
   another agent tool.

`cranepm load` refuses a data home whose projects do not lead up to one root, and `cranepm add` and
`cranepm edit` refuse a change that would leave it so: a new project names its parent, the root or a
project beneath it.

## From an agent

In Claude Code, `/cranepm:governance` does all of this for you. In another agent tool, your agent
drafts your governance with you by [the governance interview](#the-governance-interview), then passes
your settled answers to CranePM as JSON, with `--answers`:

```json
{
  "title": "Coastal work",
  "purpose": [{"slug": "know-the-coast", "text": "The coast is understood."}],
  "intent": [{"slug": "models-rest-on-measurements", "text": "Models of the coast rest on its measurements.",
              "pursues": ["know-the-coast"]}],
  "objectives": [{"slug": "models-hold", "text": "The models match the measurements.",
                  "check": "the residuals stay small", "shows": ["models-rest-on-measurements"]}],
  "scope": {"in": ["The coast's physical science."], "open": ["Whether to take on the estuary."]}
}
```

Every objective carries its `check`: the interview refuses one without. `pursues` and `shows` are
optional, and go into the trace, not the file. `scope` is optional too: it becomes the file's
`## Scope`, what is in, with its open questions under `### Open questions`.
`--answers` takes the JSON itself or a file holding it.
To revise a project's `GOVERNANCE.md`, the answers hold the whole file as it is to read after, and
`cranepm governance <folder> --revise --answers <answers>` checks them: it keeps every slug that stays,
refuses one an earlier revision retired unless it comes back as the statement it was, and with
`--settled` commits the file with the trace of each statement new, changed or retired, and the note
`--note-file` names. An open task serving an objective the revision retires is named, and the answers'
`serves`, `{"<task id>": ["<objective>", ...]}`, gives it the objectives it serves now, re-pointed in
your data home with the revision; done and cancelled tasks keep what they served. Run with no answers,
the command names the open tasks serving objectives the file as it stands no longer holds, after a hand
edit, a revert or a pull, and answers holding `serves` alone re-point them.
`cranepm governance <folder> --answers <answers>` writes a project's `GOVERNANCE.md` from it, and
`cranepm init --answers <answers>` the root's, making the data home your settings name. For init the answers
may also hold `human`, `timezone`, `workspace` and `category`, each defaulting to your settings and to
what a terminal offers. Without `--settled`, the command prints the draft, its trace and its gaps and
writes nothing; the agent shows them to you, and runs the command again with `--settled` once you have
settled the draft.

Given a data home that exists, init takes only `workspace` and `timezone` from the answers, since the
root's governance is the data home's own, and prints what it would set up until it is run with
`--settled`. From answers, init never writes the agents' permission: `cranepm init` at a terminal
offers it.
