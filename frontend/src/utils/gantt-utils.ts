import React from 'react';
import type { Task } from '../context/DashboardContext';
import { dayDiff, getNextWindow, getWindowBounds, type ZoomLevel } from './dateUtils';
import { rowFinishDate, rowStartDate } from './gantt-date-utils';

// Display helpers for the Gantt: hierarchy visibility, labels, layout and the
// dependency-chain highlight. None of them computes a scheduling fact.

export const ZOOM_ORDER = ['year', 'quarter', 'month', 'week', 'day'];

/**
 * The period a zoom level shows from the task column's edge: the year, quarter, month, week (Monday
 * first) or day holding `date` (yyyy-MM-dd), as its first day and the first day after it.
 */
export function zoomPeriod(zoom: string, date: string): { start: string; next: string } {
  const level = zoom as ZoomLevel;
  const start = getWindowBounds(new Date(date + 'T00:00:00'), level).start;
  return { start, next: getNextWindow(new Date(start + 'T00:00:00'), level) };
}

/**
 * The periods, at a zoom, holding the earliest start and the last finish among `rows` (the rows the
 * Gantt shows, as filtered and collapsed): where its timeline begins and ends. Null when no row has
 * dates.
 */
export function timelinePeriods(
  zoom: string,
  rows: readonly { start: string | null; finish: string | null }[],
): { first: { start: string; next: string }; last: { start: string; next: string } } | null {
  let firstStart: string | null = null;
  let lastFinish: string | null = null;
  for (const row of rows) {
    const start = rowStartDate(row);
    const finish = rowFinishDate(row);
    if (start !== null && (firstStart === null || start < firstStart)) firstStart = start;
    if (finish !== null && (lastFinish === null || finish > lastFinish)) lastFinish = finish;
  }
  if (firstStart === null || lastFinish === null) return null;
  return { first: zoomPeriod(zoom, firstStart), last: zoomPeriod(zoom, lastFinish) };
}

/** The chart area's width assumed until it is measured, and where nothing lays it out (jsdom). */
export const UNMEASURED_CHART_WIDTH = 1000;

/**
 * The scale at which the period holding `date` fills the chart area's width, whatever the window's
 * size: the area's width over the period's days (28 to 31 at Month, 365 or 366 at Year).
 */
export function zoomPxPerDay(zoom: string, chartWidth: number, date: string): number {
  const width = chartWidth > 0 ? chartWidth : UNMEASURED_CHART_WIDTH;
  const { start, next } = zoomPeriod(zoom, date);
  return width / dayDiff(start, next);
}

export const ZOOM_MIN_BAR_WIDTH: Record<string, number> = {
  year: 8,
  quarter: 12,
  month: 20,
  week: 30,
  day: 40,
};

// --- Task Queries ---

/** Hours shown as whole 8-hour days, for labels only. */
export function hoursToDays(hours: number): number {
  return Math.round(hours / 8);
}

export function isSummaryTask(task: Task, allTasks: Task[]): boolean {
  return allTasks.some(t => t.parent === task.id);
}

export function getDepth(task: Task, allTasks: Task[], depthCap?: number): number {
  let depth = 0;
  let current = task;
  while (current.parent !== null) {
    depth++;
    const parentSlug = current.parent;
    const parent = allTasks.find(t => t.id === parentSlug);
    if (!parent) break;
    current = parent;
  }
  if (depthCap !== undefined && depth > depthCap) {
    return depthCap;
  }
  return depth;
}

export function isTaskVisible(
  task: Task,
  allTasks: Task[],
  expandedTaskSlugs: string[] | Set<string>,
): boolean {
  if (task.parent === null) return true;
  const expandedSet = Array.isArray(expandedTaskSlugs)
    ? new Set(expandedTaskSlugs)
    : expandedTaskSlugs;
  let currentParent: string | null = task.parent;
  while (currentParent !== null) {
    if (!expandedSet.has(currentParent)) return false;
    const parentSlug: string = currentParent;
    const parent = allTasks.find(t => t.id === parentSlug);
    if (!parent) break;
    currentParent = parent.parent;
  }
  return true;
}

/**
 * The tasks in tree order: each task directly after its parent, depth first, siblings by
 * start and then id. A task whose parent is not in the list (filtered out) is a root, so a
 * filter never hides it. The file lists tasks by id, which says nothing of the tree.
 */
export function treeOrder(tasks: Task[]): Task[] {
  const ids = new Set(tasks.map(t => t.id));
  const children = new Map<string | null, Task[]>();
  for (const task of tasks) {
    const key = task.parent !== null && ids.has(task.parent) ? task.parent : null;
    const siblings = children.get(key);
    if (siblings) siblings.push(task);
    else children.set(key, [task]);
  }
  const bySiblingOrder = (a: Task, b: Task): number => {
    const sa = a.start === null ? Infinity : Date.parse(a.start);
    const sb = b.start === null ? Infinity : Date.parse(b.start);
    if (sa !== sb) return sa < sb ? -1 : 1;
    return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  };
  const result: Task[] = [];
  const visit = (key: string | null): void => {
    for (const task of (children.get(key) ?? []).sort(bySiblingOrder)) {
      result.push(task);
      visit(task.id);
    }
  };
  visit(null);
  return result;
}

// --- Display ---

/**
 * The task whose own deadline sets this task's late finish (`bindingDeadline`, computed by
 * the engine), when it is in the file and carries a deadline; else null.
 * A lookup, not a computation: the frontend reads which deadline binds.
 */
export function bindingDeadlineTask(task: Task, getTaskById: (id: string) => Task | null | undefined): Task | null {
  if (task.bindingDeadline === null) return null;
  const binding = task.bindingDeadline === task.id ? task : getTaskById(task.bindingDeadline);
  return binding?.deadline ? binding : null;
}

/** A title cut to at most `maxChars` characters, the ellipsis included. */
export function truncateTitle(title: string, maxChars: number): string {
  if (maxChars <= 0) return '';
  if (title.length <= maxChars) return title;
  if (maxChars === 1) return '\u2026';
  // A cut never falls inside $…$, so the maths before it still renders; a cut that
  // would falls before the maths instead.
  let cut = maxChars - 1;
  for (const m of title.matchAll(/\$[^$]*\$/g)) {
    const start = m.index;
    const end = start + m[0].length;
    if (start < cut && cut < end) cut = start;
  }
  return title.slice(0, cut).trimEnd() + '\u2026';
}

export function displayZoom(z: string): string {
  return z.charAt(0).toUpperCase() + z.slice(1);
}

export function normalizeZoom(z: string | undefined): string {
  if (!z) return 'month';
  const lower = z.toLowerCase();
  if (ZOOM_ORDER.includes(lower)) return lower;
  return 'month';
}

export function renderMathText(text: string): React.ReactNode {
  if (!text.includes('$')) return text;
  const parts = text.split(/(\$[^$]+\$)/g);
  return parts.map((part, i) => {
    if (part.startsWith('$') && part.endsWith('$')) {
      const math = part.slice(1, -1);
      return React.createElement('span', {
        key: i,
        'data-math': 'true',
        dangerouslySetInnerHTML: {
          __html: math.replace(/\\chi\^2/g, '\u03C7\u00B2'),
        },
      });
    }
    return part;
  });
}

// --- Layout ---

/** Whole days from `currentDate` to `dateStr` (both yyyy-MM-dd), for pixel positions. */
export function daysDiff(dateStr: string, currentDate: string): number {
  return dayDiff(currentDate, dateStr);
}

// --- Graph ---

export function getDescendants(slug: string, allTasks: Task[]): string[] {
  const result: string[] = [];
  const stack = [slug];
  while (stack.length > 0) {
    const current = stack.pop()!;
    for (const t of allTasks) {
      if (t.parent === current) {
        result.push(t.id);
        stack.push(t.id);
      }
    }
  }
  return result;
}

/**
 * The tasks linked to the selected one through dependencies, upstream and downstream:
 * the highlight shown when a task is selected.
 */
export function computeDependencyChain(
  selectedSlug: string,
  allTasks: Task[],
  expandedTaskSlugs: Set<string>,
): Set<string> {
  const chain = new Set<string>();
  const taskMap = new Map(allTasks.map(t => [t.id, t]));

  const selectedTask = taskMap.get(selectedSlug);
  if (!selectedTask) return chain;

  const summary = isSummaryTask(selectedTask, allTasks);
  const isExpanded = expandedTaskSlugs.has(selectedSlug);

  const seeds = new Set<string>();
  seeds.add(selectedSlug);

  if (summary && !isExpanded) {
    const descendants = getDescendants(selectedSlug, allTasks);
    for (const d of descendants) seeds.add(d);
  }

  const predecessorMap = new Map<string, string[]>();
  const successorMap = new Map<string, string[]>();
  for (const task of allTasks) {
    for (const dep of task.dependencies) {
      if (!predecessorMap.has(task.id)) predecessorMap.set(task.id, []);
      predecessorMap.get(task.id)!.push(dep.predecessor);
      if (!successorMap.has(dep.predecessor)) successorMap.set(dep.predecessor, []);
      successorMap.get(dep.predecessor)!.push(task.id);
    }
  }

  const visited = new Set<string>();
  const queue = [...seeds];
  for (const s of seeds) visited.add(s);

  while (queue.length > 0) {
    const current = queue.shift()!;
    chain.add(current);
    const preds = predecessorMap.get(current) || [];
    for (const p of preds) {
      if (!visited.has(p)) {
        visited.add(p);
        queue.push(p);
      }
    }
    const succs = successorMap.get(current) || [];
    for (const s of succs) {
      if (!visited.has(s)) {
        visited.add(s);
        queue.push(s);
      }
    }
  }

  return chain;
}

export function getVisibleAncestor(
  slug: string,
  allTasks: Task[],
  expandedTaskSlugs: Set<string>,
): string {
  const task = allTasks.find(t => t.id === slug);
  if (!task || task.parent === null) return slug;
  if (isTaskVisible(task, allTasks, expandedTaskSlugs)) return slug;

  const parentSlug = task.parent;
  const parent = allTasks.find(t => t.id === parentSlug);
  if (parent && isTaskVisible(parent, allTasks, expandedTaskSlugs)) {
    return parent.id;
  }
  return slug;
}
