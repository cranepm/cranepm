import type { Task } from '../context/DashboardContext';
import { formatDateTimeNY } from './dateUtils';

/** A deadline as the views name it: its kind and its instant in New York time, "hard deadline Fri …". */
export function deadlineLabel(deadline: NonNullable<Task['deadline']>): string {
  return `${deadline.kind} deadline ${formatDateTimeNY(deadline.at)}`;
}

/**
 * The hours a task's scheduled finish lands past its deadline, "12 h past", from the contract's
 * lateHours (computed by the engine); null when the schedule meets the deadline or the task has none.
 * Today's will-miss list and the task detail read it.
 */
export function hoursPast(task: Pick<Task, 'lateHours'>): string | null {
  return (task.lateHours ?? 0) > 0 ? `${task.lateHours} h past` : null;
}
