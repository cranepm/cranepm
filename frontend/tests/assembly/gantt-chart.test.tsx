/**
 * Assembly tests for GanttChart compositor wiring (S-32..S-38).
 *
 * These tests verify that props and state flow correctly through the
 * GanttChart → GanttProvider → child component chain. They render
 * the real component tree (no mocked internals) with fixture data.
 */

import { useEffect } from 'react';
import { render, screen, fireEvent, within, act } from '@testing-library/react';
import { DashboardProvider, useDashboardContext, DEFAULT_FILTER_STATE } from '../../src/context/DashboardContext';
import GanttChart from '../../src/components/GanttChart';
import { fixtureData } from './fixtures/gantt-assembly-data';
import minimal from '../../../contract/fixtures/minimal.json';
import type { DashboardData } from '../../src/context/DashboardContext';
import { zoomPxPerDay } from '../../src/utils/gantt-utils';

const WEEK_PX = zoomPxPerDay('week', 0, '2026-11-16'); // a week across the unmeasured chart area (jsdom lays out nothing)
// M-04 regression guard: import source as raw string via Vite
import tooltipSource from '../../src/components/gantt/GanttTooltip.tsx?raw';

/** Configure DashboardContext filter state for tests that need non-default values. */
function ContextConfigurator({ selectedProjectIds, showSlack, showCriticalPath, showComplete }: {
  selectedProjectIds?: string[];
  showSlack?: boolean;
  showCriticalPath?: boolean;
  showComplete?: boolean;
}) {
  const { setSelectedProjectIds, setFilterState } = useDashboardContext();
  useEffect(() => {
    if (selectedProjectIds) setSelectedProjectIds(selectedProjectIds);
  }, [selectedProjectIds, setSelectedProjectIds]);
  useEffect(() => {
    const fs = { ...DEFAULT_FILTER_STATE };
    const show = { ...fs.show };
    const status = { ...fs.status };
    if (showSlack !== undefined) show.slack = showSlack;
    if (showCriticalPath !== undefined) show.criticalPath = showCriticalPath;
    if (showComplete !== undefined) status.done = showComplete;
    setFilterState({ ...fs, show, status });
  }, [showSlack, showCriticalPath, showComplete, setFilterState]);
  return null;
}

interface RenderGanttOptions {
  zoomLevel?: string;
  selectedProjectIds?: string[];
  showSlack?: boolean;
  showCriticalPath?: boolean;
  showComplete?: boolean;
}

function renderGantt(options?: RenderGanttOptions) {
  const {
    zoomLevel = 'month',
    selectedProjectIds = ['pa000000', 'pb000000'],
    showSlack = true,
    showCriticalPath = true,
    showComplete = true,
  } = options ?? {};
  return render(
    <DashboardProvider data={fixtureData} initialZoomLevel={zoomLevel}>
      <ContextConfigurator
        selectedProjectIds={selectedProjectIds}
        showSlack={showSlack}
        showCriticalPath={showCriticalPath}
        showComplete={showComplete}
      />
      <GanttChart currentDate="2026-01-30" />
    </DashboardProvider>,
  );
}

/** Expand all project rows so child tasks become visible. */
function expandAllProjects() {
  const chevrons = screen.getAllByTestId(/^gantt-chevron-/);
  chevrons.forEach(c => fireEvent.click(c));
}

// --- S-33: GanttHeader wiring ---

describe('S-33: GanttHeader label rendering', () => {
  it('renders primary period labels at month zoom', () => {
    renderGantt();
    const primary = screen.getByTestId('gantt-header-primary');
    // At month zoom, primary labels are "Month YYYY" text nodes
    expect(primary).toBeInTheDocument();
    expect(primary.children.length).toBeGreaterThan(0);
  });

  it('renders secondary date labels positioned by getBarLeft', () => {
    renderGantt();
    const secondary = screen.getByTestId('gantt-header-secondary');
    expect(secondary).toBeInTheDocument();
    // Secondary labels have data-testid="gantt-date-label-N"
    const labels = secondary.querySelectorAll('[data-testid^="gantt-date-label-"]');
    expect(labels.length).toBeGreaterThan(0);
    // Each label is absolutely positioned (left set by getBarLeft)
    const firstLabel = labels[0] as HTMLElement;
    expect(firstLabel.style.position).toBe('absolute');
  });
});

// --- S-34 / S-36: Tooltip wiring ---

describe('S-34/S-36: Tooltip show/hide', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('shows tooltip after 300ms hover delay on a task bar', () => {
    renderGantt();
    expandAllProjects();
    const taskBar = screen.getByTestId('gantt-taskbar-pb000001');
    fireEvent.mouseEnter(taskBar, { clientX: 100, clientY: 100 });

    // Before delay: no tooltip
    expect(screen.queryByTestId('gantt-tooltip')).toBeNull();

    // Advance past the 300ms delay
    act(() => { vi.advanceTimersByTime(300); });

    expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();
  });

  it('hides tooltip on mouse leave', () => {
    renderGantt();
    expandAllProjects();
    const taskBar = screen.getByTestId('gantt-taskbar-pb000001');
    fireEvent.mouseEnter(taskBar, { clientX: 100, clientY: 100 });
    act(() => { vi.advanceTimersByTime(300); });
    expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();

    fireEvent.mouseLeave(taskBar);
    expect(screen.queryByTestId('gantt-tooltip')).toBeNull();
  });

  it('tooltip contains task title, hours, and percent complete', () => {
    renderGantt();
    expandAllProjects();
    const taskBar = screen.getByTestId('gantt-taskbar-pa000001');
    fireEvent.mouseEnter(taskBar, { clientX: 200, clientY: 200 });
    act(() => { vi.advanceTimersByTime(300); });

    const tooltip = screen.getByTestId('gantt-tooltip');
    // Task title
    expect(tooltip).toHaveTextContent('Alpha summary task');
    // Hours as the file carries them
    expect(tooltip).toHaveTextContent('64 h');
    // PercentComplete shown for in_progress tasks
    expect(tooltip).toHaveTextContent('40%');
  });
});

// --- S-34: Chevron expand/collapse ---

describe('S-34: Chevron expand/collapse', () => {
  it('toggles child visibility on chevron click', () => {
    renderGantt();
    // Expand pa to reveal pa000001 (project rows start collapsed)
    fireEvent.click(screen.getByTestId('gantt-chevron-pa000000'));

    // pa000001 is a summary task (has children pa000002, pa000003)
    // Children are collapsed by default
    expect(screen.queryByTestId('task-row-pa000002')).toBeNull();

    // Click the chevron (▶) in the label area
    const label = screen.getByTestId('gantt-label-pa000001');
    const chevron = within(label).getByText('\u25B6');
    fireEvent.click(chevron);

    // Children now visible
    expect(screen.getByTestId('task-row-pa000002')).toBeInTheDocument();
    expect(screen.getByTestId('task-row-pa000003')).toBeInTheDocument();

    // Click again to collapse
    fireEvent.click(within(label).getByText('\u25BC'));
    expect(screen.queryByTestId('task-row-pa000002')).toBeNull();
  });

  it('chevron glyph changes direction on expand/collapse', () => {
    renderGantt();
    // Expand pa to reveal pa000001
    fireEvent.click(screen.getByTestId('gantt-chevron-pa000000'));
    const label = screen.getByTestId('gantt-label-pa000001');

    // Collapsed: right-pointing triangle
    expect(within(label).getByText('\u25B6')).toBeInTheDocument();

    // Expand
    fireEvent.click(within(label).getByText('\u25B6'));

    // Expanded: down-pointing triangle
    expect(within(label).getByText('\u25BC')).toBeInTheDocument();
    expect(within(label).queryByText('\u25B6')).toBeNull();
  });
});

// --- S-35: ArrowLayer wiring ---

describe('S-35: ArrowLayer rendering', () => {
  it('renders dependency arrows at month zoom', () => {
    renderGantt();
    // Expand pa then pa000001 to make children (and their dependency arrows) visible
    fireEvent.click(screen.getByTestId('gantt-chevron-pa000000'));
    const label = screen.getByTestId('gantt-label-pa000001');
    fireEvent.click(within(label).getByText('\u25B6'));

    const arrowLayer = screen.getByTestId('gantt-arrow-layer');
    // pa000003 depends on pa000002 (FS) — should produce at least one SVG path
    const paths = arrowLayer.querySelectorAll('path');
    expect(paths.length).toBeGreaterThan(0);
  });

  it('hides arrows at year zoom', () => {
    renderGantt({ zoomLevel: 'year' });
    const arrowLayer = screen.getByTestId('gantt-arrow-layer');
    // ArrowLayer returns null at year/quarter zoom (GD-08, AR-17)
    // The wrapper div exists but should contain no arrow paths
    const paths = arrowLayer.querySelectorAll('path');
    expect(paths.length).toBe(0);
  });
});

// --- S-37: Legend toggle ---

describe('S-37: Legend toggle', () => {
  it('shows and hides legend content on toggle click', () => {
    renderGantt();
    const toggle = screen.getByTestId('legend-toggle');

    // Legend content hidden by default
    expect(screen.queryByTestId('legend-row-1')).toBeNull();

    // Click to show
    fireEvent.click(toggle);
    expect(screen.getByTestId('legend-row-1')).toBeInTheDocument();
    expect(screen.getByTestId('legend-row-2')).toBeInTheDocument();

    // Click to hide
    fireEvent.click(toggle);
    expect(screen.queryByTestId('legend-row-1')).toBeNull();
  });
});

// --- S-32: selectedProjectIds filtering ---

describe('S-32: selectedProjectIds filtering', () => {
  it('filters visible task rows by selected project IDs', () => {
    renderGantt({ selectedProjectIds: ['pa000000'] });
    // Expand pa to reveal its tasks
    fireEvent.click(screen.getByTestId('gantt-chevron-pa000000'));

    // pa tasks visible
    expect(screen.getByTestId('task-row-pa000001')).toBeInTheDocument();
    expect(screen.getByTestId('task-row-pa000004')).toBeInTheDocument();

    // pb tasks and project row not visible (filtered out)
    expect(screen.queryByTestId('task-row-pb000001')).toBeNull();
    expect(screen.queryByTestId('task-row-pb000002')).toBeNull();
  });

  it('excludes filtered-out project row itself from visible rows', () => {
    renderGantt({ selectedProjectIds: ['pa000000'] });
    // pa project row visible
    expect(screen.getByTestId('task-row-pa000000')).toBeInTheDocument();
    expect(screen.getByTestId('gantt-label-pa000000')).toBeInTheDocument();
    // pb project row excluded entirely (not just tasks)
    expect(screen.queryByTestId('task-row-pb000000')).toBeNull();
    expect(screen.queryByTestId('gantt-label-pb000000')).toBeNull();
  });
});

// --- S-34: Sticky project label wiring ---

describe('S-34: Project label sticky positioning in real tree', () => {
  it('project label rows have sticky positioning in label column', () => {
    renderGantt();
    // Both project label rows should have sticky CSS in the real tree
    const labelA = screen.getByTestId('gantt-label-pa000000');
    const labelB = screen.getByTestId('gantt-label-pb000000');
    expect(labelA).toHaveStyle({ position: 'sticky', top: '32px', zIndex: '1' });
    expect(labelB).toHaveStyle({ position: 'sticky', top: '32px', zIndex: '1' });
  });

  it('project label rows have opaque background to prevent bleed-through', () => {
    renderGantt();
    const labelA = screen.getByTestId('gantt-label-pa000000');
    // backgroundColor should be set (not transparent)
    const style = labelA.style;
    expect(style.backgroundColor).toBeTruthy();
  });
});

// --- S-32 → S-34: Prop propagation ---

describe('S-32/S-34: showSlack and showCriticalPath propagation', () => {
  it('renders slack extension when showSlack=true', () => {
    renderGantt({ showSlack: true });
    expandAllProjects();
    // pb000002 has slack=40 (> 0) — should render a slack element
    expect(screen.getByTestId('gantt-slack-pb000002')).toBeInTheDocument();
  });

  it('does not render slack extension when showSlack=false', () => {
    renderGantt({ showSlack: false });
    expect(screen.queryByTestId('gantt-slack-pb000002')).toBeNull();
  });

  it('adds critical styling when showCriticalPath=true', () => {
    renderGantt({ showCriticalPath: true });
    expandAllProjects();
    // pa000001 is critical — its taskbar should have data-critical="true"
    const taskbar = screen.getByTestId('gantt-taskbar-pa000001');
    expect(taskbar).toHaveAttribute('data-critical', 'true');
  });

  it('omits critical styling when showCriticalPath=false', () => {
    renderGantt({ showCriticalPath: false });
    expandAllProjects();
    const taskbar = screen.getByTestId('gantt-taskbar-pa000001');
    expect(taskbar).not.toHaveAttribute('data-critical');
  });
});

// --- M-04: Static analysis regression guard ---

describe('M-04: No unsafe casts in tooltip chain', () => {
  it('GanttTooltip.tsx contains no "as unknown" casts', () => {
    expect(tooltipSource).not.toContain('as unknown');
  });
});

// --- The contract fixture through the real tree (contract/fixtures/minimal.json) ---

describe('Contract fixture in the Gantt', () => {
  const FIXTURE = minimal as DashboardData;

  function renderFixture() {
    const result = render(
      <DashboardProvider data={FIXTURE} initialZoomLevel="week">
        <ContextConfigurator showSlack showCriticalPath showComplete />
        <GanttChart />
      </DashboardProvider>,
    );
    // Expand both projects and the summary hnc9x8q1.
    fireEvent.click(screen.getByTestId('gantt-chevron-0ga8bnxh'));
    fireEvent.click(screen.getByTestId('gantt-chevron-ta3jcmwy'));
    fireEvent.click(screen.getByTestId('gantt-chevron-hnc9x8q1'));
    return result;
  }

  it('marks exactly the critical tasks the file marks critical', () => {
    renderFixture();
    // contract/fixtures/README.md: critical are hnc9x8q1, j8x8j1cf, kvksfbxw, s45tvwmk, f84kdjss, 24z3375t, vzqq7f7r, z4h6m1d6, yqkddq13.
    const critical = ['hnc9x8q1', 'j8x8j1cf', 'kvksfbxw', 's45tvwmk', 'f84kdjss', '24z3375t', 'vzqq7f7r', 'z4h6m1d6', 'yqkddq13'];
    for (const t of FIXTURE.tasks) {
      if (t.milestone || t.status === 'cancelled' || t.status === 'done') continue;
      const bar = screen.getByTestId(`gantt-taskbar-${t.id}`);
      if (critical.includes(t.id)) expect(bar).toHaveAttribute('data-critical', 'true');
      else expect(bar).not.toHaveAttribute('data-critical');
    }
  });

  it('draws the milestones e3vnz0s7 and yqkddq13 as diamonds', () => {
    renderFixture();
    expect(screen.getByTestId('gantt-milestone-e3vnz0s7')).toHaveAttribute('data-shape', 'diamond');
    expect(screen.getByTestId('gantt-milestone-yqkddq13')).toHaveAttribute('data-shape', 'diamond');
  });

  it('draws qm4gpp99\'s slack bar from its finish (16 Nov 10:00) to its late finish (19 Nov 11:00)', () => {
    renderFixture();
    // Week zoom places instants in New York time (R17): 3 days and 1 hour.
    expect(Number(screen.getByTestId('gantt-slack-qm4gpp99').getAttribute('width'))).toBeCloseTo(WEEK_PX * (3 + 1 / 24), 6);
  });

  it('draws f84kdjss\'s overrun band for its soft deadline', () => {
    renderFixture();
    expect(screen.getByTestId('gantt-overrun-f84kdjss')).toHaveAttribute('data-deadline-kind', 'soft');
  });

  it('places kvksfbxw\'s bar at its instants: 16 November 15:00 to 17 November 15:00 (New York)', () => {
    renderFixture();
    const bar = screen.getByTestId('gantt-taskbar-kvksfbxw');
    const fx9 = screen.getByTestId('gantt-taskbar-qm4gpp99'); // starts 16 November 09:00
    // Week zoom places instants (R17): kvksfbxw starts six hours after qm4gpp99.
    expect(parseFloat(bar.style.left) - parseFloat(fx9.style.left)).toBeCloseTo(WEEK_PX * 6 / 24, 6);
    // It lasts one day.
    expect(parseFloat(bar.style.width)).toBeCloseTo(WEEK_PX, 6);
    // s45tvwmk starts on 17 November at 15:00, one day to the right.
    expect(parseFloat(screen.getByTestId('gantt-taskbar-s45tvwmk').style.left) - parseFloat(bar.style.left)).toBeCloseTo(WEEK_PX, 6);
  });

  it('draws the cross-project arrow s45tvwmk → vzqq7f7r dashed', () => {
    renderFixture();
    const arrow = screen.getByTestId('arrow-s45tvwmk->vzqq7f7r');
    expect(arrow).toHaveAttribute('stroke-dasharray', '6,4');
  });

  it('keeps the cross-project arrow when fx is collapsed: it leaves the fx project row (T6)', () => {
    renderFixture();
    fireEvent.click(screen.getByTestId('gantt-chevron-0ga8bnxh'));
    const arrow = screen.getByTestId('arrow-0ga8bnxh->vzqq7f7r');
    expect(arrow).toHaveAttribute('data-promoted', 'true');
    expect(arrow).toHaveAttribute('stroke-dasharray', '6,4');
    expect(arrow.querySelector('path')?.getAttribute('d')).toBeTruthy();
  });

  it('keeps one arrow between the projects when both are collapsed (T6)', () => {
    renderFixture();
    fireEvent.click(screen.getByTestId('gantt-chevron-0ga8bnxh'));
    fireEvent.click(screen.getByTestId('gantt-chevron-ta3jcmwy'));
    expect(screen.getByTestId('arrow-0ga8bnxh->ta3jcmwy')).toHaveAttribute('stroke-dasharray', '6,4');
    expect(screen.queryByTestId('arrow-s45tvwmk->vzqq7f7r')).not.toBeInTheDocument();
  });

  it('shows no row for the cancelled task jn5w539n and no arrow through it', () => {
    renderFixture();
    expect(screen.queryByTestId('task-row-jn5w539n')).not.toBeInTheDocument();
    expect(screen.queryByTestId('arrow-kvksfbxw->jn5w539n')).not.toBeInTheDocument();
    expect(screen.queryByTestId('arrow-jn5w539n->s45tvwmk')).not.toBeInTheDocument();
  });
});
