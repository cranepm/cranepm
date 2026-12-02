import {
  format,
  addDays,
  addMonths,
  addYears,
  subMonths,
  subYears,
  startOfWeek,
  endOfWeek,
  startOfMonth,
  endOfMonth,
  startOfQuarter,
  endOfQuarter,
  startOfYear,
  endOfYear,
  getISOWeek,
} from 'date-fns';

const HOURS_PER_DAY = 8;

export type ZoomLevel = 'year' | 'quarter' | 'month' | 'week' | 'day';

/** Hours as whole 8-hour days, rounded to the nearest. */
export function hoursToDays(hours: number): number {
  return Math.round(hours / HOURS_PER_DAY);
}

export function daysToHours(days: number): number {
  return days * HOURS_PER_DAY;
}

/** yyyy-MM-dd, in the runtime's local time zone. */
export function formatISODate(date: Date): string {
  return format(date, 'yyyy-MM-dd');
}

// --- Instants in the display time zone ---
// The contract carries every instant as ISO 8601 UTC. These helpers only format and lay out
// those instants for display; they compute no scheduling fact.

export const DISPLAY_TIME_ZONE = 'America/New_York';

const nyDateParts = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

/** The New York calendar date of an instant, as yyyy-MM-dd. */
export function dateInNY(instant: string): string {
  const parts = nyDateParts.formatToParts(new Date(instant));
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? '';
  return `${get('year')}-${get('month')}-${get('day')}`;
}

const nyClock = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

/** The time of day of an instant in New York, as a fraction of the day (09:00 is 0.375). */
export function dayFractionInNY(instant: string): number {
  const parts = nyClock.formatToParts(new Date(instant));
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value ?? '0');
  return (get('hour') * 60 + get('minute')) / 1440;
}

/** Whole calendar days from date `from` to date `to` (both yyyy-MM-dd); negative when `to` is earlier. */
export function dayDiff(from: string, to: string): number {
  const toUtcDays = (d: string) => {
    const [y, m, day] = d.split('-').map(Number) as [number, number, number];
    return Date.UTC(y, m - 1, day) / 86_400_000;
  };
  return toUtcDays(to) - toUtcDays(from);
}

/** Whole New York calendar days from instant `from` to instant `to`. */
export function dayDiffNY(from: string, to: string): number {
  return dayDiff(dateInNY(from), dateInNY(to));
}

const nyShortDate = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  month: 'short',
  day: 'numeric',
});

const nyLongDate = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  weekday: 'short',
  month: 'short',
  day: 'numeric',
  year: 'numeric',
});

const nyDateTime = new Intl.DateTimeFormat('en-US', {
  timeZone: DISPLAY_TIME_ZONE,
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
});

/** "Nov 16" in New York. */
export function formatShortDateNY(instant: string): string {
  return nyShortDate.format(new Date(instant));
}

/** "Mon, Nov 16, 2026" in New York. */
export function formatLongDateNY(instant: string): string {
  return nyLongDate.format(new Date(instant));
}

/** "Nov 16, 9:00 AM" in New York. */
export function formatDateTimeNY(instant: string): string {
  return nyDateTime.format(new Date(instant));
}

// The toolbar's label for the window holding `date`; weeks start on Monday.
export function formatTimeWindow(date: Date, zoomLevel: ZoomLevel): string {
  switch (zoomLevel) {
    case 'year':
      return format(date, 'yyyy');
    case 'quarter':
      return format(date, 'QQQ yyyy');
    case 'month':
      return format(date, 'MMMM yyyy');
    case 'week': {
      const weekStart = startOfWeek(date, { weekStartsOn: 1 });
      const weekEnd = endOfWeek(date, { weekStartsOn: 1 });
      if (weekStart.getMonth() === weekEnd.getMonth()) {
        return `${format(weekStart, 'MMM d')}-${format(weekEnd, 'd')}, ${format(weekStart, 'yyyy')}`;
      }
      return `${format(weekStart, 'MMM d')} - ${format(weekEnd, 'MMM d')}, ${format(weekEnd, 'yyyy')}`;
    }
    case 'day':
      return format(date, 'EEE MMM d, yyyy');
  }
}

// The Gantt header's primary label; weeks start on Monday.
export function formatTimelineHeader(date: Date, zoomLevel: ZoomLevel): string {
  const weekStart = startOfWeek(date, { weekStartsOn: 1 });
  const weekEnd = endOfWeek(date, { weekStartsOn: 1 });
  const formats: Record<ZoomLevel, string> = {
    year: format(date, 'yyyy'),
    quarter: format(date, 'QQQ yyyy'),
    month: format(date, 'MMMM yyyy'),
    week: `W${getISOWeek(weekStart)}: ${format(weekStart, 'MMM d')} - ${format(weekEnd, 'MMM d')}`,
    day: format(date, 'EEEE, MMM d'),
  };
  return formats[zoomLevel];
}

// The Gantt header's secondary label; at month zoom, the week of the month counted from the 1st.
export function formatTimelineSub(date: Date, zoomLevel: ZoomLevel): string {
  const formats: Record<ZoomLevel, string> = {
    year: format(date, 'QQQ'),
    quarter: format(date, 'MMM'),
    month: `W${Math.ceil(date.getDate() / 7)}`,
    week: format(date, 'EEE'),
    day: format(date, 'haaa'),
  };
  return formats[zoomLevel];
}

// The first and last dates (yyyy-MM-dd) of the zoom unit holding `date`; weeks run Monday to Sunday.
export function getWindowBounds(
  date: Date,
  zoomLevel: ZoomLevel,
): { start: string; end: string } {
  const weekOpts = { weekStartsOn: 1 as const };
  const bounds: Record<ZoomLevel, { start: string; end: string }> = {
    year: { start: formatISODate(startOfYear(date)), end: formatISODate(endOfYear(date)) },
    quarter: { start: formatISODate(startOfQuarter(date)), end: formatISODate(endOfQuarter(date)) },
    month: { start: formatISODate(startOfMonth(date)), end: formatISODate(endOfMonth(date)) },
    week: { start: formatISODate(startOfWeek(date, weekOpts)), end: formatISODate(endOfWeek(date, weekOpts)) },
    day: { start: formatISODate(date), end: formatISODate(date) },
  };
  return bounds[zoomLevel];
}

// `date` one zoom unit later, as yyyy-MM-dd.
export function getNextWindow(date: Date, zoomLevel: ZoomLevel): string {
  const next: Record<ZoomLevel, Date> = {
    year: addYears(date, 1),
    quarter: addMonths(date, 3),
    month: addMonths(date, 1),
    week: addDays(date, 7),
    day: addDays(date, 1),
  };
  return formatISODate(next[zoomLevel]);
}

// `date` one zoom unit earlier, as yyyy-MM-dd.
export function getPreviousWindow(date: Date, zoomLevel: ZoomLevel): string {
  const prev: Record<ZoomLevel, Date> = {
    year: subYears(date, 1),
    quarter: subMonths(date, 3),
    month: subMonths(date, 1),
    week: addDays(date, -7),
    day: addDays(date, -1),
  };
  return formatISODate(prev[zoomLevel]);
}

export {
  parseISO,
  addDays,
  addBusinessDays,
  differenceInDays,
  startOfWeek,
  endOfWeek,
  startOfMonth,
  endOfMonth,
  startOfQuarter,
  endOfQuarter,
  startOfYear,
  endOfYear,
  isWeekend,
} from 'date-fns';
