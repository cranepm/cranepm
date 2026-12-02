# Onboard a project

A project's why lives in a `GOVERNANCE.md` in its own folder, and CranePM points to it. Onboarding a
folder makes it a place of a project: sessions started there know which project they are in, and the
commits made there report their task's progress to CranePM.

## Bring in a project

A project comes to CranePM in one of two states: a repository you already work in, with its git history,
its own agent instructions and perhaps its own commit hooks, or an idea with no folder yet. Each path
below runs from a data home with its root, `~/work/cranepm-data` (see [Start your plan](start.md)),
with the category `research` and the task type `writing` registered; `<root id>` is the id
`cranepm init` printed, each `cranepm add` prints the id of what it adds and commits it in the
data home, and `cranepm onboard` commits its change there too.

### An existing project

1. Write its governance from what the repository already shows. Its README, its documentation and
   its git history usually say what the project is for and how it is pursued. Start Claude Code in the
   repository and type `/cranepm:governance`: your agent reads them and interviews you (see
   [The governance interview](start.md#the-governance-interview)), writes `GOVERNANCE.md` once you
   settle the draft, and goes on to the steps below for you. In another agent tool, your agent hands
   its settled draft to CranePM (see [From an agent](start.md#from-an-agent)). Leave the file
   uncommitted: onboarding commits it in step 4.

   ```sh
   cd ~/work/survey && claude          # then type /cranepm:governance
   ```

   When the repository already holds a `GOVERNANCE.md`, the interview writes no new one: your agent
   reads that file and brings it into the form [below](#the-form-of-governancemd) with you.

2. Add its project beneath the root:

   ```sh
   cranepm add project title="Survey" governance=~/work/survey/GOVERNANCE.md category=research parent=<root id>
   ```

3. List what onboarding will change. The dry run lists every change, then names each commit-msg or
   post-commit hook of the repository's own, which onboarding never overwrites:

   ```sh
   cranepm onboard ~/work/survey --project <project id> --dry-run
   ```

4. Move aside each hook the dry run named, then onboard the folder, with the trace the interview
   printed as `--note`. A hook moved aside no longer runs, and CranePM's takes its place; the
   repository's other hooks, such as pre-commit, run as before:

   ```sh
   mv .git/hooks/commit-msg .git/hooks/commit-msg.mine
   cranepm onboard ~/work/survey --project <project id> --note "$(cat <<'EOF'
   <the trace>
   EOF
   )"
   ```

   Onboarding appends the import of the project's `GOVERNANCE.md` and its line to the repository's
   `CLAUDE.md`, or to its `AGENTS.md` when it has no `CLAUDE.md`, and leaves the rest of the file as it
   was. It then commits the governance, the marker and those lines as
   `chore(<project id>): onboarded, Survey` (see [Onboard the folder](#onboard-the-folder)).

5. Leave the past commits as they are. The hooks check and record only the commits made after
   onboarding; the earlier ones name no task, and nothing asks them to.

6. Add the first task under the objective it serves, named by its slug in the project's
   `GOVERNANCE.md`, and start it:

   ```sh
   cranepm add task parent=<project id> title="Write up how the readings are cleaned" \
       purpose="Anyone can repeat the cleaning." acceptance_criteria="The cleaning is repeated from the write-up alone." \
       owner=human type=writing hours=3 serves=readings-trusted
   cranepm status <task id> in_progress
   ```

   From here every commit in the repository names its task (see
   [Commits report progress](#commits-report-progress)): a subject that names none is refused.

### A new project

1. Make its folder and its repository. Onboarding installs the hooks only in a repository, so git
   comes first:

   ```sh
   mkdir ~/work/thesis && cd ~/work/thesis && git init
   ```

2. Write its governance with your agent, who asks what the project is for, drafts its purpose from
   your answer, then shows the whole draft once you settle the purpose, and writes `GOVERNANCE.md` in
   the folder (see
   [The governance interview](start.md#the-governance-interview)):

   ```sh
   claude          # then type /cranepm:governance
   ```

3. Add its project beneath the root:

   ```sh
   cranepm add project title="Thesis" governance=~/work/thesis/GOVERNANCE.md category=research parent=<root id>
   ```

4. Onboard the folder, with the interview's trace as `--note`. With no `CLAUDE.md` or `AGENTS.md`
   in the folder, onboarding creates `AGENTS.md` to hold the import of the governance and its line;
   write a `CLAUDE.md` first to have them there instead. Onboarding makes the repository's first
   commit, `chore(<project id>): onboarded, Thesis`, carrying the governance, the marker and
   `AGENTS.md`:

   ```sh
   cranepm onboard ~/work/thesis --project <project id> --note "$(cat <<'EOF'
   <the trace>
   EOF
   )"
   ```

5. Add the first task under the objective it serves, and start it:

   ```sh
   cranepm add task parent=<project id> title="Draft chapter 1" \
       purpose="The question and why it matters are set out." acceptance_criteria="The advisor reads chapter 1 with no question left on what the thesis asks." \
       owner=human type=writing hours=12 serves=chapters-hold
   cranepm status <task id> in_progress
   ```

In either folder, `cranepm brief --here` now prints the project, the root above it and its open
task.

## The form of GOVERNANCE.md

Your agent writes it with you, by the governance interview (see
[Start your plan](start.md#the-governance-interview)).
[Write your governance](governance.md) says how to write each statement well. Three sections are
required, each a list of statements named by a slug:

```markdown
# Governance of my thesis

## Purpose
- clear-answer. The thesis answers whether X drives Y, with evidence a reader can check.

## Intent
- claims-rest-on-evidence. Each claim in the thesis rests on evidence the reader can follow.

## Objectives
- chapters-hold. Each chapter's claims hold under the committee's reading. Check: no claim is
  withdrawn after review.
```

A slug is lowercase letters and digits joined by hyphens, unique in the file. Each objective ends
with `Check:` and how to tell it holds; the interview refuses an objective without one. Tasks name the objectives they serve by these slugs. An
optional `## Scope` section lists what is in, with an `### Open questions` subsection.

## Onboard the folder

```sh
cranepm onboard ~/work/thesis --project k7qdm3vx --dry-run    # list what would change
cranepm onboard ~/work/thesis --project k7qdm3vx
```

The folder must be under your `workspace`. Onboarding:

- writes the marker `.cranepm` in the folder, naming the project;
- adds the folder to the project's `places` in your plan, and points the project to the folder's
  `GOVERNANCE.md` when it names none;
- in a git repository, installs a commit-msg hook that checks each commit against the convention
  below, a post-commit hook that records each commit's effect on its task, and a commit message
  template, and appends to the repository's agent instructions (its `CLAUDE.md`, or `AGENTS.md` when
  it has none, created when it is missing) the lines below, each one it does not already hold, leaving
  the rest of the file as it was. The first imports the folder's `GOVERNANCE.md`, so every agent
  session and subagent started there loads the project's governance whole; it is written when the
  folder is the repository's top and holds the project's `GOVERNANCE.md`, since the instructions at
  the top serve the whole repository. The second tells the session how to work with CranePM:

```text
@GOVERNANCE.md

Before working on a task, run `cranepm brief <id>` and start it with `cranepm status <id> in_progress` before your first edit; commit as `<type>(<id>): <summary>`; add work found along the way with `cranepm add task` under the goal it serves, and correct a task with `cranepm edit <id>`.
```

Onboarding commits its change to the project in your data home, and only it, as `cranepm add` does,
before it writes anything in the folder. In a git repository it then commits what it wrote there,
with the `GOVERNANCE.md` the project is brought in with, as `chore(<project id>): onboarded, <title>`,
its body the `--note` given. That commit is CranePM's own record of the project in its place, and
counts as work on no task. It holds only onboarding's files, and onboarding's lines alone in the agent
instructions, so anything else you have uncommitted stays uncommitted. A commit-msg or post-commit
hook that onboarding did not write stops it: it names each such hook, says to move it aside, and
changes nothing. `--dry-run` lists every change it would make, the hook it would write in place of
each such one included, then names each such hook and exits 1.

Your data home is a place too, the root's, but its commits are CranePM's own records, each naming the
task it records, and count as work on none: onboarding it writes its marker and its place alone, with
no commit hook, commit template or agent line, and says so.

The hooks run CranePM by the Python that ran `cranepm onboard`, so a commit runs your CranePM whatever your
`PATH` holds. If that Python environment moves or is rebuilt elsewhere, run `cranepm onboard` again:
it rewrites the hooks it wrote, and the line in the agent instructions where it stands in an
earlier form, and adds the import of the governance to a place onboarded before onboarding wrote it.

`cranepm load` reconciles the markers it finds under your workspace with the places your plan records, and
reports a moved place, a missing one or a marker that names no project.

## Sessions start from the project

`cranepm brief --here` walks up from the current folder to the nearest marker and prints the project,
the projects it is part of, its governance and its open tasks; outside every place it prints nothing.
The [Claude Code plugin](https://github.com/cranepm/cranepm#the-method-and-its-claude-code-plugin) runs it
when each session starts.
In another agent tool, run `cranepm brief --here` from its session-start hook, in the session's
folder, and every session begins knowing what its work is for.

## Commits report progress

In an onboarded repository, a commit's subject names its task:

```text
feat(rym2k4c0): draft the methods section
```

The type is one of `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `chore`, `perf`, `style`, `ci`,
`revert`, `data`, `analysis` or `paper`; the id is any task's. A project's id appears only in
CranePM's own record of the project, the `chore(<project id>)` commit onboarding makes. A breaking change carries `!` between
the closing parenthesis and the colon, `feat(rym2k4c0)!: rename the data columns`, and counts as any
other commit. Start a task before its first edit with `cranepm status <id> in_progress`, which records
its start in your data home, so the time it took runs from when the work began; when nothing started
it, the first commit naming it starts it, at the commit's time. A commit whose message carries the
trailer `Task-Status: done` closes the task, and `Task-Status: cancelled` cancels it. A commit that
records a decision about a task without doing its work, such as a change to its plan or a note of
what was settled, carries `Task-Status: unchanged`, and the task's status stays as it is. The post-commit
hook records each of these in your data home, so finished work reaches your plan with nothing relayed
by hand. Rebase a branch before its closing commit, never after: the record names the closing commit,
and a rebase gives that commit a new id. When another change holds the data home for longer than thirty seconds, the commit stands and
the hook prints the command that records it.
