import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import TasksTab from '../components/TasksTab';
import { DashboardDecorator, defaultMockData } from './DashboardDecorator';

const meta = {
  title: 'Dashboard/TasksTab',
  component: TasksTab,
  decorators: [DashboardDecorator()],
  parameters: { layout: 'fullscreen' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof TasksTab>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the status groups with their counts, the tasks shown
// in order, and the panel state, from contract/fixtures/minimal.json ---

const LABELS = { in_progress: 'In Progress', not_started: 'Not Started', done: 'Done', cancelled: 'Canceled' } as const;

interface PanelState {
  groups?: Partial<Record<keyof typeof LABELS, number>>;
  tasks?: string[];
  chevrons?: string[];
  empty?: string;
  loading?: boolean;
  detail?: boolean;
}

async function expectPanel(canvasElement: HTMLElement, state: PanelState): Promise<void> {
  const canvas = within(canvasElement);
  if (state.groups !== undefined) {
    const headers = Array.from(canvasElement.querySelectorAll('[data-testid^="group-header-"]'));
    await expect(headers.map(h => h.getAttribute('data-testid'))).toEqual(
      Object.keys(state.groups).map(s => `group-header-${s}`));
    for (const [status, count] of Object.entries(state.groups)) {
      await expect(canvas.getByTestId(`group-header-${status}`)).toHaveTextContent(
        `${LABELS[status as keyof typeof LABELS]}${count}`);
    }
  }
  if (state.tasks !== undefined) {
    const rows = Array.from(canvasElement.querySelectorAll('[data-testid^="task-"]'))
      .map(t => t.getAttribute('data-testid') ?? '')
      .filter(id => /^task-[a-z]+-\d+$/.test(id));
    await expect(rows).toEqual(state.tasks.map(s => `task-${s}`));
  }
  if (state.chevrons !== undefined) {
    const chevrons = Array.from(canvasElement.querySelectorAll('[data-testid^="chevron-"]')).map(c => c.getAttribute('data-testid'));
    await expect(chevrons).toEqual(state.chevrons.map(s => `chevron-${s}`));
  }
  if (state.empty !== undefined) await expect(canvas.getByTestId('empty-state')).toHaveTextContent(state.empty);
  else await expect(canvas.queryByTestId('empty-state')).toBeNull();
  if (state.loading) await expect(canvas.getByTestId('loading-indicator')).toHaveTextContent('Loading...Please wait...');
  else await expect(canvas.queryByTestId('loading-indicator')).toBeNull();
  if (state.detail !== undefined) {
    if (state.detail) await expect(await canvas.findByTestId('task-detail')).toBeInTheDocument();
    else await expect(canvas.queryByTestId('task-detail')).toBeNull();
  }
}

// The fixture's visible rows: hnc9x8q1 (a summary, collapsed over j8x8j1cf and kvksfbxw) heads In Progress.
const ALL_NOT_STARTED = ['s45tvwmk', 'e3vnz0s7', 'f84kdjss', 'qm4gpp99', '24z3375t', 'wv0fmx0q', 'vzqq7f7r', 'z4h6m1d6', 'yqkddq13'];
const FX_NOT_STARTED = ['s45tvwmk', 'e3vnz0s7', 'f84kdjss', 'qm4gpp99', '24z3375t'];

/**
 * Default state: all tasks flow through to TaskPanel (no filters active).
 * TasksTab renders a container div with data-testid="tasks-tab" wrapping TaskPanel.
 */
export const Default: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 9 }, tasks: ['hnc9x8q1', ...ALL_NOT_STARTED], chevrons: ['hnc9x8q1'] }),
};

/**
 * With a custom className applied to the container element.
 * The component that renders the tab lays it out through className.
 */
export const WithClassName: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    className: 'custom-layout',
  },
  decorators: [DashboardDecorator()],
  play: async ({ canvasElement }) => {
    await expect(within(canvasElement).getByTestId('tasks-tab')).toHaveClass('custom-layout');
    await expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 9 }, tasks: ['hnc9x8q1', ...ALL_NOT_STARTED] });
  },
};

/**
 * Empty state: no tasks in context. TaskPanel receives an empty array
 * and renders its empty state display.
 */
export const EmptyTasks: Story = {
  decorators: [
    DashboardDecorator({
      tasks: [],
      projects: defaultMockData.projects,
    }),
  ],
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: {}, tasks: [], empty: 'No tasksNo tasks have been created yet.' }),
};

/**
 * Single project tasks: only the paper project's tasks (fx) in context.
 * Since TasksTab filters are not active (defaults to passthrough),
 * all provided tasks flow through to TaskPanel.
 */
export const SingleProjectTasks: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  decorators: [
    DashboardDecorator({
      tasks: defaultMockData.tasks.filter((t) => t.project === '0ga8bnxh'),
      projects: defaultMockData.projects,
    }),
  ],
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 5 }, tasks: ['hnc9x8q1', ...FX_NOT_STARTED] }),
};

/**
 * Mixed status tasks: the fixture's tasks cover every status, grouped by TaskPanel; the
 * default filters hide done and cancelled tasks, so In Progress and Not Started show.
 */
export const MixedStatuses: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  decorators: [DashboardDecorator()],
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 9 }, tasks: ['hnc9x8q1', ...ALL_NOT_STARTED] }),
};
