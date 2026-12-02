import type { Task } from '../context/DashboardContext';
import { bgDeep, criticalPath, selection, statusColors, textPrimary } from '../tokens';

/**
 * How every view encodes a task: its fill colour is its status, and its border colour marks the
 * selection or the critical path, as the Gantt's bars and the task cards do.
 * The calendar and Today keep their border style (solid, dashed, dotted) as a second cue for the class
 * of work, so a task neither selected nor critical takes a plain light border that shows the style.
 */
export function taskFill(task: Pick<Task, 'status'>): string {
  return statusColors[task.status] ?? statusColors.not_started!;
}

/** The selection's colour first, as the Gantt draws a selected critical bar, then the critical path's. */
export function taskBorderColor(task: Pick<Task, 'critical'>, selected: boolean, plain: string = textPrimary): string {
  if (selected) return selection;
  return task.critical ? criticalPath : plain;
}

/** The relative luminance of a `#rrggbb` colour, as WCAG 2 defines it: 0 for black, 1 for white. */
export function luminance(hex: string): number {
  const channel = (i: number) => {
    const c = parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(0) + 0.7152 * channel(1) + 0.0722 * channel(2);
}

/** The WCAG 2 contrast ratio of two `#rrggbb` colours, from 1 to 21. */
export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
}

/**
 * The text colour that reads on a fill: of the design tokens' light text and dark ground, the one with
 * the higher contrast against it, so dark text sits on light fills and light text on dark ones, for
 * every status colour the tokens hold.
 */
export function textOn(fill: string): string {
  return contrast(fill, bgDeep) > contrast(fill, textPrimary) ? bgDeep : textPrimary;
}
