// canceled-status.test.tsx
// The contract's `cancelled` task status: tokens, filter default,
// label, and its group in the Tasks panel.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { statusColors, cancelled, cancelledDark, cancelledLight, tokenMap } from '../../src/tokens';
import { DashboardProvider, DEFAULT_FILTER_STATE, TASK_STATUSES } from '../../src/context/DashboardContext';
import { STATUS_LABELS } from '../../src/utils/statusLabels';
import { TaskPanel } from '../../src/components/TaskPanel';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

describe('cancelled status tokens', () => {
  it('statusColors maps cancelled to the cancelled token, which is in tokenMap', () => {
    expect(statusColors.cancelled).toBe(cancelled);
    expect(tokenMap['--cancelled']).toBe(cancelled);
  });

  it('cancelledDark and cancelledLight are exported and in tokenMap', () => {
    expect(tokenMap['--cancelled-dark']).toBe(cancelledDark);
    expect(tokenMap['--cancelled-light']).toBe(cancelledLight);
  });
});

describe('cancelled filter default and label', () => {
  it('DEFAULT_FILTER_STATE hides cancelled tasks', () => {
    expect(DEFAULT_FILTER_STATE.status).toHaveProperty('cancelled', false);
  });

  it('cancelled is one of the four statuses, labelled Canceled', () => {
    expect(TASK_STATUSES).toContain('cancelled');
    expect(STATUS_LABELS.cancelled).toBe('Canceled');
  });
});

describe('cancelled tasks in the Tasks panel', () => {
  it('a cancelled task is grouped under its own status, not dropped', () => {
    const data = makeDashboardData({
      projects: [makeProject({ id: 'p', name: 'P' })],
      tasks: [
        makeTask({ id: 'p-1', project: 'p', title: 'Kept', status: 'not_started' }),
        makeTask({ id: 'p-2', project: 'p', title: 'Dropped work', status: 'cancelled', start: null, finish: null, lateFinish: null }),
      ],
    });
    render(
      <DashboardProvider data={data}>
        <TaskPanel tasks={data.tasks} />
      </DashboardProvider>,
    );
    expect(screen.getByTestId('task-p-2')).toBeInTheDocument();
    expect(screen.getByTestId('task-p-1')).toBeInTheDocument();
  });
});
