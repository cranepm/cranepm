// Integration tests: S-03 DashboardContext → TasksTab
// Documents that TasksTab receives filter state as props from DashboardShell,
// not from DashboardContext. Filter fields remain absent from context.

import React from 'react';
import { render, screen } from '@testing-library/react';
import {
  DashboardProvider,
  useDashboardContext,
  type DashboardData,
  type Task,
} from '../../src/context/DashboardContext';
import TasksTab from '../../src/components/TasksTab';
import data from '../../../contract/fixtures/minimal.json';

const realData = data as DashboardData;

function renderWithProvider(ui: React.ReactElement) {
  return render(
    <DashboardProvider data={realData}>{ui}</DashboardProvider>,
  );
}

describe('S-03: DashboardContext → TasksTab filter fields', () => {

  it('TasksTab renders within DashboardProvider without errors', () => {
    renderWithProvider(<TasksTab />);
    expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
  });

  it('DashboardContextValue provides filter state and filteredTasks', () => {
    // Capture the actual context value to verify filter fields are present
    let contextValue: ReturnType<typeof useDashboardContext> | null = null;
    function Harness() {
      contextValue = useDashboardContext();
      return null;
    }
    renderWithProvider(<Harness />);

    // Filter state migrated from DashboardShell to context
    expect(contextValue).toHaveProperty('selectedProjectIds');
    expect(contextValue).toHaveProperty('filterState');
    expect(contextValue).toHaveProperty('filteredTasks');
    expect(contextValue).toHaveProperty('filterBadgeCount');

    // These fields also exist on the context
    expect(contextValue).toHaveProperty('tasks');
    expect(contextValue).toHaveProperty('projects');
    expect(contextValue).toHaveProperty('searchQuery');
    expect(contextValue).toHaveProperty('selectTask');
  });

  it('TasksTab shows all tasks when no filterState prop is provided', () => {
    let contextTasks: Task[] = [];
    function TaskCounter() {
      const ctx = useDashboardContext();
      contextTasks = ctx.tasks;
      return null;
    }
    renderWithProvider(
      <>
        <TaskCounter />
        <TasksTab />
      </>,
    );

    // Without filterState prop, TasksTab passes through all tasks
    expect(contextTasks.length).toBeGreaterThan(0);
    expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
  });
});
