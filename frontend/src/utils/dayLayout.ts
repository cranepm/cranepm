// Layout helpers for Today and the calendar view. They place the contract's instants (task
// segments, fixed blocks) on days and hours in the display time zone; they compute no scheduling
// fact: which tasks work today, and when, comes from the file.

import { DISPLAY_TIME_ZONE, dateInNY } from './dateUtils';

const HOUR_MS = 3_600_000;

const nyWallClock = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

/** Minutes the display zone's wall clock is ahead of UTC at instant `ms` (-300 for EST). */
function offsetMinutes(ms: number): number {
  const parts = nyWallClock.formatToParts(new Date(ms));
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value ?? '0');
  const wall = Date.UTC(get('year'), get('month') - 1, get('day'), get('hour'), get('minute'));
  return Math.round((wall - Math.floor(ms / 60_000) * 60_000) / 60_000);
}

function utcMidnight(date: string): number {
  const [y, m, d] = date.split('-').map(Number) as [number, number, number];
  return Date.UTC(y, m - 1, d);
}

/** The instant (ms) of midnight starting `date` (yyyy-MM-dd) in the display zone. */
export function startOfDayNY(date: string): number {
  const naive = utcMidnight(date);
  let start = naive - offsetMinutes(naive) * 60_000;
  const settled = offsetMinutes(start);
  if (naive - settled * 60_000 !== start) start = naive - settled * 60_000;
  return start;
}

/** The calendar date `days` after `date`, both yyyy-MM-dd. */
export function addDays(date: string, days: number): string {
  return new Date(utcMidnight(date) + days * 86_400_000).toISOString().slice(0, 10);
}

/** The Monday that begins the week holding `date`. */
export function mondayOf(date: string): string {
  const weekday = (new Date(utcMidnight(date)).getUTCDay() + 6) % 7; // Monday 0
  return addDays(date, -weekday);
}

/** The ranges the calendar view shows. */
export type CalendarRange = 'day' | 'three-days' | 'work-week' | 'week' | 'month';

/** Days each range shows: the day and three days from the anchor, the work week and the week from its Monday. */
const RANGE_DAYS: Record<Exclude<CalendarRange, 'month'>, number> = {
  day: 1,
  'three-days': 3,
  'work-week': 5,
  week: 7,
};

/** Days each range steps by: its own length, and a week for the work week. */
const RANGE_STEP_DAYS: Record<Exclude<CalendarRange, 'month'>, number> = {
  day: 1,
  'three-days': 3,
  'work-week': 7,
  week: 7,
};

/** The first day of the month holding `date`. */
export function firstOfMonth(date: string): string {
  return `${date.slice(0, 8)}01`;
}

/** The first day of the month `months` after the month holding `date`. */
export function addMonths(date: string, months: number): string {
  const [y, m] = date.split('-').map(Number) as [number, number];
  return new Date(Date.UTC(y, m - 1 + months, 1)).toISOString().slice(0, 10);
}

/**
 * The dates a range shows from its anchor date: one or three days from the anchor; the work week,
 * Monday to Friday, and the week, Monday to Sunday, of the week holding it; and for the month, the
 * whole weeks that hold its days.
 */
export function rangeDates(range: CalendarRange, anchor: string): string[] {
  if (range === 'month') {
    const first = mondayOf(firstOfMonth(anchor));
    const last = addDays(addMonths(anchor, 1), -1);
    const dates: string[] = [];
    for (let date = first; date <= last || dates.length % 7 !== 0; date = addDays(date, 1)) dates.push(date);
    return dates;
  }
  const start = range === 'week' || range === 'work-week' ? mondayOf(anchor) : anchor;
  return Array.from({ length: RANGE_DAYS[range] }, (_, i) => addDays(start, i));
}

/** The anchor one step back (-1) or forward (+1): by the range's step in days, or by a month. */
export function stepRange(range: CalendarRange, anchor: string, direction: -1 | 1): string {
  if (range === 'month') return addMonths(anchor, direction);
  return addDays(anchor, direction * RANGE_STEP_DAYS[range]);
}

/** An interval of time in ms, as the views draw it. */
export interface Interval {
  start: number;
  end: number;
}

/** The part of `interval` inside `date`'s day in the display zone, in hours from its midnight; null when none. */
export function hoursWithinDay(interval: Interval, date: string): { from: number; to: number } | null {
  const begin = startOfDayNY(date);
  const end = startOfDayNY(addDays(date, 1));
  if (interval.end <= begin || interval.start >= end) return null;
  return {
    from: (Math.max(interval.start, begin) - begin) / HOUR_MS,
    to: (Math.min(interval.end, end) - begin) / HOUR_MS,
  };
}

/** The whole hours a day's view spans: from the earliest hour drawn to the latest, or `fallback` with nothing. */
export function hourSpan(
  spans: readonly { from: number; to: number }[],
  fallback: [number, number] = [9, 17],
): [number, number] {
  if (spans.length === 0) return fallback;
  const from = Math.floor(Math.min(...spans.map((s) => s.from)));
  const to = Math.ceil(Math.max(...spans.map((s) => s.to)));
  return [Math.min(from, fallback[0]), Math.max(to, fallback[1])];
}

/** The hours `date`'s day holds in the display zone: 24, or 23 and 25 on the days the clocks change. */
export function hoursInDay(date: string): number {
  return (startOfDayNY(addDays(date, 1)) - startOfDayNY(date)) / HOUR_MS;
}

/**
 * The parts of [from, to) that no span covers, in order: the hours outside a role's availability
 * on a day, from the spans of its working intervals within the day.
 */
export function uncovered(spans: readonly { from: number; to: number }[], from: number, to: number): { from: number; to: number }[] {
  const gaps: { from: number; to: number }[] = [];
  let cursor = from;
  for (const span of [...spans].sort((a, b) => a.from - b.from)) {
    if (span.from > cursor) gaps.push({ from: cursor, to: Math.min(span.from, to) });
    cursor = Math.max(cursor, span.to);
    if (cursor >= to) break;
  }
  if (cursor < to) gaps.push({ from: cursor, to });
  return gaps.filter((g) => g.to > g.from);
}

/**
 * Rows for overlapping intervals, so none is drawn over another: each interval, in start order,
 * takes the first row whose last interval has ended. Returns each interval's row and the row count.
 */
export function packRows(intervals: readonly Interval[]): { rows: number[]; count: number } {
  const order = intervals.map((_, i) => i).sort((a, b) => intervals[a]!.start - intervals[b]!.start || a - b);
  const rowEnds: number[] = [];
  const rows = new Array<number>(intervals.length).fill(0);
  for (const i of order) {
    const interval = intervals[i]!;
    let row = rowEnds.findIndex((end) => end <= interval.start);
    if (row === -1) {
      row = rowEnds.length;
      rowEnds.push(interval.end);
    } else {
      rowEnds[row] = interval.end;
    }
    rows[i] = row;
  }
  return { rows, count: Math.max(rowEnds.length, 1) };
}

/** "09:00" for an hour of the day (fractions allowed). */
export function formatHour(hour: number): string {
  const whole = Math.floor(hour);
  const minutes = Math.round((hour - whole) * 60);
  return `${String(whole).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
}

/** The display-zone date of an instant in ms. */
export function dateOfMs(ms: number): string {
  return dateInNY(new Date(ms).toISOString());
}
