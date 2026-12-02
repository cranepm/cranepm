// Shared test fixture factories that build contract objects
// (contract/dashboard-data.schema.json, via the generated types).
// Defaults are valid against the schema; tests/utils/contract-factories.test.ts checks it.
// When the contract changes, only the defaults here need updating.

import type { DashboardData, Task, Project } from '../../src/context/DashboardContext';

/** The data date the defaults are laid out around: Monday 16 November 2026, 09:00 New York. */
export const DEFAULT_DATA_DATE = '2026-11-16T14:00:00Z';

/** The data date's week, Monday to Monday at midnight in New York (contract: scheduleSpan). */
export const DEFAULT_SCHEDULE_SPAN = { start: '2026-11-16T05:00:00Z', end: '2026-11-23T05:00:00Z' } as const;

// --- Task defaults (all non-distinguishing fields) ---

type TaskRequiredFields = 'id' | 'project' | 'title';

const TASK_FIELD_DEFAULTS: Omit<Task, TaskRequiredFields> = {
  kind: 'task',
  parent: null,
  purpose: 'Purpose TBD',
  acceptanceCriteria: 'Acceptance criteria TBD',
  type: 'code',
  status: 'not_started',
  owner: 'human',
  attended: false,
  hours: 8,
  remainingHours: null,
  deadline: null,
  startNoEarlierThan: null,
  dependencies: [],
  start: '2026-11-16T14:00:00Z',
  finish: '2026-11-16T22:00:00Z',
  lateFinish: '2026-11-16T22:00:00Z',
  bindingDeadline: null,
  heldUpBy: null,
  critical: false,
  late: false,
  lateHours: null,
  slipped: false,
  baselineFinish: null,
  milestone: false,
  ready: false,
  percentComplete: 0,
  segments: [],
};

// --- Project defaults ---

type ProjectRequiredFields = 'id' | 'name';

const PROJECT_FIELD_DEFAULTS: Omit<Project, ProjectRequiredFields> = {
  goal: 'Goal TBD',
  category: 'research',
  parent: null,
  complete: false,
  start: '2026-11-16T14:00:00Z',
  finish: '2026-11-16T22:00:00Z',
  percentComplete: 0,
};

/**
 * Create a Task with defaults for every field but slug, projectId and title.
 * The slug is the task's id, eight characters of Crockford's base32.
 */
export function makeTask(base: Pick<Task, TaskRequiredFields> & Partial<Task>): Task {
  return { ...TASK_FIELD_DEFAULTS, ...base };
}

/** Create a Project with defaults for every field but id and name. */
export function makeProject(base: Pick<Project, ProjectRequiredFields> & Partial<Project>): Project {
  return { ...PROJECT_FIELD_DEFAULTS, ...base };
}

/** Create a data file: the data date, the human's display name (the fixture's, the human), no baseline, nothing today, the data date's week, no fixed blocks, no availability, and the given projects and tasks. */
export function makeDashboardData(base: Partial<DashboardData> = {}): DashboardData {
  return {
    dataDate: DEFAULT_DATA_DATE,
    humanName: 'Alex',
    baseline: null,
    projects: [],
    tasks: [],
    today: [],
    scheduleSpan: DEFAULT_SCHEDULE_SPAN,
    fixedBlocks: [],
    availability: [],
    ...base,
  };
}
