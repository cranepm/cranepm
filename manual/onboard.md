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

3. List what onboarding will change. The dry run lists every change, then names each commit-msg,
   post-commit or post-merge hook of the repository's own, which onboarding never overwrites:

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
   [Commits report progress](#commits-report-progress)): its commit-msg hook refuses a subject that names none, unless the commit skips its hooks with `--no-verify`.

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

In either folder, `cranepm brief --here` now prints the project, the root above it and the task, which
waits on you while it is in progress.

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

- writes the marker `.cranepm` in the folder, naming the project, keeping every other key a marker
  already there holds;
- adds the folder to the project's `places` in your plan, and points the project to the folder's
  `GOVERNANCE.md` when it names none;
- in a git repository, installs a commit-msg hook that checks each commit against the convention
  below, a post-commit hook that records each commit's effect on its task, a post-merge hook that
  records the closes a merge brings onto the main branch, and a commit message
  template, and appends to the repository's agent instructions (its `CLAUDE.md`, or `AGENTS.md` when
  it has none, created when it is missing) the lines below, each one it does not already hold, leaving
  the rest of the file as it was. A line held by a file of the repository the instructions import, such
  as an `AGENTS.md` that a `CLAUDE.md` imports with `@AGENTS.md`, on a line of its own or within a sentence
  but not in code, as Claude Code reads it, counts as held, and an earlier form
  of the second line is rewritten in the file that holds it. The first imports the folder's `GOVERNANCE.md`, so every agent
  session and subagent started there loads the project's governance whole; it is written when the
  folder is the repository's top and holds the project's `GOVERNANCE.md`, since the instructions at
  the top serve the whole repository. The second tells the session how to work with CranePM:

```text
@GOVERNANCE.md

Before working on a task, run `cranepm brief <id>` and start it with `cranepm status <id> in_progress` before your first edit; commit as `<type>(<id>): <summary>`; add work found along the way with `cranepm add task` under the goal it serves, not done in the task; correct a task with `cranepm edit <id>`; and report the work with `cranepm report <id>`.
```

Onboarding commits its change to the project in your data home, and only it, as `cranepm add` does,
before it writes anything in the folder. In a git repository it then commits what it wrote there,
with the `GOVERNANCE.md` the project is brought in with, as `chore(<project id>): onboarded, <title>`,
its body the `--note` given. That commit is CranePM's own record of the project in its place, and
counts as work on no task. It holds only onboarding's files, and onboarding's lines alone in the agent
instructions, so anything else you have uncommitted stays uncommitted. A commit-msg, post-commit or
post-merge hook that onboarding did not write stops it: it names each such hook, says to move it aside, and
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
reports a moved place, a missing one or a marker that names no project. It also reports a place whose
commit template is missing: onboarding records the template's full path in the repository's settings, so
after you move a place's folder, `git commit` with no message fails until you run `cranepm onboard` there
again, which `cranepm load` names.

## Sessions start from the project

`cranepm brief --here` walks up from the current folder to the nearest marker and prints the project,
its goal, the projects it is part of, its governance, and the work that can be taken up now: in
progress, ready to start, and waiting on you, each list's first rows, short enough for an agent tool's
session-start hook to pass on whole. `cranepm brief <project id>` lists every open task. Outside every
place it prints nothing.
The [Claude Code plugin](https://github.com/cranepm/cranepm#the-method-and-its-claude-code-plugin) runs it
when each session starts.
In another agent tool, run `cranepm brief --here` from its session-start hook, in the session's
folder, to supply the project's brief at session start. This does not install the Claude Code plugin's guards in another agent tool.

`cranepm brief <task id>` is a task's whole work order. Beside what the task is for, when it is done
and what it waits on, it points to where the work's principles live: the governance of its project and
of each project above it, the working principles and the decision method, and the `CLAUDE.md`,
`AGENTS.md` and `CONTRIBUTING.md` of its places. It names `cranepm add task` for work found along the
way and `cranepm edit <id>` for a correction to the task itself, and lists, as open questions, your open tasks it waits on. An agent is instructed to work from the id and its brief. With the current Claude Code plugin installed in an onboarded place, a worker, a subagent or a session started with
`CRANEPM_WORKER` set, is refused by the plugin each call that reaches beyond this machine or that git cannot
restore, when the command names it (a script or make target that runs one is not seen), so a push or a release stays yours, its `cranepm merge` and its git commands that move the main
branch, such as `git branch -f main`, or a `git commit` in your main checkout, so landing a branch and moving main stay your session's, and
each file edit or write outside its worktree, so a change to your settings or another repository goes through
your session; Claude Code's own temporary folder stays open to it, and in the scratchpad a session
shares with the workers it starts, only the worker's own folder, named for its worktree, so no worker's
scratch file, such as a commit's message, takes the place of another's. On macOS, in a place whose local Claude Code settings, in the place's `.claude` folder, set
Claude Code's `CLAUDE_CODE_SHELL_PREFIX`, in its `env`, to the plugin's `hooks/shell-prefix.sh`, given as an
absolute path, a worker's shell commands
run with their writes held to its worktree, its git folder less your main checkout's index, HEAD and
merge and rebase state and the main branch's loose ref, the temporary folders, in a scratchpad its own
folder alone, and CranePM's own state, with the temporary files they make in a folder of their own, so a program a worker runs fails where it would write anything else of yours; `cranepm` run
alone, which writes your data home, is not held, and your own session's commands run as given. A place
without the setting is not held, and its workers may run `cranepm` with other commands. `cranepm report <task id>`, in the repository the work is
committed in, gives the worker's report from git: its branch, the commits naming the task, every
choice taken for your review, and the result a check records on the commit it passed with
`cranepm record-check <name>`.

Ask a session started in a place to run its ready agent work, and the plugin's lead, `cranepm:lead`,
starts the project's ready agent tasks in the schedule's order, each by a worker, `cranepm:worker`,
in a worktree of its own, instructed to respect your agents' capacity, and returns one report for your session to land. A lead's launches are not capped by the guard; the session's own launches with dispatch on are. Where your place turns dispatch on, with `"CRANEPM_DISPATCH": "on"` in the `env` of
its own local Claude Code settings, the session runs the lead's steps itself: it claims the run, starts
the workers, lands each branch, and ends the run once no worker runs; the lead then runs only when you
ask for it by name. There the guard refuses the session's launch of a worker while your agents' capacity of
the run's workers still run, naming the capacity, and the plugin takes each worker off that count when it returns its final report; a worker stopped before its report stays counted until `cranepm run end`. Every worker runs the session's model at its effort by default, as the plugin's agent definitions give it (`model: inherit`). Before it reports, a worker is instructed to run the tests of what it changed and record them for its report
with `cranepm record-check`; the check your place's marker names runs once for each task, when its branch
lands. The flow of found work below is the one the lead and the workers are instructed to follow; `cranepm check-found` computes its scope from your data, and nothing makes a lead run it. Work a worker finds within its own task, or a trivial fix, it does in that task. A task it adds
enters your plan at once, and the commit that adds it carries its trace and `Decision : take | scope | <the task added>`,
since a task that serves an objective you already set is your agents' to add. The run starts it without you only when your plan shows it in scope, which
`cranepm check-found <id> --by <task> --since <revision>` checks from your data, never from the worker's word:
in short, the found task sits with the task whose worker found it, in the same project and under the same
parent, and serves only objectives that task already served when the run started; or, when it fixes or
continues an earlier task of the project, and says so by waiting on it, it sits with that earlier task and
serves only its objectives. Your agents own it, and its hours are within your cap, `found_task_max_hours` on
the agents resource in `user.toml` ([Resources and availability](configure.md#resources-and-availability)).
Every other found task waits on one task of yours, which the run adds: closing it accepts what
the run found, cancelling a held task rejects it, and `cranepm edit` modifies it. [Found work](found-work.md) draws the
whole flow and gives the full rule. With the current plugin and its guard in the onboarded place, a worker or lead is refused the commands that write main when they name it; a lead returns one report of the workers' results, and you, or your session, merge
each branch.

`cranepm merge <branch>`, run in the place, lands one branch, or one run of several, at a time: a second
merge started while one lands waits its turn, naming the one landing, and gives up after `--wait`
seconds, three hours unless you say otherwise, with nothing merged. It rebases the branch onto main in
its worktree, runs the check your place's marker names, as `check = "make full"` in its `.cranepm`, and on
a pass merges the branch with a commit naming its task and carrying `Task-Status: done`, so the task
closes whether or not the worker's commits said so; then it removes the worktree and the branch. When
the branch already holds main, so the rebase leaves it as it was, and a pass of that check is recorded
on its last commit with nothing left uncommitted, the check is not run again, and the merge says so.
A conflict or a failing check merges nothing, and the command names the conflicting files or the failing
check. A conflict git settles by itself counts too, where a file's merge driver, such as `union`, joins
the lines two branches change at one place into a form neither wrote: two entries ending on the same
line keep it once, or a line both edit keeps both edits. The rebase is undone and the files named, so
you put each side's lines back as it wrote them.

Given several branches, `cranepm merge <branch> <branch>...` lands them in batches and runs the check
once for each batch rather than once for each branch. It first asks git which branches conflict, with
each other or with main, touching no file. A batch takes the branches in the order you gave them,
leaving out each that conflicts with one already in it, which waits for the next batch; a branch that
conflicts with main is tried alone, which names the conflict. The batch is merged over main on a
scratch branch, a merge commit for each branch, and checked once; on a pass main moves to it, so each
branch lands with its own merge commit closing its task. When the check fails, the batch is split in
half and each half landed in turn, so the branch that broke it is found and the rest land. If your
marker also names an exhaustive tier, as `exhaustive = "make deep"`, it runs once after the run's
landings, on main as they left it, and the command names its result. What happened to each branch,
its batches, conflicts and failures, is shown by `cranepm report` under LANDINGS, run on main or in
the worktree of a branch that did not land.

One run of a project's workers is live at a time. Your session, or a lead, claims the project with
`cranepm run start` before it starts anything, and a second claim on the project, in this session or
another, is refused and told which session's run holds it; the run's end, `cranepm run end`, releases it, and a claim whose session
has ended counts for nothing. `cranepm run list` shows the runs now live on this machine. A lead's
worker starts only in a claimed run: the plugin refuses its launch otherwise. Turn dispatch on in a place,
with `"CRANEPM_DISPATCH": "on"` in the `env` of its own local Claude Code settings, and your session's own launch of a worker is held the same: refused outside a
claimed run or while the run is stopped or halted, and recorded in the run, so a stop or a halt reaches every
worker. A place without the setting lets your session start a worker in no run, as before.

Ask only to see the ready work, to report, list or show it, and your session answers from
`cranepm brief --here`, starting nothing; a request to run it goes to the lead, or, where dispatch
is on, is run by the session itself.

You can stop a run, or halt it, through the session that runs it, or from any session in the
place. To stop it, `cranepm run stop`: no worker starts, and each running worker is instructed to commit what it has on its
own branch, its commit's checks still run, and to return its report saying where it stopped and why; the
plugin refuses its other calls. The command waits out a grace of three minutes, then the session running the
workers, or you, stops each worker still running. Its task stays in progress, its branch unmerged and its worktree kept,
so a fresh session resumes from them. Halt is for work going wrong. `cranepm run halt` refuses every
worker's call but `cranepm` at once, leaving its edits uncommitted in its worktree, which is kept, and makes each open task the run started wait on one task of yours, "Review the work the run of
<date> halted", so nothing resumes before you review it; the session running the workers, or
you, then stops every worker at once, and the claim stays until you end it with `cranepm run end`. A known limit: a halt may not reach the
helpers a worker started, since in Claude Code stopping an agent does not stop the agents it started
(anthropics/claude-code issue 82104); the plugin refuses their calls in the place all the same.

When Claude Code's permission classifier refuses the launch of a worker, that task starts nothing:
the plugin holds it on a task of yours, "Rule on the refused start of <task>", which names the refusal and
its reason, and the run goes on with its other tasks. Closing that task lets the held one start again,
cancelling the held task drops it, and `cranepm edit` changes it. Three refusals in a row stop the run's
launches until you rule on one of them.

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
trailer `Task-Status : done` closes the task, and `Task-Status : cancelled` cancels it, once the commit
is on the repository's main branch: on another branch the trailer counts as progress, and the task
closes when a merge, or a fast-forward, brings the commit onto main. A commit that
records a decision about a task without doing its work, such as a change to its plan or a note of
what was settled, carries `Task-Status : unchanged`, and the task's status stays as it is. A commit that
records a traced decision carries it in one form, which the [trace-decision skill](decision-method.md#trace-a-decision-with-claude-code) gives whole. Its
trailers are the message's last paragraph. Among them is `Decision : <take|review> | <kind> | <the choice>`.
When you revise a choice an agent took for your review, the commit carries `Revises : <commit> | <the choice>`.
It names the commit that holds the decision it replaces, so your history links each revision to what it
replaced. When you keep such a choice, the commit carries `Accepts : <commit> | <the choice>`, and its prose
quotes your answer. When an independent re-trace reaches the same outcome, its commit carries
`Confirms : <commit> | <the choice>` and the whole trace it made. The commit-msg hook accepts a record only
in that form, with each link naming a commit on the repository's main branch; a message that carries no
record passes it, so whether a choice is traced at all rests on your agents' instructions.
`cranepm reviews`, in a place, lists every choice taken for your review in its project's work that no
`Accepts`, `Revises` or `Confirms` answers yet, from the place's repositories and your data home, so a
review sitting starts from one list. A choice leaves it once you keep it or revise it, once a re-trace
confirms it, or once later work overtakes it, a `Revises` recording that its task is done or cancelled and
what replaced it. Its mark stays in its record. Each task is one row, with its choices beneath it, each with its repository, its
commit, its kind and the choice. One commit whose `Accepts` lines name each choice beneath a row answers
the row. A row with choices in two repositories takes one such commit in each. Your verdict on a
choice in your data home goes there too: `cranepm status <id> unchanged --note <record>` commits the
record and changes nothing on the task. The post-commit
hook records each of these in your data home, and the post-merge hook the closes a merge brings onto
main, so finished work reaches your plan with nothing relayed by hand. When another change holds the data home for longer than thirty seconds, the commit stands and
the hook prints the command that records it.

Commits no hook recorded, made in a clone where onboarding installed none or left standing by a hook
that could not record them, reach your plan when you read the repository's whole history:

```sh
cranepm status --history --repo <folder>
```

Each commit of its local branches that names a task makes the effect it would have made as it was made,
in the order the work was done. A task you set back after a commit closed it, or set not started after a
commit started it, stays as you set it, so running it again changes nothing.
