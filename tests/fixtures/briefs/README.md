# Brief goldens

The expected output of `cranepm brief` for every task, group and project in the contract fixture, at the fixture's data date 2026-11-16T14:00:00Z. `tests/cli/test_brief.py` compares the 13 task briefs, the one group brief (`<id>.txt`) and the three project briefs (`project-0ga8bnxh.txt` for the paper, `project-ta3jcmwy.txt` for the talk, `project-xbsm4k8p.txt` for the root above them) with the command's output. They were written by hand, apart from the implementation, so they are an oracle independent of it.

## Sources

- Every scheduling value (start, finish, late finish, critical, ready, binding deadline, status, percent complete, project start and finish) comes from `contract/fixtures/minimal.json`.
- Float comes from the hand computation in `contract/fixtures/README.md` (Backward pass and float): e3vnz0s7 4 h, f84kdjss -1 h, qm4gpp99 25 h, wv0fmx0q 18 h, every other scheduled task 0 h. Done and cancelled tasks show none.
- The format (sections, field order, spacing) is the brief's own, with the readings below.

## Conversions

Instants are shown in America/New_York. In November 2026 that is EST, UTC minus 5 hours: 14:00Z is 09:00, 22:00Z is 17:00. Weekdays were counted from Monday 16 November, which `contract/fixtures/README.md` gives. The fifteen distinct instants were cross-checked with Python's zoneinfo, which agreed on every one.

## Readings of the format

- A cancelled predecessor or successor shows a "Passes through to" line in place of its Purpose and Done when lines. Passing through means a cancelled predecessor's own predecessors (s45tvwmk waits on jn5w539n, which passes through to kvksfbxw) and a cancelled successor's own successors (kvksfbxw is waited on by jn5w539n, which passes through to s45tvwmk).
- A cancelled task's own brief lists its declared predecessors and its successors like any other task's.
- The header (the lines between the title and the first blank line) and the WHEN section show one field to a row, label then value, each label padded so the colons align: "Status    : not_started", the padding set by the widest label in the block (Remaining in a task's header, Start no earlier than in its WHEN). The other sections keep their own forms.
- Hours and Remaining show the number alone ("Hours     : 8"): the labels name the hours. Float and lag carry the unit ("0 h", "lag 2 h").
- A group's brief (hnc9x8q1) takes the group form: its title marked "(group)"; Project; Status and Hours, rolled up from the fixture; WHY with its Purpose and its project's Goal; WHEN with its rollup Start, Finish and Late finish and Critical and Ready; then CHILDREN. A group carries no owner, type, remaining hours, serves, acceptance criteria, deadline or start-no-earlier-than date of its own, so its brief shows none of those lines, and no Float line.
- Lists across projects follow natural id order, so s45tvwmk precedes wv0fmx0q in vzqq7f7r's WAITS ON.
- The fixture's ids are codes of the one form (contract/fixtures/README.md, Ids). Lists ordered by id follow the export's id order.

## The project briefs

A project brief holds a header naming the project, its parent ("part of"), its places, its governance pointer with the number of statements in each section, and its state (percent complete, done and open counts of the tasks beneath it, finish); then its open tasks as a table of id, title, owner, status, finish and the objectives each serves, with each group as an uncounted heading over its tasks. Read for the two goldens:

- The fixture's two projects have one parent, the root xbsm4k8p (Fixture work, research), and no places, and each points to a GOVERNANCE.md with one purpose, one intent and one objective statement (`src/cranepm/example/small/<folder>/GOVERNANCE.md`, the example CranePM ships, written into a scratch folder by `tests/scratch_governance.py`): "part of: xbsm4k8p", "places: none", "governance: @GOVERNANCE@/<folder>/GOVERNANCE.md · purpose 1 · intent 1 · objectives 1". Below the header, PART OF lists the chain of parents, here the root alone, which has no parent and no place, and whose GOVERNANCE.md, in the data home, holds one statement of each: "- xbsm4k8p · Fixture work · research", "part of: (top level)", "places: none", "governance: @GOVERNANCE@/data/GOVERNANCE.md · purpose 1 · intent 1 · objectives 1". Each open task serves its project's one objective (`serves` in `src/cranepm/example/small/data/nodes.jsonl`): its serves cell is that objective's slug, contract-carries for the paper and talk-given for the talk, and its task brief's Serves line gives the slug and the objective's text, the text ending before its ". Check:" part. A done or cancelled task serves none ("Serves: none"). `@GOVERNANCE@` stands for the scratch folder, which differs from run to run; the checks put the run's folder in its place before comparing.
- Counts are of tasks, the rows of `kind` "task" in `contract/fixtures/minimal.json`. The only group is hnc9x8q1 (the parent of j8x8j1cf and kvksfbxw), so the paper (0ga8bnxh) has nine tasks: 1 done (d370knsv), 1 cancelled (jn5w539n) and 7 open (24z3375t, e3vnz0s7, f84kdjss, j8x8j1cf, kvksfbxw, qm4gpp99, s45tvwmk); the talk (ta3jcmwy) has no group, and its four tasks are all open. Each status is the task's `status` in the fixture. Percent complete is the fixture's, in whole percent; the finish is the project's, as a date in America/New_York.
- Rows follow the tree order of the task briefs' lists, a child's id indented two spaces under its parent; each row's finish is the task's finish as a date in America/New_York. Each column is as wide as its widest cell, the last one unpadded.
- A group's row is a heading: its id and title, and nothing after the title (hnc9x8q1: "hnc9x8q1    Analysis"). It is listed when a task under it is listed, which in the open table is when its derived status is open; its empty cells widen no column.
- The root's brief (xbsm4k8p) has no PART OF section, since it has no parent. Its state counts every task beneath it: 1 done (d370knsv), 1 cancelled (jn5w539n) and the 11 open tasks of the paper and the talk; percent complete is the fixture's 19.67, floored to 19 as every brief's whole percent is; the finish is the talk's. Its table holds each project beneath it as a heading, "<id>      <title> (project)", over that project's rows from its own golden, each indented two spaces more, so the paper's group's children sit four spaces in.
