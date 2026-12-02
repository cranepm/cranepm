import { useState, type CSSProperties } from 'react';
import { TECHNICAL_NAME } from '../brand';
import {
  bgCard,
  bgDeep,
  bgRowAlt,
  border,
  gridMinor,
  inProgress,
  textMuted,
  textPrimary,
  textSecondary,
} from '../tokens';
import { useDashboardContext, type AvailabilityInterval, type DashboardData, type Task } from '../context/DashboardContext';

type ScheduleSpan = DashboardData['scheduleSpan'];
import { dateInNY } from '../utils/dateUtils';
import {
  formatHour,
  hourSpan,
  hoursInDay,
  hoursWithinDay,
  packRows,
  rangeDates,
  stepRange,
  uncovered,
  type CalendarRange,
} from '../utils/dayLayout';
import { ROLE_NAME } from '../utils/ownerDisplay';
import { WORK_CLASSES, WORK_CLASS_BORDER, type WorkClass } from '../utils/workClass';
import ClassKey from './ClassKey';
import { lanesOf, type LaneItem, type Lanes } from './DayTimeline';
import MathText from './MathText';
import TaskIcons from './TaskIcons';
import TaskCard from './TaskCard';
import TaskDetail from './TaskDetail';
import { taskBorderColor, taskFill, textOn } from '../utils/taskEncoding';

const HOUR_PX = 36;

/** The ranges the user picks from, in the order the picker lists them. */
export const CALENDAR_RANGES: readonly { id: CalendarRange; label: string }[] = [
  { id: 'day', label: 'Day' },
  { id: 'three-days', label: '3 days' },
  { id: 'work-week', label: 'Work week' },
  { id: 'week', label: 'Week' },
  { id: 'month', label: 'Month' },
];

/** The items a month box lists before it counts the rest. */
export const MONTH_BOX_ITEMS = 4;

/**
 * The hours the grid shows: the working hours, the full 24 hours, or a start and end whole hour the
 * user sets.
 */
export type HoursShown = 'working' | 'full' | 'custom';

/** The custom hours: from a whole hour, 0 to 23, to a later one, 1 to 24, in the day's own hours. */
export interface CustomHours {
  from: number;
  to: number;
}

/** The custom hours until the user sets others: a working day's, 08:00 to 18:00. */
export const DEFAULT_CUSTOM_HOURS: CustomHours = { from: 8, to: 18 };

/** Where the browser keeps the pick of hours and the custom hours: per-viewer conveniences, not data. */
export const HOURS_STORAGE_KEY = `${TECHNICAL_NAME}.calendarView.hours`;
export const CUSTOM_HOURS_STORAGE_KEY = `${TECHNICAL_NAME}.calendarView.customHours`;

/** Read a kept value; null when none is kept or storage is unavailable. */
function readKept(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

/** Keep a value; without storage the pick lasts while the view is open. */
function keep(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Storage unavailable (a private window, blocked site data): the pick still holds in the view.
  }
}

/** The last pick of hours kept, or the working hours when none is kept or storage is unavailable. */
function readHoursShown(): HoursShown {
  const kept = readKept(HOURS_STORAGE_KEY);
  return kept === 'full' || kept === 'custom' ? kept : 'working';
}

/** The custom hours last set, kept as "from-to"; the default when none is kept or the kept text is not a span. */
function readCustomHours(): CustomHours {
  const match = /^(\d{1,2})-(\d{1,2})$/.exec(readKept(CUSTOM_HOURS_STORAGE_KEY) ?? '');
  if (match === null) return DEFAULT_CUSTOM_HOURS;
  const [from, to] = [Number(match[1]), Number(match[2])];
  return from >= 0 && from < to && to <= 24 ? { from, to } : DEFAULT_CUSTOM_HOURS;
}

/** The hours with one end set, the other moved when needed so the span keeps at least one hour. */
export function withEnd(hours: CustomHours, end: 'from' | 'to', hour: number): CustomHours {
  if (end === 'from') return { from: hour, to: Math.max(hours.to, hour + 1) };
  return { from: Math.min(hours.from, hour - 1), to: hour };
}

/**
 * The roles whose availability the grid hatches, each across the whole width of a day's column, the
 * human's lines in one direction and the agents' perpendicular to them, so an hour both are away is
 * crossed.
 */
const SHADED_ROLES: readonly { resource: AvailabilityInterval['resource']; direction: HatchDirection }[] = [
  { resource: 'human', direction: 'down' },
  { resource: 'agents', direction: 'up' },
];

/** A hatch's direction across the screen: down draws ╲, up draws ╱, perpendicular to it. */
export type HatchDirection = 'down' | 'up';

/**
 * The side of a hatch's square tile, in pixels: one line crosses each tile corner to corner, so the
 * lines lie 20 / √2 ≈ 14 px apart.
 */
export const HATCH_TILE = 20;

/** The dots along a tile's line, as fractions of its length, none at a corner, so tiles join evenly. */
const HATCH_DOTS = Array.from({ length: 8 }, (_, i) => (i + 0.5) / 8);

/** The radius of a hatch's dots, in pixels: small, so the hatch marks the hours without crowding them. */
export const HATCH_DOT_RADIUS = 0.75;

/**
 * The hatch of the hours outside a role's availability, under the items: light dotted lines in
 * `direction`, an SVG tile with one line of dots through its centre, so a swatch centred on the tile
 * shows a line through its middle. The key shows a swatch of it.
 */
export function hatch(direction: HatchDirection): string {
  const dots = HATCH_DOTS.map((t) => {
    const x = t * HATCH_TILE;
    const y = direction === 'down' ? x : HATCH_TILE - x;
    return `<circle cx='${x}' cy='${y}' r='${HATCH_DOT_RADIUS}' fill='${textMuted}'/>`;
  });
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='${HATCH_TILE}' height='${HATCH_TILE}'>${dots.join('')}</svg>`;
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
}

/** A day's working intervals of one role, as hours within the day. */
function availableOn(date: string, availability: AvailabilityInterval[], resource: AvailabilityInterval['resource']) {
  return availability
    .filter((a) => a.resource === resource)
    .map((a) => hoursWithinDay({ start: Date.parse(a.start), end: Date.parse(a.end) }, date))
    .filter((s): s is { from: number; to: number } => s !== null);
}

/**
 * Whether a day lies in the schedule's span (the contract's `scheduleSpan`, computed by the engine),
 * from the Monday it starts on up to the Monday it ends on. Outside it the file says nothing of
 * availability, so no hour there is hatched.
 */
function inSpan(date: string, span: ScheduleSpan): boolean {
  return date >= dateInNY(span.start) && date < dateInNY(span.end);
}

const format = (options: Intl.DateTimeFormatOptions) => {
  const formatter = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', ...options });
  return (date: string) => formatter.format(new Date(`${date}T12:00:00Z`));
};
/** "Mon 16" for a date. */
const dayName = format({ weekday: 'short', day: 'numeric' });
const shortDate = format({ month: 'short', day: 'numeric' });
const longDate = format({ weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
const monthName = format({ month: 'long', year: 'numeric' });
const weekdayName = format({ weekday: 'short' });

/** The heading over a range: the day, the span of days, the week or the month. */
function rangeLabel(range: CalendarRange, dates: string[], anchor: string): string {
  const first = dates[0]!;
  const last = dates[dates.length - 1]!;
  if (range === 'day') return longDate(first);
  if (range === 'week') return `Week of ${shortDate(first)}`;
  if (range === 'month') return monthName(anchor);
  return `${shortDate(first)} – ${shortDate(last)}`;
}

interface Placed {
  item: LaneItem;
  workClass: WorkClass | 'block';
  from: number;
  to: number;
}

/** A day's items, each fixed block once, with their hours within the day. */
function placedOn(date: string, lanes: Lanes): Placed[] {
  const placed: Placed[] = [];
  const blocks = new Set<string>();
  for (const workClass of WORK_CLASSES) {
    for (const item of lanes[workClass]) {
      const within = hoursWithinDay(item, date);
      if (within === null) continue;
      if (item.task === undefined) {
        if (blocks.has(item.key)) continue;
        blocks.add(item.key);
      }
      placed.push({ item, workClass: item.task === undefined ? 'block' : workClass, ...within });
    }
  }
  return placed;
}

/**
 * How an item is drawn: a task as every view encodes it (utils/taskEncoding), its fill its status and
 * its border colour the selection or the critical path, with its class's border style as a second
 * cue, and its text the colour that reads on its fill (textOn); a fixed block grey and italic.
 */
function itemStyle(p: Placed, selectedId: string | null): CSSProperties {
  const task = p.item.task;
  const isBlock = task === undefined || p.workClass === 'block';
  return {
    boxSizing: 'border-box',
    overflow: 'hidden',
    borderRadius: '3px',
    fontSize: '11px',
    lineHeight: '14px',
    color: isBlock ? textSecondary : textOn(taskFill(task)),
    backgroundColor: isBlock ? border : taskFill(task),
    borderWidth: '2px',
    borderStyle: p.workClass === 'block' ? 'solid' : WORK_CLASS_BORDER[p.workClass],
    borderColor: isBlock ? border : taskBorderColor(task, task.id === selectedId),
    fontStyle: isBlock ? 'italic' : 'normal',
    cursor: task ? 'pointer' : 'default',
  };
}

/** An item's content: a task's type and owner icons before its title, in its text's colour; a block's title. */
function ItemContent({ p }: { p: Placed }) {
  const task = p.item.task;
  return (
    <>
      {task && <TaskIcons task={task} size={11} typeColor={textOn(taskFill(task))}
        ownerColor={textOn(taskFill(task))} />}
      <MathText>{p.item.title}</MathText>
    </>
  );
}

interface GridProps {
  days: string[];
  lanes: Lanes;
  onSelectTask: (id: string) => void;
  onHover: (hover: Hover | null) => void;
  selectedId: string | null;
}

/** The task under the pointer, and where the pointer is, for the hover card. */
interface Hover {
  task: Task;
  x: number;
  y: number;
}

/** A task item's pointer events: a click selects it, hovering shows its card. A block has none. */
function itemEvents(task: Task | undefined, onSelectTask: (id: string) => void, onHover: (hover: Hover | null) => void) {
  if (task === undefined) return {};
  const at = (e: React.MouseEvent) => onHover({ task, x: e.clientX, y: e.clientY });
  return {
    onClick: () => onSelectTask(task.id),
    onMouseEnter: at,
    onMouseMove: at,
    onMouseLeave: () => onHover(null),
  };
}

/** Above the pointer, or below it near the top of the window, as the Gantt's tooltip places itself. */
const HOVER_TOP_THRESHOLD = 80;
const HOVER_OFFSET = 12;

/**
 * The hover card: the task's card, as the task panel shows it, in the frame the Gantt's tooltip uses
 * (fixed beside the pointer, above it unless near the window's top, never catching the pointer).
 */
function HoverCard({ hover }: { hover: Hover }) {
  const below = hover.y < HOVER_TOP_THRESHOLD;
  return (
    <div
      data-testid="calendar-hover-card"
      data-placement={below ? 'below' : 'above'}
      style={{
        position: 'fixed',
        left: hover.x + HOVER_OFFSET,
        top: below ? hover.y + HOVER_OFFSET : hover.y - HOVER_OFFSET,
        transform: below ? undefined : 'translateY(-100%)',
        zIndex: 300,
        pointerEvents: 'none',
        width: '360px',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)',
        borderRadius: '6px',
      }}
    >
      <TaskCard task={hover.task} isSelected={false} depth={0} />
    </div>
  );
}

interface DayGridProps extends GridProps {
  scheduleSpan: ScheduleSpan;
  availability: AvailabilityInterval[];
  hours: HoursShown;
  customHours: CustomHours;
}

/**
 * The grid: days across, hours down; overlapping items share their day's width. The hours shown
 * are the working hours (those of either role's availability, widened to every item drawn), the
 * full day, or the custom hours, items outside them cut at their edges. The hours outside each
 * role's availability, within the schedule's span, are hatched under the items across the whole
 * column, the two roles' lines perpendicular (SHADED_ROLES).
 */
function DayGrid({ days, lanes, onSelectTask, onHover, selectedId, scheduleSpan, availability, hours, customHours }: DayGridProps) {
  const spans = days.flatMap((date) => [
    ...placedOn(date, lanes),
    ...SHADED_ROLES.flatMap((r) => availableOn(date, availability, r.resource)),
  ]);
  const working = hourSpan(spans);
  const [from, to] =
    hours === 'full'
      ? [0, Math.max(...days.map(hoursInDay), working[1])]
      : hours === 'custom'
        ? [customHours.from, customHours.to]
        : working;
  const height = (to - from) * HOUR_PX;
  const ticks = Array.from({ length: to - from + 1 }, (_, i) => from + i);
  return (
    <div data-testid="calendar-grid" style={{ display: 'flex', fontSize: '12px' }}>
      <div style={{ width: '44px', flexShrink: 0, paddingTop: '22px', position: 'relative', height: height + 22 }}>
        {ticks.map((h) => (
          <span key={h} className="tabular-figures" style={{ position: 'absolute', top: 22 + (h - from) * HOUR_PX - 7, right: '6px', color: textMuted }}>
            {formatHour(h)}
          </span>
        ))}
      </div>
      {days.map((date) => {
        const placed = placedOn(date, lanes);
        const { rows: columns, count } = packRows(placed.map((p) => ({ start: p.item.start, end: p.item.end })));
        return (
          <div key={date} data-testid="grid-day" data-date={date} style={{ flex: 1, minWidth: 0 }}>
            <div style={{ height: '22px', textAlign: 'center', color: textSecondary, fontWeight: 600 }}>{dayName(date)}</div>
            <div
              style={{
                position: 'relative',
                height,
                backgroundColor: bgDeep,
                borderLeftColor: border,
                borderLeftWidth: '1px',
                borderLeftStyle: 'solid',
              }}
            >
              {inSpan(date, scheduleSpan) &&
                SHADED_ROLES.flatMap((r) =>
                  uncovered(availableOn(date, availability, r.resource), from, to).map((gap) => (
                    <div
                      key={`${r.resource}-${gap.from}`}
                      data-testid="grid-shade"
                      data-resource={r.resource}
                      data-from={gap.from}
                      data-to={gap.to}
                      title={`${ROLE_NAME[r.resource]} unavailable, ${formatHour(gap.from)} to ${formatHour(gap.to)}`}
                      style={{
                        position: 'absolute',
                        top: (gap.from - from) * HOUR_PX,
                        height: (gap.to - gap.from) * HOUR_PX,
                        left: 0,
                        width: '100%',
                        backgroundImage: hatch(r.direction),
                      }}
                    />
                  )),
                )}
              {ticks.map((h) => (
                <div
                  key={h}
                  aria-hidden
                  style={{ position: 'absolute', top: (h - from) * HOUR_PX, left: 0, right: 0, height: '1px', backgroundColor: gridMinor }}
                />
              ))}
              {placed.map((p, i) => {
                const top = Math.max(p.from, from);
                const bottom = Math.min(p.to, to);
                if (bottom <= top) return null;
                const task = p.item.task;
                return (
                  <div
                    key={p.item.key}
                    data-testid={p.workClass === 'block' ? 'grid-block' : 'grid-segment'}
                    data-task-id={task?.id}
                    data-work-class={p.workClass}
                    title={task ? undefined : `${p.item.title}, ${formatHour(p.from)} to ${formatHour(p.to)}`}
                    {...itemEvents(task, onSelectTask, onHover)}
                    style={{
                      ...itemStyle(p, selectedId),
                      position: 'absolute',
                      top: (top - from) * HOUR_PX + 1,
                      height: (bottom - top) * HOUR_PX - 2,
                      left: `calc(${((columns[i] ?? 0) / count) * 100}% + 1px)`,
                      width: `calc(${100 / count}% - 2px)`,
                      padding: '1px 3px',
                    }}
                  >
                    <ItemContent p={p} />
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}

interface MonthProps extends GridProps {
  month: string;
  onOpenDay: (date: string) => void;
}

/**
 * The month: a box per day, weeks down and Monday to Sunday across. Each box lists its day's
 * tasks and fixed blocks in start order, each task once, the first MONTH_BOX_ITEMS of them, and
 * counts the rest; its date opens the day.
 */
function MonthGrid({ days, month, lanes, onSelectTask, onHover, selectedId, onOpenDay }: MonthProps) {
  return (
    <div
      data-testid="month-grid"
      style={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(0, 1fr))', gap: '1px', backgroundColor: border, fontSize: '12px' }}
    >
      {days.slice(0, 7).map((date) => (
        <div key={`head-${date}`} style={{ backgroundColor: bgCard, textAlign: 'center', color: textSecondary, fontWeight: 600, padding: '2px 0' }}>
          {weekdayName(date)}
        </div>
      ))}
      {days.map((date) => {
        const seen = new Set<string>();
        const items = placedOn(date, lanes)
          .sort((a, b) => a.item.start - b.item.start)
          .filter((p) => {
            const key = p.item.task?.id ?? p.item.key;
            if (seen.has(key)) return false;
            seen.add(key);
            return true;
          });
        const shown = items.slice(0, MONTH_BOX_ITEMS);
        const inMonth = date.slice(0, 7) === month.slice(0, 7);
        return (
          <div
            key={date}
            data-testid="month-day"
            data-date={date}
            data-in-month={inMonth}
            style={{ backgroundColor: inMonth ? bgDeep : bgCard, minHeight: '96px', padding: '2px 4px', minWidth: 0 }}
          >
            <button
              type="button"
              data-testid="month-day-open"
              onClick={() => onOpenDay(date)}
              style={{
                background: 'transparent',
                border: 'none',
                padding: 0,
                color: inMonth ? textPrimary : textMuted,
                fontWeight: 600,
                fontSize: '12px',
                fontFamily: 'inherit',
                cursor: 'pointer',
              }}
            >
              {Number(date.slice(8))}
            </button>
            {shown.map((p) => {
              const task = p.item.task;
              return (
                <div
                  key={p.item.key}
                  data-testid={p.workClass === 'block' ? 'month-block' : 'month-task'}
                  data-task-id={task?.id}
                  title={task ? undefined : `${p.item.title}, ${formatHour(p.from)} to ${formatHour(p.to)}`}
                  {...itemEvents(task, onSelectTask, onHover)}
                  style={{ ...itemStyle(p, selectedId), marginTop: '2px', padding: '0 3px', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}
                >
                  <ItemContent p={p} />
                </div>
              );
            })}
            {items.length > shown.length && (
              <div data-testid="month-more" style={{ color: textSecondary, marginTop: '2px' }}>
                +{items.length - shown.length} more
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** The picks of hours, in the order the toggle lists them. */
export const HOURS_CHOICES: readonly { id: HoursShown; label: string }[] = [
  { id: 'working', label: 'Working hours' },
  { id: 'full', label: '24 hours' },
  { id: 'custom', label: 'Custom' },
];

/** A select of whole hours, shown as the axis shows them. */
function HourSelect({ value, hours, label, testId, onChange }: {
  value: number;
  hours: number[];
  label: string;
  testId: string;
  onChange: (hour: number) => void;
}) {
  return (
    <select
      data-testid={testId}
      aria-label={label}
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
      style={{
        background: bgCard,
        color: textPrimary,
        borderWidth: '1px',
        borderStyle: 'solid',
        borderColor: border,
        borderRadius: '4px',
        padding: '3px 4px',
        fontSize: '13px',
        fontFamily: 'inherit',
      }}
    >
      {hours.map((h) => (
        <option key={h} value={h}>
          {formatHour(h)}
        </option>
      ))}
    </select>
  );
}

/**
 * The calendar view: fixed blocks and scheduled tasks as a grid, days across and hours down, over a
 * range the user picks, one day, three days from it, the work week, a week or a month, with a step
 * back, a step forward and a return to today; the month shows a box per day. The grid shows the
 * working hours, the full 24 hours, or a start and end whole hour the user sets, the pick and the
 * hours kept in the browser, and hatches the hours outside each role's availability. A task's border
 * marks its class: solid for the human's, dashed for attended agents', dotted for unattended
 * agents'. Fixed blocks are the grey, italic items. Hovering a task shows its task card; clicking it selects it, and the selected
 * task's detail opens beside the calendar, as the task panel shows it. Today is the file's data date.
 */
export default function CalendarView() {
  const { dataDate, tasks, scheduleSpan, fixedBlocks, availability, selectTask, selectedTaskSlug, getTaskById, activeTab } = useDashboardContext();
  const [hover, setHover] = useState<Hover | null>(null);
  // The detail shows while the calendar is the open view, so the task panel's, kept mounted on its hidden
  // tab, is never a second one on the page.
  const detail = selectedTaskSlug === null || activeTab !== 'calendar' ? null : getTaskById(selectedTaskSlug);
  const today = dateInNY(dataDate);
  const [range, setRange] = useState<CalendarRange>('week');
  const [anchor, setAnchor] = useState(today);
  const [hours, setHours] = useState<HoursShown>(readHoursShown);
  const pickHours = (next: HoursShown) => {
    setHours(next);
    keep(HOURS_STORAGE_KEY, next);
  };
  const [customHours, setCustomHours] = useState<CustomHours>(readCustomHours);
  const setEnd = (end: 'from' | 'to', hour: number) => {
    const next = withEnd(customHours, end, hour);
    setCustomHours(next);
    keep(CUSTOM_HOURS_STORAGE_KEY, `${next.from}-${next.to}`);
  };
  const dates = rangeDates(range, anchor);
  const lanes = lanesOf(tasks, fixedBlocks);
  const select = (id: string) => {
    setHover(null);
    selectTask(id);
  };
  const openDay = (date: string) => {
    setAnchor(date);
    setRange('day');
  };
  const button = (label: string, onClick: () => void, pressed?: boolean, testId?: string) => (
    <button
      key={testId}
      type="button"
      data-testid={testId}
      aria-pressed={pressed}
      onClick={onClick}
      style={{
        background: pressed ? bgRowAlt : 'transparent',
        borderWidth: '1px',
        borderStyle: 'solid',
        borderColor: pressed ? inProgress : border,
        borderRadius: '4px',
        color: pressed ? textPrimary : textSecondary,
        padding: '4px 10px',
        fontSize: '13px',
        fontFamily: 'inherit',
        cursor: 'pointer',
      }}
    >
      {label}
    </button>
  );

  return (
    <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
    <div data-testid="calendar-view" data-range={range} style={{ display: 'flex', flexDirection: 'column', gap: '12px', flex: 1, minWidth: 0 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
        {button('‹', () => setAnchor(stepRange(range, anchor, -1)), undefined, 'range-previous')}
        {button('Today', () => setAnchor(today), undefined, 'range-today')}
        {button('›', () => setAnchor(stepRange(range, anchor, 1)), undefined, 'range-next')}
        <div data-testid="range-label" style={{ color: textPrimary, fontWeight: 600, fontSize: '15px', marginLeft: '8px', marginRight: 'auto' }}>
          {rangeLabel(range, dates, anchor)}
        </div>
        {range !== 'month' && HOURS_CHOICES.map((h) => button(h.label, () => pickHours(h.id), hours === h.id, `hours-${h.id}`))}
        {range !== 'month' && hours === 'custom' && (
          <span data-testid="custom-hours" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', color: textSecondary, fontSize: '13px' }}>
            <HourSelect value={customHours.from} hours={Array.from({ length: 24 }, (_, i) => i)} label="From"
              testId="custom-hours-from" onChange={(h) => setEnd('from', h)} />
            to
            <HourSelect value={customHours.to} hours={Array.from({ length: 24 }, (_, i) => i + 1)} label="To"
              testId="custom-hours-to" onChange={(h) => setEnd('to', h)} />
          </span>
        )}
        {CALENDAR_RANGES.map((r) => button(r.label, () => setRange(r.id), range === r.id, `range-${r.id}`))}
      </div>
      <div data-testid="class-key" style={{ display: 'flex', gap: '16px', fontSize: '12px', color: textSecondary }}>
        <ClassKey />
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ width: '18px', height: '10px', backgroundColor: border, borderRadius: '2px' }} />
          <em>Fixed block</em>
        </span>
        {range !== 'month' &&
          SHADED_ROLES.map((r) => (
            <span key={r.resource} data-testid={`shade-key-${r.resource}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
              <span style={{ display: 'inline-flex', width: '18px', height: '10px', borderWidth: '1px', borderStyle: 'solid', borderColor: border, borderRadius: '2px' }}>
                <span data-testid={`shade-swatch-${r.resource}`}
                  style={{ width: '100%', backgroundImage: hatch(r.direction), backgroundPosition: 'center' }} />
              </span>
              {ROLE_NAME[r.resource]} unavailable
            </span>
          ))}
      </div>
      {range === 'month' ? (
        <MonthGrid days={dates} month={anchor} lanes={lanes} onSelectTask={select} onHover={setHover} selectedId={selectedTaskSlug}
          onOpenDay={openDay} />
      ) : (
        <DayGrid days={dates} lanes={lanes} onSelectTask={select} onHover={setHover} selectedId={selectedTaskSlug}
          scheduleSpan={scheduleSpan} availability={availability} hours={hours} customHours={customHours} />
      )}
      {hover !== null && <HoverCard hover={hover} />}
    </div>
    {detail !== null && (
      <div data-testid="calendar-detail" style={{ flexShrink: 0, width: '420px', position: 'sticky', top: 0, maxHeight: '100vh', overflowY: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          {button('Close', () => selectTask(null), undefined, 'calendar-detail-close')}
        </div>
        <TaskDetail taskSlug={detail.id} onClose={() => selectTask(null)} />
      </div>
    )}
    </div>
  );
}
