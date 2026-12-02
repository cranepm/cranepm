import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import ProjectCard from '../components/ProjectCard';
import { DashboardDecorator, defaultMockData } from './DashboardDecorator';
import type { Project, Task } from '../context/DashboardContext';
import { makeProject, makeTask } from '../../tests/fixtures/factories';
import { computed, expectColour } from './play-helpers';
import { danger, done as doneColour, warning } from '../tokens';

// The card counts its project's tasks from the context, so each story builds the contract tasks
// behind the state it shows. Data: contract objects from the test factories; the data date is the
// fixture's, 2026-11-16T14:00:00Z (Monday 09:00 New York).

interface Counts { done?: number; in_progress?: number; not_started?: number; cancelled?: number }

function leafTasks(projectId: string, counts: Counts, extra: Partial<Task> = {}): Task[] {
  const tasks: Task[] = [];
  for (const status of ['done', 'in_progress', 'not_started', 'cancelled'] as const) {
    for (let i = 0; i < (counts[status] ?? 0); i++) {
      const n = tasks.length + 1;
      tasks.push(makeTask({ id: `${projectId}-${n}`, project: projectId, title: `Task ${n}`, status, ...extra }));
    }
  }
  return tasks;
}

/** A story's args and decorator: the project, and the context tasks behind its counts. */
function cardStory(project: Project, tasks: Task[], isSelected = false): Story {
  return {
    args: { project, isSelected },
    decorators: [DashboardDecorator({ projects: [project], tasks })],
  };
}

const meta = {
  title: 'Dashboard/ProjectCard',
  component: ProjectCard,
  decorators: [DashboardDecorator()],
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: {
    onSelect: fn(),
  },
} satisfies Meta<typeof ProjectCard>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the card state each confirmed story shows ---

interface CardState {
  icon?: string;
  done?: string;
  inProgress?: number | null;
  notStarted?: number | null;
  critical?: number | null;
  subtitle?: string | null;
  deadline?: { text: RegExp; colour: string } | null;
  selected?: boolean;
  goal?: string | null;
  percent?: number;
}

async function expectCard(canvasElement: HTMLElement, state: CardState): Promise<void> {
  const canvas = within(canvasElement);
  if (state.icon !== undefined) {
    await expect(canvas.getByTestId('type-icon').querySelector('svg')).toHaveClass(`lucide-${state.icon}`);
  }
  if (state.done !== undefined) await expect(canvas.getByTestId('metric-value')).toHaveTextContent(state.done);
  const count = async (id: string, n: number | null | undefined, word: string) => {
    if (n === undefined) return;
    if (n === null) await expect(canvas.queryByTestId(id)).toBeNull();
    else await expect(canvas.getByTestId(id)).toHaveTextContent(`${n} ${word}`);
  };
  await count('inline-status-item-in_progress', state.inProgress, 'in progress');
  await count('inline-status-item-not_started', state.notStarted, 'not started');
  await count('inline-status-item-critical', state.critical, 'critical');
  if (state.subtitle === null) await expect(canvas.queryByTestId('critical-subtitle')).toBeNull();
  else if (state.subtitle !== undefined) await expect(canvas.getByTestId('critical-subtitle')).toHaveTextContent(`\u2192 ${state.subtitle}`);
  if (state.deadline === null) await expect(canvas.queryByTestId('deadline-alert')).toBeNull();
  else if (state.deadline !== undefined) {
    const alert = canvas.getByTestId('deadline-alert');
    await expect(alert.textContent).toMatch(state.deadline.text);
    await expectColour(alert, 'color', state.deadline.colour);
  }
  if (state.selected !== undefined) {
    if (state.selected) await expect(canvas.getByTestId('selected-indicator')).toBeInTheDocument();
    else await expect(canvas.queryByTestId('selected-indicator')).toBeNull();
  }
  if (state.goal === null) await expect(canvas.queryByTestId('project-goal')).toBeNull();
  else if (state.goal !== undefined) await expect(canvas.getByTestId('project-goal')).toHaveTextContent(state.goal);
  if (state.percent !== undefined) await expect(canvas.getByTestId('percentage-text')).toHaveTextContent(`${state.percent}%`);
}

/** A confirmed story's play function asserting its card state. */
function card(state: CardState): Story['play'] {
  return async ({ canvasElement }) => expectCard(canvasElement, state);
}

const alpha = makeProject({ id: 'alpha', name: 'Alpha Platform', category: 'software', percentComplete: 25 });

/** The fixture's paper project: counts, critical tasks and a named deadline, all from the contract fixture. */
export const Default: Story = {
  args: { project: defaultMockData.projects[0]!, isSelected: false },
  play: card({ icon: 'chart-line', subtitle: 'Run analysis' }),
};

export const WithHighProgress: Story = {
  ...cardStory(
  makeProject({ id: 'high', name: 'Nearly Done Project', category: 'software', percentComplete: 90 }),
  leafTasks('high', { done: 18, in_progress: 2 }),
),
  play: card({ icon: 'code-xml', done: '18/20', inProgress: 2, notStarted: null, critical: null, subtitle: null, deadline: null, percent: 90 }),
};

export const WithLowProgress: Story = {
  ...cardStory(
  makeProject({ id: 'low', name: 'Just Started Project', category: 'research', percentComplete: 8 }),
  leafTasks('low', { done: 1, in_progress: 1, not_started: 10 }),
),
  play: card({ icon: 'chart-line', done: '1/12', inProgress: 1, notStarted: 10, percent: 8 }),
};

/** Critical tasks and a hard deadline within a week: the critical count's pink left bar, the next critical task and the hard deadline's red alert. */
export const WithCriticalTasks: Story = {
  ...cardStory(
  makeProject({ id: 'crit', name: 'Critical Deadline Project', category: 'software', percentComplete: 30 }),
  [
    ...leafTasks('crit', { done: 2, not_started: 3 }),
    makeTask({ id: 'crit-9', project: 'crit', title: 'Client deliverable', status: 'in_progress', critical: true,
      start: '2026-11-16T14:00:00Z', deadline: { at: '2026-11-19T22:00:00Z', kind: 'hard' } }),
  ],
),
  play: card({ done: '2/6', critical: 1, subtitle: 'Client deliverable', deadline: { text: /CLIENT DELIVERABLE: 3 days/, colour: danger } }),
};

export const WithManyTasks: Story = {
  ...cardStory(
  makeProject({ id: 'many', name: 'Large Scale Migration', category: 'software', percentComplete: 46 }),
  leafTasks('many', { done: 22, in_progress: 12, not_started: 14 }),
),
  play: card({ done: '22/48', inProgress: 12, notStarted: 14, percent: 46 }),
};

export const Selected: Story = {
  ...cardStory(alpha, leafTasks('alpha', { done: 1, in_progress: 2, not_started: 2 }), true),
  play: card({ selected: true, done: '1/5' }),
};

export const ProposalType: Story = {
  ...cardStory(
  makeProject({ id: 'prop', name: 'Grant Proposal', category: 'proposal', percentComplete: 33 }),
  leafTasks('prop', { done: 1, in_progress: 1, not_started: 1 }),
),
  play: card({ icon: 'text-initial' }),
};

export const InfrastructureType: Story = {
  ...cardStory(
  makeProject({ id: 'infra', name: 'CI/CD Pipeline', category: 'infrastructure', percentComplete: 38 }),
  leafTasks('infra', { done: 3, in_progress: 3, not_started: 2 }),
),
  play: card({ icon: 'layers' }),
};

export const ServiceType: Story = {
  ...cardStory(
  makeProject({ id: 'svc', name: 'Department Review Committee', category: 'service', percentComplete: 50 }),
  leafTasks('svc', { done: 2, in_progress: 1, not_started: 1 }),
),
  play: card({ icon: 'handshake' }),
};

export const TravelType: Story = {
  ...cardStory(
  makeProject({ id: 'trv', name: 'AGU Fall Meeting', category: 'travel', percentComplete: 67 }),
  leafTasks('trv', { done: 4, in_progress: 1, not_started: 1 }),
),
  play: card({ icon: 'plane' }),
};

export const AdminType: Story = {
  ...cardStory(
  makeProject({ id: 'adm', name: 'Annual Performance Reviews', category: 'admin', percentComplete: 70 }),
  leafTasks('adm', { done: 7, in_progress: 2, not_started: 1 }),
),
  play: card({ icon: 'clipboard-check' }),
};

/** A category the frontend has no icon for: the neutral FileQuestionMark icon. */
export const UnknownCategory: Story = {
  ...cardStory(
  makeProject({ id: 'unk', name: 'Dojo Seminar Series', category: 'teaching', percentComplete: 20 }),
  leafTasks('unk', { done: 1, in_progress: 1, not_started: 3 }),
),
  play: card({ icon: 'file-question-mark', done: '1/5', inProgress: 1, notStarted: 3, percent: 20 }),
};

/** Selected, with a soft deadline between one and two weeks away: the clock, in the soft deadline's orange. */
export const SelectedWithDeadline: Story = {
  ...cardStory(
  makeProject({ id: 'sel', name: 'Selected + Deadline', category: 'research', percentComplete: 33 }),
  [
    ...leafTasks('sel', { done: 2, in_progress: 1, not_started: 2 }),
    makeTask({ id: 'sel-9', project: 'sel', title: 'Quarterly review', status: 'in_progress',
      deadline: { at: '2026-11-26T22:00:00Z', kind: 'soft' } }),
  ],
  true,
),
  play: card({ selected: true, deadline: { text: /Quarterly review: 10 days/, colour: warning } }),
};

/** A named deadline: a milestone whose title names it; the countdown runs from the data date. */
export const NamedDeadlineCountdown: Story = {
  ...cardStory(
  makeProject({ id: 'nd', name: 'Paper Submission', category: 'research', percentComplete: 60 }),
  [
    ...leafTasks('nd', { done: 3, in_progress: 1 }),
    makeTask({ id: 'nd-9', project: 'nd', title: 'Draft submitted to co-authors', milestone: true, hours: 0,
      deadline: { at: '2026-11-20T22:00:00Z', kind: 'hard' } }),
  ],
),
  play: card({ deadline: { text: /DRAFT SUBMITTED TO CO-AUTHORS: 4 days/, colour: danger } }),
};

export const AllComplete: Story = {
  ...cardStory(
  makeProject({ id: 'done', name: 'Fully Completed Project', category: 'research', percentComplete: 100, complete: true }),
  leafTasks('done', { done: 6 }),
),
  play: async ({ canvasElement }) => {
    await expectCard(canvasElement, { done: '6/6', inProgress: null, notStarted: null, percent: 100 });
    // A complete bar takes the done colour.
    const canvas = within(canvasElement);
    await expectColour(canvas.getByTestId('coverage-fill'), 'background-color', doneColour);
    await expectColour(canvas.getByTestId('percentage-text'), 'color', doneColour);
  },
};

/** Several critical tasks: the next critical task is the one with the earliest start that is not done. */
export const WithCriticalPath: Story = {
  ...cardStory(
  makeProject({ id: 'cp', name: 'Critical Path Demo', category: 'software', percentComplete: 25 }),
  [
    makeTask({ id: 'cp-1', project: 'cp', title: 'Design API schema', status: 'done', critical: true, start: '2026-11-12T14:00:00Z' }),
    makeTask({ id: 'cp-2', project: 'cp', title: 'Implement OAuth2 auth flow', status: 'in_progress', critical: true, start: '2026-11-16T14:00:00Z' }),
    makeTask({ id: 'cp-3', project: 'cp', title: 'Build data pipeline', status: 'not_started', critical: true, start: '2026-11-18T14:00:00Z' }),
    makeTask({ id: 'cp-4', project: 'cp', title: 'Write docs', status: 'not_started', critical: false, start: '2026-11-17T14:00:00Z' }),
  ],
),
  play: card({ critical: 3, subtitle: 'Implement OAuth2 auth flow' }),
};

export const NoCriticalTasks: Story = {
  ...cardStory(alpha, leafTasks('alpha', { done: 1, in_progress: 2, not_started: 2 })),
  play: card({ critical: null, subtitle: null, selected: false }),
};

/** Every task cancelled: the card is dimmed and badged, counted from the tasks (a display derivation). */
export const AllCancelled: Story = {
  ...cardStory(
  makeProject({ id: 'radiant', name: 'Radiant', category: 'software' }),
  leafTasks('radiant', { cancelled: 6 }, { start: null, finish: null, lateFinish: null }),
  ),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('status-badge-canceled')).toHaveTextContent('canceled');
    await expect(computed(canvas.getByTestId('project-card-radiant'), 'opacity')).toBe('0.5');
    await expect(canvas.queryByTestId('metrics-section')).toBeNull();
  },
};

/** Goal below the name, above the next critical task. */
export const WithGoal: Story = {
  ...cardStory(
  makeProject({ id: 'goal', name: 'Solar wind paper', category: 'research', percentComplete: 40,
    goal: 'Show how the solar wind helium abundance tracks the solar cycle.' }),
  leafTasks('goal', { done: 2, in_progress: 1, not_started: 2 }),
),
  play: card({ goal: 'Show how the solar wind helium abundance tracks the solar cycle.' }),
};

/** A long goal wraps across lines. */
export const WithLongGoal: Story = {
  ...cardStory(
  makeProject({ id: 'longgoal', name: 'Instrument handbook', category: 'documentation', percentComplete: 10,
    goal: 'Give every member of the instrument team one place to learn how the instrument is operated, calibrated and analysed, so that new members can start work without asking the original authors.' }),
  leafTasks('longgoal', { done: 1, not_started: 4 }),
),
  play: card({
    icon: 'file-question-mark',
    goal: 'Give every member of the instrument team one place to learn how the instrument is operated, calibrated and analysed, so that new members can start work without asking the original authors.',
  }),
};
