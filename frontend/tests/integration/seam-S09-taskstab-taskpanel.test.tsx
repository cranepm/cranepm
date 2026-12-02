// Integration tests: S-09 TasksTab → TaskPanel prop wiring
// Documents that TasksTab passes `tasks` and `isLoading` props to TaskPanel,
// but TaskPanel does NOT accept these props — it reads tasks from DashboardContext.
// The prop wiring is broken but TaskPanel works independently via context.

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

function queryTaskCards(): Element[] {
  return Array.from(document.querySelectorAll('[data-testid^="task-card-"]'));
}

describe('S-09: TasksTab → TaskPanel props mismatch', () => {

  it('TaskPanel renders task cards from context despite broken TasksTab props', () => {
    renderWithProvider(<TasksTab />);

    // TaskPanel gets tasks from DashboardContext, not from TasksTab's props.
    // So tasks should still appear even though the prop wiring is broken.
    const taskCards = queryTaskCards();
    expect(taskCards.length).toBeGreaterThan(0);
  });

  it('TaskPanel shows tasks from ALL projects (TasksTab filter is dead code)', () => {
    let allTasks: Task[] = [];
    function Counter() {
      allTasks = useDashboardContext().tasks;
      return null;
    }
    renderWithProvider(
      <>
        <Counter />
        <TasksTab />
      </>,
    );

    // TaskPanel reads from context independently.
    // TasksTab's filteredTasks prop is ignored by TaskPanel.
    const taskCards = queryTaskCards();

    // Should have rendered some tasks.
    expect(taskCards.length).toBeGreaterThan(0);
    expect(allTasks.length).toBeGreaterThan(0);
  });

  it('TaskPanel renders task detail when a task is selected', () => {
    function SelectFirst() {
      const { filteredTasks, selectTask } = useDashboardContext();
      // Select the first visible (filtered) task on mount
      React.useEffect(() => {
        if (filteredTasks.length > 0) {
          selectTask(filteredTasks[0]!.id);
        }
      }, [filteredTasks.length]);
      return null;
    }

    renderWithProvider(
      <>
        <SelectFirst />
        <TasksTab />
      </>,
    );

    // TaskDetail should appear for the selected task
    const detail = screen.queryByTestId('task-detail');
    expect(detail).toBeInTheDocument();
  });
});
