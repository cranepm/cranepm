# Changelog

Every release of CranePM is listed here, newest first, in the form of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). A release is named by its date, `YYYY.M.D.N`,
the Nth release of that day, as [SECURITY.md](SECURITY.md) says. The section of each release is its
GitHub Release's notes.

## [2026.12.11.5] - 2026-12-11

### Changed

- **The manual's diagrams are maps.** Each box in every diagram of the manual, the decision method's, the working
  principles' and found work's included, links to the section that explains it, and shows its full text on hover.
  The decision method's flow is an overview of three parts, each drawn in a chart of its own on the same page, and
  the working principles' diagram names each principle by its slug, its guard shown on hover. Every diagram
  draws its text at one size, and none is wider than the manual's column.

## [2026.12.11.4] - 2026-12-11

### Changed

- **The organization's plugins install from one marketplace.** `claude plugin marketplace add cranepm/marketplace`
  adds the CranePM organization's marketplace, its own repository, which lists CranePM's plugin and Draco, and
  `cranepm init`, the README and Start your plan give it. Plugins keep their names, so `cranepm@cranepm` and
  `draco@cranepm` install as before. CranePM's plugin names the release it came from.

## [2026.12.11.3] - 2026-12-11

### Added

- **Draco in CranePM's plugin marketplace.** `claude plugin install draco@cranepm` installs Draco, a Claude Code
  plugin for intentional scientific authorship, from the marketplace `claude plugin marketplace add
  cranepm/cranepm` adds.

### Changed

- **The platform statement says Ubuntu's checks pass.** Ubuntu is still not supported; its checks, run for
  information, passed for releases 2026.12.11.1 and 2026.12.11.2.

## [2026.12.11.2] - 2026-12-11

### Changed

- **The documentation shows how decisions are traced through the work.** The README and the manual's Why
  CranePM page describe how a traced decision's record, in the commit that makes the change, names the
  objective it serves, the governance version it derives from, its principles, evidence and alternatives, and
  links to its later revision, acceptance or independent re-trace. Evaluating CranePM describes how an evaluator
  can use those records to study how delegated work develops.
- **The documentation describes governed delegation.** The README and the manual's Why CranePM page set
  an agent's ability to make a choice apart from the authority to settle it, and describe how a review that refines
  the governance or a principle carries forward to later decisions. Evaluating CranePM adds a research question on
  delegation and oversight and relates CranePM to research on learning to defer, scalable oversight and process
  supervision.

## [2026.12.11.1] - 2026-12-11

### Added

- **A task's time on task, from its commits.** A task's brief shows the effort its work took, once a
  commit names it. Its commits, on any local branch of a place of its project on this machine, group
  into work sessions: a gap longer than its owner's `session_gap_hours`, in `user.toml`, 2 hours when
  unset, ends one session. The brief keeps that effort apart from the wall-clock time the task took and
  the working time of its calendar inside that span. For a task `cranepm merge` landed, it shows the
  landing apart, the time from its last work commit to the merge. That time is the machine's, running
  the check before the branch lands, so the task's effort leaves it out. Nothing is stored.
- **How long your done work took against its estimates, and what a new task's hours suggest.**
  `cranepm estimate` reports, by task type and owner, the effort your done tasks took over the hours
  you gave them, recent work counting more (`[estimator] half_life_days` in `user.toml`, 28 days
  when unset), and a class with little history leaning on its owner's ratio, then your whole plan's,
  then none, so a new plan's suggestions are its estimates unchanged. Its effort is each task's time on
  task, which leaves out the landing, and it reports the landings apart: how many of a class's tasks
  `cranepm merge` landed, and the median time their landings took. A new task's suggestion is the
  estimate of its effort, with that landing time named beside it. Nothing is stored.
  Beta: it suggests and never changes your plan's dates, and its ratios are under test.
- **The plugin's lead and worker run your ready agent work.** Ask a session in an onboarded place to run
  its ready agent work, and the plugin's lead, `cranepm:lead`, starts the project's ready agent tasks in
  the schedule's order, each by a worker, `cranepm:worker`, in a worktree of its own, at most your agents'
  capacity at once, and returns one report. A worker is given its task's id alone. `cranepm brief <id>` is
  its whole work order: READ FIRST points to the governance, the working principles, the decision method
  and the place's own files, and OPEN QUESTIONS lists your open tasks it waits on. `cranepm report <id>`,
  in the repository the work is committed in, gives the worker's report from git: its branch, the commits
  naming the task, every choice taken for your review, and each check `cranepm record-check` recorded as
  passed, on the commit itself or in that worktree, since a pass on uncommitted changes names the
  worktree that ran it. Work a worker finds beyond its task it adds with `cranepm add task`. The run starts a found task
  without you only when `cranepm check-found` shows it in scope from your plan: it sits with the task
  that found it, or with the earlier task it fixes, and serves only their objectives, your agents own it,
  and its hours are within `found_task_max_hours` on the agents resource in `user.toml`. Every other
  found task waits for you, on one task of yours the run adds, and with no cap set, every found task
  does. No worker or lead writes your main branch: your session lands each branch.
- **`cranepm merge` lands a worker's branch and closes its task.** Run in a place, `cranepm merge
  <branch>` rebases the branch onto main in its worktree and runs the check your place's marker names,
  as `check = "make full"` in its `.cranepm`. On a pass it merges the branch with a commit naming its
  task and carrying `Task-Status: done`, so the task closes whether or not the worker's commits said so,
  then removes the worktree and the branch. A conflict or a failing check merges nothing, and the
  command names the conflicting files or the failing check. A conflict a merge driver such as `union`
  settles by joining the two sides' lines at one place counts too, as two changelog entries ending on
  the same line, kept once, or a line both branches edit, kept both ways: the rebase is undone and the
  files named, so every line each branch wrote lands whole. `cranepm onboard` keeps every key a marker
  holds and sets only its project, so onboarding a place again keeps its check.
- **A worker's calls stay on your machine and off your main branch.** A worker is a subagent, or a
  session started with `CRANEPM_WORKER` set. The plugin refuses each of its calls that reaches beyond
  this machine or that git cannot restore, so a push or a release stays yours. It refuses a worker's `cranepm merge` and
  its git commands that move or write the main branch, such as `git branch -f main` or a `git commit`
  in your main checkout, so landing a branch stays your session's. It refuses each file edit or write
  outside the worker's worktree, so a change to your settings or another repository goes through your
  session.
- **Commits no hook recorded reach your plan.** A commit made in a clone where onboarding installed no
  hook, or one a hook could not record, reaches your plan with `cranepm status --history --repo
  <folder>`. It reads every commit of the repository's local branches that names a task, in the order
  the work was done, and makes the effect each would have made. A task you set back by hand stays as
  you set it, so running it again changes nothing.
- **A project not on this machine still loads.** A project whose governance pointer is relative to your
  workspace, whose folder is absent here and that no marker names loads from your data home, in every
  view, health and what-if, with its governance unread; `cranepm load` names it, and its briefs mark it.
- **A day's hours can run to midnight.** A range in `weekly` may end at `"24:00"`, the day's end, so
  `[["00:00", "24:00"]]` is the whole day.
- **A worker's scratch files are its own.** The workers a session starts share its scratchpad, so each
  writes only its own folder there, named for its worktree; a write at the scratchpad's top level or in
  another worker's folder is refused, and the refusal names the worker's folder. On macOS, where a worker's
  shell commands are held, its programs' temporary files go in a folder of its own too. No worker's commit
  takes another's message from a file of the same name.
- **A verdict on your plan's records has its own writer.** `cranepm status <id> unchanged --note <record>`
  commits a decision's record in your data home and changes nothing on the task. Use it for an `Accepts`
  or a `Revises` that answers a choice your data home's records took for review. The note is checked as
  every writer's note is, and its trailers hold a `Decision`, `Revises`, `Confirms` or `Accepts`.
- **Where you turn dispatch on, your session runs its place's ready work itself, and every worker starts
  in a run.** In a place whose local Claude Code settings set `CRANEPM_DISPATCH` to `on`, in their `env`,
  a session asked to run the place's ready agent work claims the run with `cranepm run start`, starts the
  workers by the lead's steps, lands each branch with `cranepm merge` and ends the run; the lead runs
  those steps as a subagent only when you ask for it by name. There the plugin refuses your session's own
  launch of a worker outside a claimed run, or while the run is stopped or halted, as it refused a
  lead's, and records it in the run, so `cranepm run stop` and `cranepm run halt` reach every worker, and
  a halt holds every task it started. The plugin also refuses a launch while as many of the run's workers
  as your agents' capacity still run, naming the capacity, and takes each worker off that count when it
  ends. Elsewhere a
  request to run the work goes to the lead, and your session's launches run, as before.
- **A worker's programs write only in its worktree.** On macOS, in a place whose local Claude Code settings
  set `CLAUDE_CODE_SHELL_PREFIX`, in its `env`, to the plugin's `hooks/shell-prefix.sh`, each shell command a worker
  runs, and every program it starts, can write only its worktree, its git folder less your main checkout's
  index, HEAD, merge and rebase state and the main branch's ref, the temporary folders and CranePM's own
  state; a write anywhere else fails before it changes anything. `cranepm` run alone,
  which writes your plan, is not held, and your own session's commands and hooks run as before.
- **One list of the choices awaiting your review.** `cranepm reviews`, in a place, lists every choice an
  agent took for your review in the project's work that you have not answered yet, with an `Accepts` that
  keeps it or a `Revises` that replaces it, or that an independent re-trace has not confirmed with a `Confirms`
  carrying its trace. A `Revises` also records a choice later work overtook, and a choice a re-trace found was
  the agent's to take. The mark stays in its record. Each task is one row, with its choices beneath it, each with its
  repository, its commit, its kind and the choice, so you answer a task's choices together. It reads the main branch of the project's repositories and of your data home, from each one's
  cutover on, and counts the older `Marked-for-review` lines before it without listing them. A worker
  may run it alone, as it runs `cranepm brief` and `cranepm report`.
- **One lead runs a project at a time.** The plugin's lead claims its project when its run starts, with
  `cranepm run start`, and releases it when the run ends, with `cranepm run end`; a second lead on the
  same project is refused and told which session's run holds it, so no ready task is started twice. The
  claim is a file on your machine, outside your plan, and one whose session has ended is cleared.
  `cranepm run list` shows the runs now live.
- **You can stop or halt the work the lead started.** `cranepm run stop` winds a run down: no worker
  starts, and each running worker commits what it has and reports where it stopped, then the lead stops
  any still running after a short grace, leaving its task in progress and its branch and worktree for a
  fresh session. `cranepm run halt`, for work going wrong, stops every worker at once, leaves its edits
  uncommitted, and holds the run's tasks on one task of yours to review. The plugin enforces both on every
  worker, and the lead now holds the tool that stops an agent. A worker launch Claude Code's permission
  classifier refuses holds its task on a task of yours naming the refusal, and three in a row stop the
  run's launches until you rule.
- **A decision's record has one form, and it is checked.** A traced decision's record is its commit's
  message, or the note you give `cranepm add`, `cranepm edit` or `cranepm status`. It names its
  objectives and principles in labelled sections. It ends with one block of trailers that git reads.
  `Serves` names the statement of your governance the decision serves, by its file, the file's version
  and its slug. `Decision` names the choice, whether taken or for your review, and its kind. A decision
  that replaces an earlier one names its commit with `Revises`, a commit your main branch holds, so a
  rebase never leaves it naming a commit main lacks; `Confirms` and `Accepts` name theirs so too. The commit-msg hook and the data home's
  writers check each record and refuse one that fails. A record
  passes when it is in form, each objective it names is one your governance holds, and the version it
  names is the one committed. A choice for your review passes when it also carries every part of its
  trace: its objectives, principles, grounds, expected answer, alternatives and the statement it serves.
  A task you or an agent add serves an objective your governance holds, so its record takes it: a note
  marking a task added for your review as `scope` is refused.
  The check runs on a record that holds a `Decision`, and on one that names a statement it serves, with
  or without a `Decision`. Once its repository has moved to the form, it also runs on a record that
  names objectives or principles. Every other record goes unchecked. A repository moves to the form at
  a cutover its marker records. `cranepm report` reads the older `Marked-for-review` lines from before
  the cutover, and gives them in the new form.
- **A demonstration of an agent run, end to end, on the example plan.** In a clone, `make demo-setup
  DEMO=<folder>` writes the example plan into a new folder and readies one of its places for a run, its
  check named and dispatch on, keeping CranePM's settings for it inside that folder, so your own plan is
  untouched. Start Claude Code there with the command setup prints, which points it at those settings, and
  ask it to run its ready agent work, then `make demo-verify
  DEMO=<folder>` shows each step of the run: the worker started in a claimed run, its decision record,
  its recorded check, the merge that landed it, and its task done in the plan. `demo/execution.py` says
  what each step is read from.

### Changed

- **Asking to see the ready work starts nothing.** A request to report, list or show a place's ready work
  is answered from `cranepm brief --here`; only a request to run it goes to the plugin's lead, and a
  worker starts only in a run the lead has claimed.
- **A task's full check runs once, when it lands.** The plugin's worker runs the tests of what it
  changed before it reports, and records them with `cranepm record-check`, so its report names them; it
  leaves the check your place's marker names to `cranepm merge`, which runs it before the branch lands.
- **A task closes once its closing commit is on main.** A commit's `Task-Status: done` or `cancelled`
  closes its task only once the commit is on the place's main branch, `main`, else `master`. On another
  branch it counts as progress, and the hook says the task closes once the commit reaches main. A
  post-merge hook, which onboarding now installs, records the closes a merge brings onto main. Run
  `cranepm onboard` again in a place onboarded before, to install it.
- **The day's solve is quicker.** The solver's presolve runs two passes rather than three. On the
  example's plan and the maintainer's own, every stage of the schedule kept or bettered its result, and
  each solve took less time.
- **A commit's hooks start sooner.** Each command loads only what it uses, so the commit-msg and
  post-commit hooks that run CranePM at every commit in an onboarded place, and the plugin's hooks
  before each tool call they check, start sooner.
- **A merge reuses the check a branch already passed.** When `cranepm merge` finds the branch already
  holding main, so the rebase leaves it as it was, and a pass of the place's check is recorded on its tip
  from a working tree with nothing uncommitted, it lands the branch without running the check again, and
  says so in its output and its merge commit. In every other case the check runs as before.
- **A second merge waits its turn, up to a limit.** A `cranepm merge` started while another lands in the
  same repository waits, naming the one landing each time it changes, and lands its branch once the
  other has. It gives up after `--wait` seconds, three hours by default, naming the one still landing,
  with nothing merged.
- **A merge of several branches checks each batch once.** `cranepm merge <branch> <branch>...` lands the
  branches given in batches that hold no conflicting pair, found by git without touching a file, and
  runs the place's check once for each batch rather than once for each branch; each branch still lands
  with its own merge commit closing its task. A batch whose check fails is split in half until the
  branch that broke it is found, and the rest land; a branch that conflicts waits for the next batch.
  A marker's `exhaustive = "<command>"` names a slower tier that runs once after such a run's landings.
  `cranepm report` shows what happened to each branch under LANDINGS. One branch lands as before.
- **The line `cranepm onboard` gives an agent names every step of working a task.** It gains the last
  step, `cranepm report <id>`, and says that work found along the way is filed, not done in the task.
  Run `cranepm onboard` again in a place to rewrite its line in place.
- **A task's brief gives every step.** It names `cranepm edit <id>` for a correction to the task
  itself, beside found work and the report.
- **A task's brief reads at a glance.** Its facts come first, one to a line with their values aligned:
  status, owner, estimated hours, project and the objectives it serves, and, once git holds them, the
  commit that closed it and how many choices its commits took for your review, with `cranepm reviews`
  to list those awaiting you. Its why is its purpose alone, its done-when a list of conditions, and its
  goal the project's first purpose statement, with `cranepm brief <project>`, which now shows the whole
  goal, for the rest. READ FIRST gives each place first, names a file in it from the place, and tells
  whoever works the task to file work found along the way with `cranepm add task`. `cranepm add` and
  `cranepm edit` refuse a purpose that holds a finding or a choice taken for review, naming the line,
  which belongs in the record of the commit or the note that makes it.
- **macOS is the supported system.** CranePM supports macOS. The checks still run on Ubuntu, for
  information only: Ubuntu is not supported, its checks have not yet passed, and a failing Ubuntu
  check no longer fails the checks' run or the README's Checks badge, which follow macOS's.

### Deprecated

- **`cranepm brief`'s `--task` and `--project` are now `--as-task` and `--as-project`.** The old names
  are the ones `cranepm merge` and `cranepm onboard` give to options that take an id, which brief's
  switches do not. The old switches still work, and each prints a line naming its new name;
  `cranepm brief --help` shows only the new names.

### Fixed

- **The commands page names the drafts folder by its rule.** It showed `cranepm governance --help`'s
  drafts folder as the machine that built the manual resolved it, a path no reader has. The page now
  shows `$XDG_CACHE_HOME/cranepm/drafts, else ~/.cache/cranepm/drafts`, and the help in your terminal
  still prints your own folder.
- **Your plan loads wherever your workspace lies.** A project's governance pointer was recorded as a
  path from your home folder, so moving the workspace, or a second machine whose workspace lies
  elsewhere, lost every pointer and stopped the load. Each writer now records it relative to your
  workspace, as `workspace:<place>/GOVERNANCE.md`, and `cranepm fmt` moves every pointer recorded
  otherwise. A pointer from your home folder whose file is missing fails the load naming that
  `cranepm fmt`.
- **A governance revision leaves your plan loading.** `cranepm governance --revise` could retire an
  objective an open task served, and your data home then did not load. Now it names each open task of
  the project that serves an objective the revised file will not hold, with the file's objectives, and
  refuses the settled revision until the answers' `serves` gives each one the objectives it serves now,
  re-pointed in your data home with the revision. Run with no answers, it names the open tasks a hand
  edit, a revert or a pull stranded. Done and cancelled tasks keep what they served, and reopening one
  whose objectives are gone asks for the ones its governance holds now, with `serves=` beside the
  status. A revision reverted can be made again: a slug that comes back as the statement it was is
  taken.
- **A broken data home is mended an edit at a time.** In a data home that did not load, a writer fell
  back to checking the nodes alone, silently, so a change could go in unchecked, and the change that
  mended one break among several was refused with the rest. Each writer now checks your data home as it
  will be once written: a change after which it loads is written, and in a home that does not load, a
  change that mends at least one break and adds none is written with a warning naming what stays
  broken. The load names every break, a line each.
- **A `user.toml` that would not load is refused at its commit.** The data home's commit hook checked
  `nodes.jsonl` alone, so a `user.toml` that stopped every command could be committed. It now reads the
  staged `user.toml` with the staged nodes as `cranepm load` does, and refuses the commit naming the
  load's error.
- **The Gantt keeps the date at the task column's edge exact.** A drag of the task column or a resize
  lost up to a pixel at the edge for each width the chart passed through, so the date there drifted.
- **Onboarding reads the files your `CLAUDE.md` imports.** `cranepm onboard` writes two lines: the import
  of your `GOVERNANCE.md`, and the line that tells an agent how to work a task. It looked for them in
  `CLAUDE.md` alone. Take a place onboarded while its `AGENTS.md` held both lines, which later gained a
  `CLAUDE.md` starting `@AGENTS.md`. Onboarding it again would have added both lines to `CLAUDE.md` a
  second time. Onboarding now also reads every file of the repository that `CLAUDE.md` imports, and
  counts a line any of them holds. It finds the imports as Claude Code does: on a line of their own or
  within a sentence, as in `See @AGENTS.md first.`, and outside code blocks and code spans. Where a file
  holds an earlier form of a line, onboarding rewrites the line in that file.
- **A moved place's commit template is reported.** Onboarding records its commit template's full path
  in the repository's settings, so once a place's folder moved, `git commit` with no message failed and
  nothing said why. `cranepm load` now reports each place whose commit template is missing, with the
  `cranepm onboard` that sets it again.
- **Two commands that rebuild the store at once both answer.** A command rebuilds the store when it finds
  the store older than your plan's files. When two commands rebuilt it at once, one could stop with
  `UNIQUE constraint failed`. Each rebuild committed its steps one by one, and the other's steps ran
  between them. A rebuild is now one transaction. A second rebuild waits for the first. A command that
  reads the store sees it whole. A rebuild that fails leaves the store as it was.
- **The example's baseline is solved on your machine.** `cranepm example` solves the example's saved
  baseline, `first-plan`, when it writes the example, where it shipped one solved on another machine,
  whose solver can place tasks differently from yours. It takes about ten seconds longer, and says so
  before it starts.
- **A session's start-up brief reaches it whole.** `cranepm brief --here`, which the plugin's hook prints
  when a session starts, ran past the 10,000 characters Claude Code passes on from a hook, so a session
  in a large project received a short preview and a file path. It now prints the project, its goal and
  the projects above it, then the work in progress, ready to start and waiting on you, each list's first
  rows, within that limit. `cranepm brief <project id>` lists every open task, and `--all` with it every
  task.

## [2026.12.2.4] - 2026-12-02

### Added

- **A Validation page.** The manual shows how good and how fast CranePM's schedules are: its solver
  against the best known answers on the PSPLIB problems, its speed on plans of 100 to 400 tasks, and
  the maintainer's own plan, with the machine and limits each ran under.

### Fixed

- **The schedule cache holds data only.** The day's schedule, `cranepm.db.schedule` beside the store,
  is a SQLite file holding the schedule as JSON text, where it was a Python pickle, which runs code
  when it is read: whoever could write that file could run code as you the next time CranePM read it.
  A cache CranePM cannot read as its form is solved again and replaced. The first command after the
  upgrade solves the plan once.
- **The checks pass in any time zone.** The tests run in a scratch home and a fixed time zone, so they
  pass on any machine and never read your own settings; the checks' first runs failed on GitHub's UTC
  machines.
- **The dashboard's not-built message.** In a clone, `cranepm dashboard` with no built views names a
  build command that runs without activating the environment.

## [2026.12.2.3] - 2026-12-02

### Added

- **A DOI to cite.** Zenodo archives each release of CranePM from now on, under one DOI that names
  them all. The README and the manual cite CranePM by it, with its badge, and CITATION.cff gives it,
  so GitHub's "Cite this repository" does too.
- **Pictures of the views.** The manual's page on the dashboard's views shows a picture of each of the
  five, drawn from `cranepm example`'s plan, the Tasks view with one task's detail open.

### Fixed

- **The checks on every Python and on Ubuntu.** The checks give each Python they name, 3.12, 3.13 and
  3.14, an environment that installs, and run on Ubuntu 24.04, where the browser the tests use
  installs. Their first run, on 2026.12.2.2, failed on both.
- **The manual's footer.** Every page of the manual ends in its copyright, with the holder and year
  the LICENSE gives, where it ended "© Copyright .".
- **What the schedule promises for hard deadlines.** The README and the spec say what holds: the
  scheduler puts meeting hard deadlines first and searches within a fixed amount of work, and when it
  finds no schedule that meets them all, it still gives one and reports each miss. They no longer say
  that a deadline it misses cannot be met.

## [2026.12.2.2] - 2026-12-02

### Changed

- **Installs with uv.** The README and the manual give uv as the way to install CranePM,
  `uv tool install cranepm`, and `uv tool upgrade cranepm` for a newer release: uv brings a supported
  Python, so you need not find one first. pip into an environment of its own stays the alternative.

### Fixed

- **The README's badges.** The Python badge names each Python the checks run, 3.12, 3.13 and 3.14; the
  checks badge shows the checks of the latest release, which now run on each push to main; and the docs
  badge reports the manual's stable version and links to https://docs.cranepm.org.

## [2026.12.2.1] - 2026-12-02

The first public release.

### Added

- **Governance per project.** Each project states its purpose, intent and objectives in a
  `GOVERNANCE.md`, and every project sits beneath one root that states the why of all your work.
- **Tasks that carry their why.** Each task names the objective it serves. `cranepm brief` gives a
  task's why, when and what it waits on, and `cranepm brief --here` tells a session what its folder
  is part of. Commits that name a task report its progress on their own.
- **Scheduling on real availability.** The schedule places each task only in hours when whoever does
  it can work, around holidays, days off, meetings, travel and other fixed blocks. It reports a
  deadline it cannot meet, with the hours it lands past it, and comes out the same from the same plan
  and the same moment.
- **The dashboard.** The plan in five views on your own machine: Projects, Today, Calendar, Gantt and
  Tasks (`cranepm dashboard`).
- **The Claude Code plugin.** It loads the working principles and the project's brief at the start of
  every session in an onboarded project, and adds `/cranepm:governance` and
  `/cranepm:trace-decision`.
- **Agent-drafted governance.** `/cranepm:governance` drafts a project's `GOVERNANCE.md` with you in
  chat, from what you say the work is for, and with no plan yet, makes your data home and its root.
- **An example plan.** `cranepm example` writes six projects beneath one root that use every input
  CranePM reads.
