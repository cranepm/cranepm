// Gantt display types. The contract's Task and Project come from the generated
// types; everything here is a display wrapper the Gantt builds
// from them, never a second copy of a scheduling fact.

import type { Task, Project, Instant } from '../../context/DashboardContext';

/**
 * A project's summary row, built from the contract's Project (its rollups) and
 * highlighted when any task beneath it is critical. A project shows once, under its
 * parent (projectTree.ts), holding its tasks and its sub-projects.
 */
export interface ProjectGanttRow {
  rowKind: 'project';
  /** The row's key: the project's id. */
  id: string;
  /** The project's id. */
  project: string;
  parent: null;
  /** How many project rows hold this one: where it pins, under theirs. */
  depth: number;
  /** The label's indent level. */
  indent: number;
  /** The project's name. */
  title: string;
  start: Instant | null;
  finish: Instant | null;
  percentComplete: number;
  complete: boolean;
  /** True when any task beneath the project is critical, each counted once (highlighting only). */
  critical: boolean;
  projectRecord: Project;
}

/** A Gantt row: a contract task, or a project summary row. */
export type GanttRow = Task | ProjectGanttRow;

export function isProjectRow(row: GanttRow): row is ProjectGanttRow {
  // A row is a project row only when it says so: test doubles of tasks may carry other row kinds.
  return 'rowKind' in row && (row as { rowKind: unknown }).rowKind === 'project';
}

export interface TooltipDataBase {
  type: string;
  position?: { x: number; y: number };
}

export interface TaskTooltipData extends TooltipDataBase {
  type: 'task';
  task: Task;
}

export interface MilestoneTooltipData extends TooltipDataBase {
  type: 'milestone';
  task: Task;
}

export interface SummaryTooltipData extends TooltipDataBase {
  type: 'summary';
  task: Task;
}

/** Positive float: the slack bar from `finish` to `lateFinish`. */
export interface SlackTooltipData extends TooltipDataBase {
  type: 'slack';
  task: Task;
}

/** Negative float: the overrun band from `lateFinish` to `finish`. */
export interface OverrunTooltipData extends TooltipDataBase {
  type: 'overrun';
  task: Task;
}

export interface LagTooltipData extends TooltipDataBase {
  type: 'lag';
  lagHours: number;
  afterTask?: string;
  beforeTask?: string;
}

export interface ArrowTooltipData extends TooltipDataBase {
  type: 'arrow';
  sourceSlug?: string;
  targetSlug?: string;
  fromTask?: string;
  toTask?: string;
  lagHours: number;
  isCritical: boolean;
}

export interface TodayTooltipData extends TooltipDataBase {
  type: 'today';
  dayOfWeek: string;
  date: string;
}

export interface ProjectTooltipData extends TooltipDataBase {
  type: 'project';
  project: { id: string; name: string };
  dateRange?: string;
  taskCount?: number;
  statusBreakdown: Record<string, number>;
  showCriticalPath: boolean;
  criticalPathPercent?: number;
}

export type TooltipData =
  | TaskTooltipData
  | MilestoneTooltipData
  | SummaryTooltipData
  | SlackTooltipData
  | OverrunTooltipData
  | LagTooltipData
  | ArrowTooltipData
  | TodayTooltipData
  | ProjectTooltipData;
