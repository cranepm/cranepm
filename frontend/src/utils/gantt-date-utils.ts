// The New York dates of a Gantt row's `start` and `finish`; null for a cancelled task, which has
// no dates.

import type { Instant } from '../context/DashboardContext';
import { dateInNY } from './dateUtils';

interface Dated {
  start: Instant | null;
  finish: Instant | null;
}

export function rowStartDate(row: Dated): string | null {
  return row.start === null ? null : dateInNY(row.start);
}

export function rowFinishDate(row: Dated): string | null {
  return row.finish === null ? null : dateInNY(row.finish);
}
