// t4sk0006: each zoom level shows the span its name says across the chart area, on a laptop's
// window and on a 2560 px monitor, and again when the window moves to a screen of another size.
// jsdom lays out nothing, so the chart area's width and its scrollbar are stubbed here; the
// browser's own layout is measured by tests/e2e/layout.spec.ts.
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { useEffect } from 'react';
import { render, screen, act } from '@testing-library/react';
import { DashboardProvider, useDashboardContext } from '../../../src/context/DashboardContext';
import type { DashboardData } from '../../../src/context/DashboardContext';
import GanttChart from '../../../src/components/GanttChart';
import { ZOOM_ORDER } from '../../../src/utils/gantt-utils';
import minimal from '../../../../contract/fixtures/minimal.json';

/** The days of the period holding the fixture's data date, Monday 16 November 2026, at each zoom level. */
const PERIOD_DAYS: Record<string, number> = { year: 365, quarter: 92, month: 30, week: 7, day: 1 };

/** The chart area's width in a 1280 px window and in a 2560 px one (the label column and the page's padding aside). */
const NARROW = 1057;
const WIDE = 2337;

let chartAreaWidth = NARROW;
const observers: Array<{ callback: ResizeObserverCallback; elements: Element[] }> = [];

class StubResizeObserver {
  private entry: { callback: ResizeObserverCallback; elements: Element[] };
  constructor(callback: ResizeObserverCallback) {
    this.entry = { callback, elements: [] };
    observers.push(this.entry);
  }
  observe(element: Element) { this.entry.elements.push(element); }
  unobserve() {}
  disconnect() { this.entry.elements = []; }
}

/** The window moves to a screen of another size: the chart area's width changes and its observers hear of it. */
function resizeChartArea(width: number) {
  chartAreaWidth = width;
  act(() => {
    for (const { callback, elements } of observers) {
      const entries = elements.map(target => ({ target, contentRect: { width } })) as unknown as ResizeObserverEntry[];
      if (entries.length > 0) callback(entries, {} as ResizeObserver);
    }
  });
}

beforeEach(() => {
  observers.length = 0;
  chartAreaWidth = NARROW;
  vi.stubGlobal('ResizeObserver', StubResizeObserver);
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
    const width = this.dataset.testid === 'gantt-chart-area' ? chartAreaWidth : 0;
    return { width, height: 0, x: 0, y: 0, top: 0, left: 0, right: width, bottom: 0, toJSON: () => ({}) } as DOMRect;
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

/** The Gantt's tab is the one shown, so the chart scrolls to its focus period. */
function OnGanttTab() {
  const { setActiveTab } = useDashboardContext();
  useEffect(() => setActiveTab('gantt'), [setActiveTab]);
  return null;
}

function renderAt(zoom: string) {
  return render(
    <DashboardProvider data={minimal as DashboardData} initialZoomLevel={zoom}>
      <OnGanttTab />
      <GanttChart />
    </DashboardProvider>,
  );
}

/** The days the chart area shows: its width over the scale, read from the weekly grid lines. */
function spanShown(): number {
  const lefts = screen.getAllByTestId('gantt-grid-line').map(el => parseFloat(el.style.left));
  const pxPerDay = (lefts[1]! - lefts[0]!) / 7;
  return chartAreaWidth / pxPerDay;
}

describe('each zoom level shows its span on any window (t4sk0006)', () => {
  for (const [name, width] of [['narrow (1280 px window)', NARROW], ['wide (2560 px monitor)', WIDE]] as const) {
    it(`shows a year at Year, a quarter at Quarter, a month at Month, a week at Week and a day at Day: ${name}`, () => {
      for (const zoom of ZOOM_ORDER) {
        chartAreaWidth = width;
        const { unmount } = renderAt(zoom);
        expect(spanShown()).toBeCloseTo(PERIOD_DAYS[zoom]!, 6);
        unmount();
      }
    });
  }

  it('keeps the span when the window moves to a screen of another size', () => {
    renderAt('month');
    expect(spanShown()).toBeCloseTo(30, 6);
    resizeChartArea(WIDE);
    expect(spanShown()).toBeCloseTo(30, 6);
    resizeChartArea(NARROW);
    expect(spanShown()).toBeCloseTo(30, 6);
  });

  it('draws the rows and grid across the whole chart area on a wide monitor', () => {
    chartAreaWidth = WIDE;
    renderAt('year');
    const row = screen.getAllByTestId(/^task-row-/)[0]!;
    expect(parseFloat(row.style.minWidth)).toBeGreaterThanOrEqual(WIDE);
  });
});

/** The periods holding the fixture's data date and following it, as the header names them. */
const PERIODS: Record<string, [string, string]> = {
  year: ['2026', '2027'],
  quarter: ['Q4 2026', 'Q1 2027'],
  month: ['November 2026', 'December 2026'],
  week: ['W47: Nov 16 - Nov 22', 'W48: Nov 23 - Nov 29'],
  day: ['Monday, Nov 16', 'Tuesday, Nov 17'],
};

/** Where a period's box in the header starts, from the timeline's origin: its name pins inside it (t4sk0013). */
function periodBoxX(name: string): number {
  const label = screen.getAllByTestId(/^gantt-date-label-primary-/).find(el => el.textContent === name);
  if (!label) throw new Error(`no header label ${name}`);
  return parseFloat(label.closest<HTMLElement>('[data-testid^="gantt-header-period-"]')!.style.left);
}

/** Where a period starts, in px from the task column's edge as the chart area is scrolled. */
function periodX(name: string): number {
  return periodBoxX(name) - screen.getByTestId('gantt-chart-area').scrollLeft;
}

describe('each zoom level starts its period at the task column\'s edge (t4sk0006)', () => {
  for (const [name, width] of [['narrow (1280 px window)', NARROW], ['wide (2560 px monitor)', WIDE]] as const) {
    it(`scrolls the period holding the data date to the task column's edge, the next to the right edge: ${name}`, () => {
      for (const zoom of ZOOM_ORDER) {
        chartAreaWidth = width;
        const { unmount } = renderAt(zoom);
        const [first, second] = PERIODS[zoom]!;
        expect(periodX(first)).toBeCloseTo(0, 6);
        expect(periodX(second)).toBeCloseTo(width, 6);
        unmount();
      }
    });
  }

  it('labels each hour of the day at Day, 00 first', () => {
    renderAt('day');
    const hours = screen.getAllByTestId(/^gantt-date-label-\d+$/).map(el => el.textContent);
    expect(hours.slice(0, 24)).toEqual(Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0')));
  });
});

describe('the label column scrolls as far as the chart area (t4sk0006)', () => {
  it('ends the label column in a spacer as tall as the chart area\'s horizontal scrollbar', () => {
    // A system that draws scrollbars in the layout takes 15 px of the chart area's height for it.
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockImplementation(function (this: HTMLElement) {
      return this.dataset.testid === 'gantt-chart-area' ? 623 : 0;
    });
    vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockImplementation(function (this: HTMLElement) {
      return this.dataset.testid === 'gantt-chart-area' ? 608 : 0;
    });
    renderAt('month');
    expect(screen.getByTestId('gantt-scrollbar-spacer')).toHaveStyle({ height: '15px' });
  });
});

// t4sk0007: the timeline ends with the period, at the zoom, holding the last finish among the rows
// shown, and a filter that changes the last row shown moves the end with it. The talk here runs on to
// Thursday 14 January 2027; the paper still finishes on Thursday 19 November 2026.
const LATE_TALK = {
  ...minimal,
  projects: minimal.projects.map(p => p.id === 'ta3jcmwy' ? { ...p, finish: '2027-01-14T21:00:00Z' } : p),
  tasks: minimal.tasks.map(t => t.id === 'yqkddq13' ? { ...t, start: '2027-01-14T21:00:00Z', finish: '2027-01-14T21:00:00Z' } : t),
} as DashboardData;

let setProjects: ((ids: string[]) => void) | null = null;
function ProjectFilter() {
  setProjects = useDashboardContext().setSelectedProjectIds;
  return null;
}

/** Where the timeline ends: the width the date header and the chart's content span, and are cut at. */
const timelineEnd = () => {
  const header = parseFloat(screen.getByTestId('gantt-timeline-header').style.minWidth);
  expect(parseFloat(screen.getByTestId('gantt-chart-content').style.width)).toBe(header);
  return header;
};
/** Where a period starts, from the timeline's origin. */
const labelX = periodBoxX;

describe('the timeline ends with the period holding the last finish (t4sk0007)', () => {
  for (const [name, width] of [['narrow (1280 px window)', NARROW], ['wide (2560 px monitor)', WIDE]] as const) {
    it(`ends at Month with January 2027, then with November 2026 once a filter shows the paper alone: ${name}`, () => {
      chartAreaWidth = width;
      render(
        <DashboardProvider data={LATE_TALK} initialZoomLevel="month">
          <OnGanttTab />
          <ProjectFilter />
          <GanttChart />
        </DashboardProvider>,
      );
      // November's 30 days fill the area, so January's 31 reach a day past its width.
      const pxPerDay = width / 30;
      expect(timelineEnd()).toBeCloseTo(labelX('January 2027') + 31 * pxPerDay, 6);
      act(() => setProjects!(['0ga8bnxh']));
      expect(timelineEnd()).toBeCloseTo(labelX('November 2026') + width, 6);
    });
  }
});
