// Single source of truth for task-status display labels.
// Keys are the contract's four task statuses.
// The label for `cancelled` keeps the frontend's American spelling, 'Canceled'.
// Guarded by tests/utils/statusLabels.test.ts.

export const STATUS_LABELS: Record<string, string> = {
  in_progress: 'In Progress',
  not_started: 'Not Started',
  done: 'Done',
  cancelled: 'Canceled',
};
