// statusLabels.test.ts
// The display labels are keyed by the contract's four task statuses.
// The label for `cancelled` keeps the frontend's American spelling, 'Canceled'.
// Each negative check is paired with a positive control so it cannot pass vacuously.

import { describe, it, expect } from 'vitest';
import { STATUS_LABELS } from '../../src/utils/statusLabels';
import { TASK_STATUSES } from '../../src/context/DashboardContext';

describe('STATUS_LABELS', () => {
  it('has exactly one label per contract status', () => {
    expect(Object.keys(STATUS_LABELS).sort()).toEqual([...TASK_STATUSES].sort());
  });

  it('maps cancelled to the American label "Canceled"', () => {
    expect(STATUS_LABELS.cancelled).toBe('Canceled');
  });

  it('carries no label for blocked', () => {
    expect(STATUS_LABELS.in_progress).toBe('In Progress');
    expect(STATUS_LABELS.blocked).toBeUndefined();
  });
});
