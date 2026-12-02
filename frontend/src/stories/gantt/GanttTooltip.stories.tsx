import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import GanttTooltip from '../../components/gantt/GanttTooltip';
import type { TooltipData } from '../../components/gantt/gantt-types';
import type { Task } from '../../context/DashboardContext';
import { GanttDecorator, sampleTask } from './GanttDecorator';
import { expectColour } from '../play-helpers';
import { warning } from '../../tokens';

// Each story shows the real GanttTooltip: the decorator calls showTooltip on load,
// and the tooltip appears after its 300 ms delay.

const meta = {
  title: 'Gantt/GanttTooltip',
  component: GanttTooltip,
  decorators: [GanttDecorator()],
  parameters: { layout: 'padded' },
  // A story tagged `confirmed` runs in the test suite, and its play function asserts its state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof GanttTooltip>;

export default meta;
type Story = StoryObj<typeof meta>;

const POSITION = { x: 40, y: 160 };

/** The tooltip, once its 300 ms show delay has passed. */
async function tooltip(canvasElement: HTMLElement) {
  const el = await within(canvasElement).findByTestId('gantt-tooltip', {}, { timeout: 3000 });
  return within(el);
}

function taskTooltip(task: Task): TooltipData {
  return { type: 'task', task, position: POSITION };
}

/** In-progress task on the critical path: title, status icon with critical ring, hours, percent, dates, late finish, owner. */
export const TaskTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('alpha-2')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('Implement data pipeline');
    await expect(t.getByTestId('tooltip-project-name')).toHaveTextContent('Project Alpha');
    const icon = t.getByTestId('tooltip-status-icon');
    await expect(icon).toHaveAttribute('data-status', 'in_progress');
    await expect(icon).toHaveAttribute('data-critical-path', 'true');
    await expect(t.getByTestId('tooltip-hours')).toHaveTextContent('72 h');
    await expect(t.getByText('45%')).toBeInTheDocument();
    await expect(t.getByTestId('tooltip-late-finish')).toHaveTextContent(/^Late finish /);
    await expect(t.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('aria-label', 'Unattended agents');
  },
};

/** Milestone: diamond-prefixed title, status icon, date, owner. */
export const MilestoneTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'milestone', task: sampleTask('alpha-4'), position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('\u25C6 Alpha release');
    await expect(t.queryByTestId('tooltip-hours')).toBeNull();
    await expect(t.getByTestId('tooltip-date-range').textContent).not.toContain('\u2013');
    await expect(t.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('aria-label', 'Human');
  },
};

/** Done task: no progress figure, no late finish. */
export const CompleteTask: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('alpha-1')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-status-icon')).toHaveAttribute('data-status', 'done');
    await expect(t.queryByText(/%$/)).toBeNull();
    await expect(t.queryByTestId('tooltip-float')).toBeNull();
  },
};

/** Critical task with negative float: the critical ring, and the deadline that binds its late finish. */
export const CriticalPathTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('beta-2')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-status-icon')).toHaveAttribute('data-critical-path', 'true');
    await expect(t.getByTestId('tooltip-overrun')).toHaveTextContent('Late for Load test the service (beta-2)');
  },
};

/** Summary task: child count and status counts. */
export const SummaryTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'summary', task: sampleTask('alpha-5'), position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    // Counts come from the data file: the done child counts though the default status filter hides its row.
    await expect(t.getByTestId('tooltip-task-count')).toHaveTextContent('2 tasks');
    await expect(t.getByTestId('status-count-in_progress')).toHaveTextContent('1 in progress');
    await expect(t.getByTestId('status-count-done')).toBeInTheDocument();
  },
};

/** Slack bar tooltip: the late finish, no float number. */
export const SlackTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'slack', task: sampleTask('beta-1'), position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('Set up CI/CD pipeline');
    await expect(t.getByTestId('tooltip-float')).toHaveTextContent(/^Late finish [^0-9]*\d/);
    await expect(t.queryByTestId('tooltip-overrun')).toBeNull();
  },
};

/** Overrun band tooltip: the late finish, and the task's own soft deadline named with its date and kind. */
export const OverrunTooltip: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'overrun', task: sampleTask('beta-2'), position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    const overrun = t.getByTestId('tooltip-overrun');
    await expect(overrun).toHaveTextContent('Late for Load test the service (beta-2): Nov 23, 5:00 PM, soft');
    await expectColour(overrun, 'color', warning);
    await expect(t.getByTestId('tooltip-late-finish')).toHaveTextContent(/^Late finish /);
  },
};

/** Overrun inherited from a later task's deadline: the tooltip names that task, its date and kind, in its colour. */
export const OverrunInheritedTooltip: Story = {
  decorators: [GanttDecorator({
    tooltip: {
      type: 'overrun',
      task: { ...sampleTask('beta-1'), lateFinish: '2026-11-18T22:00:00Z', critical: true, bindingDeadline: 'beta-2' },
      position: POSITION,
    },
  })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    const overrun = t.getByTestId('tooltip-overrun');
    await expect(overrun).toHaveTextContent('Late for Load test the service (beta-2): Nov 23, 5:00 PM, soft');
    await expectColour(overrun, 'color', warning);
  },
};

/** Hidden: no tooltip shown, the component renders nothing. */
export const Hidden: Story = {
  play: async ({ canvasElement }) => {
    await new Promise(resolve => setTimeout(resolve, 600));
    await expect(within(canvasElement).queryByTestId('gantt-tooltip')).toBeNull();
  },
};

/** In-progress task off the critical path, with percent. */
export const InProgressTask: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('alpha-7')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('Role-based access control');
    await expect(t.getByText('17%')).toBeInTheDocument();
    await expect(t.getByTestId('tooltip-status-icon')).not.toHaveAttribute('data-critical-path');
  },
};

/** Not-started critical task: hollow icon with the critical ring. */
export const PendingCritical: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip({ ...sampleTask('beta-1'), critical: true }) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    const icon = t.getByTestId('tooltip-status-icon');
    await expect(icon).toHaveAttribute('data-status', 'not_started');
    await expect(icon).toHaveAttribute('data-critical-path', 'true');
    await expect(t.queryByText(/%$/)).toBeNull();
  },
};

/** Owner: the human. */
export const ExecutorHuman: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('beta-1')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('aria-label', 'Human');
  },
};

/** Owner Agents. */
export const ExecutorAgent: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('alpha-3')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('aria-label', 'Unattended agents');
  },
};

/** Milestone with its owner. */
export const MilestoneWithExecutor: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'milestone', task: sampleTask('alpha-4'), position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('\u25C6 Alpha release');
    await expect(t.getByTestId('tooltip-owner').querySelector('svg')).toHaveAttribute('aria-label', 'Human');
  },
};

/** Purpose after the project name, in a task tooltip. */
export const TaskWithPurpose: Story = {
  decorators: [GanttDecorator({ tooltip: taskTooltip(sampleTask('alpha-3')) })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-purpose')).toHaveTextContent('Let the co-authors run the pipeline.');
  },
};

/** Purpose in a milestone tooltip: the diamonds open the task tooltip on hover. */
export const MilestoneWithPurpose: Story = {
  decorators: [GanttDecorator({ tooltip: { type: 'milestone', task: { ...sampleTask('alpha-4'),
    purpose: 'Mark the point where the pipeline is ready for the paper, so the analysis can start from released code.' }, position: POSITION } })],
  play: async ({ canvasElement }) => {
    const t = await tooltip(canvasElement);
    await expect(t.getByTestId('tooltip-title')).toHaveTextContent('\u25C6 Alpha release');
    await expect(t.getByTestId('tooltip-purpose')).toHaveTextContent('Mark the point where the pipeline is ready for the paper');
  },
};
