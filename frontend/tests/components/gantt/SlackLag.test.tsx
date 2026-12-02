// SlackLag.test.tsx: lag gaps in the Gantt compositor (finish-to-start only).
// Lag is drawn after the predecessor's finish and labelled in hours, as the file carries it (T2).
// 

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import GanttChart from '../../../src/components/GanttChart';
import { DashboardProvider, useDashboardContext } from '../../../src/context/DashboardContext';
import type { Task } from '../../../src/context/DashboardContext';
import { resolveToken } from '../../test-utils/tokens';
import { makeTask, makeProject, makeDashboardData } from '../../fixtures/factories';
import { zoomPxPerDay } from '../../../src/utils/gantt-utils';

const PROJECT = makeProject({ id: 'proj', name: 'Lag demo', start: '2026-11-09T14:00:00Z', finish: '2026-11-20T22:00:00Z' });

function taskA(overrides: Partial<Task> = {}): Task {
  return makeTask({
    id: 'proj-a', project: 'proj', title: 'Predecessor', status: 'in_progress', hours: 24,
    start: '2026-11-09T14:00:00Z', finish: '2026-11-11T22:00:00Z', lateFinish: '2026-11-11T22:00:00Z',
    percentComplete: 50,
    ...overrides,
  });
}

function taskB(lagHours: number, overrides: Partial<Task> = {}): Task {
  return makeTask({
    id: 'proj-b', project: 'proj', title: 'Successor', hours: 16,
    dependencies: [{ predecessor: 'proj-a', lagHours }],
    start: '2026-11-13T14:00:00Z', finish: '2026-11-16T22:00:00Z', lateFinish: '2026-11-18T22:00:00Z',
    ...overrides,
  });
}

function ExpandAll({ children }: { children: React.ReactNode }) {
  const { setExpandedTaskSlugs, expandedTaskSlugs, setFilterState, filterState } = useDashboardContext();
  React.useEffect(() => {
    if (!expandedTaskSlugs.has('proj')) setExpandedTaskSlugs(new Set(['proj']));
  }, [expandedTaskSlugs, setExpandedTaskSlugs]);
  React.useEffect(() => {
    if (filterState.show.slack) setFilterState({ ...filterState, show: { ...filterState.show, slack: false } });
  }, [filterState, setFilterState]);
  return <>{children}</>;
}

function renderChart(tasks: Task[], zoom = 'week') {
  const data = makeDashboardData({ projects: [PROJECT], tasks });
  return render(
    <DashboardProvider data={data} initialZoomLevel={zoom}>
      <ExpandAll>
        <GanttChart />
      </ExpandAll>
    </DashboardProvider>,
  );
}

const GAP = 'lag-gap-proj-a->proj-b';
const LABEL = 'lag-label-proj-a->proj-b';

describe('SlackLag: lag gaps', () => {
  describe('lag gap rendering', () => {
    // Decisions: [LG-01, LG-02, T2]
    it('Renders a lag gap with its label in hours for a dependency with positive lag', () => {
      renderChart([taskA(), taskB(16)]);
      expect(screen.getByTestId(GAP)).toBeInTheDocument();
      expect(screen.getByTestId(LABEL).textContent).toBe('+16h');
    });

    // Decisions: [LG-15]
    it('Lag gap contains an SVG with a 6x6 diagonal hatching pattern', () => {
      renderChart([taskA(), taskB(16)]);
      const pattern = screen.getByTestId(GAP).querySelector('pattern');
      expect(pattern).toBeInTheDocument();
      expect(pattern).toHaveAttribute('width', '6');
      expect(pattern).toHaveAttribute('height', '6');
    });

    // Decisions: [LG-11]
    it('Lag gap is 14px tall, subordinate to the 24px task bar', () => {
      renderChart([taskA(), taskB(16)]);
      expect(screen.getByTestId(GAP)).toHaveStyle({ height: '14px' });
      expect(screen.getByTestId(LABEL)).toHaveStyle({ fontWeight: '700' });
    });

    // Decisions: [LG-08] 8 working hours to a day: 16 h of lag is two days wide
    it('Lag gap starts at the predecessor bar\'s right edge and is 8 working hours to a day wide', () => {
      renderChart([taskA(), taskB(16)]);
      const bar = screen.getByTestId('gantt-taskbar-proj-a');
      const left = parseFloat(bar.style.left) + parseFloat(bar.style.width);
      const gap = screen.getByTestId(GAP);
      expect(parseFloat(gap.style.left)).toBeCloseTo(left, 6);
      expect(parseFloat(gap.style.width)).toBeCloseTo(2 * zoomPxPerDay('week', 0, '2026-11-16'), 6);
    });

    // Decisions: [LG-13]
    it('Lag gap uses --arrow-non-critical for its outline', () => {
      renderChart([taskA(), taskB(16)]);
      expect(screen.getByTestId(GAP)).toHaveStyle({ borderColor: resolveToken('--arrow-non-critical') });
    });

    // Decisions: [LG-14]
    it('Lag gap keeps --arrow-non-critical when both ends are critical', () => {
      renderChart([taskA({ critical: true }), taskB(16, { critical: true })]);
      expect(screen.getByTestId(GAP)).toHaveStyle({ borderColor: resolveToken('--arrow-non-critical') });
    });

    // Decisions: [LG-21]
    it('No lag gap when the dependency has zero lag', () => {
      renderChart([taskA(), taskB(0)]);
      expect(screen.getByTestId('gantt-taskbar-proj-b')).toBeInTheDocument();
      expect(screen.queryByTestId(GAP)).not.toBeInTheDocument();
    });

    // Quarter zoom: 2 h of lag is a box a few px wide, too narrow for "+2h".
    it('Draws the whole label above a box too narrow to hold it', () => {
      renderChart([taskA(), taskB(2)], 'quarter');
      const label = screen.getByTestId(LABEL);
      expect(label.textContent).toBe('+2h');
      expect(label).toHaveAttribute('data-placement', 'above');
      // Outside the box, whose overflow is hidden, so nothing clips it.
      expect(screen.getByTestId(GAP)).not.toContainElement(label);
    });

    it('Keeps the label inside a box wide enough to hold it', () => {
      renderChart([taskA(), taskB(16)]);
      const label = screen.getByTestId(LABEL);
      expect(label).toHaveAttribute('data-placement', 'inside');
      expect(screen.getByTestId(GAP)).toContainElement(label);
    });

    it('Shows fractional lag hours as the file carries them', () => {
      renderChart([taskA(), taskB(2.5)]);
      expect(screen.getByTestId(LABEL).textContent).toBe('+2.5h');
    });

    it('No lag gap when the predecessor is cancelled (not in the Gantt, T3)', () => {
      renderChart([taskA({ status: 'cancelled', start: null, finish: null, lateFinish: null }), taskB(16)]);
      expect(screen.queryByTestId(GAP)).not.toBeInTheDocument();
    });
  });

  describe('interaction and visibility', () => {
    // Decisions: [LG-09, SS-03]
    it('Clicking a lag gap selects the source task; the chain keeps both endpoints undimmed', async () => {
      const user = userEvent.setup();
      renderChart([taskA(), taskB(16)]);
      await user.click(screen.getByTestId(GAP));
      expect(screen.getByTestId('gantt-taskbar-proj-a')).toHaveAttribute('data-selected', 'true');
      expect(screen.getByTestId('gantt-taskbar-proj-b')).toHaveStyle({ opacity: '1' });
    });

    // Decisions: [SL-13]
    it('Lag gaps stay visible when the slack toggle is off', () => {
      renderChart([taskA(), taskB(16)]);
      expect(screen.getByTestId(GAP)).toBeInTheDocument();
      expect(screen.queryByTestId('gantt-slack-proj-b')).not.toBeInTheDocument();
    });

    // Decisions: [LG-20]
    it('Hovering a lag gap shows a 2px --selection border', async () => {
      const user = userEvent.setup();
      renderChart([taskA(), taskB(16)]);
      await user.hover(screen.getByTestId(GAP));
      expect(screen.getByTestId(GAP)).toHaveStyle({ borderColor: resolveToken('--selection'), borderWidth: '2px' });
    });
  });
});
