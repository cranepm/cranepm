import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import TaskRow from '../../components/gantt/TaskRow';
import { GanttDecorator, sampleTask } from './GanttDecorator';
import { makeTask, makeProject } from '../../../tests/fixtures/factories';
import { computed, expectColour } from '../play-helpers';
import { criticalPath, danger, done, inProgress, notStarted, selection, warning } from '../../tokens';
import { zoomPxPerDay } from '../../utils/gantt-utils';

const taskDone = sampleTask('alpha-1');
const taskInProgress = sampleTask('alpha-2');
const taskNotStarted = sampleTask('beta-1');
const taskMilestone = sampleTask('alpha-4');
const taskSummary = sampleTask('alpha-5');
const taskSoftOverrun = sampleTask('beta-2');

// Overrun band cases: negative float coloured by the deadline that binds it: a task's own hard
// deadline, and a deadline-free task feeding it, which inherits it.
const OVERRUN_PROJECT = makeProject({ id: 'ov', name: 'Overrun cases', start: '2026-11-16T14:00:00Z', finish: '2026-11-20T22:00:00Z' });
const taskHardOverrun = makeTask({
  id: 'ov-1', project: 'ov', title: 'Submit abstract',
  purpose: 'Get the talk onto the programme.',
  deadline: { at: '2026-11-18T22:00:00Z', kind: 'hard' },
  hours: 32, start: '2026-11-16T14:00:00Z', finish: '2026-11-19T22:00:00Z', lateFinish: '2026-11-18T22:00:00Z',
  bindingDeadline: 'ov-1', critical: true,
});
const taskInheritedOverrun = makeTask({
  id: 'ov-2', project: 'ov', title: 'Draft figures',
  purpose: 'Feed the abstract its figures.',
  hours: 24, start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z', lateFinish: '2026-11-17T22:00:00Z',
  bindingDeadline: 'ov-1', critical: true,
});
const OVERRUN_TASKS = [taskHardOverrun, taskInheritedOverrun];

const meta = {
  title: 'Gantt/TaskRow',
  component: TaskRow,
  decorators: [GanttDecorator()],
  parameters: { layout: 'padded' },
  // A story tagged `confirmed` runs in the test suite, and its play function asserts its state.
  tags: ['autodocs', 'confirmed'],
  argTypes: {
    rowIndex: { control: 'number' },
    isSummary: { control: 'boolean' },
  },
} satisfies Meta<typeof TaskRow>;

export default meta;
type Story = StoryObj<typeof meta>;

/** In-progress task with 45% progress, on the critical path. */
export const Default: Story = {
  args: { task: taskInProgress, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const bar = canvas.getByTestId('gantt-taskbar-alpha-2');
    await expectColour(bar, 'background-color', inProgress);
    await expect(canvas.getByTestId('gantt-progress-alpha-2').style.width).toBe('45%');
    await expect(canvas.getByTestId('gantt-executor-alpha-2').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
    await expect(bar).not.toHaveAttribute('data-critical');
  },
};

/** Done task (100% progress). Dark fill covers the full bar width. */
export const Complete: Story = {
  args: { task: taskDone, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(canvas.getByTestId('gantt-taskbar-alpha-1'), 'background-color', done);
    await expect(canvas.getByTestId('gantt-progress-alpha-1').style.width).toBe('100%');
    await expect(canvas.getByTestId('gantt-executor-alpha-1').querySelector('svg')).toHaveAttribute('data-work-class', 'human');
  },
};

/** Not-started task. Grey status colour, minimal progress indicator. */
export const Pending: Story = {
  args: { task: taskNotStarted, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(canvas.getByTestId('gantt-taskbar-beta-1'), 'background-color', notStarted);
    await expect(canvas.getByTestId('gantt-progress-beta-1').style.width).toBe('3px');
  },
};

/** Milestone (the `milestone` flag). Rendered as a rotated diamond. */
export const Milestone: Story = {
  args: { task: taskMilestone, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const diamond = canvas.getByTestId('gantt-milestone-alpha-4');
    await expect(diamond).toHaveAttribute('data-shape', 'diamond');
    await expect(diamond.style.transform).toBe('rotate(45deg)');
    await expect(canvas.queryByTestId('gantt-taskbar-alpha-4')).toBeNull();
  },
};

/** Critical task with the critical outline. */
export const CriticalPath: Story = {
  decorators: [GanttDecorator({ showCriticalPath: true })],
  args: { task: taskInProgress, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const bar = within(canvasElement).getByTestId('gantt-taskbar-alpha-2');
    await expect(bar).toHaveAttribute('data-critical', 'true');
    await expectColour(bar, 'border-top-color', criticalPath);
    await expect(computed(bar, 'border-top-width')).toBe('2px');
  },
};

/** Selected task with selection border (non-critical, critical path off). */
export const Selected: Story = {
  decorators: [GanttDecorator({ selectedTaskSlug: 'beta-1', showCriticalPath: false })],
  args: { task: taskNotStarted, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const bar = await within(canvasElement).findByTestId('gantt-taskbar-beta-1');
    await expect(bar).toHaveAttribute('data-selected', 'true');
    await expect(bar).not.toHaveAttribute('data-critical');
    await expectColour(bar, 'border-top-color', selection);
  },
};

/** Selected task that is also critical: both selection and critical outlines. */
export const SelectedAndCritical: Story = {
  decorators: [GanttDecorator({ selectedTaskSlug: 'alpha-2', showCriticalPath: true })],
  args: { task: taskInProgress, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(await canvas.findByTestId('gantt-outline-selection-alpha-2'), 'border-top-color', selection);
    await expectColour(canvas.getByTestId('gantt-outline-critical-alpha-2'), 'border-top-color', criticalPath);
  },
};

/** Positive float: the slack bar runs from finish to lateFinish, with no number on it. */
export const WithSlack: Story = {
  decorators: [GanttDecorator({ showSlack: true, showCriticalPath: false })],
  args: { task: taskNotStarted, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const slackBar = canvas.getByTestId('gantt-slack-beta-1');
    await expect(Number(slackBar.getAttribute('width'))).toBeGreaterThan(0);
    await expect(slackBar.closest('svg')?.textContent).toBe('');
    await expect(canvas.queryByTestId('gantt-overrun-beta-1')).toBeNull();
  },
};

/** Summary task (expanded): reduced opacity (0.35) when expanded and not selected. */
export const SummaryExpanded: Story = {
  decorators: [GanttDecorator({ expanded: ['alpha', 'beta', 'alpha-5'] })],
  args: { task: taskSummary, rowIndex: 0, isSummary: true },
  play: async ({ canvasElement }) => {
    const bar = await within(canvasElement).findByTestId('gantt-taskbar-alpha-5');
    await expect(bar).toHaveAttribute('data-expanded', 'true');
    await expect(bar.style.opacity).toBe('0.35');
  },
};

/** Summary task (collapsed): full opacity. */
export const SummaryCollapsed: Story = {
  args: { task: taskSummary, rowIndex: 0, isSummary: true },
  play: async ({ canvasElement }) => {
    const bar = within(canvasElement).getByTestId('gantt-taskbar-alpha-5');
    await expect(bar).toHaveAttribute('data-span', 'es-ef');
    await expect(bar).not.toHaveAttribute('data-expanded');
    await expect(bar.style.opacity).toBe('1');
  },
};

/** Summary task that is selected: selection border; the expanded dim is overridden. */
export const SummarySelected: Story = {
  decorators: [GanttDecorator({ selectedTaskSlug: 'alpha-5' })],
  args: { task: taskSummary, rowIndex: 0, isSummary: true },
  play: async ({ canvasElement }) => {
    const bar = await within(canvasElement).findByTestId('gantt-taskbar-alpha-5');
    await expect(bar).toHaveAttribute('data-selected', 'true');
    await expectColour(bar, 'border-top-color', selection);
    await expect(bar.style.opacity).toBe('1');
  },
};

/**
 * Week zoom: the bar sits at its instants in New York time: Mon 16 Nov 09:00 to
 * Fri 27 Nov 17:00 is 11 days and 8 hours, at the week's scale over the unmeasured chart area (a story has none).
 */
export const WeekZoom: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'week' })],
  args: { task: taskInProgress, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('gantt-taskbar-label-alpha-2')).toHaveTextContent('Implement data pipeline');
    const width = canvas.getByTestId('gantt-taskbar-alpha-2').getBoundingClientRect().width;
    await expect(Math.abs(width - (11 + 8 / 24) * zoomPxPerDay('week', 0, '2026-11-16'))).toBeLessThan(1.5);
  },
};

/** Quarter zoom: a task of a few days is a narrow bar; the label is hidden when too few characters fit. */
export const QuarterZoom: Story = {
  decorators: [GanttDecorator({ tasks: OVERRUN_TASKS, projects: [OVERRUN_PROJECT], zoomLevel: 'quarter' })],
  args: { task: taskHardOverrun, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('gantt-taskbar-ov-1')).toHaveAttribute('data-label-hidden', 'true');
    await expect(canvas.queryByTestId('gantt-taskbar-label-ov-1')).toBeNull();
  },
};

/** Year zoom: compact bars. */
export const YearZoom: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'year' })],
  args: { task: taskInProgress, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const bar = canvas.getByTestId('gantt-taskbar-alpha-2');
    await expect(bar).toHaveAttribute('data-label-hidden', 'true');
    await expect(bar.getBoundingClientRect().width).toBeLessThan(40);
  },
};

/** Negative float, hard deadline: the overrun band over the end of the bar, hatched in the danger colour. */
export const OverrunHardDeadline: Story = {
  decorators: [GanttDecorator({ tasks: OVERRUN_TASKS, projects: [OVERRUN_PROJECT], zoomLevel: 'week' })],
  args: { task: taskHardOverrun, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const band = within(canvasElement).getByTestId('gantt-overrun-ov-1');
    await expect(band).toHaveAttribute('data-deadline-kind', 'hard');
    await expectColour(band, 'stroke', danger);
  },
};

/** Negative float, soft deadline: the overrun band hatched in the warning colour. */
export const OverrunSoftDeadline: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'week' })],
  args: { task: taskSoftOverrun, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const band = within(canvasElement).getByTestId('gantt-overrun-beta-2');
    await expect(band).toHaveAttribute('data-deadline-kind', 'soft');
    await expectColour(band, 'stroke', warning);
  },
};

/**
 * Negative float inherited from a later task's deadline: "Draft figures" has no deadline of its
 * own; the hard deadline of "Submit abstract" (ov-1) binds it, so its band takes the danger colour.
 */
export const OverrunInheritedDeadline: Story = {
  decorators: [GanttDecorator({ tasks: OVERRUN_TASKS, projects: [OVERRUN_PROJECT], zoomLevel: 'week' })],
  args: { task: taskInheritedOverrun, rowIndex: 0 },
  play: async ({ canvasElement }) => {
    const band = within(canvasElement).getByTestId('gantt-overrun-ov-2');
    await expect(band).toHaveAttribute('data-deadline-kind', 'hard');
    await expectColour(band, 'stroke', danger);
  },
};
