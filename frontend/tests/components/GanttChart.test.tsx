// GanttChart.test.tsx
// Generated from ganttchart-test-specs.yaml
// Decision documents: decisions-gantt-layout.md, decisions-gantt-decomposition.md,
//   decisions-gantt-scroll.md, decisions-ganttprovider.md, decisions-gantt-slacklag.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GanttChart from '../../src/components/GanttChart';
import { useDashboardContext } from '../../src/context/DashboardContext';
import { resolveToken } from '../test-utils/tokens';
import { makeTask as makeContractTask, makeProject as makeContractProject } from '../fixtures/factories';
import type { Task, Project } from '../../src/context/DashboardContext';
import { zoomPxPerDay } from '../../src/utils/gantt-utils';
import { HEADER_LAYER } from '../../src/components/gantt/layers';

vi.mock('../../src/context/DashboardContext', () => ({
  useDashboardContext: vi.fn(),
}));

// --- Mock DashboardContext helper (the contract-era context API) ---

function mockDashboardContext(overrides: Record<string, unknown> = {}) {
  const tasks = (overrides.tasks || []) as Array<Record<string, unknown>>;
  const mock = {
    dataDate: '2026-11-16T14:00:00Z',
    humanName: 'Alex',
    tasks: [],
    projects: [],
    today: [],
    selectedTaskSlug: null,
    expandedTaskSlugs: new Set<string>(),
    selectTask: vi.fn(),
    toggleTaskExpanded: vi.fn(),
    setExpandedTaskSlugs: vi.fn(),
    getTaskById: vi.fn((slug: string) => tasks.find((t) => t.id === slug) ?? null),
    getProjectById: vi.fn(),
    getChildren: vi.fn((parentSlug: string) =>
      tasks.filter((t) => t.parent === parentSlug),
    ),
    isSummary: vi.fn((slug: string) =>
      tasks.some((t) => t.parent === slug),
    ),
    getSuccessors: vi.fn(() => []),
    searchQuery: '',
    searchOptions: { caseSensitive: false },
    setSearchQuery: vi.fn(),
    setSearchOptions: vi.fn(),
    filterState: {
      status: { in_progress: true, not_started: true, done: false, cancelled: false },
      show: { criticalPath: false, today: true },
      taskTypes: {},
      categories: {},
    },
    setFilterState: vi.fn(),
    selectedProjectIds: [],
    setSelectedProjectIds: vi.fn(),
    readyFilter: false,
    setReadyFilter: vi.fn(),
    zoomLevel: 'month',
    setZoomLevel: vi.fn(),
    hierarchyDepthCap: 'All',
    setHierarchyDepthCap: vi.fn(),
    activeTab: 'gantt',
    setActiveTab: vi.fn(),
    filteredTasks: tasks,
    filterBadgeCount: 0,
    ...overrides,
  };
  (useDashboardContext as ReturnType<typeof vi.fn>).mockReturnValue(mock);
  return mock;
}

// --- Render helper ---
// GanttChart creates GanttProvider internally (CL-40).
// Tests mock DashboardContext; GanttProvider reads from it. Project rows start
// expanded here, so tasks show beneath them unless a test sets the expansion.

function renderGanttChart(
  contextOverrides: {
    tasks?: unknown[];
    projects?: Array<{ id: string }>;
    selectedTaskSlug?: string | null;
    expandedTaskSlugs?: Set<string>;
    zoomLevel?: string;
    showSlack?: boolean;
    showCriticalPath?: boolean;
    showToday?: boolean;
    categories?: Record<string, boolean>;
    dataDate?: string;
  } = {},
  props: {
    currentDate?: string;
  } = {},
) {
  const {
    tasks = [],
    projects = [],
    selectedTaskSlug = null,
    expandedTaskSlugs,
    zoomLevel = 'month',
    showSlack = false,
    showCriticalPath = false,
    showToday = true,
    categories = {},
    dataDate,
  } = contextOverrides;

  const mockOverrides: Record<string, unknown> = {
    tasks,
    projects,
    selectedTaskSlug,
    zoomLevel,
    expandedTaskSlugs: expandedTaskSlugs ?? new Set(projects.map(p => p.id)),
    filterState: {
      status: { in_progress: true, not_started: true, done: false, cancelled: false },
      show: { criticalPath: showCriticalPath, today: showToday, slack: showSlack },
      taskTypes: {},
      categories,
    },
  };
  if (dataDate !== undefined) mockOverrides.dataDate = dataDate;

  const mock = mockDashboardContext(mockOverrides);
  const result = render(<GanttChart currentDate={props.currentDate} />);
  return { ...result, mockContext: mock };
}

// --- Data builders: contract objects through the shared factories ---

function makeTask(overrides: Record<string, unknown>) {
  const slug = String(overrides.id ?? 'p1-task');
  return makeContractTask({
    id: slug,
    project: String(overrides.project ?? 'p1'),
    title: String(overrides.title ?? slug),
    ...overrides,
  } as Task);
}

function makeProject(overrides: Record<string, unknown> = {}) {
  return makeContractProject({
    id: 'p1',
    name: 'Project 1',
    category: 'software',
    ...overrides,
  } as Project);
}

describe('GanttChart compositor', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- GRID LAYOUT STRUCTURE (4 tests) ---

  describe('grid layout structure', () => {
    // slug: gc_renders_root_with_testid
    // Decisions: [CL-39]
    it('Renders root element with data-testid gantt-chart', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toHaveAttribute(
        'data-testid',
        'gantt-chart',
      );
      // Compositor guard: stub fallback lacks grid layout — ensures compositor is running
      expect(screen.getByTestId('gantt-chart')).toHaveStyle({
        display: 'grid',
      });
    });

    // slug: gc_grid_layout_has_named_areas
    // Decisions: [CL-17, CL-39, CL-68]
    it('Root container uses CSS grid per CL-17', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toHaveStyle({
        display: 'grid',
      });
    });

    // slug: gc_grid_columns_160px_and_1fr
    // Decisions: [CL-17, CL-04]
    it('Grid template columns are 160px fixed + 1fr flexible per CL-17', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toHaveStyle({
        gridTemplateColumns: '160px 1fr',
      });
    });

    // slug: gc_grid_first_row_32px_header
    // Decisions: [CL-17, CL-42, CL-68]
    it('Grid template rows are 1fr auto per CL-17 (header moved inside chart area scroll container)', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toHaveStyle({
        gridTemplateRows: '1fr auto',
      });
    });
  });

  // --- SUB-COMPONENT MOUNTING (5 tests) ---

  describe('sub-component mounting', () => {
    // slug: gc_mounts_gantt_header
    // Decisions: [CL-42, GD-10, CL-43]
    it('Renders GanttHeader sub-component inside the chart area scroll container', () => {
      renderGanttChart();

      expect(
        screen.getByTestId('gantt-timeline-header'),
      ).toBeInTheDocument();
      expect(screen.getByTestId('gantt-timeline-header')).toHaveAttribute(
        'data-testid',
        'gantt-timeline-header',
      );
    });

    // slug: gc_mounts_arrow_layer
    // Decisions: [CL-42, GD-08]
    it('Renders ArrowLayer sub-component within the chart area', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 120,
            
          }),
        ],
      });

      expect(screen.getByTestId('gantt-arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-arrow-layer')).toHaveAttribute(
        'data-testid',
        'gantt-arrow-layer',
      );
    });

    // slug: gc_mounts_zoom_controls — SUPERSEDED (removed cycle 5)

    // slug: gc_mounts_gantt_tooltip
    // Decisions: [CL-42, GD-05]
    it('GanttTooltip is mounted but hidden by default', () => {
      renderGanttChart();

      expect(
        screen.queryByTestId('gantt-tooltip'),
      ).not.toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart')).toHaveAttribute(
        'data-testid',
        'gantt-chart',
      );
      // Compositor guard: verify Legend is mounted (stub lacks sub-components)
      expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
    });

    // slug: gc_mounts_legend_component
    // Decisions: [CL-42, CL-44]
    it('Renders Legend component in the legend grid area with toggle button', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-legend')).toHaveAttribute(
        'data-testid',
        'gantt-legend',
      );
    });
  });

  // --- ROW RENDERING (4 tests) ---

  describe('row rendering', () => {
    // slug: gc_renders_taskrow_per_visible_task
    // Decisions: [CL-41, GD-07]
    it('Renders one TaskRow per entry in visibleTasks', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 120,
            
          }),
          makeTask({
            id: 't2',
            title: 'Task 2',
            status: 'done',
            project: 'p1',
            parent: null,
            hours: 80,
            
          }),
          makeTask({
            id: 't3',
            title: 'Task 3',
            status: 'not_started',
            project: 'p1',
            parent: null,
            hours: 80,
            
          }),
        ],
      });

      const taskRows = screen.getAllByTestId(/^task-row-/);
      expect(taskRows).toHaveLength(3);
      expect(screen.getByTestId('task-row-t1')).toBeInTheDocument();
      // Task 1 appears in both label column and task bar — use getAllByText
      expect(screen.getAllByText('Task 1')[0]).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // slug: gc_no_taskrows_when_no_tasks
      // Decisions: [CL-41]
      it('Renders zero TaskRows when tasks array is empty', () => {
        renderGanttChart();

        expect(screen.queryAllByTestId(/^task-row-/)).toHaveLength(0);
        expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-chart')).toHaveAttribute(
          'data-testid',
          'gantt-chart',
        );
        // Compositor guard: verify header renders even when empty (stub lacks it)
        expect(
          screen.getByTestId('gantt-timeline-header'),
        ).toBeInTheDocument();
      });
    });

    // slug: gc_collapsed_summary_hides_children
    // Decisions: [CL-20, CL-41]
    it('Collapsed summary task hides its child TaskRows per CL-20', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'summary1',
            title: 'Summary',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 248,
            
          }),
          makeTask({
            id: 'child1',
            title: 'Child 1',
            status: 'in_progress',
            project: 'p1',
            parent: 'summary1',
            hours: 120,
            
          }),
          makeTask({
            id: 'child2',
            title: 'Child 2',
            status: 'done',
            project: 'p1',
            parent: 'summary1',
            hours: 128,
            
          }),
        ],
        expandedTaskSlugs: new Set<string>(),
      });

      expect(screen.getByTestId('task-row-summary1')).toBeInTheDocument();
      expect(
        screen.queryByTestId('task-row-child1'),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByTestId('task-row-child2'),
      ).not.toBeInTheDocument();
      expect(screen.queryAllByTestId(/^task-row-/)).toHaveLength(1);
    });

    // slug: gc_expanded_summary_shows_children
    // Decisions: [CL-20, CL-41]
    it('Expanded summary task shows its child TaskRows per CL-20', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'summary1',
            title: 'Summary',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 248,
            
          }),
          makeTask({
            id: 'child1',
            title: 'Child 1',
            status: 'in_progress',
            project: 'p1',
            parent: 'summary1',
            hours: 120,
            
          }),
          makeTask({
            id: 'child2',
            title: 'Child 2',
            status: 'done',
            project: 'p1',
            parent: 'summary1',
            hours: 128,
            
          }),
        ],
        expandedTaskSlugs: new Set(['summary1']),
      });

      expect(screen.getByTestId('task-row-summary1')).toBeInTheDocument();
      expect(screen.getByTestId('task-row-child1')).toBeInTheDocument();
      expect(screen.getByTestId('task-row-child2')).toBeInTheDocument();
      expect(screen.queryAllByTestId(/^task-row-/)).toHaveLength(3);
    });
  });

  // --- LEGEND TOGGLE (3 tests) ---

  describe('legend toggle', () => {
    // slug: gc_legend_hidden_by_default
    // Decisions: [CL-44, CL-07]
    it('Legend items are not visible when legendVisible defaults to false per CL-44', () => {
      renderGanttChart();

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(
        screen.queryByTestId('legend-item-done'),
      ).not.toBeInTheDocument();
      expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute(
        'data-testid',
        'legend-toggle',
      );
    });

    // slug: gc_legend_toggle_shows_items
    // Decisions: [CL-07, CL-44, CL-08]
    it('Clicking legend toggle button makes legend items visible per CL-07', async () => {
      renderGanttChart();

      await userEvent.click(screen.getByTestId('legend-toggle'));

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-done')).toBeInTheDocument();
      expect(screen.getByText('Done')).toBeInTheDocument();
    });

    // slug: gc_legend_toggle_hides_items
    // Decisions: [CL-07, CL-44]
    it('Clicking legend toggle button twice hides legend items again per CL-07', async () => {
      renderGanttChart();

      await userEvent.click(screen.getByTestId('legend-toggle'));
      await userEvent.click(screen.getByTestId('legend-toggle'));

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(
        screen.queryByTestId('legend-item-done'),
      ).not.toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute(
        'data-testid',
        'legend-toggle',
      );
    });
  });

  // --- ROW BACKGROUNDS (1 test) ---

  describe('row backgrounds', () => {
    // slug: gc_alternating_row_backgrounds
    // Decisions: [CL-11]
    it('Task rows alternate between --bg-page and --bg-row-alt backgrounds per CL-11', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 40,
            
          }),
          makeTask({
            id: 't2',
            title: 'Task 2',
            status: 'not_started',
            project: 'p1',
            parent: null,
            hours: 40,
            
          }),
        ],
      });

      expect(screen.getByTestId('task-row-t1')).toHaveStyle({
        backgroundColor: resolveToken('--bg-page'),
      });
      expect(screen.getByTestId('task-row-t2')).toHaveStyle({
        backgroundColor: resolveToken('--bg-row-alt'),
      });
    });
  });

  // --- TODAY MARKER AND GRID LINES (2 tests) ---

  describe('today marker and grid lines', () => {
    // slug: gc_renders_today_marker_in_chart
    // Decisions: [CL-32, CL-09]
    it('Renders today marker as a vertical line in the chart area per CL-32', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 480,
            
          }),
        ],
      });

      expect(screen.getByTestId('today-marker')).toBeInTheDocument();
      expect(screen.getByTestId('today-marker')).toHaveAttribute(
        'data-testid',
        'today-marker',
      );
    });

    // R2: Show -> Today turns the today marker off and on.
    it('Hides the today marker when Show Today is off', () => {
      renderGanttChart({
        projects: [makeProject({ id: 'p1', name: 'Project 1' })],
        tasks: [makeTask({ id: 't1', title: 'Task 1', project: 'p1', parent: null })],
        showToday: false,
      });
      expect(screen.queryByTestId('today-marker')).toBeNull();
    });

    // slug: gc_renders_grid_lines_in_chart
    // Decisions: [CL-32, CL-12]
    it('Renders grid lines at date boundaries in the chart area per CL-32', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 480,
            
          }),
        ],
      });

      expect(screen.getByTestId('gantt-grid-lines')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-grid-lines')).toHaveAttribute(
        'data-testid',
        'gantt-grid-lines',
      );
    });
  });

  // --- UNSCHEDULED SECTION removed per CL-68 (3 tests removed) ---

  // --- SCROLL SYNC (2 tests) ---

  describe('scroll sync', () => {
    // slug: gc_chart_area_has_overflow_auto
    // Decisions: [SC-11, CL-43]
    it('Chart area container has overflow auto for scrolling per SC-11', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Task 1',
            status: 'in_progress',
            project: 'p1',
            parent: null,
            hours: 120,
            
          }),
        ],
      });

      expect(screen.getByTestId('gantt-chart-area')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-chart-area')).toHaveStyle({
        overflow: 'auto',
      });
    });

    // slug: gc_header_receives_scroll_sync_callback
    // Decisions: [CL-42, CL-43, GD-10]
    it('GanttHeader is a sticky child inside the chart area scroll container per CL-42/CL-43', () => {
      renderGanttChart();

      const header = screen.getByTestId('gantt-timeline-header');
      const chartArea = screen.getByTestId('gantt-chart-area');
      expect(header).toBeInTheDocument();
      expect(chartArea).toBeInTheDocument();

      // CL-42/CL-43: header is sticky inside scroll container
      expect(header).toHaveStyle({ position: 'sticky' });
      expect(header).toHaveStyle({ top: '0px' });
      // CL-30: header z-index 2
      expect(header).toHaveStyle({ zIndex: '2' });

      // CL-42: content wrapper follows header with position: relative
      const contentWrapper = screen.getByTestId('gantt-chart-content');
      expect(contentWrapper).toBeInTheDocument();
      expect(contentWrapper).toHaveStyle({ position: 'relative' });
    });
  });

  // --- Z-INDEX LAYERING (1 test) ---

  describe('z-index layering', () => {
    // slug: gc_corner_cell_z_index_above_header_and_labels
    // Decisions: [CL-30]
    it('Corner cell sits over the label rows, in the header\'s layer, per CL-30', () => {
      renderGanttChart();

      expect(screen.getByTestId('gantt-corner-cell')).toHaveStyle({
        zIndex: String(HEADER_LAYER),
      });
      // The label rows paint in their own stacking context, so no pinned row's layer reaches over it.
      expect(screen.getByTestId('gantt-labels').style.isolation).toBe('isolate');
    });
  });

  // --- ERROR HANDLING (1 test) ---

  describe('error handling', () => {
    describe('edge cases', () => {
      // slug: gc_renders_empty_state_gracefully
      // Decisions: [CL-39, CL-17, CL-68]
      it('Renders complete grid structure with no tasks and no projects', () => {
        renderGanttChart();

        expect(screen.getByTestId('gantt-chart')).toBeInTheDocument();
        expect(
          screen.getByTestId('gantt-timeline-header'),
        ).toBeInTheDocument();
        expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
        expect(
          screen.queryByTestId('gantt-unscheduled'),
        ).not.toBeInTheDocument();
        expect(screen.getByTestId('gantt-chart')).toHaveAttribute(
          'data-testid',
          'gantt-chart',
        );
      });
    });
  });

  // --- LAG GAP TYPE DISPATCH (4 tests) ---


  // --- PROP FORWARDING TO GANTTPROVIDER (3 tests) — CL-66 cycle 2 ---

  describe('prop forwarding to GanttProvider (CL-66)', () => {
    // slug: gc_forwards_showCriticalPath_to_provider
    // Decisions: [CL-66, CL-40, CL-70]
    it('showCriticalPath prop forwarded to inner GanttProvider — critical outline renders, no bullet', () => {
      renderGanttChart(
        {
          tasks: [
            makeTask({
              id: 't-crit',
              title: 'Critical task',
              status: 'in_progress',
              project: 'p1',
              parent: null,
              hours: 40.0,
              percentComplete: 50,
              critical: true,
              dependencies: [],
              
            }),
          ],
          showCriticalPath: true,
        },
      );

      // TB-04: critical outline indicated by data-critical attribute
      expect(
        screen.getByTestId('gantt-taskbar-t-crit'),
      ).toHaveAttribute('data-critical', 'true');
      // CL-70: no critical bullet anywhere
      expect(
        screen.queryByTestId('critical-bullet-t-crit'),
      ).not.toBeInTheDocument();
    });

    // slug: gc_forwards_showSlack_to_provider
    // Decisions: [CL-66, CL-40]
    it('showSlack prop forwarded to inner GanttProvider — slack extension renders', () => {
      renderGanttChart(
        {
          tasks: [
            makeTask({
              id: 't-slack',
              title: 'Task with slack',
              lateFinish: '2026-11-19T22:00:00Z',
              status: 'not_started',
              project: 'p1',
              parent: null,
              hours: 24.0,
              percentComplete: 0,
              critical: false,
              dependencies: [],
              
            }),
          ],
          showSlack: true,
        },
      );

      expect(
        screen.getByTestId('gantt-slack-t-slack'),
      ).toBeInTheDocument();
      expect(
        screen.getByTestId('gantt-slack-t-slack'),
      ).toHaveAttribute('data-testid', 'gantt-slack-t-slack');
    });

    // slug: gc_forwards_currentDate_to_provider
    // Decisions: [CL-66, CL-40, CL-32]
    it('Today marker sits at the file\'s data date; the currentDate prop only moves the scroll', () => {
      renderGanttChart(
        {
          tasks: [
            makeTask({
              id: 't-date',
              title: 'Date test task',
              status: 'in_progress',
              project: 'p1',
              parent: null,
              hours: 80.0,
              percentComplete: 25,
            }),
          ],
        },
        { currentDate: '2026-01-20' },
      );

      // The focus date's month, January 2026, starts before the task's start less a month
      // (2026-10-16), so the origin is 2026-01-01, and January's 31 days fill the chart area.
      // Data date 2026-11-16 → 319 days and half a day from the origin at month zoom.
      const marker = screen.getByTestId('today-marker');
      expect(parseFloat(marker.style.left)).toBeCloseTo(319.5 * zoomPxPerDay('month', 0, '2026-01-20'), 6);
    });
  });

  // --- CYCLE 4: LABEL COLUMN (F-2), GRID LINES (F-5), COVERAGE GAPS ---

  describe('cycle 4 feedback', () => {
    // slug: gc_label_column_renders_task_names
    // Decisions: [CL-04, CL-15, CL-70]
    it('Label column renders task names synchronized with visibleTasks', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-parent',
            title: 'Parent Task',
            status: 'in_progress',
            project: 'proj',
            parent: null,
            hours: 80.0,
            percentComplete: 50,
          }),
          makeTask({
            id: 'proj-child',
            title: 'Child Task',
            status: 'not_started',
            project: 'proj',
            parent: 'proj-parent',
            hours: 40.0,
            percentComplete: 0,
            
          }),
        ],
        expandedTaskSlugs: new Set(['proj-parent']),
      });

      // CL-04: task names visible in label column
      expect(screen.getByText('Parent Task')).toBeInTheDocument();
      expect(screen.getByText('Child Task')).toBeInTheDocument();
    });

    // slug: gc_grid_lines_renders_vertical_lines
    // Decisions: [CL-12, CL-32, ZL-20]
    it('Grid lines container renders vertical line elements at date boundaries', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 't1',
            title: 'Multi-month task',
            status: 'in_progress',
            project: 'p1',
            hours: 640.0,
            percentComplete: 25,
          }),
        ],
      });

      const gridLines = screen.getByTestId('gantt-grid-lines');
      expect(gridLines).toBeInTheDocument();
      // CL-12: grid lines container must have child elements (not empty)
      expect(gridLines.children.length).toBeGreaterThanOrEqual(1);
    });

    // slug: gc_lag_gap_fs_default_type_anchor
    // Decisions: [CL-65, LG-01]
    it('FS dependency (default case) with lag=16h renders gap from predecessor end', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-task-a',
            title: 'Predecessor (FS)',
            status: 'in_progress',
            project: 'proj',
            hours: 40.0,
            percentComplete: 25,
          }),
          makeTask({
            id: 'proj-task-b',
            title: 'Successor (FS)',
            status: 'not_started',
            project: 'proj',
            hours: 32.0,
            percentComplete: 0,
            dependencies: [{ predecessor: 'proj-task-a', lagHours: 16.0 }],
            
          }),
        ],
      });

      // FS default branch exercises lines 237-241
      expect(screen.getByTestId('lag-gap-proj-task-a->proj-task-b')).toBeInTheDocument();
      expect(screen.getByTestId('lag-label-proj-task-a->proj-task-b')).toHaveTextContent('+16h');
    });

    // slug: gc_lag_gap_hover_shows_selection_border
    // Decisions: [CL-65, LG-01]
    it('LagGap hover changes border width to 2px', async () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-task-a',
            title: 'Predecessor',
            status: 'in_progress',
            project: 'proj',
            hours: 40.0,
            percentComplete: 25,
          }),
          makeTask({
            id: 'proj-task-b',
            title: 'Successor',
            status: 'not_started',
            project: 'proj',
            hours: 32.0,
            percentComplete: 0,
            dependencies: [{ predecessor: 'proj-task-a', lagHours: 16.0 }],
            
          }),
        ],
      });

      const lagGap = screen.getByTestId('lag-gap-proj-task-a->proj-task-b');
      expect(lagGap).toBeInTheDocument();

      // Fire mouseenter to exercise handleMouse (line 338)
      const user = userEvent.setup();
      await user.hover(lagGap);
      expect(lagGap).toHaveStyle({ borderWidth: '2px' });
    });

  });

  // --- CYCLE 5: LAG/LEAD TOGGLE DESELECT (F-14), LABEL NAME TIER (F-18) ---

  describe('cycle 5 feedback', () => {
    // slug: gc_lag_gap_toggle_deselect
    // Decisions: [CL-65, LG-01]
    it('Clicking a lag gap when its predecessor is selected calls selectTask(null) to deselect', async () => {
      const { mockContext } = renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-task-a',
            title: 'Predecessor',
            status: 'in_progress',
            project: 'proj',
            parent: null,
            hours: 40.0,
            percentComplete: 25,
          }),
          makeTask({
            id: 'proj-task-b',
            title: 'Successor',
            status: 'not_started',
            project: 'proj',
            parent: null,
            hours: 32.0,
            percentComplete: 0,
            dependencies: [{ predecessor: 'proj-task-a', lagHours: 16.0 }],
            
          }),
        ],
        selectedTaskSlug: 'proj-task-a',
      });

      const lagGap = screen.getByTestId('lag-gap-proj-task-a->proj-task-b');
      const user = userEvent.setup();
      await user.click(lagGap);

      expect(mockContext.selectTask).toHaveBeenCalledWith(null);
    });


  });

  // --- CYCLE 6: CLICK EMPTY AREA TO DESELECT (F-23) ---

  describe('cycle 6 feedback', () => {
    // slug: gc_click_empty_chart_area_deselects
    // Decisions: [SS-11]
    it('Clicking empty chart area calls selectTask(null) to deselect', async () => {
      const { mockContext } = renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-task-a',
            title: 'Selected task',
            status: 'in_progress',
            project: 'proj',
            hours: 40.0,
            percentComplete: 50,
          }),
        ],
        selectedTaskSlug: 'proj-task-a',
      });

      // Click the chart area background directly (not a child element)
      const chartArea = screen.getByTestId('gantt-chart-area');
      const user = userEvent.setup();
      await user.click(chartArea);

      expect(mockContext.selectTask).toHaveBeenCalledWith(null);
    });
  });

  // --- LAG LABEL OVERFLOW PREVENTION (LG-21, 2 tests) ---

  describe('lag label overflow prevention (LG-21)', () => {

    // slug: sl_lag_gap_overflow_hidden
    // Decisions: [LG-21, LG-11] - LagGap container has overflow: hidden
    it('LagGap container div has overflow: hidden to clip labels on narrow gaps', () => {
      renderGanttChart({
        tasks: [
          makeTask({
            id: 'proj-task-a',
            title: 'Prep',
            status: 'done',
            project: 'proj',
            parent: null,
            hours: 24.0,
            percentComplete: 100,
            critical: false,
            dependencies: [],
            
          }),
          makeTask({
            id: 'proj-task-b',
            title: 'Deploy',
            status: 'in_progress',
            project: 'proj',
            parent: null,
            hours: 24.0,
            percentComplete: 0,
            critical: false,
            dependencies: [{ predecessor: 'proj-task-a', lagHours: 16.0 }],
            
          }),
        ],
        zoomLevel: 'month',
      });

      const arrowId = 'proj-task-a->proj-task-b';
      const gapEl = screen.getByTestId(`lag-gap-${arrowId}`);
      expect(gapEl.style.overflow).toBe('hidden');
    });
  });

  // --- CONTRACT STATES (M1): project rows, cancelled tasks, titles ---

  describe('contract rows and labels', () => {
    it('Shows a project row before its tasks, built from the Project', () => {
      renderGanttChart({
        tasks: [makeTask({ id: 'p1-1', title: 'First task' })],
        projects: [makeProject({ name: 'Project One' })],
      });
      const rows = screen.getAllByTestId(/^task-row-/).map(r => r.getAttribute('data-testid'));
      expect(rows).toEqual(['task-row-p1', 'task-row-p1-1']);
      expect(screen.getByTestId('gantt-label-p1')).toHaveTextContent('Project One');
      expect(screen.getByTestId('gantt-label-p1')).toHaveStyle({ fontWeight: '600' });
    });

    // R9: the category filter applies on the Gantt too: a project whose category is off has no row.
    it('Hides the project row of a category the filter turns off', () => {
      renderGanttChart({
        tasks: [makeTask({ id: 'p1-1', title: 'First task' })],
        projects: [makeProject({ id: 'p1', name: 'Project One', category: 'research' })],
        categories: { research: false },
      });
      expect(screen.queryByTestId('task-row-p1')).not.toBeInTheDocument();
    });

    it('Hides a collapsed project\'s tasks', () => {
      renderGanttChart({
        tasks: [makeTask({ id: 'p1-1', title: 'First task' })],
        projects: [makeProject()],
        expandedTaskSlugs: new Set<string>(),
      });
      expect(screen.getByTestId('task-row-p1')).toBeInTheDocument();
      expect(screen.queryByTestId('task-row-p1-1')).not.toBeInTheDocument();
    });

    it('Gives a cancelled task no row, bar or label (T3)', () => {
      renderGanttChart({
        tasks: [
          makeTask({ id: 'p1-1', title: 'Kept' }),
          makeTask({ id: 'p1-2', title: 'Dropped', status: 'cancelled', start: null, finish: null, lateFinish: null }),
        ],
      });
      expect(screen.getByTestId('task-row-p1-1')).toBeInTheDocument();
      expect(screen.queryByTestId('task-row-p1-2')).not.toBeInTheDocument();
      expect(screen.queryByTestId('gantt-label-p1-2')).not.toBeInTheDocument();
    });

    it('Labels a row with its full title, cut by an ellipsis when too long (A1)', () => {
      const long = 'A very long task title that cannot fit in the label column';
      renderGanttChart({ tasks: [makeTask({ id: 'p1-1', title: long })] });
      const label = screen.getByTestId('gantt-label-p1-1');
      expect(label).toHaveAttribute('title', long);
      expect(label).toHaveStyle({ textOverflow: 'ellipsis', whiteSpace: 'nowrap' });
      expect(label).toHaveTextContent(long);
    });
  });
});
