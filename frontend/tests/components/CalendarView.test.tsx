// The calendar view: fixed blocks and scheduled tasks as a grid, days across
// and hours down, over a range of one day, three days, the work week, a week or a month, with a
// step back, a step forward and a return to today; each task's border marks its class; the working
// hours or the full day, with each role's hours outside its availability hatched. And the day
// layout helpers behind it.

import { afterEach, beforeEach, describe, it, expect, vi } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider, type AvailabilityInterval } from '../../src/context/DashboardContext';
import CalendarView, {
  CUSTOM_HOURS_STORAGE_KEY,
  HATCH_TILE,
  HOURS_STORAGE_KEY,
  MONTH_BOX_ITEMS,
  withEnd,
} from '../../src/components/CalendarView';
import {
  addDays,
  addMonths,
  hoursInDay,
  hoursWithinDay,
  mondayOf,
  packRows,
  rangeDates,
  startOfDayNY,
  stepRange,
  uncovered,
} from '../../src/utils/dayLayout';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'Paper' });
const seg = (start: string, end: string) => ({ start, end });
const tasks = [
  makeTask({ id: 'h0000001', project: project.id, title: 'Write the draft', owner: 'human',
    segments: [seg('2026-11-16T14:00:00Z', '2026-11-16T18:00:00Z'), seg('2026-11-17T14:00:00Z', '2026-11-17T16:00:00Z')] }),
  makeTask({ id: 'a0000001', project: project.id, title: 'Run the fit', owner: 'agents', attended: true,
    segments: [seg('2026-11-16T15:00:00Z', '2026-11-16T17:00:00Z')] }),
  makeTask({ id: 'u0000001', project: project.id, title: 'Sweep the archive', owner: 'agents',
    segments: [seg('2026-11-18T14:00:00Z', '2026-11-18T22:00:00Z')] }),
  makeTask({ id: 'u0000002', project: project.id, title: 'Next week', owner: 'agents',
    segments: [seg('2026-11-24T14:00:00Z', '2026-11-24T15:00:00Z')] }),
];
const fixedBlocks = [{ title: 'Group meeting', resource: 'human' as const, start: '2026-11-17T19:00:00Z', end: '2026-11-17T20:00:00Z' }];

// The file's week, 16 to 22 November: the human works 10:00 to 18:00 New York (15:00 to 23:00Z) and the agents
// 09:00 to 17:00 (14:00 to 22:00Z), Monday to Friday; the group meeting removes Tuesday 14:00 to 15:00 from the human's.
const iv = (resource: AvailabilityInterval['resource'], start: string, end: string): AvailabilityInterval => ({ resource, start, end });
const availability = ['16', '17', '18', '19', '20'].flatMap((d) => [
  iv('agents', `2026-11-${d}T14:00:00Z`, `2026-11-${d}T22:00:00Z`),
  ...(d === '17'
    ? [iv('human', `2026-11-17T15:00:00Z`, `2026-11-17T19:00:00Z`), iv('human', `2026-11-17T20:00:00Z`, `2026-11-17T23:00:00Z`)]
    : [iv('human', `2026-11-${d}T15:00:00Z`, `2026-11-${d}T23:00:00Z`)]),
]);

function renderCalendar(extra: { tasks?: typeof tasks; availability?: AvailabilityInterval[] } = {}) {
  const data = makeDashboardData({ projects: [project], tasks: extra.tasks ?? tasks, fixedBlocks,
    availability: extra.availability ?? availability });
  return render(<DashboardProvider data={data}><CalendarView /></DashboardProvider>);
}

/** The dots of a hatch, read from its SVG tile: each circle's centre and radius. */
function dotsOf(backgroundImage: string) {
  const svg = decodeURIComponent(backgroundImage.replace(/^url\("?data:image\/svg\+xml,/, '').replace(/"?\)$/, ''));
  return [...svg.matchAll(/<circle cx='([\d.]+)' cy='([\d.]+)' r='([\d.]+)'/g)]
    .map((m) => ({ x: Number(m[1]), y: Number(m[2]), r: Number(m[3]) }));
}

/** Each hatched span of the day `date`, as its role and its hours. */
const shades = (date: string) =>
  within(screen.getAllByTestId('grid-day').find((d) => d.dataset.date === date)!)
    .queryAllByTestId('grid-shade')
    .map((el) => [el.dataset.resource, Number(el.dataset.from), Number(el.dataset.to)]);

const gridDates = () => within(screen.getByTestId('calendar-grid')).getAllByTestId('grid-day').map((d) => d.dataset.date);
const label = () => screen.getByTestId('range-label').textContent;

describe('dayLayout', () => {
  it('finds midnight in New York across the end of daylight time', () => {
    expect(new Date(startOfDayNY('2026-11-01')).toISOString()).toBe('2026-11-01T04:00:00.000Z');
    expect(new Date(startOfDayNY('2026-11-02')).toISOString()).toBe('2026-11-02T05:00:00.000Z');
    // 1 November holds 25 hours: 23:00 EST is its 24th hour from midnight, and the interval is cut at its end.
    expect(hoursWithinDay({ start: Date.parse('2026-11-02T04:00:00Z'), end: Date.parse('2026-11-02T06:00:00Z') }, '2026-11-01'))
      .toEqual({ from: 24, to: 25 });
  });

  it('finds the Monday of a week and steps days and months', () => {
    expect(mondayOf('2026-11-22')).toBe('2026-11-16');
    expect(mondayOf('2026-11-16')).toBe('2026-11-16');
    expect(addDays('2026-11-30', 2)).toBe('2026-12-02');
    expect(addMonths('2026-11-18', 1)).toBe('2026-12-01');
    expect(addMonths('2026-01-31', -1)).toBe('2025-12-01');
  });

  it('packs overlapping intervals into separate rows and reuses a row once it is free', () => {
    expect(packRows([{ start: 0, end: 4 }, { start: 2, end: 6 }, { start: 4, end: 8 }])).toEqual({ rows: [0, 1, 0], count: 2 });
  });

  it('gives each range its dates from the anchor', () => {
    expect(rangeDates('day', '2026-11-18')).toEqual(['2026-11-18']);
    expect(rangeDates('three-days', '2026-11-18')).toEqual(['2026-11-18', '2026-11-19', '2026-11-20']);
    // The work week is Monday to Friday of the week holding the anchor, a Saturday's included.
    expect(rangeDates('work-week', '2026-11-18')).toEqual(['2026-11-16', '2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20']);
    expect(rangeDates('work-week', '2026-11-22')).toEqual(rangeDates('work-week', '2026-11-16'));
    expect(rangeDates('week', '2026-11-18')).toEqual(['2026-11-16', '2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20',
      '2026-11-21', '2026-11-22']);
    // November 2026 begins on a Sunday and ends on a Monday: six whole weeks, 26 October to 6 December.
    const november = rangeDates('month', '2026-11-18');
    expect([november.length, november[0], november[november.length - 1]]).toEqual([42, '2026-10-26', '2026-12-06']);
    // February 2027 begins on a Monday and ends on a Sunday: exactly four weeks.
    expect(rangeDates('month', '2027-02-10')).toHaveLength(28);
  });

  it('steps each range by its length, and the month by a month', () => {
    expect(stepRange('day', '2026-11-18', 1)).toBe('2026-11-19');
    expect(stepRange('three-days', '2026-11-18', -1)).toBe('2026-11-15');
    expect(stepRange('work-week', '2026-11-18', 1)).toBe('2026-11-25');
    expect(stepRange('week', '2026-11-18', 1)).toBe('2026-11-25');
    expect(stepRange('month', '2026-11-18', -1)).toBe('2026-10-01');
  });
});

describe('CalendarView', () => {
  it('opens on the data date\'s week as a grid, each task\'s border marking its class, with the fixed blocks', () => {
    renderCalendar();
    expect(screen.getByTestId('calendar-view').dataset.range).toBe('week');
    expect(gridDates()).toEqual(['2026-11-16', '2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20', '2026-11-21',
      '2026-11-22']);
    const grid = screen.getByTestId('calendar-grid');
    const styleOf = (id: string) =>
      within(grid).getAllByTestId('grid-segment').filter((el) => el.dataset.taskId === id).map((el) => el.style.borderStyle);
    expect(styleOf('h0000001')).toEqual(['solid', 'solid']);
    expect(styleOf('a0000001')).toEqual(['dashed']);
    expect(styleOf('u0000001')).toEqual(['dotted']);
    expect(styleOf('u0000002')).toEqual([]);
    expect(within(within(grid).getAllByTestId('grid-day')[1]!).getByTestId('grid-block').textContent).toBe('Group meeting');
  });

  it('shows one day, three days, the work week and a week from the data date', () => {
    renderCalendar();
    fireEvent.click(screen.getByTestId('range-day'));
    expect([gridDates(), label()]).toEqual([['2026-11-16'], 'Mon, Nov 16, 2026']);
    fireEvent.click(screen.getByTestId('range-three-days'));
    expect([gridDates(), label()]).toEqual([['2026-11-16', '2026-11-17', '2026-11-18'], 'Nov 16 – Nov 18']);
    fireEvent.click(screen.getByTestId('range-work-week'));
    expect([gridDates(), label()]).toEqual([['2026-11-16', '2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20'],
      'Nov 16 – Nov 20']);
    fireEvent.click(screen.getByTestId('range-next'));
    expect(gridDates()).toEqual(['2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27']);
    fireEvent.click(screen.getByTestId('range-week'));
    expect(label()).toBe('Week of Nov 23');
  });

  it('steps back and forward by the range and returns to today', () => {
    renderCalendar();
    fireEvent.click(screen.getByTestId('range-next'));
    expect(label()).toBe('Week of Nov 23');
    expect(screen.getAllByTestId('grid-segment').map((el) => el.dataset.taskId)).toEqual(['u0000002']);
    fireEvent.click(screen.getByTestId('range-three-days'));
    expect(gridDates()).toEqual(['2026-11-23', '2026-11-24', '2026-11-25']);
    fireEvent.click(screen.getByTestId('range-previous'));
    expect(gridDates()).toEqual(['2026-11-20', '2026-11-21', '2026-11-22']);
    fireEvent.click(screen.getByTestId('range-today'));
    expect(gridDates()).toEqual(['2026-11-16', '2026-11-17', '2026-11-18']);
  });

  it('shows the month as a box per day, each listing what fits of its day and counting the rest', () => {
    const busy = Array.from({ length: MONTH_BOX_ITEMS + 2 }, (_, i) =>
      makeTask({ id: `b000000${i}`, project: project.id, title: `Busy ${i}`, owner: 'agents',
        segments: [seg(`2026-11-19T1${i}:00:00Z`, `2026-11-19T1${i}:30:00Z`)] }));
    renderCalendar({ tasks: [...tasks, ...busy] });
    fireEvent.click(screen.getByTestId('range-month'));
    expect(screen.queryByTestId('calendar-grid')).toBeNull();
    expect(label()).toBe('November 2026');
    const boxes = screen.getAllByTestId('month-day');
    expect([boxes.length, boxes[0]!.dataset.date, boxes[0]!.dataset.inMonth]).toEqual([42, '2026-10-26', 'false']);
    const box = (date: string) => boxes.find((b) => b.dataset.date === date)!;
    // Monday 16: the draft once, though it works in one segment, and the attended fit.
    expect(within(box('2026-11-16')).getAllByTestId('month-task').map((el) => [el.dataset.taskId, el.style.borderStyle]))
      .toEqual([['h0000001', 'solid'], ['a0000001', 'dashed']]);
    expect(within(box('2026-11-17')).getByTestId('month-block').textContent).toBe('Group meeting');
    expect(within(box('2026-11-19')).getAllByTestId('month-task')).toHaveLength(MONTH_BOX_ITEMS);
    expect(within(box('2026-11-19')).getByTestId('month-more').textContent).toBe('+2 more');
    expect(within(box('2026-11-16')).queryByTestId('month-more')).toBeNull();
  });

  it('steps a month at a time, and a day\'s date opens that day', () => {
    renderCalendar();
    fireEvent.click(screen.getByTestId('range-month'));
    fireEvent.click(screen.getByTestId('range-next'));
    expect(label()).toBe('December 2026');
    fireEvent.click(screen.getByTestId('range-previous'));
    fireEvent.click(screen.getByTestId('range-previous'));
    expect(label()).toBe('October 2026');
    fireEvent.click(screen.getByTestId('range-today'));
    expect(label()).toBe('November 2026');
    const tuesday = screen.getAllByTestId('month-day').find((b) => b.dataset.date === '2026-11-24')!;
    fireEvent.click(within(tuesday).getByTestId('month-day-open'));
    expect([screen.getByTestId('calendar-view').dataset.range, gridDates()]).toEqual(['day', ['2026-11-24']]);
  });

  it('has one layout: no toggle to a week of timelines', () => {
    renderCalendar();
    expect(screen.queryByTestId('layout-timelines')).toBeNull();
    expect(screen.queryByTestId('day-timeline')).toBeNull();
    expect(screen.getAllByRole('button', { pressed: true }).map((b) => b.textContent)).toEqual(['Working hours', 'Week']);
  });
});

describe('dayLayout: hours and their gaps', () => {
  it('counts the hours of a day, the days the clocks change included', () => {
    expect([hoursInDay('2026-11-16'), hoursInDay('2026-11-01'), hoursInDay('2026-03-08')]).toEqual([24, 25, 23]);
  });

  it('finds the hours no span covers', () => {
    expect(uncovered([{ from: 10, to: 12 }, { from: 9, to: 10.5 }, { from: 14, to: 18 }], 8, 17))
      .toEqual([{ from: 8, to: 9 }, { from: 12, to: 14 }]);
    expect(uncovered([], 9, 17)).toEqual([{ from: 9, to: 17 }]);
    expect(uncovered([{ from: 0, to: 24 }], 9, 17)).toEqual([]);
  });
});

describe('CalendarView: the hours shown and each role\'s availability', () => {
  beforeEach(() => window.localStorage.clear());
  afterEach(() => vi.restoreAllMocks());

  it('shows the working hours, hatching each role\'s hours outside its availability under the items', () => {
    renderCalendar();
    // Monday: the hours run from the agents' 09:00 to the human's 18:00; the human is out 09:00 to 10:00, the agents 17:00 to 18:00.
    expect(shades('2026-11-16')).toEqual([['human', 9, 10], ['agents', 17, 18]]);
    // Tuesday: the group meeting, 14:00 to 15:00, is out of the human's availability, and the block is drawn over its hatch.
    expect(shades('2026-11-17')).toEqual([['human', 9, 10], ['human', 14, 15], ['agents', 17, 18]]);
    const tuesday = screen.getAllByTestId('grid-day').find((d) => d.dataset.date === '2026-11-17')!;
    const hatch = within(tuesday).getAllByTestId('grid-shade')[1]!;
    const block = within(tuesday).getByTestId('grid-block');
    expect(hatch.compareDocumentPosition(block) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // Each role's hatch runs across the whole day in light dotted lines, the human's in one direction (╲) and the
    // agents' perpendicular (╱), each line through its tile's centre, about 14 px apart.
    expect([hatch.style.left, hatch.style.width]).toEqual(['0px', '100%']);
    const agentsHatch = within(tuesday).getAllByTestId('grid-shade').find((el) => el.dataset.resource === 'agents')!;
    expect([agentsHatch.style.left, agentsHatch.style.width]).toEqual(['0px', '100%']);
    const human = dotsOf(hatch.style.backgroundImage);
    const agents = dotsOf(agentsHatch.style.backgroundImage);
    for (const dots of [human, agents]) {
      expect(dots.length).toBeGreaterThanOrEqual(3); // dotted, not one solid stroke
      for (const d of dots) expect(d.r).toBeLessThanOrEqual(1); // light
    }
    for (const d of human) expect(d.y).toBeCloseTo(d.x, 6); // ╲: down to the right
    for (const d of agents) expect(d.y).toBeCloseTo(HATCH_TILE - d.x, 6); // ╱: perpendicular
    expect(HATCH_TILE / Math.SQRT2).toBeCloseTo(14, 0);
    // Saturday: neither role works, so the whole day is hatched both ways, crossed, over the hours shown.
    expect(shades('2026-11-21')).toEqual([['human', 9, 18], ['agents', 9, 18]]);
    // The key's swatches show the grid's own hatch, centred, so a line crosses each swatch's middle;
    // its labels carry no mark of the direction.
    for (const [el, swatch] of [[hatch, 'shade-swatch-human'], [agentsHatch, 'shade-swatch-agents']] as const) {
      expect(screen.getByTestId(swatch).style.backgroundImage).toBe(el.style.backgroundImage);
      expect(screen.getByTestId(swatch).style.backgroundPosition).toBe('center center');
    }
    // The key and each hatched span name the role, never the human's display name (the file's is Alex).
    expect(screen.getByTestId('shade-key-human').textContent).toBe('Human unavailable');
    expect(screen.getByTestId('shade-key-agents').textContent).toBe('Agents unavailable');
    expect([hatch.title, agentsHatch.title]).toEqual(['Human unavailable, 14:00 to 15:00', 'Agents unavailable, 17:00 to 18:00']);
  });

  it('shows the full 24 hours on Alex\'s pick, and keeps the pick in the browser', () => {
    const { unmount } = renderCalendar();
    fireEvent.click(screen.getByTestId('hours-full'));
    expect(shades('2026-11-16')).toEqual([['human', 0, 10], ['human', 18, 24], ['agents', 0, 9], ['agents', 17, 24]]);
    expect(window.localStorage.getItem(HOURS_STORAGE_KEY)).toBe('full');
    unmount();
    renderCalendar();
    expect(screen.getByTestId('hours-full').getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(screen.getByTestId('hours-working'));
    expect(shades('2026-11-16')).toEqual([['human', 9, 10], ['agents', 17, 18]]);
  });

  it('shows a start and end whole hour Alex sets, and keeps them and the pick in the browser', () => {
    const { unmount } = renderCalendar();
    expect(screen.queryByTestId('custom-hours')).toBeNull();
    fireEvent.click(screen.getByTestId('hours-custom'));
    // Until the human sets others, 08:00 to 18:00.
    expect(shades('2026-11-21')).toEqual([['human', 8, 18], ['agents', 8, 18]]);
    fireEvent.change(screen.getByTestId('custom-hours-from'), { target: { value: '7' } });
    fireEvent.change(screen.getByTestId('custom-hours-to'), { target: { value: '20' } });
    // Monday 07:00 to 20:00: the human is out until 10:00 and from 18:00, the agents until 09:00 and from 17:00.
    expect(shades('2026-11-16')).toEqual([['human', 7, 10], ['human', 18, 20], ['agents', 7, 9], ['agents', 17, 20]]);
    expect([window.localStorage.getItem(HOURS_STORAGE_KEY), window.localStorage.getItem(CUSTOM_HOURS_STORAGE_KEY)])
      .toEqual(['custom', '7-20']);
    unmount();
    renderCalendar();
    expect(screen.getByTestId('hours-custom').getAttribute('aria-pressed')).toBe('true');
    expect([(screen.getByTestId('custom-hours-from') as HTMLSelectElement).value,
      (screen.getByTestId('custom-hours-to') as HTMLSelectElement).value]).toEqual(['7', '20']);
    expect(shades('2026-11-21')).toEqual([['human', 7, 20], ['agents', 7, 20]]);
  });

  it('keeps at least one hour between the start and the end Alex sets', () => {
    expect(withEnd({ from: 8, to: 18 }, 'from', 20)).toEqual({ from: 20, to: 21 });
    expect(withEnd({ from: 8, to: 18 }, 'to', 5)).toEqual({ from: 4, to: 5 });
    expect(withEnd({ from: 8, to: 18 }, 'to', 12)).toEqual({ from: 8, to: 12 });
  });

  it('reads kept hours that are not a span as the default', () => {
    window.localStorage.setItem(HOURS_STORAGE_KEY, 'custom');
    window.localStorage.setItem(CUSTOM_HOURS_STORAGE_KEY, '18-8');
    renderCalendar();
    expect(shades('2026-11-21')).toEqual([['human', 8, 18], ['agents', 8, 18]]);
  });

  it('works when the browser\'s storage is unavailable', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('storage blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('storage blocked'); });
    renderCalendar();
    expect(screen.getByTestId('hours-working').getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(screen.getByTestId('hours-full'));
    expect(screen.getByTestId('hours-full').getAttribute('aria-pressed')).toBe('true');
  });

  it("hatches within the schedule's span, as the file gives it, not as far as its availability reaches", () => {
    // Two weeks, availability in the first only: in the second neither role can work, so it is hatched whole.
    const data = makeDashboardData({ projects: [project], tasks, fixedBlocks, availability,
      scheduleSpan: { start: '2026-11-16T05:00:00Z', end: '2026-11-30T05:00:00Z' } });
    render(<DashboardProvider data={data}><CalendarView /></DashboardProvider>);
    fireEvent.click(screen.getByTestId('range-next'));
    // Both roles are hatched over every hour shown that week, 09:00 to 17:00.
    expect(shades('2026-11-23')).toEqual([['human', 9, 17], ['agents', 9, 17]]);
  });

  it('hatches no hour on days the file\'s availability does not cover, and offers no hours in the month', () => {
    renderCalendar();
    fireEvent.click(screen.getByTestId('range-next'));
    expect(screen.queryAllByTestId('grid-shade')).toEqual([]);
    fireEvent.click(screen.getByTestId('range-month'));
    expect([screen.queryByTestId('hours-full'), screen.queryByTestId('grid-shade')]).toEqual([null, null]);
  });
});

// The key shows each class of work by its role, never a person's name,
// with both cues a block carries: its border swatch and its owner icon.
describe("CalendarView: the classes' key", () => {
  beforeEach(() => window.localStorage.clear());

  it('names each class by its role, with its border swatch and its owner icon', () => {
    renderCalendar();
    const key = screen.getByTestId('class-key');
    for (const [c, role, border, icon] of [
      ['human', 'Human', 'solid', 'lucide-user'],
      ['attended', 'Attended agents', 'dashed', 'lucide-bot-message-square'],
      ['unattended', 'Unattended agents', 'dotted', 'lucide-bot'],
    ] as const) {
      const entry = within(key).getByTestId(`class-key-${c}`);
      expect(entry.textContent).toBe(role);
      expect((entry.firstElementChild as HTMLElement).style.borderStyle).toBe(border);
      const svg = within(entry).getByTestId(`class-key-icon-${c}`);
      expect(svg.getAttribute('class')).toMatch(new RegExp(`\\b${icon}\\b`));
    }
  });
});
