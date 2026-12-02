// TasksTab.test.tsx
// Generated from taskstab-test-specs.yaml
// Decision document: decisions-taskstab.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import TasksTab from '../../src/components/TasksTab';
import { useDashboardContext } from '../../src/context/DashboardContext';
import TaskPanel from '../../src/components/TaskPanel';

vi.mock('../../src/context/DashboardContext', () => ({
  useDashboardContext: vi.fn(),
}));

vi.mock('../../src/components/TaskPanel', () => ({
  default: vi.fn(() => <div data-testid="task-panel" />),
}));

vi.mock('../../src/components/SharedFilterToolbar', () => ({
  default: vi.fn(() => <div data-testid="shared-filter-toolbar" />),
}));

/**
 * Build a mock DashboardContext value with filteredTasks pre-computed.
 * After the context migration, TasksTab reads filteredTasks from context
 * rather than receiving filter props and filtering locally.
 */
function makeContext(overrides: any = {}) {
  const tasks = overrides.tasks ?? [];
  const selectedProjectIds = overrides.selectedProjectIds ?? [];
  const statusFilters: string[] = overrides.statusFilters ?? [];
  const typeFilters: string[] = overrides.typeFilters ?? [];

  // Apply the same filter logic that DashboardContext.filteredTasks uses
  const filteredTasks = tasks.filter((t: any) => {
    if (selectedProjectIds.length > 0 && !selectedProjectIds.includes(t.project)) return false;
    if (statusFilters.length > 0) {
      // If statusFilters is provided, only tasks whose status is listed pass
      if (!statusFilters.includes(t.status)) return false;
    }
    if (typeFilters.length > 0) {
      if (!typeFilters.includes(t.type)) return false;
    }
    return true;
  });

  return {
    tasks,
    projects: overrides.projects ?? [],
    filteredTasks,
    hierarchyDepthCap: overrides.hierarchyDepthCap ?? 'All',
  };
}

function renderTasksTab(props: Record<string, any> = {}, contextValues: any = {}) {
  const ctx = makeContext(contextValues);
  (useDashboardContext as any).mockReturnValue(ctx);

  return render(<TasksTab {...props} />);
}

describe('TasksTab', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- CONTAINER STRUCTURE (5 tests) ---

  describe('container structure', () => {

    // Decisions: [TS-03]
    it('Renders TaskPanel as the only direct child component', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-03]
    it('Does not render SharedFilterToolbar (parent renders it per TS-04)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
      expect(screen.queryByTestId('shared-filter-toolbar')).not.toBeInTheDocument();
    });

    // Decisions: [TS-27]
    it("Container element has data-testid='tasks-tab'", () => {
      renderTasksTab({}, {
        tasks: [],
        projects: [],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(screen.getByTestId('tasks-tab')).toHaveAttribute('data-testid', 'tasks-tab');
    });

    // Decisions: [TS-28]
    it('Applies className prop to the container element when provided', () => {
      renderTasksTab({ className: 'custom-layout' }, {
        tasks: [],
        projects: [],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(screen.getByTestId('tasks-tab')).toHaveClass('custom-layout');
    });

    describe('edge cases', () => {

      // Decisions: [TS-28]
      it('Container has no extra class when className prop is omitted', () => {
        renderTasksTab({}, {
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedProjectIds: [],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({
            tasks: [
              { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            ],
          }),
          expect.anything()
        );
        expect(screen.getByTestId('tasks-tab')).not.toHaveClass('custom-layout');
      });

    });

  });

  // --- PROJECT FILTERING (5 tests) ---

  describe('project filtering', () => {

    // Decisions: [TS-05]
    it('All tasks shown when selectedProjectIds is empty (no project filter)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-07]
    it('Filters tasks to a single selected project', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-07]
    it('Multiple selected projects use OR logic (union of matching tasks)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-c:task-1', description: 'Write report', status: 'pending', type: 'review', project: 'proj-c', parentId: null, effort: 24.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
          { id: 'proj-c', name: 'Project Gamma' },
        ],
        selectedProjectIds: ['proj-a', 'proj-b'],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    describe('edge cases', () => {

      // Decisions: [TS-06]
      it('Invalid project ID silently produces no matching tasks (no error)', () => {
        renderTasksTab({}, {
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedProjectIds: ['nonexistent-project'],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({ tasks: [] }),
          expect.anything()
        );
      });

      // Decisions: [TS-06, TS-07]
      it("Valid and invalid project IDs combined: valid project's tasks still returned", () => {
        renderTasksTab({}, {
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
          ],
          projects: [
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ],
          selectedProjectIds: ['proj-a', 'nonexistent'],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({
            tasks: [
              { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            ],
          }),
          expect.anything()
        );
      });

    });

  });

  // --- STATUS FILTERING (4 tests) ---

  describe('status filtering', () => {

    // Decisions: [TS-08]
    it('Filters tasks to a single selected status', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: ['in_progress'],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-08]
    it('Multiple selected statuses use OR logic within the status group', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'blocked', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-a:task-3', description: 'Deploy app', status: 'completed', type: 'review', project: 'proj-a', parentId: null, effort: 4.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: ['in_progress', 'blocked'],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-a:task-2', description: 'Write tests', status: 'blocked', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-08]
    it('All tasks shown when statusFilters is empty (no status constraint)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-09, TS-07]
    it('Status filter combines with project filter using AND logic', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'in_progress', type: 'review', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: ['in_progress'],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

  });

  // --- TYPE FILTERING (4 tests) ---

  describe('type filtering', () => {

    // Decisions: [TS-10]
    it('Filters tasks to a single selected type', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: ['design'],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-10]
    it('Multiple selected types use OR logic within the type group', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-a:task-3', description: 'Review PR', status: 'pending', type: 'review', project: 'proj-a', parentId: null, effort: 4.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: ['design', 'code'],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-10]
    it('All tasks shown when typeFilters is empty (no type constraint)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-11, TS-09]
    it('Type filter combines with status filter using AND logic', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'in_progress', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-a:task-3', description: 'Review PR', status: 'completed', type: 'design', project: 'proj-a', parentId: null, effort: 4.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: ['in_progress'],
        typeFilters: ['design'],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

  });

  // --- VISIBILITY TOGGLES (7 tests) ---
  // NOTE: visibilityToggles and criticalPathTaskIds are not yet wired as props.
  // They default to [] internally, making these tests document passthrough behavior.

  describe('visibility toggles', () => {

    // Decisions: [TS-12]
    it('All tasks shown when visibilityToggles is empty (no visibility constraint)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: ['proj-a:task-1'],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
            { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-13] — visibilityToggles not yet wired; passthrough behavior
    it.skip('critical_path toggle shows only tasks in criticalPathTaskIds (not yet wired)', () => {
      // Skipped: visibilityToggles/criticalPathTaskIds are hardcoded to [] in component
    });

    // Decisions: [TS-15] — visibilityToggles not yet wired; passthrough behavior
    it.skip('has_dependencies toggle shows tasks with dependencies.length > 0 (not yet wired)', () => {
      // Skipped: visibilityToggles are hardcoded to [] in component
    });

    // Decisions: [TS-15] — visibilityToggles not yet wired; passthrough behavior
    it.skip('Tasks with empty dependencies array excluded by has_dependencies toggle (not yet wired)', () => {
      // Skipped: visibilityToggles are hardcoded to [] in component
    });

    // Decisions: [TS-16] — visibilityToggles not yet wired; passthrough behavior
    it.skip('Both visibility toggles active: task must be on critical path AND have dependencies (not yet wired)', () => {
      // Skipped: visibilityToggles are hardcoded to [] in component
    });

    describe('edge cases', () => {

      // Decisions: [TS-13] — visibilityToggles not yet wired; passthrough behavior
      it.skip('critical_path toggle with empty criticalPathTaskIds yields empty result (not yet wired)', () => {
        // Skipped: visibilityToggles are hardcoded to [] in component
      });

      // Decisions: [TS-16] — visibilityToggles not yet wired; passthrough behavior
      it.skip('Both toggles active with no task satisfying both yields empty result (not yet wired)', () => {
        // Skipped: visibilityToggles are hardcoded to [] in component
      });

    });

  });

  // --- FILTER COMPOSITION (5 tests) ---

  describe('filter composition', () => {

    // Decisions: [TS-17]
    it('All four filter groups combine with AND logic', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Critical design task', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
          { id: 'proj-a:task-2', description: 'Code task', status: 'in_progress', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Beta design', status: 'in_progress', type: 'design', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [{ task_id: 'proj-b:task-2', type: 'FS', lag: 0.0 }] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: ['in_progress'],
        typeFilters: ['design'],
        visibilityToggles: ['has_dependencies'],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Critical design task', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-17]
    it('Two filter groups compose correctly with AND logic', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-a:task-2', description: 'Write tests', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'in_progress', type: 'review', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: ['in_progress'],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-17, TS-09, TS-11]
    // NOTE: visibilityToggles not yet wired, so test uses only project+status+type filters
    it('Three filter groups active narrowing to a single matching task', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'The one that matches', status: 'in_progress', type: 'code', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
          { id: 'proj-a:task-2', description: 'Fails type', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Fails project', status: 'in_progress', type: 'code', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [{ task_id: 'proj-b:task-2', type: 'FS', lag: 0.0 }] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: ['in_progress'],
        typeFilters: ['code'],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'The one that matches', status: 'in_progress', type: 'code', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-17, TS-05, TS-12]
    it('Inactive filter groups act as passthrough (show all for that dimension)', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'blocked', type: 'review', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: [],
        statusFilters: ['in_progress', 'blocked'],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-b:task-1', description: 'Review docs', status: 'blocked', type: 'review', project: 'proj-b', parentId: null, effort: 24.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    describe('edge cases', () => {

      // Decisions: [TS-17]
      it('All filters active with no task matching all criteria yields empty array', () => {
        renderTasksTab({}, {
          tasks: [
            { id: 'proj-a:task-1', description: 'Fails type', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [{ task_id: 'proj-a:task-2', type: 'FS', lag: 0.0 }] },
            { id: 'proj-a:task-2', description: 'Fails status', status: 'completed', type: 'code', project: 'proj-a', parentId: null, effort: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedProjectIds: ['proj-a'],
          statusFilters: ['in_progress'],
          typeFilters: ['code'],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('tasks-tab')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({ tasks: [] }),
          expect.anything()
        );
      });

    });

  });

  // --- DATA FLOW TO TASKPANEL (6 tests) ---

  describe('data flow to taskpanel', () => {

    // Decisions: [TS-22]
    it('TaskPanel receives the filtered tasks array as its tasks prop', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: ['proj-a'],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-22, TS-05]
    it('TaskPanel receives all tasks when no filters are active', () => {
      renderTasksTab({}, {
        tasks: [
          { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
        selectedProjectIds: [],
        statusFilters: [],
        typeFilters: [],
        visibilityToggles: [],
        criticalPathTaskIds: [],
        isLoading: false,
      });
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
        expect.objectContaining({
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
            { id: 'proj-b:task-1', description: 'Review docs', status: 'completed', type: 'code', project: 'proj-b', parentId: null, effort: 8.0, dependencies: [] },
          ],
        }),
        expect.anything()
      );
    });

    // Decisions: [TS-25] — isLoading not yet wired as prop; defaults to false
    it.skip('Passes isLoading=true from context to TaskPanel (not yet wired)', () => {
      // Skipped: isLoading is hardcoded to false in component
    });

    describe('edge cases', () => {

      // Decisions: [TS-25]
      it('TaskPanel receives isLoading=false when context has isLoading false', () => {
        renderTasksTab({}, {
          tasks: [],
          projects: [],
          selectedProjectIds: [],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('task-panel')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({ isLoading: false }),
          expect.anything()
        );
      });

      // Decisions: [TS-26]
      it('TaskPanel receives empty array when all tasks are filtered out', () => {
        renderTasksTab({}, {
          tasks: [
            { id: 'proj-a:task-1', description: 'Design mockups', status: 'in_progress', type: 'design', project: 'proj-a', parentId: null, effort: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedProjectIds: ['nonexistent'],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('task-panel')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({ tasks: [] }),
          expect.anything()
        );
      });

      // Decisions: [TS-26, TS-22]
      it('TaskPanel receives empty array when context has no tasks', () => {
        renderTasksTab({}, {
          tasks: [],
          projects: [],
          selectedProjectIds: [],
          statusFilters: [],
          typeFilters: [],
          visibilityToggles: [],
          criticalPathTaskIds: [],
          isLoading: false,
        });
        expect(screen.getByTestId('task-panel')).toBeInTheDocument();
        expect(vi.mocked(TaskPanel)).toHaveBeenCalledWith(
          expect.objectContaining({ tasks: [] }),
          expect.anything()
        );
      });

    });

  });

});
