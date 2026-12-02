import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, userEvent, within } from 'storybook/test';
import DashboardShell from '../components/DashboardShell';
import { DISPLAY_NAME } from '../brand';
import { DashboardDecorator } from './DashboardDecorator';
import { inProgress } from '../tokens';
import { expectColour } from './play-helpers';

const meta = {
  title: 'Dashboard/DashboardShell',
  component: DashboardShell,
  decorators: [DashboardDecorator(undefined, { initialZoomLevel: 'week' })],
  parameters: { layout: 'fullscreen' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof DashboardShell>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the active tab and its panel, the toolbar (time controls on
// the Gantt only; Filters right after the project selector), and each tab's content ---

type Tab = 'projects' | 'gantt' | 'tasks';

async function expectShell(canvasElement: HTMLElement, tab: Tab): Promise<void> {
  const canvas = within(canvasElement);
  await expect(canvas.getByText(DISPLAY_NAME)).toBeInTheDocument();
  for (const id of ['projects', 'gantt', 'tasks'] as const) {
    const panel = canvasElement.querySelector<HTMLElement>(`#tab-${id}`);
    await expect(panel?.style.display).toBe(id === tab ? 'block' : 'none');
  }
  const active = canvasElement.querySelector<HTMLElement>(`[data-tab="${tab}"]`);
  if (active === null) throw new Error(`no tab button ${tab}`);
  await expectColour(active, 'border-bottom-color', inProgress);
  const bar = canvas.getByTestId('shared-filter-toolbar');
  const order = Array.from(bar.children).map(c => c.getAttribute('data-testid'));
  await expect(order.slice(0, 2)).toEqual(['sft-project-selector', 'sft-filters-button']);
  if (tab === 'gantt') await expect(canvas.getByTestId('sft-zoom-controls')).toBeInTheDocument();
  else await expect(canvas.queryByTestId('sft-zoom-controls')).toBeNull();
}

async function openTab(canvasElement: HTMLElement, tab: Tab): Promise<void> {
  const button = canvasElement.querySelector<HTMLElement>(`[data-tab="${tab}"]`);
  if (button === null) throw new Error(`no tab button ${tab}`);
  await userEvent.click(button);
}

/** Projects tab (default): the sticky header, the tab bar and the ProjectCard list. */
export const Default: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  play: async ({ canvasElement }) => {
    await expectShell(canvasElement, 'projects');
    const canvas = within(canvasElement);
    await expect(Array.from(canvasElement.querySelectorAll('[data-tab]')).map((b) => b.textContent)).toEqual([
      'Projects', 'Today', 'Calendar', 'Gantt', 'Tasks',
    ]);
    await expect(canvas.getByTestId('project-card-0ga8bnxh')).toBeInTheDocument();
    await expect(canvas.getByTestId('project-card-ta3jcmwy')).toBeInTheDocument();
  },
};

/** Tasks tab: the SharedFilterToolbar and the TaskPanel with its group headers. */
export const TasksTab: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  play: async ({ canvasElement }) => {
    await openTab(canvasElement, 'tasks');
    await expectShell(canvasElement, 'tasks');
    const tasks = within(canvasElement).getByTestId('tasks-tab');
    await expect(within(tasks).getByTestId('group-header-in_progress')).toBeInTheDocument();
    await expect(within(tasks).getByTestId('group-header-not_started')).toBeInTheDocument();
  },
};

/** Gantt tab: the toolbar with its time controls, and the Gantt chart. */
export const GanttTab: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  play: async ({ canvasElement }) => {
    await openTab(canvasElement, 'gantt');
    await expectShell(canvasElement, 'gantt');
    await expect(within(canvasElement).getByTestId('gantt-chart')).toBeInTheDocument();
  },
};
