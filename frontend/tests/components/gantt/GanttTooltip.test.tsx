// GanttTooltip.test.tsx
// Generated from gantt-tooltip-test-specs.yaml
// Decision document: decisions-gantt-tooltip.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import GanttTooltip from '../../../src/components/gantt/GanttTooltip';
import { useGanttContext } from '../../../src/components/gantt/GanttProvider';
import { useDashboardContext } from '../../../src/context/DashboardContext';
import { resolveToken } from '../../test-utils/tokens';

vi.mock('../../../src/components/gantt/GanttProvider', () => ({
  useGanttContext: vi.fn(),
}));

vi.mock('../../../src/context/DashboardContext', async () => {
  const actual = await vi.importActual('../../../src/context/DashboardContext');
  return {
    ...actual as any,
    useDashboardContext: vi.fn().mockReturnValue({
      projects: [
        { id: 'proj-a', name: 'Project Alpha' },
        { id: 'proj-b', name: 'Project Beta' },
      ],
    }),
  };
});

function mockGanttContext(overrides: Record<string, any> = {}) {
  const ctx = {
    tooltipVisible: false,
    tooltipData: null,
    tasks: [],
    projects: [],
    ...overrides,
  };
  (useGanttContext as any).mockReturnValue(ctx);
  // The summary tooltip counts children from the data file (the dashboard's tasks).
  (useDashboardContext as any).mockReturnValue({
    projects: [
      { id: 'proj-a', name: 'Project Alpha' },
      { id: 'proj-b', name: 'Project Beta' },
    ],
    tasks: overrides.dataTasks ?? ctx.tasks,
  });
  return ctx;
}

describe('GanttTooltip', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- TOOLTIP VISIBILITY (2 tests) ---

  describe('tooltip visibility', () => {
    // Decisions: [GT-02] - Tooltip renders nothing when not visible
    it('Renders nothing when tooltipVisible is false in context', () => {
      mockGanttContext({
        tooltipVisible: false,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Design review',
            status: 'in_progress',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip-wrapper')).toHaveAttribute(
        'data-testid',
        'gantt-tooltip-wrapper'
      );
      expect(screen.getByTestId('gantt-tooltip-wrapper')).toBeEmptyDOMElement();
    });

    // Decisions: [GT-02, GT-99] - Tooltip renders container when visible
    it('Renders tooltip container when tooltipVisible is true', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Design review',
            status: 'in_progress',
            project: 'proj-a',
            hours: 24.0,
            dependencies: [],
            
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Design review',
            status: 'in_progress',
            project: 'proj-a',
            hours: 24.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
    });
  });

  // --- TASK TOOLTIP CONTENT (3 tests) ---

  describe('task tooltip content', () => {
    // gtt_task_tooltip_shows_all_fields: REMOVED — superseded by GT-118

    // Decisions: [GT-10] - Task tooltip shows progress when in_progress
    it('Task tooltip shows progress percentage only when status is in_progress', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Data pipeline',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            percentComplete: 45,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Data pipeline',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            percentComplete: 45,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Data pipeline')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('45%');
    });

    // Every percentage the views show is a whole number.
    it('Task tooltip shows the progress as a whole-number percentage', () => {
      const task = {
        id: 'proj-a-task-1', title: 'Data pipeline', status: 'in_progress', project: 'proj-a', hours: 40.0,
        percentComplete: 33.3333, dependencies: [], start: '2026-01-15T14:00:00Z', finish: '2026-01-20T22:00:00Z',
      };
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'task', task },
        tasks: [task],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-progress').textContent).toBe('33%');
    });

    // gtt_task_tooltip_shows_critical_path_badge: REMOVED — superseded by GT-118
  });

  // --- MILESTONE TOOLTIP CONTENT (2 tests) ---

  describe('milestone tooltip content', () => {
    // Decisions: [GT-20, GT-109, GT-118] - Milestone tooltip fields with diamond icon and status icon
    it('Milestone tooltip displays diamond icon, name, and status icon', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'milestone',
          task: {
            id: 'proj-a-milestone-1',
            title: 'Design complete',
            status: 'not_started',
            project: 'proj-a',
            hours: 0, milestone: true,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-milestone-1',
            title: 'Design complete',
            status: 'not_started',
            project: 'proj-a',
            hours: 0, milestone: true,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('\u25C6');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Design complete');
      // GT-118: status encoded via icon, not text
      expect(
        screen.getByTestId('tooltip-status-icon')
      ).toHaveAttribute('data-status', 'not_started');
    });

  });

  // --- SUMMARY TASK TOOLTIP CONTENT (2 tests) ---
  // gtt_summary_tooltip_shows_fields: REMOVED — superseded by GT-119
  // gtt_summary_tooltip_shows_status_hint: REMOVED — superseded by GT-119

  describe('summary task tooltip content (GT-119)', () => {
    // Decisions: [GT-119, GT-115] - Summary tooltip renders child status dots
    it('Summary tooltip renders one colored dot per child task, sorted by status', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'summary',
          task: {
            id: 'proj-a-parent',
            title: 'Backend Module',
            status: 'in_progress',
            project: 'proj-a',
            hours: 120.0,
            parent: null,
            percentComplete: 45,
          },
        },
        tasks: [
          {
            id: 'proj-a-parent',
            title: 'Backend Module',
            status: 'in_progress',
            project: 'proj-a',
            parent: null,
            hours: 120.0,
            dependencies: [],
          },
          { id: 'proj-a-child-1', parent: 'proj-a-parent', status: 'done', project: 'proj-a' },
          { id: 'proj-a-child-2', parent: 'proj-a-parent', status: 'in_progress', project: 'proj-a' },
          { id: 'proj-a-child-3', parent: 'proj-a-parent', status: 'in_progress', project: 'proj-a' },
          { id: 'proj-a-child-4', parent: 'proj-a-parent', status: 'not_started', project: 'proj-a' },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Backend Module')).toBeInTheDocument();
      expect(screen.getByTestId('tooltip-status-counts')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('2 in progress');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('1 done');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('4 tasks');
    });

    // Decisions: [GT-119] - No children text
    it("Summary tooltip does not render 'N children' or 'N of M active' text", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'summary',
          task: {
            id: 'proj-a-parent',
            title: 'Sprint tasks',
            status: 'in_progress',
            project: 'proj-a',
            hours: 80.0,
            parent: null,
            percentComplete: 60,
          },
        },
        tasks: [
          {
            id: 'proj-a-parent',
            title: 'Sprint tasks',
            status: 'in_progress',
            project: 'proj-a',
            parent: null,
            hours: 80.0,
            dependencies: [],
          },
          { id: 'proj-a-c1', parent: 'proj-a-parent', status: 'done', project: 'proj-a' },
          { id: 'proj-a-c2', parent: 'proj-a-parent', status: 'in_progress', project: 'proj-a' },
        ],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Sprint tasks')).toBeInTheDocument();
      expect(screen.queryByText('children')).not.toBeInTheDocument();
    });
  });

  // --- DEADLINE TOOLTIP CONTENT (3 tests) ---


  // --- DEADLINE DAYS REMAINING COLOR STATES (5 tests) ---


  // --- SLACK TOOLTIP CONTENT (1 test) ---

  describe('slack tooltip content', () => {
    // Decisions: [GT-40] - Slack tooltip fields
    it('Slack tooltip shows the task and its late finish, with no float number (T2)', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'slack',
          task: { id: 'proj-a-task-1', title: 'Data analysis', project: 'proj-a', status: 'not_started', finish: '2026-11-16T22:00:00Z', lateFinish: '2026-11-19T22:00:00Z', deadline: null },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Data analysis');
      expect(screen.getByTestId('tooltip-late-finish')).toHaveTextContent('Late finish Nov 19, 5:00 PM');
      expect(screen.getByTestId('gantt-tooltip')).not.toHaveTextContent(/days/);
    });
  });

  // --- LAG TOOLTIP CONTENT (1 test) ---

  describe('lag tooltip content', () => {
    // Decisions: [GT-50] - Lag tooltip fields
    it('Lag tooltip displays lag hours, predecessor, and successor task names', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'lag',
          lagHours: 3,
          afterTask: 'Core refactor',
          beforeTask: 'Integration tests',
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Lag: 3 h');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Core refactor');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Integration tests');
    });
  });

  // --- LEAD TOOLTIP CONTENT (1 test) ---


  // --- DEPENDENCY ARROW TOOLTIP CONTENT (2 tests) ---

  describe('dependency arrow tooltip content', () => {
    // Decisions: [GT-70] - Arrow tooltip with dependency type and lag
    it('Arrow tooltip displays from/to tasks and the lag in hours', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'arrow',
          fromTask: 'Design review',
          toTask: 'Implementation',
          lagHours: 2,
          isCritical: false,
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Design review');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Implementation');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('+2 h');
    });

    // Decisions: [GT-110] - Arrow tooltip zero lag text
    it("Arrow tooltip shows '(no lag)' in muted text when lag is zero", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'arrow',
          dependencyType: 'Finish-to-Start',
          fromTask: 'Task A',
          toTask: 'Task B',
          lagHours: 0,
          critical: false,
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('(no lag)');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Task A');
    });
  });

  // --- TODAY MARKER TOOLTIP CONTENT (1 test) ---

  describe('today marker tooltip content', () => {
    // Decisions: [GT-80, GT-113] - Today tooltip with separate lines
    it('Today marker tooltip shows title, day of week, and date on separate lines', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'today',
          dayOfWeek: 'Thursday',
          date: 'January 30, 2026',
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Today');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Thursday');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('January 30, 2026');
    });
  });

  // --- PROJECT BAR TOOLTIP CONTENT (2 tests) ---

  describe('project bar tooltip content', () => {
    // Decisions: [GT-90] - Project tooltip fields
    it('Project bar tooltip displays project name, date range, task count, and status breakdown', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'project',
          project: { id: 'proj-a', name: 'Project Alpha' },
          dateRange: 'Q2 2025 - Q1 2026',
          taskCount: 12,
          statusBreakdown: {
            done: 3,
            in_progress: 5,
            not_started: 4,
          },
          showCriticalPath: false,
        },
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('12 tasks');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('3 done');
    });

    // Decisions: [GT-90] - Project tooltip critical path percentage
    it('Project tooltip shows critical path percentage when toggle is on', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'project',
          project: { id: 'proj-a', name: 'Project Alpha' },
          dateRange: 'Q2 2025 - Q1 2026',
          taskCount: 10,
          statusBreakdown: {
            complete: 3,
            in_progress: 4,
            pending: 3,
          },
          showCriticalPath: true,
          criticalPathPercent: 60,
        },
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('60% on critical path');
    });
  });

  // --- ERROR HANDLING (4 tests) ---

  describe('error handling', () => {
    describe('edge cases', () => {
      // Decisions: [GT-02] - Null tooltipData guard
      it('Renders nothing when tooltipData is null even if tooltipVisible is true', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: null,
          tasks: [],
          projects: [],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByTestId('gantt-tooltip-wrapper')).toHaveAttribute(
          'data-testid',
          'gantt-tooltip-wrapper'
        );
        expect(screen.getByTestId('gantt-tooltip-wrapper')).toBeEmptyDOMElement();
      });

      // Decisions: [GT-02] - Unknown tooltip type
      it('Renders tooltip container but no specific content for an unknown tooltip type', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: { type: 'unknown_type' },
          tasks: [],
          projects: [],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('');
      });

      // Decisions: [GT-10] - Missing dependencies
      it('Task tooltip renders without blocked-by section when dependencies is empty', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: {
            type: 'task',
            task: {
              id: 'proj-a-task-1',
              title: 'Standalone task',
              status: 'not_started',
              project: 'proj-a',
              hours: 16.0,
              dependencies: [],
              start: '2026-02-01T14:00:00Z',
              finish: '2026-02-02T22:00:00Z',
            },
          },
          tasks: [
            {
              id: 'proj-a-task-1',
              title: 'Standalone task',
              status: 'not_started',
              project: 'proj-a',
              hours: 16.0,
              dependencies: [],
            },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByText('Standalone task')).toBeInTheDocument();
        expect(screen.queryByText('Blocked by')).not.toBeInTheDocument();
      });

    });
  });

  // --- BOUNDARY CASES (3 tests) ---

  describe('boundary cases', () => {
    describe('edge cases', () => {
      // Decisions: [GT-10] - No progress for complete tasks
      it('Task tooltip omits progress percentage for complete tasks', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: {
            type: 'task',
            task: {
              id: 'proj-a-task-1',
              title: 'Finished work',
              status: 'done',
              project: 'proj-a',
              hours: 24.0,
              percentComplete: 100,
              dependencies: [],
              start: '2026-01-10T14:00:00Z',
              finish: '2026-01-12T22:00:00Z',
            },
          },
          tasks: [
            {
              id: 'proj-a-task-1',
              title: 'Finished work',
              status: 'done',
              project: 'proj-a',
              hours: 24.0,
              percentComplete: 100,
              dependencies: [],
            },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByText('Finished work')).toBeInTheDocument();
        expect(screen.queryByText('100%')).not.toBeInTheDocument();
      });


      // Decisions: [GT-102] - No slack when zero
      it('Summary tooltip omits slack field when slack is zero', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: {
            type: 'summary',
            task: {
              id: 'proj-a-parent',
              title: 'Critical Module',
              status: 'in_progress',
              project: 'proj-a',
              hours: 80.0,
              parent: null,
              percentComplete: 60,
              slack: 0,
              start: '2026-01-15T14:00:00Z',
              finish: '2026-02-15T22:00:00Z',
            },
          },
          tasks: [
            {
              id: 'proj-a-parent',
              title: 'Critical Module',
              status: 'in_progress',
              project: 'proj-a',
              hours: 80.0,
              parent: null,
              dependencies: [],
            },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByText('Critical Module')).toBeInTheDocument();
        expect(screen.queryByText('Slack')).not.toBeInTheDocument();
      });
    });
  });

  // --- VISUAL: SHARED TOOLTIP STYLING (6 tests) ---

  describe('shared tooltip styling', () => {
    // Decisions: [GT-05, GT-99] - Background token
    it('Tooltip uses --bg-deep token for background color', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Style test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Style test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Style test')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveStyle({
        backgroundColor: resolveToken('--bg-deep'),
      });
    });

    // Decisions: [GT-05, GT-99] - Border token
    it('Tooltip uses --border token for border color', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Border test',
            status: 'not_started',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Border test',
            status: 'not_started',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Border test')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
    });

    // Decisions: [GT-99] - Title text color
    it('Tooltip title text uses --text-primary token', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Title color test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Title color test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Title color test')).toBeInTheDocument();
      expect(screen.getByTestId('tooltip-title')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // gtt_visual_critical_path_badge_color: REMOVED — superseded by GT-118

    // Decisions: [GT-111] - Today title selection color
    it('Today marker tooltip title uses --selection token instead of --text-primary', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'today',
          dayOfWeek: 'Monday',
          date: 'March 9, 2026',
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Today');
      expect(screen.getByTestId('tooltip-title')).toHaveStyle({
        color: resolveToken('--selection'),
      });
    });

    // Decisions: [GT-112] - Project status breakdown colors
    it('Project tooltip status breakdown lines use respective status color tokens', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'project',
          project: { id: 'proj-a', name: 'Project Alpha' },
          dateRange: 'Q1 2026 - Q2 2026',
          taskCount: 12,
          statusBreakdown: {
            done: 3,
            in_progress: 5,
            not_started: 4,
          },
          showCriticalPath: false,
        },
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('status-line-done')).toHaveStyle({
        color: resolveToken('--done'),
      });
      expect(screen.getByTestId('status-line-in-progress')).toHaveStyle({
        color: resolveToken('--in-progress'),
      });
    });
  });

  // --- POSITIONING (2 tests) ---

  describe('positioning', () => {
    // Decisions: [GT-02] - Default above placement
    it('Tooltip positions above the trigger element by default', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Position test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
          position: { x: 200, y: 300 },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Position test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveAttribute(
        'data-placement',
        'above'
      );
    });

    describe('edge cases', () => {
      // Decisions: [GT-02, GT-104] - Below fallback when near top edge
      it('Tooltip falls back to below when near top viewport edge', () => {
        mockGanttContext({
          tooltipVisible: true,
          tooltipData: {
            type: 'task',
            task: {
              id: 'proj-a-task-1',
              title: 'Near top',
              status: 'not_started',
              project: 'proj-a',
              hours: 8.0,
              dependencies: [],
              start: '2026-01-15T14:00:00Z',
              finish: '2026-01-15T22:00:00Z',
            },
            position: { x: 200, y: 10 },
          },
          tasks: [
            {
              id: 'proj-a-task-1',
              title: 'Near top',
              status: 'not_started',
              project: 'proj-a',
              hours: 8.0,
              dependencies: [],
            },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        });

        render(
          <div data-testid="gantt-tooltip-wrapper">
            <GanttTooltip />
          </div>
        );

        expect(screen.getByTestId('gantt-tooltip')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-tooltip')).toHaveAttribute(
          'data-placement',
          'below'
        );
      });
    });
  });

  // --- STRUCTURAL VISUAL PROPERTIES (4 tests) ---

  describe('structural visual properties', () => {
    // Decisions: [GT-04, GT-99] - Max width 280px
    it('Tooltip container has max-width of 280px', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title:
              'A very long task description that might exceed the tooltip max width boundary',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title:
              'A very long task description that might exceed the tooltip max width boundary',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('very long task');
      expect(screen.getByTestId('gantt-tooltip')).toHaveStyle({ maxWidth: '280px' });
    });

    // Decisions: [GT-08, GT-99] - Pointer element
    it('Tooltip renders an 8px pointer triangle element', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Pointer test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Pointer test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Pointer test')).toBeInTheDocument();
      expect(screen.getByTestId('tooltip-pointer')).toBeInTheDocument();
    });

    // Decisions: [GT-103] - Fade animation class
    it('Tooltip has fade-in animation CSS class when visible', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Fade test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Fade test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Fade test')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveClass('tooltip-fade-in');
    });

    // Decisions: [GT-105] - Box shadow
    it('Tooltip has box shadow for depth separation', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Shadow test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-15T22:00:00Z',
          },
        },
        tasks: [
          {
            id: 'proj-a-task-1',
            title: 'Shadow test',
            status: 'in_progress',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
          },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Shadow test')).toBeInTheDocument();
      expect(
        screen.getByTestId('gantt-tooltip').getAttribute('style')
      ).toContain('box-shadow');
    });
  });

  // --- COMPUTED FIELD COMPLIANCE (5 tests) ---
  // GT-114 through GT-117: Eliminate phantom field access per DMS-39.


  // --- UNIFIED TOOLTIP LAYOUT (8 tests) ---
  // GT-118: Status icon + critical ring + date range

  describe('unified tooltip layout (GT-118)', () => {
    // Decisions: [GT-118] - Task tooltip unified layout
    it('Task tooltip shows name on row 1, status icon + duration on row 2, date range on row 3', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Implement data pipeline',
            status: 'in_progress',
            project: 'proj-a',
            hours: 80.0,
            percentComplete: 45,
            critical: false,
            dependencies: [],
            start: '2026-01-20T14:00:00Z',
            finish: '2026-02-10T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Implement data pipeline')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('80 h');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('45%');
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Jan 20');
      expect(screen.getByTestId('tooltip-status-icon')).toBeInTheDocument();
    });

    // Decisions: [GT-118] - Status icon data attribute
    it('Task tooltip status icon has data-status attribute matching task status', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Waiting task',
            status: 'not_started',
            project: 'proj-a',
            hours: 24.0,
            critical: false,
            dependencies: [],
            start: '2026-02-12T14:00:00Z',
            finish: '2026-02-15T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('tooltip-status-icon')).toBeInTheDocument();
      expect(screen.getByTestId('tooltip-status-icon')).toHaveAttribute(
        'data-status',
        'not_started'
      );
    });

    // Decisions: [GT-118] - No status text line
    it('Task tooltip does not render separate status text line', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Complete task',
            status: 'done',
            project: 'proj-a',
            hours: 40.0,
            critical: false,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Complete task')).toBeInTheDocument();
      expect(screen.queryByText('Complete')).not.toBeInTheDocument();
      expect(
        screen.getByTestId('tooltip-status-icon')
      ).toHaveAttribute('data-status', 'done');
    });

    // Decisions: [GT-118, GT-114] - Critical ring on status icon
    it('Task tooltip status icon has critical path ring when isCritical is true', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Critical task',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            critical: true,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(
        screen.getByTestId('tooltip-status-icon')
      ).toHaveAttribute('data-critical-path', 'true');
      expect(
        screen.getByTestId('tooltip-status-icon').getAttribute('style')
      ).toContain('box-shadow');
    });

    // Decisions: [GT-118] - No critical badge
    it("Task tooltip does not render a 'Critical path' text badge", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Critical pipeline',
            status: 'in_progress',
            project: 'proj-a',
            hours: 40.0,
            critical: true,
            dependencies: [],
            start: '2026-01-15T14:00:00Z',
            finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Critical pipeline')).toBeInTheDocument();
      expect(screen.queryByText('Critical path')).not.toBeInTheDocument();
      expect(screen.queryByTestId('critical-path-badge')).not.toBeInTheDocument();
    });

    // Decisions: [GT-118] - Date range row
    it('Task tooltip shows date range on row 3 in muted text', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Architecture review',
            status: 'not_started',
            project: 'proj-a',
            hours: 32.0,
            critical: false,
            dependencies: [],
            start: '2026-03-01T14:00:00Z',
            finish: '2026-03-05T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByText('Architecture review')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('Mar 1');
      expect(screen.getByTestId('tooltip-date-range')).toBeInTheDocument();
    });


    // Decisions: [GT-118] - Pending icon hollow
    it('Pending task status icon uses hollow circle (transparent background)', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Pending work',
            status: 'not_started',
            project: 'proj-a',
            hours: 16.0,
            critical: false,
            dependencies: [],
            start: '2026-03-10T14:00:00Z',
            finish: '2026-03-12T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(
        screen.getByTestId('tooltip-status-icon')
      ).toHaveAttribute('data-status', 'not_started');
      expect(screen.getByTestId('tooltip-status-icon')).toHaveStyle({
        borderRadius: '50%',
      });
      expect(screen.getByTestId('tooltip-status-icon')).toHaveStyle({
        background: 'transparent',
      });
    });
  });

  // --- EXECUTOR DISPLAY (8 tests) ---
  // GT-120: executor row on task/milestone tooltips
  // GT-121: scheduledResource suppression rule (redundancy evidence)

  describe('maths in the tooltip', () => {
    it("renders the title's maths, the project's name and the purpose's", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: { id: 'proj-a-task-1', title: 'Fit $\\sigma_c$', purpose: 'Bound $T_e$', status: 'in_progress', type: 'code',
                  project: 'proj-a', hours: 4, dependencies: [], owner: 'human', critical: false,
                  start: '2026-03-10T14:00:00Z', finish: '2026-03-10T18:00:00Z' },
          position: { x: 100, y: 200 },
        },
        tasks: [],
      });
      (useDashboardContext as any).mockReturnValue({ projects: [{ id: 'proj-a', name: 'The $\\alpha$ survey' }], tasks: [] });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-title').querySelectorAll('.katex').length).toBe(1);
      expect(screen.getByTestId('tooltip-project-name').querySelectorAll('.katex').length).toBe(1);
      expect(screen.getByTestId('tooltip-title').textContent).not.toContain('$');
    });
  });

  describe('executor display', () => {
    // Decisions: [GT-120, GT-121] - the human's display name as owner label
    it("Task tooltip shows the person icon, never the name, for a task the human owns", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1',
            title: 'Human-only task',
            status: 'in_progress',
            type: 'code',
            project: 'proj-a',
            hours: 24.0,
            dependencies: [],
            owner: 'human',
            critical: false,
            start: '2026-03-10T14:00:00Z',
            finish: '2026-03-13T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('data-work-class', 'human');
      expect(screen.getByTestId('tooltip-owner')).toHaveTextContent('');
    });

    // Decisions: [GT-120, GT-121] - Agent executor label
    it("Task tooltip shows the bot icon for a task the agents own unattended", () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-2',
            title: 'Agent-only task',
            status: 'in_progress',
            type: 'code',
            project: 'proj-a',
            hours: 8.0,
            dependencies: [],
            owner: 'agents',
            critical: false,
            start: '2026-03-10T14:00:00Z',
            finish: '2026-03-11T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
      expect(screen.getByTestId('tooltip-owner')).toHaveTextContent('');
    });






    // Decisions: [GT-120, GT-20] - Milestone executor display
    it('Milestone tooltip shows the owner with the diamond icon still present', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'milestone',
          task: {
            id: 'proj-a-milestone-1',
            title: 'Project review gate',
            status: 'not_started',
            type: 'meeting',
            project: 'proj-a',
            hours: 0, milestone: true,
            dependencies: [],
            owner: 'human',
            critical: false,
            start: '2026-03-20T14:00:00Z',
            finish: '2026-03-20T22:00:00Z',
          },
        },
        tasks: [],
        projects: [],
      });

      render(
        <div data-testid="gantt-tooltip-wrapper">
          <GanttTooltip />
        </div>
      );

      expect(screen.getByTestId('tooltip-owner')).toBeInTheDocument();
      expect(screen.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('data-work-class', 'human');
      expect(screen.getByTestId('tooltip-owner')).toHaveTextContent('');
      // Regression guard: diamond icon still present
      expect(screen.getByTestId('gantt-tooltip')).toHaveTextContent('\u25C6');
    });
  });

  // --- CRITICAL RING from the contract's critical flag (one network-wide definition) ---

  describe('critical ring from the critical flag', () => {

    // slug: gt_criticalRing_portfolio_uses_is_critical
    // Decisions: [DMS-61]
    it('Task tooltip critical ring follows task.critical', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: {
          type: 'task',
          task: {
            id: 'proj-a-task-1', title: 'Critical task', status: 'in_progress',
            project: 'proj-a', hours: 40.0, dependencies: [],
            critical: true, 
            start: '2026-01-15T14:00:00Z', finish: '2026-01-20T22:00:00Z',
          },
        },
        tasks: [], projects: [],
      });
      render(<div data-testid="gantt-tooltip-wrapper"><GanttTooltip /></div>);
      expect(screen.getByTestId('tooltip-status-icon')).toHaveAttribute('data-critical-path', 'true');
    });




  });

  // --- CONTRACT STATES (M1): float from instants, deadline kinds, New York dates ---

  describe('float and overrun lines', () => {
    const base = {
      id: 'proj-a-task-1', title: 'Collect conference dates', status: 'not_started', project: 'proj-a',
      type: 'admin', owner: 'agents', hours: 3, percentComplete: 0, critical: true, milestone: false,
      start: '2026-11-16T20:00:00Z', finish: '2026-11-17T15:00:00Z',
    };

    it('Overrun tooltip names the own soft deadline of the task, in the warning colour', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'overrun', task: { ...base, lateFinish: '2026-11-16T22:00:00Z', deadline: { at: '2026-11-16T22:00:00Z', kind: 'soft' }, bindingDeadline: 'proj-a-task-1' } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-late-finish')).toHaveTextContent('Late finish Nov 16, 5:00 PM');
      expect(screen.getByTestId('tooltip-overrun')).toHaveTextContent('Late for Collect conference dates (proj-a-task-1): Nov 16, 5:00 PM, soft');
      expect(screen.getByTestId('tooltip-overrun')).toHaveStyle({ color: resolveToken('--warning') });
    });

    it('Overrun tooltip names the own hard deadline of the task, in the danger colour', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'overrun', task: { ...base, lateFinish: '2026-11-16T22:00:00Z', deadline: { at: '2026-11-16T22:00:00Z', kind: 'hard' }, bindingDeadline: 'proj-a-task-1' } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-overrun')).toHaveTextContent('Late for Collect conference dates (proj-a-task-1): Nov 16, 5:00 PM, hard');
      expect(screen.getByTestId('tooltip-overrun')).toHaveStyle({ color: resolveToken('--danger') });
    });

    it('Overrun tooltip names an inherited deadline: the later task, its date and kind, in its colour', () => {
      const later = { ...base, id: 'proj-a-task-9', title: 'Submit abstract', deadline: { at: '2026-11-17T22:00:00Z', kind: 'hard' } };
      mockGanttContext({
        tooltipVisible: true,
        findTask: (slug: string) => (slug === later.id ? later : null),
        tooltipData: { type: 'overrun', task: { ...base, lateFinish: '2026-11-16T22:00:00Z', deadline: null, bindingDeadline: later.id } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-overrun')).toHaveTextContent('Late for Submit abstract (proj-a-task-9): Nov 17, 5:00 PM, hard');
      expect(screen.getByTestId('tooltip-overrun')).toHaveStyle({ color: resolveToken('--danger') });
    });

    it('Overrun tooltip says the deadline is not shown when none in the file binds', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'overrun', task: { ...base, lateFinish: '2026-11-16T22:00:00Z', deadline: null, bindingDeadline: null } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-overrun')).toHaveTextContent('Late for a deadline not shown');
    });

    it('Task tooltip shows the late finish and no overrun line for positive float', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'task', task: { ...base, lateFinish: '2026-11-19T22:00:00Z', deadline: null } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-late-finish')).toHaveTextContent('Late finish Nov 19, 5:00 PM');
      expect(screen.queryByTestId('tooltip-overrun')).not.toBeInTheDocument();
    });

    it('Task tooltip shows the date range in New York dates across a UTC day boundary', () => {
      mockGanttContext({
        tooltipVisible: true,
        // 03:00Z on 17 November is 22:00 on 16 November in New York.
        tooltipData: { type: 'task', task: { ...base, start: '2026-11-16T14:00:00Z', finish: '2026-11-17T03:00:00Z', lateFinish: null, deadline: null } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-date-range')).toHaveTextContent('Nov 16 – Nov 16');
      expect(screen.queryByTestId('tooltip-late-finish')).not.toBeInTheDocument();
    });

    it('Task tooltip shows the hours the file carries', () => {
      mockGanttContext({
        tooltipVisible: true,
        tooltipData: { type: 'task', task: { ...base, lateFinish: null, deadline: null } },
      });
      render(<GanttTooltip />);
      expect(screen.getByTestId('tooltip-hours')).toHaveTextContent('3 h');
    });
  });
});

// Task purpose in the Gantt tooltip, for tasks and milestones.
describe('GanttTooltip purpose', () => {
  const base = {
    project: 'proj-a',
    status: 'not_started',
    dependencies: [],
    start: '2026-11-16T14:00:00Z',
    finish: '2026-11-16T18:00:00Z',
    lateFinish: '2026-11-16T18:00:00Z',
    deadline: null,
  };

  it('shows the purpose in a task tooltip after the project name', () => {
    const task = { ...base, id: 'proj-a-1', title: 'Run analysis', purpose: 'Produce the figures.', hours: 4, milestone: false };
    mockGanttContext({ tooltipVisible: true, tooltipData: { type: 'task', task, position: { x: 0, y: 0 } }, tasks: [task] });
    render(<GanttTooltip />);
    const purpose = screen.getByTestId('tooltip-purpose');
    expect(purpose).toHaveTextContent('Produce the figures.');
    const project = screen.getByTestId('tooltip-project-name');
    expect(project.compareDocumentPosition(purpose) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('shows the purpose in a milestone tooltip', () => {
    const task = { ...base, id: 'proj-a-2', title: 'Draft submitted', purpose: 'Hand the draft over.', hours: 0, milestone: true };
    mockGanttContext({ tooltipVisible: true, tooltipData: { type: 'milestone', task, position: { x: 0, y: 0 } }, tasks: [task] });
    render(<GanttTooltip />);
    expect(screen.getByTestId('tooltip-purpose')).toHaveTextContent('Hand the draft over.');
  });

  it('shows no purpose line when the purpose is empty', () => {
    const task = { ...base, id: 'proj-a-3', title: 'No purpose', purpose: '', hours: 2, milestone: false };
    mockGanttContext({ tooltipVisible: true, tooltipData: { type: 'task', task, position: { x: 0, y: 0 } }, tasks: [task] });
    render(<GanttTooltip />);
    expect(screen.queryByTestId('tooltip-purpose')).not.toBeInTheDocument();
  });
});

describe('summary tooltip counts (defect from the third review)', () => {
  const parent = { id: 'pa-1', title: 'Analysis', status: 'in_progress', project: 'pa', hours: 16, parent: null, percentComplete: 25 };
  const doneChild = { id: 'pa-2', title: 'Gather', parent: 'pa-1', status: 'done', project: 'pa' };
  const openChild = { id: 'pa-3', title: 'Review', parent: 'pa-1', status: 'in_progress', project: 'pa' };

  function showSummary(ganttRows: unknown[], dataTasks: unknown[]) {
    mockGanttContext({ tooltipVisible: true, tooltipData: { type: 'summary', task: parent }, tasks: ganttRows, dataTasks });
    render(<GanttTooltip />);
  }

  it('counts the children in the data, not only the rows the Gantt shows', () => {
    // The done child is hidden by the default status filter, so the Gantt's rows omit it.
    showSummary([parent, openChild], [parent, doneChild, openChild]);
    expect(screen.getByTestId('tooltip-task-count')).toHaveTextContent('2 tasks');
    expect(screen.getByTestId('status-count-done')).toBeInTheDocument();
  });

  it('says "1 task" for one child', () => {
    showSummary([parent, openChild], [parent, openChild]);
    expect(screen.getByTestId('tooltip-task-count')).toHaveTextContent(/^1 task$/);
  });
});
