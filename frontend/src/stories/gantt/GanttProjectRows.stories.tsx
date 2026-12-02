import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, userEvent, within } from 'storybook/test';
import GanttChart from '../../components/GanttChart';
import { GanttDecorator } from './GanttDecorator';
import type { Task, Project } from '../../context/DashboardContext';
import { makeTask, makeProject } from '../../../tests/fixtures/factories';
import { computed, expectColour } from '../play-helpers';
import { border, bgRowAlt, inProgress, notStarted, textPrimary, textSecondary } from '../../tokens';

const meta = {
  title: 'Gantt/GanttProjectRows',
  component: GanttChart,
  parameters: { layout: 'padded' },
  // A story tagged `confirmed` runs in the test suite, and its play function asserts its state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof GanttChart>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Projects and their tasks; project rows are built from each Project's rollups ---

const PROJECTS: Project[] = [
  makeProject({
    id: 'swp', name: 'SolarWindPy', category: 'software',
    goal: 'Keep the solar wind analysis library usable for the group.',
    start: '2026-11-09T14:00:00Z', finish: '2026-12-04T22:00:00Z', percentComplete: 40,
  }),
  makeProject({
    id: 'ahe', name: 'NH AHe Saturation Paper', category: 'research',
    goal: 'Publish the helium saturation result.',
    start: '2026-11-16T14:00:00Z', finish: '2026-12-11T22:00:00Z', percentComplete: 10,
  }),
  makeProject({
    id: 'dash', name: 'Dashboard', category: 'infrastructure',
    goal: 'See the schedule in one place.',
    start: '2026-11-23T14:00:00Z', finish: '2026-12-04T22:00:00Z', percentComplete: 0,
  }),
];

const t = (
  id: string, project: string, title: string,
  start: string, finish: string, overrides: Partial<Task> = {},
): Task => makeTask({
  id, project, title,
  start: `${start}T14:00:00Z`, finish: `${finish}T22:00:00Z`, lateFinish: `${finish}T22:00:00Z`,
  ...overrides,
});

const TASKS: Task[] = [
  t('swp-1', 'swp', 'Refactor the fitting module', '2026-11-09', '2026-11-13', { status: 'done', percentComplete: 100, lateFinish: null }),
  t('swp-2', 'swp', 'Add the plasma moments API', '2026-11-16', '2026-11-27', { status: 'in_progress', percentComplete: 30, remainingHours: 50, hours: 72, owner: 'agents' }),
  t('swp-3', 'swp', 'Write the tutorial notebook', '2026-11-30', '2026-12-04', { type: 'documentation', dependencies: [{ predecessor: 'swp-2', lagHours: 0 }] }),
  t('ahe-1', 'ahe', 'Fit the saturation curve', '2026-11-16', '2026-11-25', { status: 'in_progress', percentComplete: 20, remainingHours: 48, hours: 64, critical: true, type: 'analysis' }),
  t('ahe-2', 'ahe', 'Draft the results section', '2026-11-26', '2026-12-11', { critical: true, type: 'papers', dependencies: [{ predecessor: 'ahe-1', lagHours: 0 }] }),
  t('dash-1', 'dash', 'Storybook setup', '2026-11-23', '2026-12-04', { type: 'code' }),
];

/** All three projects collapsed: project summary bars with bold labels, sticky, with chevrons. */
export const CollapsedProjects: Story = {
  decorators: [GanttDecorator({ tasks: TASKS, projects: PROJECTS, expanded: [] })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    for (const id of ['swp', 'ahe', 'dash']) {
      const label = canvas.getByTestId(`gantt-label-${id}`);
      await expect(computed(label, 'font-weight')).toBe('600');
      await expect(computed(label, 'position')).toBe('sticky');
      await expect(canvas.getByTestId(`gantt-chevron-${id}`)).toHaveTextContent('\u25B6');
      await expect(canvas.getByTestId(`gantt-taskbar-${id}`)).toHaveAttribute('data-row-kind', 'project');
    }
    await expectColour(canvas.getByTestId('gantt-taskbar-swp'), 'background-color', inProgress);
    await expectColour(canvas.getByTestId('gantt-taskbar-dash'), 'background-color', notStarted);
    await expect(canvas.queryByTestId('gantt-label-swp-2')).toBeNull();
    await expect(canvas.queryByTestId('gantt-label-ahe-1')).toBeNull();
  },
};

/** SolarWindPy expanded by its chevron: its tasks show below; its bar dims to 0.35. */
export const OneExpanded: Story = {
  decorators: [GanttDecorator({ tasks: TASKS, projects: PROJECTS, expanded: [] })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await userEvent.click(canvas.getByTestId('gantt-chevron-swp'));
    await expect(canvas.getByTestId('gantt-chevron-swp')).toHaveTextContent('\u25BC');
    await expect(await canvas.findByTestId('gantt-label-swp-2')).toBeInTheDocument();
    await expect(canvas.getByTestId('gantt-label-swp-3')).toBeInTheDocument();
    // Done tasks are hidden by default; the other projects stay collapsed.
    await expect(canvas.queryByTestId('gantt-label-swp-1')).toBeNull();
    await expect(canvas.queryByTestId('gantt-label-ahe-1')).toBeNull();
    await expect(canvas.getByTestId('gantt-taskbar-swp').style.opacity).toBe('0.35');
  },
};

/** All projects expanded: the full hierarchy, owner glyphs on tasks only. */
export const AllExpanded: Story = {
  decorators: [GanttDecorator({ tasks: TASKS, projects: PROJECTS })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    for (const slug of ['swp-2', 'swp-3', 'ahe-1', 'ahe-2', 'dash-1']) {
      await expectColour(await canvas.findByTestId(`gantt-label-${slug}`), 'color', textPrimary);
    }
    await expect(canvas.getByTestId('gantt-executor-swp-2').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
    await expect(canvas.getByTestId('gantt-executor-ahe-1').querySelector('svg')).toHaveAttribute('data-work-class', 'human');
    for (const id of ['swp', 'ahe', 'dash']) {
      await expect(canvas.queryByTestId(`gantt-executor-${id}`)).toBeNull();
    }
  },
};

/** One project row in its normal state: --bg-row-alt background, 3px left border, secondary label colour. */
export const NormalVisualState: Story = {
  decorators: [GanttDecorator({
    tasks: TASKS.filter(task => task.project === 'swp'),
    projects: [PROJECTS[0]!],
    expanded: [],
  })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const row = canvas.getByTestId('task-row-swp');
    await expectColour(row, 'background-color', bgRowAlt);
    await expect(computed(row, 'border-left-width')).toBe('3px');
    await expectColour(row, 'border-left-color', border);
    await expectColour(canvas.getByTestId('gantt-label-swp'), 'color', textSecondary);
    await expect(canvas.getByTestId('gantt-taskbar-swp')).not.toHaveAttribute('data-critical');
  },
};

/** A project row highlighted as critical because one of its tasks is critical. */
export const CriticalPathProject: Story = {
  decorators: [GanttDecorator({
    tasks: TASKS.filter(task => task.project === 'ahe'),
    projects: [PROJECTS[1]!],
    showCriticalPath: true,
  })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(await canvas.findByTestId('gantt-taskbar-ahe')).toHaveAttribute('data-critical', 'true');
    await expect(canvas.getByTestId('gantt-taskbar-ahe-1')).toHaveAttribute('data-critical', 'true');
    await expect(canvas.getByTestId('gantt-taskbar-ahe-2')).toHaveAttribute('data-critical', 'true');
  },
};

// --- Pinned project rows: a collapsed project, then two expanded ones, in a frame that scrolls ---

const SCROLL_PROJECTS: Project[] = [
  makeProject({ id: 'quiet', name: 'Quiet project', category: 'research', start: '2026-11-16T14:00:00Z', finish: '2026-11-20T22:00:00Z' }),
  makeProject({ id: 'busy', name: 'Busy project', category: 'software', start: '2026-11-16T14:00:00Z', finish: '2026-11-27T22:00:00Z' }),
  makeProject({ id: 'next', name: 'Next project', category: 'infrastructure', start: '2026-11-16T14:00:00Z', finish: '2026-11-27T22:00:00Z' }),
];

const SCROLL_TASKS: Task[] = [
  t('quiet-1', 'quiet', 'Hidden while collapsed', '2026-11-16', '2026-11-20'),
  ...Array.from({ length: 10 }, (_, i) => t(`busy-${i + 1}`, 'busy', `Busy task ${i + 1}`, '2026-11-16', '2026-11-27')),
  ...Array.from({ length: 10 }, (_, i) => t(`next-${i + 1}`, 'next', `Next task ${i + 1}`, '2026-11-16', '2026-11-27')),
];

const twoFrames = () => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));

/**
 * A project row stays pinned under the date header only while its own section scrolls past:
 * the collapsed project scrolls off like any row, and the expanded one scrolls off with its
 * last task as the next project's row takes its place. The label column and the chart stay
 * row-aligned through scrolling, collapsing and expanding.
 */
export const PinnedWhileItsSectionScrolls: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  decorators: [GanttDecorator({ tasks: SCROLL_TASKS, projects: SCROLL_PROJECTS, expanded: ['busy', 'next'], zoomLevel: 'week', height: 320 })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const area = canvas.getByTestId('gantt-chart-area');
    await canvas.findByTestId('task-row-next-10');
    const rowHeight = canvas.getByTestId('task-row-busy').getBoundingClientRect().height;
    const top = (testId: string) => canvas.getByTestId(testId).getBoundingClientRect().top;
    const scrollTo = async (y: number) => { area.scrollTop = y; await twoFrames(); };
    /** Each row's top in the chart, checked first to match its label's top. */
    const rowTop = async (id: string) => {
      await expect(Math.abs(top(`gantt-label-${id}`) - top(`task-row-${id}`))).toBeLessThan(1);
      return top(`task-row-${id}`);
    };
    const aligned = async (ids: string[]) => { for (const id of ids) await rowTop(id); };

    // Two rows down: the collapsed project has scrolled off; the busy project's row is pinned.
    await scrollTo(2 * rowHeight);
    const pinTop = area.getBoundingClientRect().top + 32;
    await expect((await rowTop('quiet')) - pinTop).toBeCloseTo(-2 * rowHeight, 0);
    await expect((await rowTop('busy')) - pinTop).toBeCloseTo(0, 0);

    // Half a row past the busy section's end: its row has left with it, and the next row is pinned.
    await scrollTo(12.5 * rowHeight);
    await expect((await rowTop('busy')) - pinTop).toBeCloseTo(-1.5 * rowHeight, 0);
    await expect((await rowTop('next')) - pinTop).toBeCloseTo(0, 0);
    await aligned(['next-1', 'next-2', 'next-3']);

    // The sections add no stacking context, so each head's layer is set against the arrows (layers.ts).
    for (const testId of ['gantt-section-chart-busy', 'gantt-section-label-busy']) {
      const section = canvas.getByTestId(testId);
      await expect(computed(section, 'position')).toBe('static');
      await expect(computed(section, 'z-index')).toBe('auto');
    }

    // Collapsing and expanding keep the two columns row-aligned.
    await scrollTo(0);
    await userEvent.click(canvas.getByTestId('gantt-chevron-busy'));
    await expect(canvas.queryByTestId('task-row-busy-1')).toBeNull();
    await aligned(['quiet', 'busy', 'next', 'next-1', 'next-10']);
    await userEvent.click(canvas.getByTestId('gantt-chevron-busy'));
    await canvas.findByTestId('task-row-busy-1');
    await scrollTo(4 * rowHeight);
    await aligned(['busy', 'busy-5', 'busy-10', 'next', 'next-1']);
    await expect((await rowTop('busy')) - pinTop).toBeCloseTo(0, 0);
  },
};
