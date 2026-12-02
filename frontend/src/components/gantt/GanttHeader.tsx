import { useGanttContext } from './GanttProvider';
import { timelinePeriods } from '../../utils/gantt-utils';
import { bgCard, textMuted, border } from '../../tokens';
import { HEADER_LAYER } from './layers';

export interface GanttHeaderProps {
  contentWidth?: number;
}

interface PeriodDescriptor {
  periodStart: Date;
  primary: string;
  secondaryLabels: string[];
  secondaryDates: Date[];
}

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];
/**
 * Every header label starts at the left edge of the time it names, inset by the
 * same padding in both rows, so a top-row label lines up with its first second-row unit.
 */
export const HEADER_LABEL_PADDING_PX = 4;

const MONTH_ABBREV = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

/**
 * Generates primary and secondary header labels for a single period
 * at the given zoom level. The periodDate anchors which period to generate
 * (e.g., which month, which week).
 */
function getHeaderLabelsForPeriod(
  effectiveZoom: string,
  periodDate: Date,
): PeriodDescriptor {
  switch (effectiveZoom) {
    case 'year': {
      const year = periodDate.getFullYear();
      return {
        periodStart: new Date(year, 0, 1),
        primary: `${year}`,
        secondaryLabels: ['Q1', 'Q2', 'Q3', 'Q4'],
        secondaryDates: [
          new Date(year, 0, 1),
          new Date(year, 3, 1),
          new Date(year, 6, 1),
          new Date(year, 9, 1),
          new Date(year + 1, 0, 1), // end boundary
        ],
      };
    }
    case 'quarter': {
      const month = periodDate.getMonth();
      const quarter = Math.floor(month / 3) + 1;
      const year = periodDate.getFullYear();
      const qStartMonth = (quarter - 1) * 3;
      return {
        periodStart: new Date(year, qStartMonth, 1),
        primary: `Q${quarter} ${year}`,
        secondaryLabels: [
          MONTH_ABBREV[qStartMonth]!,
          MONTH_ABBREV[qStartMonth + 1]!,
          MONTH_ABBREV[qStartMonth + 2]!,
        ],
        secondaryDates: [
          new Date(year, qStartMonth, 1),
          new Date(year, qStartMonth + 1, 1),
          new Date(year, qStartMonth + 2, 1),
          new Date(year, qStartMonth + 3, 1), // end boundary
        ],
      };
    }
    case 'month': {
      // The weeks start on Mondays, and the days a week cut by the month's edge has in this month
      // stand as a week of their own only when they hold its Thursday (four days or more), as ISO
      // 8601 counts a week in the year holding its Thursday (the Week zoom's numbers); fewer are
      // folded into the next week at the month's start, or the one before at its end, so no sliver
      // of a day or two is labelled beside a whole week.
      const year = periodDate.getFullYear();
      const monthIdx = periodDate.getMonth();
      const monthName = MONTH_NAMES[monthIdx];
      const firstDay = new Date(year, monthIdx, 1);
      const nextMonth = new Date(year, monthIdx + 1, 1);
      const mondays: Date[] = [];
      for (let d = 1 + ((8 - firstDay.getDay()) % 7 || 7); d <= new Date(year, monthIdx + 1, 0).getDate(); d += 7) {
        mondays.push(new Date(year, monthIdx, d));
      }
      const days = (from: Date, to: Date) => Math.round((to.getTime() - from.getTime()) / 86400000);
      if (mondays.length > 0 && days(firstDay, mondays[0]!) < 4) mondays.shift();
      if (mondays.length > 0 && days(mondays[mondays.length - 1]!, nextMonth) < 4) mondays.pop();
      const weekDates = [firstDay, ...mondays, nextMonth];
      return {
        periodStart: firstDay,
        primary: `${monthName} ${year}`,
        secondaryLabels: mondays.concat(firstDay).map((_, i) => `W${i + 1}`),
        secondaryDates: weekDates,
      };
    }
    case 'week': {
      // Find Monday of the week containing periodDate
      const dayOfWeek = periodDate.getDay();
      const daysFromMonday = (dayOfWeek + 6) % 7;
      const monday = new Date(periodDate.getTime());
      monday.setDate(periodDate.getDate() - daysFromMonday);
      monday.setHours(0, 0, 0, 0);
      // ISO week number
      const tempDate = new Date(monday.getTime());
      tempDate.setDate(tempDate.getDate() + 3 - ((tempDate.getDay() + 6) % 7));
      const week1 = new Date(tempDate.getFullYear(), 0, 4);
      const weekNum = 1 + Math.round(
        ((tempDate.getTime() - week1.getTime()) / 86400000 - 3 + ((week1.getDay() + 6) % 7)) / 7,
      );
      const sunday = new Date(monday.getTime());
      sunday.setDate(monday.getDate() + 6);
      const monAbbrev = MONTH_ABBREV[monday.getMonth()]!;
      const sunAbbrev = MONTH_ABBREV[sunday.getMonth()]!;
      const weekRange = `W${weekNum}: ${monAbbrev} ${monday.getDate()} - ${sunAbbrev} ${sunday.getDate()}`;
      const dayDates = [0, 1, 2, 3, 4, 5, 6].map(offset => {
        const d = new Date(monday.getTime());
        d.setDate(monday.getDate() + offset);
        return d;
      });
      const nextMonday = new Date(monday.getTime());
      nextMonday.setDate(monday.getDate() + 7);
      dayDates.push(nextMonday);
      return {
        periodStart: monday,
        primary: weekRange,
        // One letter a day, Monday first; H is Thursday and U is Sunday.
        secondaryLabels: ['M', 'T', 'W', 'H', 'F', 'S', 'U'],
        secondaryDates: dayDates,
      };
    }
    case 'day': {
      const dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
      const dayStart = new Date(periodDate.getFullYear(), periodDate.getMonth(), periodDate.getDate());
      const dayName = dayNames[dayStart.getDay()];
      const monthAb = MONTH_ABBREV[dayStart.getMonth()];
      const dayNum = dayStart.getDate();
      // A tick at every hour of the day, 00 to 23, in New York time. The chart's x axis is New York
      // wall-clock time, and getBarLeft reads a header Date's calendar
      // fields as that wall clock, so a tick at hour h of this day sits where an instant at
      // h:00 New York sits, whatever the browser's zone.
      const tickHours = Array.from({ length: 24 }, (_, h) => h);
      return {
        periodStart: dayStart,
        primary: `${dayName}, ${monthAb} ${dayNum}`,
        secondaryLabels: tickHours.map(h => String(h).padStart(2, '0')),
        secondaryDates: [
          ...tickHours.map(h => new Date(dayStart.getFullYear(), dayStart.getMonth(), dayStart.getDate(), h)),
          new Date(dayStart.getFullYear(), dayStart.getMonth(), dayStart.getDate() + 1), // end boundary
        ],
      };
    }
  }
  return { periodStart: new Date(0), primary: '', secondaryLabels: [], secondaryDates: [] };
}

/**
 * Advance a date to the start of the next period at the given zoom level.
 */
function advancePeriod(date: Date, zoom: string): Date {
  switch (zoom) {
    case 'year':
      return new Date(date.getFullYear() + 1, 0, 1);
    case 'quarter': {
      const qStart = Math.floor(date.getMonth() / 3) * 3;
      return new Date(date.getFullYear(), qStart + 3, 1);
    }
    case 'month':
      return new Date(date.getFullYear(), date.getMonth() + 1, 1);
    case 'week': {
      const dow = date.getDay();
      const daysFromMonday = (dow + 6) % 7;
      const monday = new Date(date.getTime());
      monday.setDate(date.getDate() - daysFromMonday);
      monday.setHours(0, 0, 0, 0);
      const nextMonday = new Date(monday.getTime());
      nextMonday.setDate(monday.getDate() + 7);
      return nextMonday;
    }
    case 'day': {
      const next = new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1);
      return next;
    }
  }
  return new Date(date.getTime() + 86400000);
}

/**
 * Generates header labels for ALL periods spanning startDate to endDate.
 * Each period produces its own primary label and secondary labels/dates.
 */
function getAllHeaderLabels(
  effectiveZoom: string,
  startDate: Date,
  endDate: Date,
): PeriodDescriptor[] {
  const periods: PeriodDescriptor[] = [];
  let cursor = new Date(startDate.getTime());

  // Guards against an endless loop.
  const MAX_PERIODS = 1000;
  let count = 0;

  while (cursor <= endDate && count < MAX_PERIODS) {
    const period = getHeaderLabelsForPeriod(effectiveZoom, cursor);
    periods.push(period);
    cursor = advancePeriod(cursor, effectiveZoom);
    count++;
  }

  return periods;
}

export default function GanttHeader({ contentWidth }: GanttHeaderProps) {
  const ctx = useGanttContext();
  const { effectiveZoom, focusPeriod, getBarLeft, visibleTasks, globalOriginDate } = ctx;

  // The periods from the timeline's start, the origin, to the one holding the rows' last finish (the
  // timeline's end, timelinePeriods), and always the focus period and the one after it, so the chart
  // area's two edges fall on labelled period starts.
  const span = timelinePeriods(effectiveZoom, visibleTasks);
  const from = globalOriginDate;
  const to = span && span.last.start > focusPeriod.next ? span.last.start : focusPeriod.next;
  const periods: PeriodDescriptor[] = getAllHeaderLabels(
    effectiveZoom,
    new Date(from + 'T00:00:00'),
    new Date(to + 'T00:00:00'),
  );

  // The narrowest unit, in px, whose label is shown, per zoom level.
  const MIN_LABEL_WIDTH: Record<string, number> = {
    year: 30, quarter: 25, month: 20, week: 15, day: 15,
  };

  let globalLabelIndex = 0;

  return (
    <div
      data-testid="gantt-timeline-header"
      data-zoom={effectiveZoom}
      className="tabular-figures"
      style={{
        position: 'sticky',
        top: 0,
        height: '32px',
        minWidth: contentWidth,
        // Cut at the timeline's end, so a period drawn past it, such as the one after the focus period,
        // scrolls the chart area no further.
        overflowX: 'clip',
        backgroundColor: bgCard,
        zIndex: HEADER_LAYER,
        display: 'flex',
        borderBottomWidth: '1px',
        borderBottomStyle: 'solid',
        borderBottomColor: border,
      }}
    >
      <div style={{ flex: 1, position: 'relative' }}>
        <div data-testid="gantt-header-primary" style={{ position: 'relative', height: '16px', color: textMuted, fontSize: '10px', fontWeight: 600 }}>
          {periods.map((period, pIdx) => {
            const leftPx = getBarLeft(period.periodStart);
            const widthPx = getBarLeft(advancePeriod(period.periodStart, effectiveZoom)) - leftPx;
            // The period's box spans its time and is cut there (clip, which makes no scroll
            // container, so the name stays sticky to the chart area): the name pins at the task
            // column's edge while any of its period is in view, and the next period's box pushes
            // it out rather than overlapping it.
            return (
              <div
                key={`primary-${pIdx}`}
                data-testid={`gantt-header-period-${pIdx}`}
                style={{
                  position: 'absolute',
                  left: `${leftPx}px`,
                  width: `${widthPx}px`,
                  top: 0,
                  height: '100%',
                  overflow: 'clip',
                }}
              >
                <span
                  data-testid={`gantt-date-label-primary-${pIdx}`}
                  style={{
                    position: 'sticky',
                    left: 0,
                    display: 'inline-block',
                    paddingLeft: `${HEADER_LABEL_PADDING_PX}px`,
                    whiteSpace: 'nowrap',
                    fontSize: '10px',
                    fontWeight: 600,
                    color: textMuted,
                  }}
                >
                  {period.primary}
                </span>
              </div>
            );
          })}
        </div>
        <div
          data-testid="gantt-header-secondary"
          style={{ position: 'relative', height: '16px' }}
        >
        {periods.map((period) => {
          return period.secondaryLabels.map((label, index) => {
            const labelIdx = globalLabelIndex++;
            const boundaryDate = period.secondaryDates[index]!;
            const leftPx = getBarLeft(boundaryDate);
            const spanPx = getBarLeft(period.secondaryDates[index + 1]!) - leftPx;
            const minWidth = MIN_LABEL_WIDTH[effectiveZoom]!;
            const isHidden = spanPx < minWidth;
            return (
              <span
                key={`label-${labelIdx}`}
                data-testid={`gantt-date-label-${labelIdx}`}
                style={{
                  position: 'absolute',
                  left: `${leftPx}px`,
                  width: `${spanPx}px`,
                  boxSizing: 'border-box',
                  paddingLeft: `${HEADER_LABEL_PADDING_PX}px`,
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                  textAlign: 'left',
                  fontSize: '9px',
                  color: textMuted,
                  visibility: isHidden ? 'hidden' : undefined,
                }}
              >
                {label}
              </span>
            );
          });
        })}
        </div>
      </div>
    </div>
  );
}
