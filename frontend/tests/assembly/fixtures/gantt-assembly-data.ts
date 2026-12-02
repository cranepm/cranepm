import type { DashboardData, Task, Project } from '../../../src/context/DashboardContext';
import { makeTask, makeProject, makeDashboardData } from '../../fixtures/factories';

// Assembly test fixture for GanttChart compositor wiring (S-32..S-38).
// Two projects, six tasks covering: a summary parent with two children joined
// by a dependency, a milestone, a critical task, a task with float, and a
// dependency across the two projects. Instants are UTC; 14:00Z to 22:00Z is
// 09:00 to 17:00 in New York.

export const projects: Project[] = [
  makeProject({
    id: 'pa000000',
    name: 'Project Alpha',
    goal: 'Show the alpha analysis to the group.',
    category: 'research',
    start: '2026-01-12T14:00:00Z',
    finish: '2026-01-23T22:00:00Z',
    percentComplete: 40,
  }),
  makeProject({
    id: 'pb000000',
    name: 'Project Beta',
    goal: 'Keep the beta service running.',
    category: 'admin',
    start: '2026-01-20T14:00:00Z',
    finish: '2026-01-28T22:00:00Z',
    percentComplete: 10,
  }),
];

export const tasks: Task[] = [
  // --- Project Alpha: summary parent with two children, plus a milestone ---
  makeTask({
    id: 'pa000001',
    project: 'pa000000',
    title: 'Alpha summary task',
    purpose: 'Group the alpha analysis work.',
    status: 'in_progress',
    type: 'analysis',
    hours: 64,
    start: '2026-01-15T14:00:00Z',
    finish: '2026-01-23T22:00:00Z',
    lateFinish: '2026-01-23T22:00:00Z',
    critical: true,
    percentComplete: 40,
  }),
  makeTask({
    id: 'pa000002',
    project: 'pa000000',
    parent: 'pa000001',
    title: 'Alpha child one',
    purpose: 'Write the code for the alpha analysis.',
    status: 'in_progress',
    type: 'code',
    owner: 'agents',
    hours: 40,
    remainingHours: 16,
    start: '2026-01-15T14:00:00Z',
    finish: '2026-01-20T22:00:00Z',
    lateFinish: '2026-01-20T22:00:00Z',
    critical: true,
    percentComplete: 60,
  }),
  makeTask({
    id: 'pa000003',
    project: 'pa000000',
    parent: 'pa000001',
    title: 'Alpha child two',
    purpose: 'Review the alpha results.',
    type: 'review',
    hours: 24,
    dependencies: [{ predecessor: 'pa000002', lagHours: 0 }],
    start: '2026-01-21T14:00:00Z',
    finish: '2026-01-23T22:00:00Z',
    lateFinish: '2026-01-23T22:00:00Z',
    critical: true,
  }),
  makeTask({
    id: 'pa000004',
    project: 'pa000000',
    title: 'Alpha kickoff',
    purpose: 'Mark the start of the alpha work.',
    status: 'done',
    type: 'meeting',
    hours: 0,
    milestone: true,
    start: '2026-01-12T22:00:00Z',
    finish: '2026-01-12T22:00:00Z',
    lateFinish: null,
    percentComplete: 100,
  }),
  // --- Project Beta ---
  makeTask({
    id: 'pb000001',
    project: 'pb000000',
    title: 'Beta primary task',
    purpose: 'Migrate the beta service.',
    status: 'in_progress',
    type: 'code',
    hours: 56,
    remainingHours: 48,
    start: '2026-01-20T14:00:00Z',
    finish: '2026-01-28T22:00:00Z',
    lateFinish: '2026-01-28T22:00:00Z',
    critical: true,
    percentComplete: 14,
  }),
  makeTask({
    id: 'pb000002',
    project: 'pb000000',
    title: 'Beta secondary task',
    purpose: 'Document the beta migration.',
    type: 'documentation',
    owner: 'agents',
    hours: 8,
    dependencies: [{ predecessor: 'pa000003', lagHours: 0 }],
    start: '2026-01-26T14:00:00Z',
    finish: '2026-01-26T22:00:00Z',
    lateFinish: '2026-01-28T22:00:00Z',
  }),
];

export const fixtureData: DashboardData = makeDashboardData({
  dataDate: '2026-01-15T14:00:00Z',
  projects,
  tasks,
});
