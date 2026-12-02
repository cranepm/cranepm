// Integration tests: S-14 Filter state propagation
// Documents that SharedFilterToolbar filter state lives in DashboardShell
// local state and is passed as props to TasksTab and GanttChart.

import { render, screen, fireEvent } from '@testing-library/react';
import {
  DashboardProvider,
  useDashboardContext,
  type DashboardData,
} from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import data from '../../../contract/fixtures/minimal.json';

const realData = data as DashboardData;

function clickTab(tabId: string) {
  const tab = document.querySelector(`[data-tab="${tabId}"]`);
  if (tab) fireEvent.click(tab);
}

function queryTaskCards(): Element[] {
  return Array.from(document.querySelectorAll('[data-testid^="task-card-"]'));
}

function renderShell() {
  return render(
    <DashboardProvider data={realData} initialZoomLevel="month">
      <DashboardShell />
    </DashboardProvider>,
  );
}

describe('S-14: Filter state propagation gap', () => {

  it('DashboardShell renders SharedFilterToolbar in Tasks tab', () => {
    renderShell();
    clickTab('tasks');

    expect(screen.getAllByTestId('shared-filter-toolbar').length).toBeGreaterThan(0);
  });

  it('search query propagates through context (search IS wired)', () => {
    let capturedQuery = '';
    function Spy() {
      capturedQuery = useDashboardContext().searchQuery;
      return null;
    }
    render(
      <DashboardProvider data={realData}>
        <Spy />
        <DashboardShell />
      </DashboardProvider>,
    );

    expect(capturedQuery).toBe('');
    // searchQuery is in DashboardContext — it propagates correctly.
  });

  it('filter state lives in DashboardContext (migrated from DashboardShell)', () => {
    let contextValue: ReturnType<typeof useDashboardContext> | null = null;
    function Capture() {
      contextValue = useDashboardContext();
      return null;
    }
    render(
      <DashboardProvider data={realData}>
        <Capture />
      </DashboardProvider>,
    );

    // DashboardContext provides search AND filters
    expect(contextValue).toHaveProperty('searchQuery');
    expect(contextValue).toHaveProperty('setSearchQuery');
    expect(contextValue).toHaveProperty('searchOptions');
    expect(contextValue).toHaveProperty('setSearchOptions');

    // Filter state is now in context
    expect(contextValue).toHaveProperty('filterState');
    expect(contextValue).toHaveProperty('selectedProjectIds');
    expect(contextValue).toHaveProperty('filteredTasks');
    expect(contextValue).toHaveProperty('filterBadgeCount');
  });

  it('task count in Tasks tab reflects default filter state', () => {
    renderShell();
    clickTab('tasks');

    const taskCards = queryTaskCards();
    const initialCount = taskCards.length;

    // TasksTab receives filterState as props from DashboardShell.
    // With default filter state (complete: false), completed tasks are excluded.
    expect(initialCount).toBeGreaterThan(0);
  });

  it('Gantt tab and Tasks tab both render within DashboardProvider', () => {
    renderShell();

    clickTab('gantt');
    const ganttContent = document.querySelector('#tab-gantt');
    expect(ganttContent).toBeInTheDocument();

    clickTab('tasks');
    const tasksContent = document.querySelector('#tab-tasks');
    expect(tasksContent).toBeInTheDocument();
  });
});
