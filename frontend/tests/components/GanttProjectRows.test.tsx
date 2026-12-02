// GanttProjectRows.test.tsx: project summary rows in the Gantt.
// A project row is built from the contract's Project (its rollups: start, finish,
// percentComplete, complete) and highlighted when any task beneath it is critical
//. Decisions: CL-72, SC-05, TB-12, XC-09, GT-119.

import { describe, it, expect } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import GanttChart from '../../src/components/GanttChart';
import GanttTooltip from '../../src/components/gantt/GanttTooltip';
import { GanttContext, type GanttContextValue } from '../../src/components/gantt/GanttProvider';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import type { Task, Project } from '../../src/context/DashboardContext';
import { resolveToken } from '../test-utils/tokens';
import { makeTask, makeProject, makeDashboardData } from '../fixtures/factories';
import { zoomPxPerDay } from '../../src/utils/gantt-utils';

const ALPHA = makeProject({
  id: 'proj-a', name: 'Project Alpha', category: 'research',
  start: '2026-11-09T14:00:00Z', finish: '2026-11-20T22:00:00Z', percentComplete: 40,
});
const BETA = makeProject({
  id: 'proj-b', name: 'Project Beta', category: 'software',
  start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z',
});

const TASKS: Task[] = [
  makeTask({ id: 'proj-a-1', project: 'proj-a', title: 'Alpha first', status: 'in_progress', start: '2026-11-09T14:00:00Z', finish: '2026-11-13T22:00:00Z', lateFinish: '2026-11-13T22:00:00Z', critical: true, percentComplete: 60 }),
  makeTask({ id: 'proj-a-2', project: 'proj-a', title: 'Alpha second', start: '2026-11-16T14:00:00Z', finish: '2026-11-20T22:00:00Z', lateFinish: '2026-11-20T22:00:00Z', owner: 'agents' }),
  makeTask({ id: 'proj-b-1', project: 'proj-b', title: 'Beta first', start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z', lateFinish: '2026-11-20T22:00:00Z' }),
];

let dashboard: ReturnType<typeof useDashboardContext> | null = null;
function Capture({ children }: { children: React.ReactNode }) {
  dashboard = useDashboardContext();
  return <>{children}</>;
}

function renderChart(
  { projects = [ALPHA, BETA], tasks = TASKS, expanded = [] as string[], critical = false }:
  { projects?: Project[]; tasks?: Task[]; expanded?: string[]; critical?: boolean } = {},
) {
  const data = makeDashboardData({ projects, tasks });
  const result = render(
    <DashboardProvider data={data} initialZoomLevel="week">
      <Capture>
        <GanttChart />
      </Capture>
    </DashboardProvider>,
  );
  act(() => {
    dashboard!.setExpandedTaskSlugs(new Set(expanded));
    dashboard!.setFilterState({ ...dashboard!.filterState, show: { ...dashboard!.filterState.show, criticalPath: critical } });
  });
  return result;
}

describe('GanttProjectRows', () => {
  describe('project row rendering', () => {
    it('Renders one project row per project, labelled with its name', () => {
      renderChart();
      expect(screen.getByTestId('task-row-proj-a')).toBeInTheDocument();
      expect(screen.getByTestId('task-row-proj-b')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-label-proj-a')).toHaveTextContent('Project Alpha');
    });

    it('Project row label has no indentation (depth 0)', () => {
      renderChart();
      expect(screen.getByTestId('gantt-label-proj-a')).toHaveStyle({ paddingLeft: '8px' });
    });

    it('Project row label is bold and uses --text-secondary (CL-72)', () => {
      renderChart();
      const label = screen.getByTestId('gantt-label-proj-a');
      expect(label).toHaveStyle({ fontWeight: '600', color: resolveToken('--text-secondary') });
    });

    it('Project row shows a chevron for expand and collapse', () => {
      renderChart();
      expect(screen.getByTestId('gantt-chevron-proj-a')).toHaveStyle({ width: '16px' });
    });

    it('Project row is sticky 32px below the top, at z-index 1 (CL-72, SC-05)', () => {
      renderChart();
      expect(screen.getByTestId('task-row-proj-a')).toHaveStyle({ position: 'sticky', top: '32px', zIndex: '1' });
      expect(screen.getByTestId('gantt-label-proj-a')).toHaveStyle({ position: 'sticky', top: '32px' });
    });

    it('Project row uses --bg-row-alt and a 3px --border left border', () => {
      renderChart();
      const row = screen.getByTestId('task-row-proj-a');
      expect(row).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt'), borderLeftWidth: '3px', borderLeftColor: resolveToken('--border') });
      expect(screen.getByTestId('gantt-label-proj-a')).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
    });

    it('Project bar spans the project\'s rollup dates and carries no in-bar label', () => {
      renderChart();
      const bar = screen.getByTestId('gantt-taskbar-proj-a');
      expect(bar).toHaveAttribute('data-row-kind', 'project');
      // Week zoom places instants in New York time (R17): 9 November 09:00 to
      // 20 November 17:00 is 11 days and 8 hours.
      expect(parseFloat(bar.style.width)).toBeCloseTo(zoomPxPerDay('week', 0, '2026-11-16') * (11 + 8 / 24), 6);
      expect(screen.queryByTestId('gantt-taskbar-label-proj-a')).not.toBeInTheDocument();
    });

    it('Project bar is coloured by its rollups (in progress once work is done)', () => {
      renderChart();
      expect(screen.getByTestId('gantt-taskbar-proj-a')).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
      expect(screen.getByTestId('gantt-taskbar-proj-b')).toHaveStyle({ backgroundColor: resolveToken('--not-started') });
    });
  });

  describe('expand and collapse', () => {
    it('A collapsed project row hides its tasks', () => {
      renderChart();
      expect(screen.queryByTestId('task-row-proj-a-1')).not.toBeInTheDocument();
    });

    it('An expanded project row shows its tasks after it', () => {
      renderChart({ expanded: ['proj-a'] });
      const order = screen.getAllByTestId(/^task-row-/).map(r => r.getAttribute('data-testid'));
      expect(order).toEqual(['task-row-proj-a', 'task-row-proj-a-1', 'task-row-proj-a-2', 'task-row-proj-b']);
    });

    it('Clicking the chevron expands the project', async () => {
      const user = userEvent.setup();
      renderChart();
      await user.click(screen.getByTestId('gantt-chevron-proj-a'));
      expect(screen.getByTestId('task-row-proj-a-1')).toBeInTheDocument();
    });

    it('An expanded project bar dims to 0.35 opacity (TB-12)', () => {
      renderChart({ expanded: ['proj-a'] });
      expect(screen.getByTestId('gantt-bar-fill-proj-a')).toHaveStyle({ opacity: '0.35' });
    });
  });

  describe('sections: a project row pins only within its own section', () => {
    // The ids of the rows a section holds, in order: its project's row, then its visible tasks.
    const held = (section: HTMLElement, prefix: 'task-row-' | 'gantt-label-') =>
      Array.from(section.querySelectorAll(`[data-testid^="${prefix}"]`)).map(el => el.getAttribute('data-testid')!.slice(prefix.length));

    it('Each project\'s section holds its row and its visible tasks, in both columns alike', () => {
      renderChart({ expanded: ['proj-a'] });
      for (const column of ['chart', 'label'] as const) {
        const prefix = column === 'chart' ? 'task-row-' : 'gantt-label-';
        expect(held(screen.getByTestId(`gantt-section-${column}-proj-a`), prefix)).toEqual(['proj-a', 'proj-a-1', 'proj-a-2']);
        // A collapsed project's section holds only its row, so the row scrolls off like any row.
        expect(held(screen.getByTestId(`gantt-section-${column}-proj-b`), prefix)).toEqual(['proj-b']);
      }
    });

    it('A task whose project has no row sits outside every section', () => {
      const orphan = makeTask({ id: 'proj-x-1', project: 'proj-x', title: 'Orphan task' });
      renderChart({ projects: [ALPHA], tasks: [...TASKS, orphan], expanded: ['proj-a'] });
      expect(screen.getByTestId('task-row-proj-x-1').closest('[data-testid^="gantt-section-"]')).toBeNull();
      expect(screen.getByTestId('gantt-label-proj-x-1').closest('[data-testid^="gantt-section-"]')).toBeNull();
    });
  });

  describe('owner glyph exclusion (XC-09)', () => {
    it('Project rows show no owner glyph; task rows do', () => {
      renderChart({ expanded: ['proj-a'] });
      expect(screen.queryByTestId('gantt-executor-proj-a')).not.toBeInTheDocument();
      expect(screen.getByTestId('gantt-executor-proj-a-2').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
    });
  });

  describe('critical highlighting (display)', () => {
    it('A project row is outlined critical when any of its tasks is critical', () => {
      renderChart({ critical: true });
      expect(screen.getByTestId('gantt-taskbar-proj-a')).toHaveAttribute('data-critical', 'true');
      expect(screen.getByTestId('gantt-taskbar-proj-b')).not.toHaveAttribute('data-critical');
    });

    it('No critical outline when the critical path is hidden', () => {
      renderChart({ critical: false });
      expect(screen.getByTestId('gantt-taskbar-proj-a')).not.toHaveAttribute('data-critical');
    });
  });

  describe('edge cases', () => {
    it('No projects renders no project rows', () => {
      renderChart({ projects: [], tasks: [] });
      expect(screen.queryAllByTestId(/^task-row-/)).toHaveLength(0);
    });

    it('A project with no scheduled task has a row but no bar', () => {
      const empty = makeProject({ id: 'proj-z', name: 'Empty project', start: null, finish: null });
      renderChart({ projects: [empty], tasks: [] });
      expect(screen.getByTestId('task-row-proj-z')).toBeInTheDocument();
      expect(screen.queryByTestId('gantt-taskbar-proj-z')).not.toBeInTheDocument();
    });

    it('A task whose project is not in the file still renders, after the project rows', () => {
      const orphan = makeTask({ id: 'proj-x-1', project: 'proj-x', title: 'Orphan task' });
      renderChart({ projects: [ALPHA], tasks: [...TASKS, orphan] });
      const order = screen.getAllByTestId(/^task-row-/).map(r => r.getAttribute('data-testid'));
      expect(order).toEqual(['task-row-proj-a', 'task-row-proj-b-1', 'task-row-proj-x-1']);
    });
  });

  describe('project tooltip content', () => {
    function renderTooltip(data: Record<string, unknown>) {
      const ctx = { tooltipVisible: true, tooltipData: data, tasks: [] } as unknown as GanttContextValue;
      return render(
        <DashboardProvider data={makeDashboardData({ projects: [ALPHA] })}>
          <GanttContext.Provider value={ctx}>
            <GanttTooltip />
          </GanttContext.Provider>
        </DashboardProvider>,
      );
    }

    it('Shows the project name as title', () => {
      renderTooltip({ type: 'project', project: { id: 'proj-a', name: 'Project Alpha' }, statusBreakdown: {}, showCriticalPath: false });
      expect(screen.getByTestId('tooltip-title')).toHaveTextContent('Project Alpha');
    });

    it('Shows the per-status task counts in their status colours (GT-119)', () => {
      renderTooltip({
        type: 'project', project: { id: 'proj-a', name: 'Project Alpha' },
        statusBreakdown: { done: 3, in_progress: 5, not_started: 4 }, showCriticalPath: false,
      });
      expect(screen.getByTestId('status-line-done')).toHaveTextContent('3 done');
      expect(screen.getByTestId('status-line-done')).toHaveStyle({ color: resolveToken('--done') });
      expect(screen.getByTestId('status-line-in-progress')).toHaveStyle({ color: resolveToken('--in-progress') });
      expect(screen.getByTestId('status-line-not-started')).toHaveTextContent('4 not started');
      expect(screen.getByTestId('status-line-not-started')).toHaveStyle({ color: resolveToken('--not-started') });
    });

    it('Shows the date range and the critical-path share only when given and toggled on', () => {
      renderTooltip({
        type: 'project', project: { id: 'proj-a', name: 'Project Alpha' }, dateRange: 'Nov 9 – Nov 20',
        statusBreakdown: {}, showCriticalPath: true, criticalPathPercent: 40,
      });
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Nov 9 – Nov 20');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('40% on critical path');
    });

    it('Omits the critical-path share when the toggle is off', () => {
      renderTooltip({
        type: 'project', project: { id: 'proj-a', name: 'Project Alpha' },
        statusBreakdown: {}, showCriticalPath: false, criticalPathPercent: 40,
      });
      expect(screen.getByTestId('gantt-tooltip')).not.toHaveTextContent('critical path');
    });
  });
});

// --- Projects nested as the project tree does (task t4sk0010) ---
// Made-up ids: the root holds two projects, and the first holds a sub-project. Every project but
// the root has one parent (docs/SPEC.md section 3, Parents).
describe('nested project rows', () => {
  const ROOT = makeProject({ id: 'r0000000', name: 'Root work' });
  const PAPER = makeProject({ id: 'a0000000', name: 'Paper', parent: 'r0000000' });
  const TOOL = makeProject({ id: 'b0000000', name: 'Tool', parent: 'r0000000' });
  const DATA = makeProject({ id: 's0000000', name: 'Paper data', parent: 'a0000000' });
  const NESTED_TASKS: Task[] = [
    makeTask({ id: 'a0000001', project: 'a0000000', title: 'Write the paper' }),
    makeTask({ id: 'b0000001', project: 'b0000000', title: 'Build the tool' }),
    makeTask({ id: 's0000001', project: 's0000000', title: 'Reduce the data', critical: true }),
  ];
  const renderNested = () => {
    renderChart({ projects: [ROOT, PAPER, TOOL, DATA], tasks: NESTED_TASKS,
      expanded: ['r0000000', 'a0000000', 'b0000000', 's0000000'], critical: true });
  };
  const rowOrder = () => Array.from(document.querySelectorAll('[data-testid^="gantt-label-"]'))
    .map(el => el.getAttribute('data-testid')!.slice('gantt-label-'.length))
    .filter(id => id !== 'resize-handle');

  it('lists the root first, then each project under its parent', () => {
    renderNested();
    expect(rowOrder()).toEqual(['r0000000', 'a0000000', 'a0000001', 's0000000', 's0000001', 'b0000000', 'b0000001']);
  });

  it('puts each sub-project\'s section inside its parent\'s, in the label column and the chart alike', () => {
    renderNested();
    for (const column of ['label', 'chart']) {
      const root = screen.getByTestId(`gantt-section-${column}-r0000000`);
      const paper = screen.getByTestId(`gantt-section-${column}-a0000000`);
      expect(root.contains(paper)).toBe(true);
      expect(paper.contains(screen.getByTestId(`gantt-section-${column}-s0000000`))).toBe(true);
      // No section adds a stacking context, so each head's layer is set against the arrows (layers.ts).
      expect(paper.style.position).toBe('');
      expect(paper.style.zIndex).toBe('');
      expect(root.style.position).toBe('');
    }
  });

  it('pins each nested head one row below the head holding it, and indents its label and its tasks one level', () => {
    renderNested();
    const top = (id: string) => parseFloat(screen.getByTestId(`gantt-label-${id}`).style.top);
    expect(top('a0000000') - top('r0000000')).toBe(48);
    expect(top('s0000000') - top('a0000000')).toBe(48);
    const indent = (id: string) => parseFloat(screen.getByTestId(`gantt-label-${id}`).style.paddingLeft);
    expect(indent('a0000000') - indent('r0000000')).toBe(12);
    expect(indent('a0000001') - indent('a0000000')).toBe(12);
  });

  it('shows each project once, inside its parent\'s section and no other project\'s', async () => {
    // Made-up ids: the tool also holds a group, and a project for the tool's manual sits under it.
    const GROUP = makeTask({ id: 'g0000000', project: 'b0000000', title: 'Release', kind: 'group' });
    const MANUAL = makeProject({ id: 'm0000000', name: 'Tool manual', parent: 'g0000000' });
    const projects = [ROOT, PAPER, TOOL, DATA, MANUAL];
    renderChart({ projects,
      tasks: [...NESTED_TASKS, GROUP, makeTask({ id: 'm0000001', project: 'm0000000', title: 'Write the manual' })],
      expanded: ['r0000000', 'a0000000', 'b0000000', 'g0000000', 's0000000', 'm0000000'] });
    const rows = rowOrder();
    for (const p of projects) expect(rows.filter(id => id === p.id)).toHaveLength(1);
    expect(rows.filter(id => id.includes('@'))).toEqual([]);
    const inside = (outer: string, inner: string) => screen.getByTestId(`gantt-section-label-${outer}`)
      .contains(screen.getByTestId(`gantt-label-${inner}`));
    expect(inside('a0000000', 's0000000')).toBe(true);
    expect(inside('b0000000', 's0000000')).toBe(false);
    expect(inside('b0000000', 'm0000000')).toBe(true);
    expect(inside('a0000000', 'm0000000')).toBe(false);
  });

  it('highlights every project above a critical task, and no other', () => {
    renderNested();
    for (const id of ['r0000000', 'a0000000', 's0000000']) {
      expect(screen.getByTestId(`gantt-taskbar-${id}`)).toHaveAttribute('data-critical', 'true');
    }
    expect(screen.getByTestId('gantt-taskbar-b0000000')).not.toHaveAttribute('data-critical');
  });

  it('opens the projects that hold sub-projects at the start, so the tree shows first', () => {
    render(
      <DashboardProvider data={makeDashboardData({ projects: [ROOT, PAPER, TOOL, DATA], tasks: NESTED_TASKS })}>
        <GanttChart />
      </DashboardProvider>,
    );
    // The tool holds no sub-project, so it starts closed.
    expect(rowOrder()).toEqual(['r0000000', 'a0000000', 'a0000001', 's0000000', 'b0000000']);
  });

  it('draws a dependency out of a folded sub-project from the row that folds it', async () => {
    // Made-up dependency: the tool's task waits on the paper data's task.
    const waits = NESTED_TASKS.map(t => t.id === 'b0000001'
      ? { ...t, dependencies: [{ predecessor: 's0000001', lagHours: 0 }] } : t);
    renderChart({ projects: [ROOT, PAPER, TOOL, DATA], tasks: waits,
      expanded: ['r0000000', 'a0000000', 'b0000000', 's0000000'] });
    expect(screen.getByTestId('arrow-s0000001->b0000001')).toBeInTheDocument();
    await userEvent.click(screen.getByTestId('gantt-chevron-a0000000'));
    // The paper is closed, so its sub-project's task is drawn at the paper's row, promoted.
    expect(screen.getByTestId('arrow-a0000000->b0000001')).toHaveAttribute('data-promoted');
  });

  it('folds the sub-projects with their parent', async () => {
    renderNested();
    await userEvent.click(screen.getByTestId('gantt-chevron-a0000000'));
    expect(rowOrder()).toEqual(['r0000000', 'a0000000', 'b0000000', 'b0000001']);
  });
});
