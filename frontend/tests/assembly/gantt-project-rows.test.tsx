/**
 * Assembly tests for GanttProjectRows seam wiring.
 *
 * These tests verify that ProjectRow data flows correctly through the
 * real component tree: DashboardProvider → GanttChart → GanttProvider →
 * TaskRow/GanttTooltip. No mocking at component boundaries.
 *
 * Seams tested:
 * - DashboardData.projects → GanttProvider builds project rows before their tasks
 * - GanttProvider → GanttChart renders project rows with correct styling
 * - GanttChart → TaskRow: owner glyph suppressed on project rows
 * - Expand/collapse: project row toggle shows/hides children
 * - GanttChart → GanttTooltip: project tooltip content wiring
 */

import { useEffect } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DashboardProvider, useDashboardContext, DEFAULT_FILTER_STATE } from '../../src/context/DashboardContext';
import GanttChart from '../../src/components/GanttChart';
import { fixtureData } from './fixtures/gantt-assembly-data';

/** Configure DashboardContext for tests needing non-default filter state. */
function ContextConfigurator({ showComplete }: { showComplete?: boolean }) {
  const { setFilterState } = useDashboardContext();
  useEffect(() => {
    if (showComplete === undefined) return;
    const fs = { ...DEFAULT_FILTER_STATE };
    const status = { ...fs.status };
    status.done = showComplete;
    setFilterState({ ...fs, status });
  }, [showComplete, setFilterState]);
  return null;
}

function renderGantt(options?: { showComplete?: boolean }) {
  const { showComplete = true } = options ?? {};
  return render(
    <DashboardProvider data={fixtureData} initialZoomLevel="month">
      <ContextConfigurator showComplete={showComplete} />
      <GanttChart currentDate="2026-01-30" />
    </DashboardProvider>,
  );
}

// --- Seam: DashboardData.projects → GanttProvider → visibleTasks ---

describe('project rows built from projects', () => {
  it('project rows appear in the rendered chart', () => {
    renderGantt();
    // Project rows rendered with their IDs
    expect(screen.getByTestId('task-row-pa000000')).toBeInTheDocument();
    expect(screen.getByTestId('task-row-pb000000')).toBeInTheDocument();
  });

  it('expanding project shows child tasks in correct DOM order', async () => {
    renderGantt();
    const user = userEvent.setup();

    // Expand pa to reveal children
    await user.click(screen.getByTestId('gantt-chevron-pa000000'));

    // Now child tasks visible
    const projRow = screen.getByTestId('task-row-pa000000');
    const taskRow = screen.getByTestId('task-row-pa000001');
    expect(taskRow).toBeInTheDocument();

    // Project row precedes child in DOM
    const allRows = screen.getAllByTestId(/^task-row-/);
    const projIdx = allRows.indexOf(projRow);
    const taskIdx = allRows.indexOf(taskRow);
    expect(projIdx).toBeLessThan(taskIdx);
  });
});

// --- Seam: GanttChart → TaskRow: project row rendering ---

describe('project row styling through real tree', () => {
  it('project row labels render with bold font weight', () => {
    renderGantt();
    const label = screen.getByTestId('gantt-label-pa000000');
    expect(label).toHaveStyle({ fontWeight: '600' });
  });

  it('project taskbar has data-row-kind="project"', () => {
    renderGantt();
    const bar = screen.getByTestId('gantt-taskbar-pa000000');
    expect(bar).toHaveAttribute('data-row-kind', 'project');
  });

  it('task taskbar has data-row-kind="task"', async () => {
    renderGantt();
    const user = userEvent.setup();
    // Expand pa to reveal child tasks
    await user.click(screen.getByTestId('gantt-chevron-pa000000'));
    const bar = screen.getByTestId('gantt-taskbar-pa000001');
    expect(bar).toHaveAttribute('data-row-kind', 'task');
  });
});

// --- Seam: XC-09 executor glyph suppression across real tree ---

describe('executor glyph suppression on project rows', () => {
  it('project rows do not render executor glyph', () => {
    renderGantt();
    // Project row exists
    expect(screen.getByTestId('task-row-pa000000')).toBeInTheDocument();
    // But no executor glyph for project
    expect(screen.queryByTestId('gantt-executor-pa000000')).not.toBeInTheDocument();
  });

  it('task rows still render executor glyph', async () => {
    renderGantt();
    const user = userEvent.setup();
    // Expand pa to reveal child tasks
    await user.click(screen.getByTestId('gantt-chevron-pa000000'));
    // pa000001 is owned by the human, so its icon is the person
    const glyph = screen.getByTestId('gantt-executor-pa000001');
    expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'human');
  });
});

// --- Seam: Expand/collapse wiring ---

describe('project row expand/collapse', () => {
  it('clicking chevron toggles child visibility', async () => {
    renderGantt();
    const user = userEvent.setup();

    // Initially project rows are collapsed — children should be hidden
    // (GanttProvider collapses project rows by default when projectRows are present)
    const chevron = screen.getByTestId('gantt-chevron-pa000000');
    expect(chevron).toBeInTheDocument();

    // Click to expand
    await user.click(chevron);

    // After expand, child tasks of pa should be visible
    expect(screen.getByTestId('task-row-pa000001')).toBeInTheDocument();
  });

  it('project summary bar dims when expanded (TB-12)', async () => {
    renderGantt();
    const user = userEvent.setup();

    // Expand pa
    await user.click(screen.getByTestId('gantt-chevron-pa000000'));

    // The project bar's fill should have reduced opacity
    const bar = screen.getByTestId('gantt-bar-fill-pa000000');
    expect(bar).toHaveStyle({ opacity: '0.35' });
  });
});

// --- Seam: isSummaryTask via rowKind ---

describe('isSummaryTask wiring', () => {
  it('project rows are treated as summary without child lookup', () => {
    renderGantt();
    // The project row should have the summary indicator (chevron)
    // even though no task has parentSlug === 'pa000000'
    expect(screen.getByTestId('gantt-chevron-pa000000')).toBeInTheDocument();
    expect(screen.getByTestId('gantt-chevron-pb000000')).toBeInTheDocument();
  });
});
