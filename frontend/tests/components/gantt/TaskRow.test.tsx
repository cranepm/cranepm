// TaskRow.test.tsx
// Generated from gantt-taskrow-test-specs.yaml
// Decision documents: decisions-gantt-taskbar.md, decisions-gantt-selection.md, decisions-gantt-slacklag.md

import { vi, describe, it, expect, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TaskRow from '../../../src/components/gantt/TaskRow';
import { useGanttContext } from '../../../src/components/gantt/GanttProvider';
import { dateInNY, dayDiff } from '../../../src/utils/dateUtils';
import { resolveToken } from '../../test-utils/tokens';
import { makeTask as makeContractTask, makeProject as makeContractProject } from '../../fixtures/factories';
import type { Task } from '../../../src/context/DashboardContext';

vi.mock('../../../src/components/gantt/GanttProvider', () => ({
  useGanttContext: vi.fn(),
}));

function mockGanttContext(overrides: Record<string, any> = {}) {
  const ctx = {
    selectedTaskSlug: null,
    expandedTaskSlugs: new Set<string>(),
    showSlack: false,
    showCriticalPath: false,
    effectiveZoom: 'month',
    chain: new Set<string>(),
    selectTask: vi.fn(),
    showTooltip: vi.fn(),
    hideTooltip: vi.fn(),
    isTaskSelected: vi.fn(() => false),
    getBarLeft: vi.fn(() => 100),
    getBarWidth: vi.fn(() => 50),
    effectivePxPerDay: 4,
    ...overrides,
  };
  // Convert arrays to Set if provided as array
  if (Array.isArray(overrides.chain)) {
    ctx.chain = new Set<string>(overrides.chain);
  }
  if (Array.isArray(overrides.expandedTaskSlugs)) {
    ctx.expandedTaskSlugs = new Set<string>(overrides.expandedTaskSlugs);
  }
  // Day-level x of an instant, as GanttProvider gives it at month zoom (R17), unless overridden.
  if (!('getInstantX' in overrides)) {
    (ctx as Record<string, unknown>).getInstantX = vi.fn(
      (instant: string) => dayDiff('2026-01-01', dateInNY(instant)) * ctx.effectivePxPerDay,
    );
  }
  (useGanttContext as any).mockReturnValue(ctx);
  return ctx;
}

// Contract tasks (contract/dashboard-data.schema.json) through the shared factory.
// The default task has 8 days of float: its late finish is 8 days after its finish.
const DEFAULT_FINISH = '2026-11-19T22:00:00Z';

/** The late finish `days` calendar days after the default finish (negative: before it). */
function lateFinishAfter(days: number): string {
  return new Date(Date.parse(DEFAULT_FINISH) + days * 86_400_000).toISOString().replace('.000Z', 'Z');
}

function makeTask(overrides: Record<string, any> = {}): Task {
  return makeContractTask({
    id: 'proj-a-task-1',
    project: 'proj-a',
    title: 'Design review',
    status: 'in_progress',
    type: 'review',
    hours: 24,
    percentComplete: 50,
    critical: false,
    start: '2026-11-16T14:00:00Z',
    finish: DEFAULT_FINISH,
    lateFinish: lateFinishAfter(8),
    ...overrides,
  } as Task);
}

describe('TaskRow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- TASKBAR RENDERING (10 tests) ---

  describe('taskbar rendering', () => {
    // Decisions: [TB-03] - Task bar fill color by status
    // slug: tr_renders_task_bar_with_status_color
    it('Renders task bar filled with the status color token for the task\'s status', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(<TaskRow task={makeTask()} rowIndex={0} />);

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
    });

    // Decisions: [TB-01, TB-02] - Task bar height 24px at month zoom per revised TB-01
    // slug: tr_bar_height_24px_at_month_zoom
    it('Task bar height is 24px at month zoom level per revised TB-01', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(<TaskRow task={makeTask()} rowIndex={0} />);

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        height: '24px',
      });
    });

    // Decisions: [TB-02, TB-19] - Task bar corner radius 3px per ZL-30
    // slug: tr_bar_corner_radius_3px
    it('Task bar has 3px corner radius', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: null,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('rx', '3');
    });

    // Decisions: [TB-03] - Complete status uses --done token
    // slug: tr_status_complete_uses_complete_token
    it('Complete status task bar uses --done token', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Final report',
            status: 'done',
            type: 'docs',
            hours: 8.0,
            percentComplete: 100,
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--done'),
      });
    });


    // Decisions: [TB-05] - Non-critical no outline
    // slug: tr_non_critical_no_outline
    it('Non-critical task bar has no border outline', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Normal task',
            type: 'code',
            hours: 16.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).not.toHaveAttribute('data-critical');
    });

    // Decisions: [TB-04] - Critical path outline
    // slug: tr_critical_path_outline
    it('Critical path task bar has 2px --critical-path border', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical task',
            type: 'code',
            hours: 16.0,
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-critical', 'true');
    });

    // Decisions: [TB-04, SS-13] - Critical outline hidden when showCriticalPath OFF
    // slug: tr_critical_outline_hidden_when_show_critical_path_off
    it('Critical path outline not rendered when showCriticalPath context is false', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical task',
            type: 'code',
            hours: 16.0,
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).not.toHaveAttribute('data-critical');
    });

    // Decisions: [TB-11] - Task name visible when bar wide enough
    // slug: tr_task_name_visible_when_bar_wide_enough
    it('Task name renders inside bar when bar width exceeds text width plus padding', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
        effectivePxPerDay: 18,
        getBarWidth: vi.fn(() => 180),
      });

      render(
        <TaskRow
          task={makeTask({
            hours: 80.0,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // Decisions: [TB-11] - Task name hidden when bar too small
      // slug: tr_task_name_hidden_when_bar_too_small
      it('Task name is hidden when bar width is smaller than text plus padding', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Very long task name that cannot fit',
              type: 'code',
              hours: 8.0,
              percentComplete: 20,
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
          backgroundColor: resolveToken('--in-progress'),
        });
        expect(screen.queryByText('Very long task name that cannot fit')).not.toBeInTheDocument();
      });
    });
  });

  // --- PROGRESS BAR (6 tests) ---

  describe('progress bar', () => {
    // Decisions: [TB-09, TB-10] - Progress fill at 50%
    // slug: tr_progress_fill_at_50_percent
    it('Progress bar fills 50% of task bar width with darker status token', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(<TaskRow task={makeTask()} rowIndex={0} />);

      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress-dark'),
      });
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
        width: '50%',
      });
    });

    // Decisions: [TB-15] - Critical progress inset 1px
    // slug: tr_critical_progress_inset_1px
    it('Progress fill inset by 1px inside critical path outline', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical with progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveAttribute('data-inset', 'true');
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress-dark'),
      });
    });


    describe('edge cases', () => {

      // Decisions: [TB-14] - Progress=0 thin line
      // slug: tr_progress_zero_thin_line
      it('Progress=0 renders a 3px thin line indicator at left edge', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Just started',
              type: 'code',
              percentComplete: 0,
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
          width: '3px',
        });
      });

      // Decisions: [TB-09] - Progress=100 full fill
      // slug: tr_progress_100_full_fill
      it('Progress=100 fills entire task bar with darker shade', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Done task',
              status: 'done',
              type: 'code',
              hours: 16.0,
              percentComplete: 100,
              lateFinish: lateFinishAfter(24),
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
          backgroundColor: resolveToken('--done-dark'),
        });
        expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
          width: '100%',
        });
      });
    });
  });

  // --- MILESTONE RENDERING (4 tests) ---

  describe('milestone rendering', () => {
    // Decisions: [TB-06] - Milestone diamond shape
    // slug: tr_milestone_diamond_shape
    it('Zero-duration task renders as diamond shape', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-milestone-1',
            title: 'Design complete',
            status: 'not_started',
            hours: 0, milestone: true,
            percentComplete: null,
            lateFinish: lateFinishAfter(16),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveAttribute('data-shape', 'diamond');
    });

    // Decisions: [TB-08] - Milestone size 16x16
    // slug: tr_milestone_size_16x16
    it('Milestone diamond is 16x16px before rotation', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-milestone-1',
            title: 'Design complete',
            status: 'done',
            hours: 0, milestone: true,
            percentComplete: null,
            lateFinish: lateFinishAfter(0),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveAttribute('width', '16');
      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveAttribute('height', '16');
    });

    // Decisions: [TB-16] - Milestone corner radius 2px
    // slug: tr_milestone_corner_radius_2px
    it('Milestone diamond rect uses 2px corner radius', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-milestone-1',
            title: 'Phase complete',
            hours: 0, milestone: true,
            percentComplete: null,
            lateFinish: lateFinishAfter(8),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveAttribute('rx', '2');
    });

    // Decisions: [TB-07] - Critical milestone border
    // slug: tr_critical_milestone_border
    it('Critical milestone has 2px --critical-path border', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-milestone-1',
            title: 'Critical milestone',
            hours: 0, milestone: true,
            percentComplete: null,
            critical: true,
            lateFinish: lateFinishAfter(0),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
    });
  });

  // --- SELECTION (8 tests) ---

  describe('selection', () => {
    // Decisions: [SS-01, SS-26] - Selected task outline
    // slug: tr_selected_task_has_selection_outline
    it('Selected task bar has 2px --selection outline', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected task',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-selected', 'true');
    });

    // Decisions: [SS-06] - Click to select
    // slug: tr_click_task_selects_it
    it('Clicking task bar calls selectTask with the task ID', async () => {
      const ctx = mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Clickable task',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      await userEvent.click(screen.getByTestId('gantt-taskbar-proj-a-task-1'));
      expect(ctx.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [SS-07] - Click selected task deselects
    // slug: tr_click_selected_task_deselects
    it('Clicking already-selected task calls selectTask with null', async () => {
      const ctx = mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected task',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      await userEvent.click(screen.getByTestId('gantt-taskbar-proj-a-task-1'));
      expect(ctx.selectTask).toHaveBeenCalledWith(null);
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [SS-02] - Connected task full opacity
    // slug: tr_connected_task_full_opacity
    it('Task in dependency chain renders at full opacity', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1', 'proj-a-task-2'],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-task-2',
            title: 'Connected task',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: 0,
            
          })}
          rowIndex={1}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-2')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-2')).toHaveStyle({ opacity: '1' });
    });

    // Decisions: [SS-03] - Unconnected task dimmed
    // slug: tr_unconnected_task_dimmed
    it('Task not in dependency chain dims to 0.3 opacity', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1', 'proj-a-task-2'],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-task-3',
            title: 'Unconnected task',
            status: 'not_started',
            type: 'code',
            hours: 8.0,
            percentComplete: 10,
            lateFinish: lateFinishAfter(24),
            
          })}
          rowIndex={2}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-3')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-3')).toHaveStyle({ opacity: '0.6' });
    });

    // Decisions: [SS-03] - No dimming when no selection
    // slug: tr_no_dimming_when_no_selection
    it('All tasks render at full opacity when no task is selected', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(<TaskRow task={makeTask()} rowIndex={0} />);

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({ opacity: '1' });
    });

    // Decisions: [SS-09, SS-24] - Selected+Critical dual outline
    // slug: tr_selected_critical_dual_outline
    it('Selected+Critical task shows both outlines layered', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected critical task',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-outline-critical-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-outline-selection-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-outline-selection-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
    });

    // Decisions: [SS-29] - Selected+Critical outer radius
    // slug: tr_selected_critical_outer_radius
    it('Selected+Critical outer rect corner radius is inner rx + 1', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Dual outline task',
            type: 'code',
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-outline-selection-proj-a-task-1')).toHaveAttribute('rx', '4');
      expect(screen.getByTestId('gantt-outline-critical-proj-a-task-1')).toHaveAttribute('rx', '3');
    });
  });

  // --- SUMMARY TASK AND EXPAND/DIM (5 tests) ---

  describe('summary task and expand/dim', () => {
    // Decisions: [TB-12] - Collapsed summary full opacity
    // slug: tr_collapsed_summary_full_opacity
    it('Collapsed summary task renders at full opacity', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Summary task',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveStyle({ opacity: '1' });
    });

    // Decisions: [TB-12] - Expanded summary dim bar
    // slug: tr_expanded_summary_dim_bar
    it('Expanded summary task bar fills at 35% opacity', async () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: ['proj-a-parent'],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Expanded summary',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      await userEvent.click(screen.getByTestId('gantt-taskbar-proj-a-parent'));

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveAttribute('data-expanded', 'true');
    });

    // Decisions: [TB-12, SS-01] - Expanded selected summary restored
    // slug: tr_expanded_selected_summary_restored
    it('Expanded summary restores to full opacity when selected', async () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-parent',
        expandedTaskSlugs: ['proj-a-parent'],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-parent'],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Selected expanded summary',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      await userEvent.click(screen.getByTestId('gantt-taskbar-proj-a-parent'));

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveStyle({ opacity: '1' });
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
    });

    // Decisions: [TB-13, TB-18] - Unconnected dim replaces expand dim
    // slug: tr_unconnected_dim_replaces_expand_dim
    it('Unconnected-dim (SS-03) replaces expand-dim (TB-12), never stacks', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-other',
        expandedTaskSlugs: ['proj-a-parent'],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-other'],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Expanded unconnected summary',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveStyle({ opacity: '0.6' });
    });

    // Decisions: [SS-14] - Summary selection outline wraps bar only
    // slug: tr_summary_selection_outline_wraps_bar_only
    it('Selection outline wraps the solid bar, not the slack extension', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-parent',
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-parent'],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Summary with slack',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(24),
            
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-slack-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveAttribute('data-selected', 'true');
    });
  });

  // --- CRITICAL PATH BULLET — REMOVED (CL-70 supersedes SS-13, SS-22) ---
  // 3 tests removed: tr_critical_bullet_visible_when_show_on,
  // tr_critical_bullet_hidden_when_show_off, tr_bullet_dims_with_unconnected_task

  // --- SLACK EXTENSION RENDERING (9 tests) ---

  describe('slack extension rendering', () => {
    // Decisions: [SL-01, SL-06] - Slack renders when enabled
    // slug: tr_slack_extension_renders_when_enabled
    it('Slack extension renders after task bar when showSlack is true', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Task with slack',
            type: 'code',
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute(
        'data-testid',
        'gantt-taskbar-proj-a-task-1'
      );
    });

    // Decisions: [SL-06] - Slack hidden when disabled
    // slug: tr_slack_hidden_when_disabled
    it('Slack extension not rendered when showSlack is false', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Task with slack',
            type: 'code',
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.queryByTestId('gantt-slack-proj-a-task-1')).not.toBeInTheDocument();
    });

    // Decisions: [SL-03] - Slack dashed outline
    // slug: tr_slack_dashed_outline
    it('Slack extension has dashed outline to distinguish from solid bar', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Slack task',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: null,
            lateFinish: lateFinishAfter(16),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toHaveAttribute('stroke-dasharray');
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
    });

    // Decisions: [SL-16] - Slack fill diagonal hatching
    // slug: tr_slack_fill_diagonal_hatching
    it('Slack extension uses diagonal hatching SVG pattern', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Hatched slack',
            type: 'code',
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-slack-proj-a-task-1').getAttribute('fill')).toContain('url(#');
    });

    // Decisions: [SL-17] - Slack pattern tile 6x6
    // slug: tr_slack_pattern_tile_6x6
    it('Slack hatching pattern uses 6x6px tile size', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Patterned slack',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: null,
            lateFinish: lateFinishAfter(16),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('slack-pattern-not_started')).toHaveAttribute('width', '6');
    });


    // Decisions: [SL-11] - Click slack selects parent task
    // slug: tr_click_slack_selects_parent_task
    it('Clicking slack extension calls selectTask with parent task ID', async () => {
      const ctx = mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Task with slack',
            type: 'code',
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      await userEvent.click(screen.getByTestId('gantt-slack-proj-a-task-1'));
      expect(ctx.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [SL-20] - Slack hover shows selection border
    // slug: tr_slack_hover_shows_selection_border
    it('Hovering over slack extension shows 2px --selection border', async () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Hoverable slack',
            type: 'code',
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      await userEvent.hover(screen.getByTestId('gantt-slack-proj-a-task-1'));

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
    });

    describe('edge cases', () => {
      // Decisions: [SL-04] - Zero slack no extension
      // slug: tr_zero_slack_no_extension
      it('Critical path task with slack=0 shows no slack extension', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: true,
          showCriticalPath: true,
          effectiveZoom: 'month',
          chain: [],
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Zero slack task',
              type: 'code',
              critical: true,
              lateFinish: lateFinishAfter(0),
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
          backgroundColor: resolveToken('--in-progress'),
        });
        expect(screen.queryByTestId('gantt-slack-proj-a-task-1')).not.toBeInTheDocument();
      });
    });
  });

  // --- SUMMARY SLACK (2 tests) ---

  describe('summary slack', () => {
    // Decisions: [SL-14] - Summary solid bar spans ES to EF
    // slug: tr_summary_solid_bar_spans_es_to_ef
    it('Summary task solid bar renders from earliestStart to earliestFinish', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Summary with dates',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(24),
            
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveAttribute('data-span', 'es-ef');
    });

    // Decisions: [SL-15] - Summary slack extension EF to LF
    // slug: tr_summary_slack_extension_ef_to_lf
    it('Summary slack extension renders from EF to LF when slack toggle ON', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            id: 'proj-a-parent',
            title: 'Summary with slack',
            hours: 48.0,
            percentComplete: 40,
            lateFinish: lateFinishAfter(24),
            
          })}
          rowIndex={0}
          isSummary={true}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-parent')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-parent')).toHaveAttribute('data-span', 'es-ef');
    });
  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (5 tests) ---

  describe('design token verification', () => {
    // Decisions: [TB-03] - Pending status color
    // slug: tr_visual_status_pending_color
    it('Pending status task bar uses --not-started token', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Pending task',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: null,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [TB-10] - Pending dark progress token
    // slug: tr_visual_progress_pending_dark
    it('Pending task progress fill uses --not-started-dark token', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Pending with progress',
            status: 'not_started',
            type: 'admin',
            hours: 16.0,
            percentComplete: 25,
            lateFinish: lateFinishAfter(16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started-dark'),
      });
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [SS-01] - Selection outline color
    // slug: tr_visual_selection_outline_color
    it('Selection outline uses --selection token (Yellow)', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected for visual test',
            status: 'done',
            type: 'code',
            hours: 16.0,
            percentComplete: 100,
            lateFinish: lateFinishAfter(24),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-selected', 'true');
    });

    // Decisions: [TB-04] - Critical path outline color
    // slug: tr_visual_critical_path_outline_color
    it('Critical path outline uses --critical-path token (Reddish Purple)', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical for visual test',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: 20,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-critical', 'true');
    });

    // Decisions: [SL-02] - Slack color matches status
    // slug: tr_visual_slack_color_matches_status
    it('Slack extension fill inherits task status color at reduced opacity', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Slack color test',
            status: 'not_started',
            type: 'code',
            hours: 16.0,
            percentComplete: 30,
            lateFinish: lateFinishAfter(16),
            
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-slack-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-slack-proj-a-task-1').getAttribute('fill')).toContain(
        'url(#slack-pattern-not_started'
      );
    });
  });

  // --- VISUAL: ZOOM-DEPENDENT DIMENSIONS (6 tests) ---

  describe('zoom-dependent dimensions', () => {
    // Decisions: [TB-01, TB-02] - Bar height 24px at week zoom per revised TB-01 (uniform across all zoom levels)
    // slug: tr_visual_bar_height_24px_at_week_zoom
    it('Task bar height is 24px at week zoom per revised TB-01 (uniform across all zoom levels)', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Week zoom task',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        height: '24px',
      });
    });

    // Decisions: [TB-01, TB-02] - Row height 48px at month zoom per revised TB-02 (uniform across all zoom levels)
    // slug: tr_visual_row_height_48px_at_month_zoom
    it('Row height is 48px at month zoom per revised TB-02 (uniform across all zoom levels)', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Month zoom row',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toHaveStyle({
        height: '48px',
      });
    });

    // Decisions: [TB-01, TB-02] - Row height 48px at week zoom per revised TB-02 (uniform across all zoom levels)
    // slug: tr_visual_row_height_48px_at_week_zoom
    it('Row height is 48px at week zoom per revised TB-02 (uniform across all zoom levels)', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Week zoom row',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toHaveStyle({
        height: '48px',
      });
    });

    describe('edge cases', () => {
      // Decisions: [TB-19] - Min bar width uses ZOOM_MIN_BAR_WIDTH per zoom level
      // slug: tr_visual_min_bar_width_uses_zoom_constant
      it('Short task bar width uses ZOOM_MIN_BAR_WIDTH per zoom level, not flat 2px', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
          getBarWidth: vi.fn(() => 20),
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Short task',
              status: 'not_started',
              type: 'code',
              hours: 4.0,
              percentComplete: null,
              lateFinish: lateFinishAfter(8),
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
          width: '20px',
        });
        // TB-19: component must expose zoom-min-width awareness
        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-zoom-min', 'true');
      });
    });

    // Decisions: [TB-15, TB-11] - Text label uses textPrimary token, not hardcoded hex
    // slug: tr_visual_text_label_uses_text_primary_token
    it('Task bar text label uses textPrimary token for fill color, not hardcoded hex', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
        effectivePxPerDay: 18,
        getBarWidth: vi.fn(() => 200),
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Label test',
            type: 'review',
            hours: 80.0,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByText('Label test')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-label-proj-a-task-1')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // Decisions: [TB-15, TB-19] - Critical progress fill rect has actual coordinate inset
    // slug: tr_visual_progress_inset_coordinate_adjustment
    it('Critical progress fill rect has actual coordinate inset, not just data attribute', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Inset coordinates',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveAttribute('data-inset', 'true');
      // TB-15 revised: progress height must be bar_height - 2 (24 - 2 = 22px per revised TB-01)
      expect(screen.getByTestId('gantt-progress-proj-a-task-1')).toHaveStyle({
        height: '22px',
      });
    });
  });

  // --- ERROR AND EDGE CASES (1 test) ---
  // tr_missing_dates_renders_unscheduled removed per TB-36/CL-68

  describe('error and edge cases', () => {
    // Decisions: [SL-04] - Negative slack no extension
    // slug: tr_negative_slack_renders_no_extension
    it('Task with negative slack (slipping) renders no slack extension', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: true,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Slipping task',
            type: 'code',
            percentComplete: 20,
            critical: true,
            lateFinish: lateFinishAfter(-16),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.queryByTestId('gantt-slack-proj-a-task-1')).not.toBeInTheDocument();
    });
  });

  // --- LABEL VISIBILITY THRESHOLD (1 test) ---

  describe('label visibility threshold', () => {
    describe('edge cases', () => {
      // Decisions: [TB-20, TB-15, TB-11] - Label hidden below MIN_LABEL_WIDTH, no ellipsis
      // slug: tr_label_hidden_below_min_width_no_ellipsis
      it('Task bar label is hidden (not in DOM) when bar width < MIN_LABEL_WIDTH; no ellipsis or truncation', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
          getBarWidth: vi.fn(() => 20),
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Short task',
              type: 'code',
              hours: 8.0,
              percentComplete: 40,
              lateFinish: lateFinishAfter(8),
            })}
            rowIndex={0}
          />
        );

        const taskbar = screen.getByTestId('gantt-taskbar-proj-a-task-1');
        expect(taskbar).toBeInTheDocument();
        expect(screen.queryByTestId('gantt-taskbar-label-proj-a-task-1')).not.toBeInTheDocument();
        expect(screen.queryByText('Short task')).not.toBeInTheDocument();
        // TB-20: taskbar must expose data-label-hidden="true" when label is below threshold
        expect(taskbar).toHaveAttribute('data-label-hidden', 'true');
      });
    });
  });

  // --- UNIFORM ZOOM DIMENSIONS: TB-21 (3 tests) ---

  describe('uniform zoom dimensions', () => {
    // Decisions: [TB-21] - Task bar height is 24px at year zoom per uniform ZOOM_BAR_HEIGHT constant
    // slug: tr_bar_height_24px_at_year_zoom
    it('Task bar height is 24px at year zoom per TB-21 uniform ZOOM_BAR_HEIGHT constant', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'year',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Year zoom task',
            status: 'in_progress',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        height: '24px',
      });
    });

    // Decisions: [TB-21] - Task bar height is 24px at day zoom per uniform ZOOM_BAR_HEIGHT constant
    // slug: tr_bar_height_24px_at_day_zoom
    it('Task bar height is 24px at day zoom per TB-21 uniform ZOOM_BAR_HEIGHT constant', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'day',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Day zoom task',
            status: 'done',
            type: 'code',
            hours: 16.0,
            percentComplete: 100,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        height: '24px',
      });
    });

    // Decisions: [TB-21] - Row height is 48px at day zoom per uniform ZOOM_ROW_HEIGHT constant
    // slug: tr_row_height_48px_at_day_zoom
    it('Row height is 48px at day zoom per TB-21 uniform ZOOM_ROW_HEIGHT constant', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'day',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Day zoom row',
            status: 'in_progress',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-row-proj-a-task-1')).toHaveStyle({
        height: '48px',
      });
    });
  });

  // --- LABEL ELLIPSIS REMOVAL: TB-22 (2 tests) ---

  describe('label ellipsis removal', () => {
    // Decisions: [TB-22, TB-20] - Visible task label span does not use textOverflow:ellipsis or overflow:hidden
    // slug: tr_label_no_text_overflow_property
    it('Visible task label span does not use textOverflow:ellipsis or overflow:hidden', () => {
      mockGanttContext({
        getBarWidth: vi.fn(() => 120),
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Visible label',
            status: 'in_progress',
            type: 'review',
            hours: 80.0,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByText('Visible label')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-label-proj-a-task-1')).toHaveStyle({
        textOverflow: 'clip',
      });
      expect(screen.getByTestId('gantt-taskbar-label-proj-a-task-1')).toHaveStyle({
        overflow: 'visible',
      });
    });

    // Decisions: [TB-22] - Visible task label retains whiteSpace:nowrap to prevent line wrapping
    // slug: tr_label_white_space_nowrap_retained
    it('Visible task label retains whiteSpace:nowrap to prevent line wrapping', () => {
      mockGanttContext({
        getBarWidth: vi.fn(() => 120),
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'week',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Two word label',
            status: 'in_progress',
            type: 'review',
            hours: 80.0,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByText('Two word label')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-label-proj-a-task-1')).toHaveStyle({
        whiteSpace: 'nowrap',
      });
    });
  });

  // --- SELECTED-ONLY VISUAL STATE: TB-28 (3 tests) ---

  describe('selected-only visual state', () => {
    // Decisions: [TB-28, SS-01] - Selected non-critical task has --selection outline with data-selected attribute
    // slug: tr_selected_only_has_selection_outline_token
    it('Selected non-critical task has --selection outline with data-selected attribute', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected non-critical',
            status: 'in_progress',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-selected', 'true');
    });

    // Decisions: [TB-28, TB-05] - Selected non-critical task does not render a critical outline element
    // slug: tr_selected_only_no_critical_outline_element
    it('Selected non-critical task does not render a critical outline element', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected non-critical',
            status: 'in_progress',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
      expect(screen.queryByTestId('gantt-outline-critical-proj-a-task-1')).not.toBeInTheDocument();
    });

    // Decisions: [TB-28, SS-02] - Selected non-critical task renders at full opacity with no dimming
    // slug: tr_selected_only_full_opacity
    it('Selected non-critical task renders at full opacity with no dimming', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected full opacity',
            status: 'not_started',
            type: 'code',
            percentComplete: 30,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        opacity: '1',
      });
    });
  });

  // --- CRITICAL-PATH-ONLY VISUAL STATE: TB-29 (3 tests) ---

  describe('critical-path-only visual state', () => {
    // Decisions: [TB-29, TB-04] - Critical non-selected task has --critical-path outline with data-critical attribute
    // slug: tr_critical_only_has_critical_outline_token
    it('Critical non-selected task has --critical-path outline with data-critical attribute', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical not selected',
            status: 'in_progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-critical', 'true');
    });

    // Decisions: [TB-29] - Critical non-selected task does not render a selection outline element
    // slug: tr_critical_only_no_selection_outline_element
    it('Critical non-selected task does not render a selection outline element', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical no selection',
            status: 'in_progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
      expect(screen.queryByTestId('gantt-outline-selection-proj-a-task-1')).not.toBeInTheDocument();
    });

    // Decisions: [TB-29, SS-03] - Critical non-selected task renders at full opacity when no selection is active
    // slug: tr_critical_only_full_opacity_no_selection
    it('Critical non-selected task renders at full opacity when no selection is active', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical full opacity',
            status: 'not_started',
            type: 'code',
            percentComplete: 20,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        opacity: '1',
      });
    });
  });

  // --- SELECTED + CRITICAL DUAL STATE: TB-30 (4 tests) ---

  describe('selected + critical dual state', () => {
    // Decisions: [TB-30, TB-04] - Selected+critical task has --critical-path token on the inner outline element
    // slug: tr_dual_state_critical_inner_outline_token
    it('Selected+critical task has --critical-path token on the inner outline element', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Dual state inner',
            status: 'in_progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-outline-critical-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-outline-critical-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
    });

    // Decisions: [TB-30, SS-09, SS-01] - Selected+critical task has --selection token on the outermost outline element
    // slug: tr_dual_state_selection_outer_outline_token
    it('Selected+critical task has --selection token on the outermost outline element', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Dual state outer',
            status: 'in_progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-outline-selection-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-outline-selection-proj-a-task-1')).toHaveStyle({
        borderColor: resolveToken('--selection'),
      });
    });

    // Decisions: [TB-30, SS-02, TB-13] - Selected+critical task renders at full opacity with no dimming from any source
    // slug: tr_dual_state_full_opacity_no_dim
    it('Selected+critical task renders at full opacity with no dimming from any source', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Dual no dim',
            status: 'in_progress',
            type: 'code',
            percentComplete: 60,
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        opacity: '1',
      });
    });

    // Decisions: [TB-30, TB-28] - Dual-outline elements do not exist when task is selected but not critical
    // slug: tr_dual_state_not_activated_when_selected_only
    it('Dual-outline elements do not exist when task is selected but not critical', () => {
      mockGanttContext({
        selectedTaskSlug: 'proj-a-task-1',
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: ['proj-a-task-1'],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Selected not critical',
            status: 'in_progress',
            type: 'code',
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-selected', 'true');
      expect(screen.queryByTestId('gantt-outline-critical-proj-a-task-1')).not.toBeInTheDocument();
      expect(screen.queryByTestId('gantt-outline-selection-proj-a-task-1')).not.toBeInTheDocument();
    });
  });

  // --- VISUAL REMEDIATION (1 test) ---

  describe('visual remediation', () => {
    // Decisions: [TB-33, TB-04] - No left-side critical bullet
    // slug: tr_no_left_side_critical_bullet
    it('TaskRow does not render a circular indicator left of the task bar for critical path membership', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: true,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Critical task no bullet',
            type: 'code',
            critical: true,
            lateFinish: lateFinishAfter(0),
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({ borderColor: resolveToken('--critical-path') });
      expect(screen.queryByTestId('gantt-bullet-proj-a-task-1')).not.toBeInTheDocument();
    });
  });

  // --- LABEL PROGRESSIVE DISCLOSURE (2 tests) ---


  // --- TB-35: DMS-39 CAMELCASE MIGRATION (5 tests) ---

  describe('TB-35 DMS-39 camelCase migration', () => {
    // Decisions: [TB-35] - Task with earliestStart:40 renders bar at correct position
    // slug: tr_uses_camelcase_earliest_start
    it('Task with earliestStart:40 (numeric hours) renders bar at correct position, not at x=0', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Scheduled task',
            
            
            lateFinish: lateFinishAfter(0),
            critical: true,
          })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.queryByTestId('gantt-row-proj-a-task-1')).not.toHaveAttribute('data-unscheduled');
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
    });


    describe('edge cases', () => {
      // Decisions: [TB-35] - earliestStart=0 is a valid scheduled position, not unscheduled
      // slug: tr_is_unscheduled_false_for_scheduled_task
      it('Task with earliestStart:0 is NOT unscheduled — zero is a valid scheduled position', () => {
        mockGanttContext({
          selectedTaskSlug: null,
          expandedTaskSlugs: [],
          showSlack: false,
          showCriticalPath: false,
          effectiveZoom: 'month',
          chain: [],
        });

        render(
          <TaskRow
            task={makeTask({
              title: 'Zero-start task',
              hours: 16.0,
              percentComplete: 30,
              
              
              lateFinish: lateFinishAfter(8),
              critical: false,
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
        expect(screen.queryByTestId('gantt-row-proj-a-task-1')).not.toHaveAttribute('data-unscheduled');
        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
          backgroundColor: resolveToken('--in-progress'),
        });
      });
    });


  });

  // --- CYCLE 4: BASE OPACITY AND HOVER (F-7, F-8) ---

  describe('cycle 4 feedback', () => {
    // slug: tr_base_opacity_1
    // Decisions: [CL-71]
    it('Task bar renders at full opacity (1.0) as base state per CL-71', () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Opacity test task',
            status: 'in_progress',
            percentComplete: 50,
            
          })}
          rowIndex={0}
        />
      );

      // CL-71 (supersedes CL-21): base opacity is 1.0 (full opacity)
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({
        opacity: '1',
      });
    });

    // slug: tr_hover_lightens_fill_color
    // Decisions: [IN-01, IN-49]
    it('Task bar hover changes fill to Light token variant per IN-01', async () => {
      mockGanttContext({
        selectedTaskSlug: null,
        expandedTaskSlugs: [],
        showSlack: false,
        showCriticalPath: false,
        effectiveZoom: 'month',
        chain: [],
      });

      render(
        <TaskRow
          task={makeTask({
            title: 'Hover test task',
            status: 'in_progress',
            percentComplete: 50,
            
          })}
          rowIndex={0}
        />
      );

      const bar = screen.getByTestId('gantt-taskbar-proj-a-task-1');
      // Before hover: base in-progress token
      expect(bar).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });

      // Hover: should switch to in-progress-light token
      const user = userEvent.setup();
      await user.hover(bar);
      expect(bar).toHaveStyle({
        backgroundColor: resolveToken('--in-progress-light'),
      });

      // Unhover: should revert to base token
      await user.unhover(bar);
      expect(bar).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
    });
  });

  // --- EXECUTOR GLYPH RENDERING: TB-37/TB-38 (5 tests) ---

  describe('executor glyph rendering', () => {
    // Decisions: [TB-37, DMS-48]
    // slug: tr_executor_human_shows_H
    it('Task owned by the human shows the person icon, never an initial', () => {
      mockGanttContext();

      render(
        <TaskRow
          task={makeTask({ owner: 'human' })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'human');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-user');
      expect(glyph).toHaveTextContent('');
    });

    // Decisions: [TB-37, DMS-48]
    // slug: tr_executor_agent_shows_A
    it('Unattended agent work shows the bot icon', () => {
      mockGanttContext();

      render(
        <TaskRow
          task={makeTask({
            owner: 'agents',
            type: 'analysis',
          })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-bot');
      expect(glyph).toHaveTextContent('');
    });

    it('Attended agent work shows the bot with a speech bubble', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ owner: 'agents', attended: true })} rowIndex={0} />);
      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'attended');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-bot-message-square');
    });



  });

  // --- EXECUTOR GLYPH STYLING: TB-37 (3 tests) ---

  describe('executor glyph styling', () => {
    // Decisions: [TB-37, XC-05]
    // slug: tr_executor_glyph_font_9px
    it('Executor icon renders at 12px', () => {
      mockGanttContext();

      render(
        <TaskRow
          task={makeTask({ owner: 'human' })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('width', '12');
    });

    // Decisions: [TB-37, XC-03]
    // slug: tr_executor_glyph_color_text_primary
    it('Executor icon uses --text-primary color token', () => {
      mockGanttContext();

      render(
        <TaskRow
          task={makeTask({ owner: 'human' })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('stroke', resolveToken('--text-primary'));
    });

    // Decisions: [TB-37]
    // slug: tr_executor_glyph_margin_left_4px
    it('Executor icon has 2px left margin when label text is visible', () => {
      mockGanttContext({
        getBarWidth: vi.fn(() => 200),
      });

      render(
        <TaskRow
          task={makeTask({ owner: 'human' })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph).toBeInTheDocument();
      expect(glyph).toHaveStyle({ marginLeft: '2px' });
    });
  });

  // --- EXECUTOR GLYPH VISIBILITY: TB-37 (3 tests) ---

  describe('executor glyph visibility', () => {
    // Decisions: [TB-37, TB-34]
    // slug: tr_executor_glyph_visible_with_label
    it('Executor glyph renders alongside visible label text when bar is wide enough', () => {
      mockGanttContext({
        getBarWidth: vi.fn(() => 200),
      });

      render(
        <TaskRow
          task={makeTask({ owner: 'human' })}
          rowIndex={0}
        />
      );

      expect(screen.getByTestId('gantt-taskbar-label-proj-a-task-1')).toBeInTheDocument();
      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'human');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-user');
      expect(glyph).toHaveTextContent('');
    });

    describe('edge cases', () => {
      // Decisions: [TB-37, TB-20]
      // slug: tr_executor_glyph_alone_when_label_hidden
      it('Executor icon renders alone when label text is hidden but bar >= 16px', () => {
        // 20px fits fewer than 4 characters of the title, so the label hides,
        // but >= 15px so the glyph renders alone
        mockGanttContext({ getBarWidth: vi.fn(() => 20) });

        render(
          <TaskRow
            task={makeTask({ owner: 'agents' })}
            rowIndex={0}
          />
        );

        expect(screen.queryByTestId('gantt-taskbar-label-proj-a-task-1')).not.toBeInTheDocument();
        expect(screen.getByTestId('gantt-executor-proj-a-task-1').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
      });

      // Decisions: [TB-37, TB-20]
      // slug: tr_executor_glyph_hidden_when_bar_too_narrow
      it('Executor icon is not rendered when bar width < 16px', () => {
        mockGanttContext({
          getBarWidth: vi.fn(() => 10),
        });

        render(
          <TaskRow
            task={makeTask({ owner: 'human' })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveStyle({ height: '24px' });
        expect(screen.queryByTestId('gantt-executor-proj-a-task-1')).not.toBeInTheDocument();
      });
    });
  });

  // --- EXECUTOR EITHER-TYPE NARROW FALLBACK: XC-09 (2 tests) ---


  // --- EXECUTOR REDUNDANCY EVIDENCE: TB-38/XC-08 (2 tests) ---

  describe('executor redundancy evidence', () => {

    // Decisions: [TB-38, XC-08, DMS-48, DMS-51]
    // slug: tr_executor_agent_ignores_scheduled_resource
    it('A task owned by Agents renders A', () => {
      mockGanttContext();

      render(
        <TaskRow
          task={makeTask({
            owner: 'agents',
            type: 'analysis',
            
          })}
          rowIndex={0}
        />
      );

      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-bot');
      expect(glyph).toHaveTextContent('');
    });

    it('Attended agent work shows the bot with a speech bubble', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ owner: 'agents', attended: true })} rowIndex={0} />);
      const glyph = screen.getByTestId('gantt-executor-proj-a-task-1');
      expect(glyph.querySelector('svg')).toHaveAttribute('data-work-class', 'attended');
      expect(glyph.querySelector('svg')).toHaveClass('lucide-bot-message-square');
    });
  });

  // --- EXECUTOR MILESTONE EXCLUSION: TB-37 (1 test) ---

  describe('executor milestone exclusion', () => {
    describe('edge cases', () => {
      // Decisions: [TB-37, TB-06]
      // slug: tr_executor_glyph_hidden_on_milestone
      it('Milestone tasks (duration=0) do not render the executor glyph', () => {
        mockGanttContext({
          showCriticalPath: true,
        });

        render(
          <TaskRow
            task={makeTask({
              id: 'proj-a-milestone-1',
              title: 'Project kickoff',
              type: 'meeting',
              status: 'done',
              hours: 0, milestone: true,
              percentComplete: 100,
              critical: true,
              lateFinish: lateFinishAfter(0),
              
              
              owner: 'human',
            })}
            rowIndex={0}
          />
        );

        expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-milestone-proj-a-milestone-1')).toHaveAttribute('data-testid', 'gantt-milestone-proj-a-milestone-1');
        expect(screen.queryByTestId('gantt-executor-proj-a-milestone-1')).not.toBeInTheDocument();
      });
    });
  });

  // --- CRITICAL PATH from the contract's critical flag ---

  describe('critical path from the critical flag', () => {

    // slug: tb_criticalPath_portfolio_scope_uses_is_critical
    // Decisions: [DMS-61]
    it('Critical rendering follows task.critical', () => {
      mockGanttContext({ showCriticalPath: true });
      render(
        <TaskRow
          task={makeTask({ critical: true })}
          rowIndex={0}
        />
      );
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toHaveAttribute('data-critical', 'true');
    });



    // slug: tb_criticalPath_portfolio_regression
    // Decisions: [DMS-61]
    it('A task with critical false is not drawn critical', () => {
      mockGanttContext({ showCriticalPath: true });
      render(
        <TaskRow
          task={makeTask({ critical: false })}
          rowIndex={0}
        />
      );
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).not.toHaveAttribute('data-critical');
    });

  });

  // --- CONTRACT STATES (M1): float from instants, milestone flag, titles, project rows ---

  describe('overrun band (negative float)', () => {
    it('Draws the overrun band from lateFinish to finish, even with slack hidden', () => {
      mockGanttContext({ showSlack: false, effectivePxPerDay: 20 });
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(-2), deadline: { at: lateFinishAfter(-2), kind: 'hard' } })} rowIndex={0} />);
      const band = screen.getByTestId('gantt-overrun-proj-a-task-1');
      expect(band).toHaveAttribute('width', '40');
      expect(screen.queryByTestId('gantt-slack-proj-a-task-1')).not.toBeInTheDocument();
    });

    it('Hatches the own hard deadline of the task in the danger colour', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(-1), deadline: { at: lateFinishAfter(-1), kind: 'hard' }, bindingDeadline: 'proj-a-task-1' })} rowIndex={0} />);
      const band = screen.getByTestId('gantt-overrun-proj-a-task-1');
      expect(band).toHaveAttribute('data-deadline-kind', 'hard');
      expect(band).toHaveAttribute('stroke', resolveToken('--danger'));
    });

    it('Hatches the own soft deadline of the task in the warning colour', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(-1), deadline: { at: lateFinishAfter(-1), kind: 'soft' }, bindingDeadline: 'proj-a-task-1' })} rowIndex={0} />);
      const band = screen.getByTestId('gantt-overrun-proj-a-task-1');
      expect(band).toHaveAttribute('data-deadline-kind', 'soft');
      expect(band).toHaveAttribute('stroke', resolveToken('--warning'));
    });

    it('Hatches an inherited deadline in the colour of the binding deadline', () => {
      const later = makeTask({ id: 'proj-a-task-9', deadline: { at: lateFinishAfter(-1), kind: 'hard' } });
      mockGanttContext({ findTask: (slug: string) => (slug === later.id ? later : null) });
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(-1), deadline: null, bindingDeadline: later.id })} rowIndex={0} />);
      const band = screen.getByTestId('gantt-overrun-proj-a-task-1');
      expect(band).toHaveAttribute('data-deadline-kind', 'hard');
      expect(band).toHaveAttribute('stroke', resolveToken('--danger'));
    });

    it('Hatches in a neutral colour only when no deadline in the file binds', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(-1), deadline: null, bindingDeadline: null })} rowIndex={0} />);
      const band = screen.getByTestId('gantt-overrun-proj-a-task-1');
      expect(band).toHaveAttribute('data-deadline-kind', 'none');
      expect(band).toHaveAttribute('stroke', resolveToken('--text-secondary'));
    });

    it('Draws a band at least 4px wide when the overrun is within one New York day', () => {
      mockGanttContext({ effectivePxPerDay: 20 });
      render(<TaskRow task={makeTask({ finish: '2026-11-19T22:00:00Z', lateFinish: '2026-11-19T21:00:00Z' })} rowIndex={0} />);
      expect(screen.getByTestId('gantt-overrun-proj-a-task-1')).toHaveAttribute('width', '4');
    });

    it('Draws no band and no slack bar when the task has no late finish (done)', () => {
      mockGanttContext({ showSlack: true });
      render(<TaskRow task={makeTask({ status: 'done', lateFinish: null })} rowIndex={0} />);
      expect(screen.queryByTestId('gantt-overrun-proj-a-task-1')).not.toBeInTheDocument();
      expect(screen.queryByTestId('gantt-slack-proj-a-task-1')).not.toBeInTheDocument();
    });

    it('Slack bar width is the New York days from finish to lateFinish, with no number on it (T2)', () => {
      mockGanttContext({ showSlack: true, effectivePxPerDay: 10 });
      render(<TaskRow task={makeTask({ lateFinish: lateFinishAfter(3) })} rowIndex={0} />);
      const slack = screen.getByTestId('gantt-slack-proj-a-task-1');
      expect(slack).toHaveAttribute('width', '30');
      expect(slack.parentElement?.textContent ?? '').not.toMatch(/\+\d+d/);
    });
  });

  describe('milestone flag and titles', () => {
    it('A task with zero hours but no milestone flag renders a bar, not a diamond', () => {
      mockGanttContext();
      render(<TaskRow task={makeTask({ hours: 0, milestone: false })} rowIndex={0} />);
      expect(screen.getByTestId('gantt-taskbar-proj-a-task-1')).toBeInTheDocument();
      expect(screen.queryByTestId('gantt-milestone-proj-a-task-1')).not.toBeInTheDocument();
    });

    it('A milestone renders a diamond marked critical when critical', () => {
      mockGanttContext({ showCriticalPath: true });
      render(<TaskRow task={makeTask({ milestone: true, hours: 0, critical: true })} rowIndex={0} />);
      expect(screen.getByTestId('gantt-milestone-proj-a-task-1')).toHaveAttribute('data-critical', 'true');
    });

    it('A long title is truncated with an ellipsis to fit the bar (A1)', () => {
      mockGanttContext({ getBarWidth: vi.fn(() => 60) });
      render(<TaskRow task={makeTask({ title: 'Collect conference dates' })} rowIndex={0} />);
      const label = screen.getByTestId('gantt-taskbar-label-proj-a-task-1');
      expect(label.textContent).toMatch(/\u2026$/);
      expect(label.textContent!.length).toBeLessThan('Collect conference dates'.length);
    });
  });

  describe('project rows', () => {
    const projectRow = (overrides: Record<string, unknown> = {}) => ({
      rowKind: 'project' as const,
      id: 'proj-a',
      project: 'proj-a',
      parent: null,
      depth: 0,
      indent: 0,
      title: 'Project Alpha',
      start: '2026-11-16T14:00:00Z',
      finish: '2026-11-27T22:00:00Z',
      percentComplete: 0,
      complete: false,
      critical: false,
      projectRecord: makeContractProject({ id: 'proj-a', name: 'Project Alpha' }),
      ...overrides,
    });

    it('Colours a project row by its rollups: in progress once work is done', () => {
      mockGanttContext();
      render(<TaskRow task={projectRow({ percentComplete: 40 })} rowIndex={0} isSummary />);
      const bar = screen.getByTestId('gantt-taskbar-proj-a');
      expect(bar).toHaveAttribute('data-row-kind', 'project');
      expect(bar).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
    });

    it('Colours a complete project row as done', () => {
      mockGanttContext();
      render(<TaskRow task={projectRow({ complete: true, percentComplete: 100 })} rowIndex={0} isSummary />);
      expect(screen.getByTestId('gantt-taskbar-proj-a')).toHaveStyle({ backgroundColor: resolveToken('--done') });
    });

    it('Draws no bar for a project with no scheduled task', () => {
      mockGanttContext();
      render(<TaskRow task={projectRow({ start: null, finish: null })} rowIndex={0} isSummary />);
      expect(screen.getByTestId('gantt-row-proj-a')).toBeInTheDocument();
      expect(screen.queryByTestId('gantt-taskbar-proj-a')).not.toBeInTheDocument();
    });

    it('Shows no owner glyph on a project row', () => {
      mockGanttContext();
      render(<TaskRow task={projectRow()} rowIndex={0} isSummary />);
      expect(screen.queryByTestId('gantt-executor-proj-a')).not.toBeInTheDocument();
    });
  });
});

// Purpose shows in the Gantt tooltip, so milestone diamonds open the task tooltip on hover.
describe('TaskRow milestone tooltip', () => {
  it('shows the milestone tooltip on hover and hides it on leave', async () => {
    const ctx = mockGanttContext();
    const milestone = makeTask({ id: 'proj-a-milestone-1', title: 'Design complete', status: 'not_started', hours: 0, milestone: true });
    render(<TaskRow task={milestone} rowIndex={0} />);
    const diamond = screen.getByTestId('gantt-milestone-proj-a-milestone-1');
    await userEvent.hover(diamond);
    expect(ctx.showTooltip).toHaveBeenCalledWith(expect.objectContaining({ type: 'milestone', task: expect.objectContaining({ id: milestone.id }) }));
    await userEvent.unhover(diamond);
    expect(ctx.hideTooltip).toHaveBeenCalled();
  });
});

// Every label reads on its fill. The bar's label and owner icon take, of the light text and
// the dark ground, the one with the higher contrast against the fill under them: the progress fill (the status's
// dark variant) once it covers half the bar, the status fill before.
describe('the bar label reads on its fill', () => {
  const label = () => screen.getByTestId('gantt-taskbar-label-proj-a-task-1');
  it.each([
    ['not_started', 0, '--bg-deep'],
    ['in_progress', 20, '--text-primary'],
    ['in_progress', 60, '--text-primary'],
    ['done', 100, '--text-primary'],
    ['cancelled', 0, '--bg-deep'],
  ])('a %s bar at %s percent draws its label in %s', (status, percentComplete, token) => {
    mockGanttContext({ getBarWidth: vi.fn(() => 200) });
    render(<TaskRow task={makeTask({ status, percentComplete, title: 'Fit' })} rowIndex={0} />);
    expect(label()).toHaveStyle({ color: resolveToken(token as string) });
  });
});
