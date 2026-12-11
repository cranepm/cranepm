// Generated from contract/dashboard-data.schema.json by scripts/generate-types.mjs; do not edit; run npm run types
/**
 * An instant in ISO 8601 UTC, to the second, with the Z designator.
 */
export type Instant = string;
export type Task = {
  /**
   * The node's id: eight characters drawn once from Crockford's base32 alphabet, unique across every node and stable; commit messages name a task by it.
   */
  id: string;
  /**
   * The node's kind: a task, a step of doing, or a group, a grouping of work with no why of its own. A group's status, dates, hours, float and percent complete roll up from the tasks beneath it, and it carries no type, owner, acceptance criteria or remaining hours of its own. Projects are in projects, not here.
   */
  kind: 'group' | 'task';
  /**
   * The id of the node's nearest project, which is in the file.
   */
  project: string;
  /**
   * The id of the node the task or group is part of when that node is a group in the file; null when it is its nearest project.
   */
  parent: string | null;
  /**
   * The node's title; a named deadline is a milestone whose title names it, and the Gantt truncates a long title.
   */
  title: string;
  /**
   * Why the node exists, shown on the task card and in the Gantt tooltip. A task always has one; a group may state one, and is null when it states none.
   */
  purpose: string | null;
  /**
   * How to tell the task is done. Null for a group, which carries none.
   */
  acceptanceCriteria: string | null;
  /**
   * The task's type, an open string such as code, papers, analysis; the frontend styles the values it knows and gives others a neutral style. Null for a group, which carries none.
   */
  type: string | null;
  /**
   * The node's status. A task's status is an input set by status updates; a group's is derived from the tasks beneath it: cancelled when every task is cancelled, done when every task is done or cancelled and at least one is done, in progress when any task has started or is done, otherwise not started. There is no blocked status: waiting lives in dependencies and startNoEarlierThan.
   */
  status: 'not_started' | 'in_progress' | 'done' | 'cancelled';
  /**
   * The role the task occupies: the human or the agents, the two roles; the human's display name is an input the user configures, not part of the file. An agents task is attended or unattended (attended). Null for a group, which occupies no role.
   */
  owner: ('human' | 'agents') | null;
  /**
   * Whether an agents task is attended agent work, which needs the human's attention while it runs and takes a share of the human's capacity; the input from the node. With owner it names the task's class of work: the human's, attended agents' (owner agents, attended) or unattended agents' (owner agents, not attended); the views mark each class. False for a group, which carries no work of its own.
   */
  attended: boolean;
  /**
   * The task's duration in working time, in hours; this is the estimate. Durations are numbers of working hours. For a group, which carries no hours of its own, the sum of its children's hours, cancelled children excluded, rolled up by the engine. Zero for a milestone.
   */
  hours: number;
  /**
   * Remaining work in working hours for a task in progress, set by status updates; it replaces the estimate when scheduling. Null for any other status and for every group, which carries no remaining hours.
   */
  remainingHours: number | null;
  /**
   * Optional deadline: an instant plus hard or soft. It caps the task's late finish. A named deadline is a milestone carrying a deadline, whose title names it.
   */
  deadline: Deadline | null;
  /**
   * Optional start-no-earlier-than date.
   */
  startNoEarlierThan: Instant | null;
  /**
   * This task's predecessors, finish-to-start only. Successors are derived, never written; the frontend derives arrows and dependency-chain highlighting from this list.
   */
  dependencies: Dependency[];
  /**
   * Scheduled start computed by the engine; the actual start for a task in progress or done; the rollup of its children for a group, which carries no actual dates; null for a cancelled task.
   */
  start: Instant | null;
  /**
   * Scheduled finish computed by the engine; the actual finish for a done task; equal to start for a milestone; the rollup of its children for a group; null for a cancelled task.
   */
  finish: Instant | null;
  /**
   * CPM late finish computed by the engine over the whole network, across all projects and including cross-project dependencies. A task with no successor takes its own project's finish, or its own deadline when that is earlier; any other task takes the earliest of its successors' late starts less lag, or its own deadline when that is earlier. For a group, the latest late finish of its children. The Gantt draws float from finish to lateFinish; a lateFinish before finish is negative float. Null for a done or cancelled task.
   */
  lateFinish: Instant | null;
  /**
   * The id of the task whose own deadline sets this task's lateFinish, directly or carried back from its successors; computed by the engine. The frontend colours negative float by that deadline's kind. Among candidates for the late finish the earliest wins; on equal instants a deadline wins over the project's finish, and between deadlines the id first in natural order wins. Null when the late finish comes from the project's finish, for a done or cancelled task and for a group, and when the binding task is not in the file (its project is archived).
   */
  bindingDeadline: string | null;
  /**
   * What held this task up, computed by the engine: the task and how it held it. Null when the data date or the start-no-earlier-than date sets the start, for a done or cancelled task and for a group, and when the task that held it is not in the file (its project is archived).
   */
  heldUpBy: HeldUp | null;
  /**
   * True when the task's total float, computed over the whole network, is zero or less; for a group, true when a child is critical. Computed by the engine.
   */
  critical: boolean;
  /**
   * True when the task is open (not started or in progress) and its deadline, hard or soft, is before the data date; computed by the engine. False for a group, which carries no deadline.
   */
  late: boolean;
  /**
   * The calendar hours an open task's (not started or in progress) scheduled finish lands past its deadline, hard or soft, and 0 when it meets it; computed by the engine. A task above 0 will miss its deadline, and Today counts and lists it with these hours; a late task, its deadline passed, is one of them. Null without a deadline, for a done or cancelled task and for a group.
   */
  lateHours: number | null;
  /**
   * True when the node's finish is later than its finish in the compared baseline (baseline); computed by the engine. A group compares its rolled-up finish. False when no baseline is saved, and when the baseline or the schedule holds no finish for it.
   */
  slipped: boolean;
  /**
   * The node's finish in the compared baseline (baseline); null when no baseline is saved, and when the baseline holds no finish for it.
   */
  baselineFinish: Instant | null;
  /**
   * A task with zero duration.
   */
  milestone: boolean;
  /**
   * Readiness computed by the engine: the task can start at the data date.
   */
  ready: boolean;
  /**
   * Computed by the engine: work done as a share of the estimate; for a group, the rollup over its children.
   */
  percentComplete: number;
  /**
   * The working intervals the schedule places an open task's remaining work in, from its start (its resume, for a task in progress) to its finish, one per run of working time, in time order; for the calendar view and Today. Empty for a milestone, a done or cancelled task and a group. Computed by the engine.
   */
  segments: Segment[];
};

/**
 * The frontend contract: the shape of /dashboard-data.json, the one data file the frontend loads. The export layer writes it from the core model; the frontend's data layer reads it and its types derive from this schema. Every instant is ISO 8601 UTC. Durations are numbers of working hours. Objects are closed. Archived projects and their tasks are absent. A named deadline is a milestone whose title names it.
 */
export interface DashboardData {
  /**
   * The data date: the 'now' the schedule was computed from. Countdowns in the views measure from it, never from the clock.
   */
  dataDate: string;
  /**
   * The display name of the human role, an input the user configures. The views show it wherever they name the human; the agents role shows as Agents.
   */
  humanName: string;
  /**
   * The saved baseline every task's slipped and baselineFinish compare against: the most recently saved, named by its name and when it was saved; null when none is saved.
   */
  baseline: BaselineRef | null;
  /**
   * Projects that are not archived.
   */
  projects: Project[];
  /**
   * Tasks of the projects in the file, including done and cancelled ones, so the dependencies that run through them hold.
   */
  tasks: Task[];
  /**
   * The ids of every task working on the data date's day in the human's time zone, of all three classes of work (the human's, attended agents' and unattended agents'), in the order their first working interval starts, then natural id order. A task works on the day when one of its segments falls in it, so a milestone, which takes no working time, and work done before the data date are not listed. Late tasks are not added: a late task is found by its late flag. Each entry is the id of a task in the file; computed by the engine.
   */
  today: string[];
  scheduleSpan: ScheduleSpan;
  /**
   * The occurrences of every fixed block, of either role, that overlap the schedule's span (scheduleSpan); in start order, then role, then title. Computed by the engine.
   */
  fixedBlocks: FixedBlock[];
  /**
   * Each role's availability over the schedule's span (scheduleSpan): every interval in which the human or the agents can work, each as long as it runs, from the role's weekly hours less its holidays, its exception days and its fixed blocks, cut at the span's edges; in start order, then role. The calendar view hatches the hours outside it. Computed by the engine.
   */
  availability: AvailabilityInterval[];
}
/**
 * A saved baseline, named: its dates stay in CranePM's store.
 */
export interface BaselineRef {
  /**
   * The name the human gave the baseline when saving it.
   */
  name: string;
  /**
   * When the baseline was saved.
   */
  savedAt: string;
}
export interface Project {
  /**
   * The project's id: eight characters drawn once from Crockford's base32 alphabet, unique across every node, a project's or a task's, and stable.
   */
  id: string;
  /**
   * The project's name; the Gantt truncates a long one.
   */
  name: string;
  /**
   * One or two sentences stating why the project exists, shown on the project card; null for a project not on this machine, whose GOVERNANCE.md lies in a folder this machine lacks, so its goal is unread.
   */
  goal: string | null;
  /**
   * The project's category, an open string; the frontend styles the values it knows and gives others a neutral style.
   */
  category: string;
  /**
   * The id of the node the project is part of, a project or a group in the file; null for the root.
   */
  parent: string | null;
  /**
   * Whether the project is complete, derived from its tasks by the engine.
   */
  complete: boolean;
  /**
   * Rollup: the earliest start of the project's tasks; null when no task has a start.
   */
  start: Instant | null;
  /**
   * Rollup: the latest finish of the project's tasks; null when no task has a finish.
   */
  finish: Instant | null;
  /**
   * Rollup computed by the engine: work done as a share of the estimate over the tasks beneath the project that are not cancelled, each once.
   */
  percentComplete: number;
}
export interface Deadline {
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  at: string;
  /**
   * Hard or soft.
   */
  kind: 'hard' | 'soft';
}
export interface Dependency {
  /**
   * Id of the predecessor task, which is in the file; the relation is finish-to-start.
   */
  predecessor: string;
  /**
   * Lag in working hours; 0 when none.
   */
  lagHours: number;
}
export interface HeldUp {
  /**
   * Id of the task that held this task up: held by a dependency, the predecessor whose finish plus lag set its start, reached through a predecessor group to a task beneath it and through a cancelled predecessor to the task that set its finish; held by a resource, the task after whose release it starts, the resource full until then. The latest boundary wins, then the id first in natural order.
   */
  task: string;
  /**
   * How it held this task up: dependency when the task is one this task's dependencies reach, and resource otherwise, when this task waited for it to release a resource they share.
   */
  kind: 'dependency' | 'resource';
  /**
   * The resource this task waited for, present exactly when kind is resource: the role's id, human or agents, or category:<name> for a category held one at a time, the one that was full until the task named releases it. When one release frees two full resources, the one first in text order.
   */
  resource?: string;
}
export interface Segment {
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  start: string;
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  end: string;
}
/**
 * The schedule's span: the stretch the computed schedule covers, from the Monday that begins the data date's week to the Monday after the week of the latest finish, both midnights in the human's time zone. fixedBlocks and availability cover it, and the calendar view hatches the hours outside each role's availability within it and nowhere else. Computed by the engine.
 */
export interface ScheduleSpan {
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  start: string;
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  end: string;
}
export interface FixedBlock {
  /**
   * What the block is, e.g. a meeting or travel.
   */
  title: string;
  /**
   * The role whose availability the block removes: the human or the agents.
   */
  resource: 'human' | 'agents';
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  start: string;
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  end: string;
}
export interface AvailabilityInterval {
  /**
   * The role that can work in this interval: the human or the agents.
   */
  resource: 'human' | 'agents';
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  start: string;
  /**
   * An instant in ISO 8601 UTC, to the second, with the Z designator.
   */
  end: string;
}
