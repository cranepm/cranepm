// Storybook decorator: wraps a story in the dashboard context.
// Default data is the hand-worked contract fixture (contract/fixtures/minimal.json), which
// the contract checks validate against the schema: one home for story data.
// A story that needs another state builds contract objects with the test factories
// (tests/fixtures/factories.ts) and passes them as overrides.

import type { Decorator } from '@storybook/react-vite';
import { DashboardProvider } from '../context/DashboardContext';
import type { DashboardData, Task, Project } from '../context/DashboardContext';
import { textPrimary } from '../tokens';
import minimalFixture from '../../../contract/fixtures/minimal.json';

/** The contract fixture: two projects, fourteen tasks, one dependency between the projects. */
export const defaultMockData = minimalFixture as DashboardData;

export const mockProjects: Project[] = defaultMockData.projects;
export const mockTasks: Task[] = defaultMockData.tasks;

export function DashboardDecorator(
  overrides?: Partial<DashboardData>,
  providerProps?: { initialZoomLevel?: string },
): Decorator {
  const data: DashboardData = { ...defaultMockData, ...overrides };

  return (Story) => (
    <DashboardProvider data={data} initialZoomLevel={providerProps?.initialZoomLevel}>
      <div style={{ padding: '16px', backgroundColor: '#151515', color: textPrimary, minHeight: '100vh' }}>
        <Story />
      </div>
    </DashboardProvider>
  );
}
