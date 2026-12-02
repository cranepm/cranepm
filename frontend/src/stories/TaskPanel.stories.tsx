import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, userEvent, within } from 'storybook/test';
import { TaskPanel } from '../components/TaskPanel';
import { DashboardDecorator, defaultMockData } from './DashboardDecorator';

const meta = {
  title: 'Dashboard/TaskPanel',
  component: TaskPanel,
  decorators: [DashboardDecorator()],
  parameters: { layout: 'fullscreen' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof TaskPanel>;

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

/** All tasks with group headers for each status (In Progress, Not Started, Done, Canceled). */
export const Default: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    statusFilter: 'all',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 9, done: 1, cancelled: 1 }, tasks: ['hnc9x8q1', ...ALL_NOT_STARTED, 'd370knsv', 'jn5w539n'], chevrons: ['hnc9x8q1'], detail: false }),
};

/** Click a task to open the detail panel alongside the task list. */
export const WithSelectedTask: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    statusFilter: 'all',
  },
  play: async ({ canvasElement }) => {
    // Click the in-progress summary task hnc9x8q1: the detail panel opens beside the list.
    await userEvent.click(within(canvasElement).getByTestId('task-hnc9x8q1'));
    await expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 9, done: 1, cancelled: 1 }, detail: true });
    // The detail panel shows the clicked task, not some other one.
    const detail = within(await within(canvasElement).findByTestId('task-detail'));
    await expect(detail.getByText('Analysis')).toBeInTheDocument();
    await expect(detail.getByText('hnc9x8q1')).toBeInTheDocument();
  },
};

/** Empty state: no tasks to display, so the empty icon and message show. */
export const Empty: Story = {
  decorators: [
    DashboardDecorator({
      tasks: [],
      projects: defaultMockData.projects,
    }),
  ],
  args: {},
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: {}, tasks: [], empty: 'No tasksNo tasks have been created yet.' }),
};

/** Filtered to show only in-progress tasks. Only the In Progress group header appears. */
export const FilteredInProgress: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    statusFilter: 'in_progress',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1 }, tasks: ['hnc9x8q1'], chevrons: ['hnc9x8q1'] }),
};

/** Filtered to a single project (the paper, fx) with all status groups. */
export const SingleProject: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    projectId: '0ga8bnxh',
    statusFilter: 'all',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 5, done: 1, cancelled: 1 }, tasks: ['hnc9x8q1', ...FX_NOT_STARTED, 'd370knsv', 'jn5w539n'] }),
};

/** Filtered to a project with fewer tasks (the talk, tk). */
export const SmallProject: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    projectId: 'ta3jcmwy',
    statusFilter: 'all',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 0, not_started: 4, done: 0, cancelled: 0 }, tasks: ['wv0fmx0q', 'vzqq7f7r', 'z4h6m1d6', 'yqkddq13'], chevrons: [] }),
};

/** Loading state: the toolbar disabled and the loading indicator shown. */
export const Loading: Story = {
  args: {
    isLoading: true,
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: {}, tasks: [], loading: true }),
};

/** Parent-child hierarchy with expand/collapse chevrons: hnc9x8q1 (Analysis) is the parent of j8x8j1cf and kvksfbxw. */
export const WithHierarchy: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    projectId: '0ga8bnxh',
    statusFilter: 'all',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: { in_progress: 1, not_started: 5, done: 1, cancelled: 1 }, tasks: ['hnc9x8q1', ...FX_NOT_STARTED, 'd370knsv', 'jn5w539n'], chevrons: ['hnc9x8q1'] }),
};

/** Empty search results after filtering. Shows "no matches" message with clear-filters button. */
export const NoMatches: Story = {
  args: {
    projectId: 'ta3jcmwy',
    statusFilter: 'done',
  },
  play: async ({ canvasElement }) => expectPanel(canvasElement, { groups: {}, tasks: [], empty: 'No tasks match the current filtersStatus: DoneClear filters' }),
};
