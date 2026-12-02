// the human's third story review (R14 to R18), checked on the real views rendering
// contract/fixtures/minimal.json. Each check also runs on a planted error where the
// fixture can carry one; checks of layout rules show their plant by failing on the
// code before the change (recorded in each commit).

import { useEffect } from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import {
  DashboardProvider,
  DEFAULT_FILTER_STATE,
  useDashboardContext,
  type DashboardData,
} from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import minimal from '../../../contract/fixtures/minimal.json';

const FIXTURE = minimal as DashboardData;

function Configure({ expanded }: { expanded: string[] }) {
  const { setFilterState, setExpandedTaskSlugs } = useDashboardContext();
  useEffect(() => {
    setFilterState({
      ...DEFAULT_FILTER_STATE,
      show: { ...DEFAULT_FILTER_STATE.show, slack: true },
      status: { ...DEFAULT_FILTER_STATE.status, done: true },
    });
    setExpandedTaskSlugs(new Set(expanded));
  }, [setFilterState, setExpandedTaskSlugs, expanded]);
  return null;
}

function renderShell(zoom: string, expanded: string[] = ['xbsm4k8p', '0ga8bnxh', 'ta3jcmwy', 'hnc9x8q1'], data: DashboardData = FIXTURE) {
  return render(
    <DashboardProvider data={data} initialZoomLevel={zoom}>
      <Configure expanded={expanded} />
      <DashboardShell />
    </DashboardProvider>,
  );
}

function openTab(tabId: string) {
  const tab = document.querySelector(`[data-tab="${tabId}"]`);
  if (!tab) throw new Error(`no tab ${tabId}`);
  fireEvent.click(tab);
}

const px = (el: HTMLElement) => parseFloat(el.style.left);

describe('R14: the chart grid runs on Mondays at week and day zoom', () => {
  it('draws a grid line at every Monday column of the week header', () => {
    renderShell('week');
    openTab('gantt');
    const header = screen.getByTestId('gantt-header-secondary');
    const mondays = [...header.querySelectorAll<HTMLElement>('[data-testid^="gantt-date-label-"]')]
      .filter((el) => el.textContent === 'M').map(px).filter((x) => x > 0);
    const grid = new Set(screen.getAllByTestId('gantt-grid-line').map(px));
    expect(mondays.length).toBeGreaterThan(0);
    for (const x of mondays) expect(grid.has(x)).toBe(true);
  });

  it('draws a grid line at every Monday of the day header', () => {
    renderShell('day');
    openTab('gantt');
    const header = screen.getByTestId('gantt-header-primary');
    // Each day's name pins inside its period's box, which marks where the day starts (t4sk0013).
    const mondays = [...header.querySelectorAll<HTMLElement>('[data-testid^="gantt-date-label-primary-"]')]
      .filter((el) => el.textContent.startsWith('Monday'))
      .map((el) => px(el.closest<HTMLElement>('[data-testid^="gantt-header-period-"]')!)).filter((x) => x > 0);
    const grid = new Set(screen.getAllByTestId('gantt-grid-line').map(px));
    expect(mondays.length).toBeGreaterThan(0);
    for (const x of mondays) expect(grid.has(x)).toBe(true);
  });
});

// t4sk0013: Month's second row is weeks, so its grid runs on Mondays too, whatever day the timeline
// begins on. Here the earliest start moves to Friday 13 November 2026.
describe('the chart grid runs on Mondays at month zoom (t4sk0013)', () => {
  const EARLIEST = '2026-11-12T14:00:00Z';
  const LATER = {
    ...FIXTURE,
    projects: FIXTURE.projects.map((p) => (p.start === EARLIEST ? { ...p, start: '2026-11-13T14:00:00Z' } : p)),
    tasks: FIXTURE.tasks.map((t) => (t.start === EARLIEST ? { ...t, start: '2026-11-13T14:00:00Z' } : t)),
  } as DashboardData;

  it('draws a grid line where each week of the month header after its first starts, on its Monday', () => {
    renderShell('month', undefined, LATER);
    openTab('gantt');
    const header = screen.getByTestId('gantt-header-secondary');
    // The weeks before the timeline's end, where the header is cut.
    const end = parseFloat(screen.getByTestId('gantt-chart-content').style.width);
    const weeks = [...header.querySelectorAll<HTMLElement>('[data-testid^="gantt-date-label-"]')]
      .filter((el) => el.textContent !== 'W1').map(px).filter((x) => x < end);
    const grid = screen.getAllByTestId('gantt-grid-line').map(px);
    expect(weeks.length).toBeGreaterThan(0);
    for (const x of weeks) expect(grid.some((g) => Math.abs(g - x) < 0.01), `a grid line at ${x}`).toBe(true);
  });
});

describe('R16: the Filters button keeps its place across tabs', () => {
  it('is the control right after the project selector on every tab', () => {
    renderShell('week');
    const positions: number[] = [];
    for (const tab of ['projects', 'gantt', 'tasks']) {
      openTab(tab);
      const toolbar = screen.getByTestId('shared-filter-toolbar');
      const controls = [...toolbar.children];
      const selector = controls.findIndex((el) => el.getAttribute('data-testid') === 'sft-project-selector');
      const filters = controls.findIndex((el) => el.querySelector('[data-testid="sft-filters-button"]') !== null
        || el.getAttribute('data-testid') === 'sft-filters-button');
      expect(filters, `tab ${tab}`).toBe(selector + 1);
      positions.push(filters);
    }
    expect(new Set(positions).size).toBe(1);
  });
});

// d attribute "M x,y L x,y ..." to points
function points(d: string): Array<{ x: number; y: number }> {
  return [...d.matchAll(/[ML]\s*(-?[\d.]+),(-?[\d.]+)/g)].map((m) => ({ x: Number(m[1]), y: Number(m[2]) }));
}

function arrowPoints(id: string) {
  const arrow = screen.getByTestId(`arrow-${id}`);
  const path = arrow.tagName.toLowerCase() === 'path' ? arrow : arrow.querySelector('path');
  return points(path?.getAttribute('d') ?? '');
}

const barRect = (slug: string) => {
  const bar = screen.getByTestId(`gantt-taskbar-${slug}`);
  const left = parseFloat(bar.style.left);
  return { left, right: left + parseFloat(bar.style.width) };
};

describe('R17: bars at their instants at day and week zoom; the j8x8j1cf → kvksfbxw handoff runs forward', () => {
  // j8x8j1cf finishes Monday 16 November 13:00 New York; kvksfbxw starts 15:00 after its 2 h lag.
  for (const zoom of ['day', 'week']) {
    it(`places kvksfbxw after j8x8j1cf's finish and draws the arrow without looping around the bars (${zoom} zoom)`, () => {
      renderShell(zoom);
      openTab('gantt');
      const fx3 = barRect('j8x8j1cf');
      const fx4 = barRect('kvksfbxw');
      expect(fx4.left).toBeGreaterThan(fx3.right);
      const p = arrowPoints('j8x8j1cf->kvksfbxw');
      expect(p.length).toBeGreaterThanOrEqual(4);
      const ys = p.map((q) => q.y);
      // No loop: the route stays between the two rows' centres and never runs past
      // kvksfbxw's start by more than the exit stub, nor left of where it starts from j8x8j1cf
      // and of the arrowhead's approach.
      expect(Math.min(...ys)).toBe(p[0]!.y);
      expect(Math.max(...ys)).toBe(p[p.length - 1]!.y);
      for (const q of p) {
        expect(q.x).toBeLessThanOrEqual(Math.max(fx3.right, fx4.left) + 8);
        expect(q.x).toBeGreaterThanOrEqual(Math.min(fx3.right, fx4.left - 24));
      }
      expect(p[p.length - 1]!.x).toBeCloseTo(fx4.left, 6);
    });
  }

  it('draws a plain forward L at day zoom, where the 2 h gap fits the arrowhead', () => {
    renderShell('day');
    openTab('gantt');
    const p = arrowPoints('j8x8j1cf->kvksfbxw');
    expect(p).toHaveLength(4);
    for (let i = 1; i < p.length; i++) expect(p[i]!.x).toBeGreaterThanOrEqual(p[i - 1]!.x);
  });

  it('keeps day-level placement at month zoom: kvksfbxw starts at qm4gpp99\'s left edge (both 16 November)', () => {
    renderShell('month');
    openTab('gantt');
    expect(barRect('kvksfbxw').left).toBe(barRect('qm4gpp99').left);
  });

  it('puts the today marker at the data date\'s instant at week zoom', () => {
    renderShell('week');
    openTab('gantt');
    // The data date is 16 November 09:00 New York, qm4gpp99's start.
    expect(px(screen.getByTestId('today-marker'))).toBeCloseTo(barRect('qm4gpp99').left, 6);
  });
});

describe('R18: the hierarchy selector opens rows down to the chosen level', () => {
  function chooseLevel(level: string) {
    if (!screen.queryByTestId('hierarchy-depth-selector')) fireEvent.click(screen.getByTestId('sft-filters-button'));
    fireEvent.click(screen.getByTestId(`hierarchy-depth-${level}`));
  }

  it('on the Gantt: 1 opens the projects, 2 opens hnc9x8q1 to show j8x8j1cf and kvksfbxw, All opens every row', () => {
    renderShell('week', []);
    openTab('gantt');
    expect(screen.queryByTestId('task-row-hnc9x8q1')).not.toBeInTheDocument();
    chooseLevel('1');
    expect(screen.getByTestId('task-row-hnc9x8q1')).toBeInTheDocument();
    expect(screen.getByTestId('task-row-wv0fmx0q')).toBeInTheDocument();
    expect(screen.queryByTestId('task-row-j8x8j1cf')).not.toBeInTheDocument();
    chooseLevel('2');
    expect(screen.getByTestId('task-row-j8x8j1cf')).toBeInTheDocument();
    expect(screen.getByTestId('task-row-kvksfbxw')).toBeInTheDocument();
    chooseLevel('1');
    expect(screen.queryByTestId('task-row-j8x8j1cf')).not.toBeInTheDocument();
    chooseLevel('All');
    expect(screen.getByTestId('task-row-j8x8j1cf')).toBeInTheDocument();
  });

  it('on the Gantt: the chevron still opens hnc9x8q1 after level 1 is chosen', () => {
    renderShell('week', []);
    openTab('gantt');
    chooseLevel('1');
    fireEvent.click(screen.getByTestId('gantt-chevron-hnc9x8q1'));
    expect(screen.getByTestId('task-row-j8x8j1cf')).toBeInTheDocument();
  });

  it('on the Tasks tab: level 1 hides hnc9x8q1\'s children, level 2 shows them', () => {
    renderShell('week', []);
    openTab('tasks');
    chooseLevel('1');
    expect(screen.getByTestId('task-card-hnc9x8q1')).toBeInTheDocument();
    expect(screen.queryByTestId('task-card-j8x8j1cf')).not.toBeInTheDocument();
    chooseLevel('2');
    expect(screen.getByTestId('task-card-j8x8j1cf')).toBeInTheDocument();
  });
});
