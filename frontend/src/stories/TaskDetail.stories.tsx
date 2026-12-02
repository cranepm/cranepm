import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import TaskDetail from '../components/TaskDetail';
import { DashboardDecorator } from './DashboardDecorator';

// Each story shows one task of the contract fixture (contract/fixtures/minimal.json),
// the default data of DashboardDecorator.

const meta = {
  title: 'Dashboard/TaskDetail',
  component: TaskDetail,
  decorators: [DashboardDecorator()],
  parameters: { layout: 'centered' },
  tags: ['autodocs', 'confirmed'],
  args: {
    onClose: fn(),
  },
} satisfies Meta<typeof TaskDetail>;

export default meta;
type Story = StoryObj<typeof meta>;

const PAPER = { name: 'Fixture paper', goal: "Show that the contract carries one small project's schedule and intent end to end." };
const TALK = { name: 'Fixture talk', goal: "Present the paper's result at the group meeting, so the contract carries a dependency between projects." };

/** Asserts the SERVES section and the acceptance criteria shown as written. */
async function servesAndCriteria(canvasElement: HTMLElement, project: { name: string; goal: string }, criteria: string): Promise<void> {
  const canvas = within(canvasElement);
  await expect(canvas.getByTestId('serves-project')).toHaveTextContent(project.name);
  await expect(canvas.getByTestId('serves-goal')).toHaveTextContent(project.goal);
  await expect(canvas.getByTestId('requirement-section')).toHaveTextContent(criteria);
}

/** A task not started, owned by the human, with acceptance criteria. */
export const Default: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 'wv0fmx0q',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('task-id')).toHaveTextContent('wv0fmx0q');
    await expect(canvas.getByTestId('task-description')).toHaveTextContent('Draft talk outline');
    await expect(canvas.getByTestId('purpose-section')).toHaveTextContent('Decide what the talk claims');
    await expect(canvas.getByTestId('requirement-section')).toHaveTextContent('ACCEPTANCE CRITERIA');
    await servesAndCriteria(canvasElement, TALK, 'Outline in the talk notes.');
    await expect(canvas.getByTestId('status-badge')).toHaveTextContent('Not Started');
    await expect(canvas.getByTestId('effort-value')).toHaveTextContent('4h');
    await expect(canvas.getByTestId('owner-value')).toHaveTextContent('Human');
  },
};

/** A task in progress, owned by Agents, 50% complete. */
export const InProgress: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 'j8x8j1cf',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('status-badge')).toHaveTextContent('In Progress');
    await expect(canvas.getByTestId('owner-value')).toHaveTextContent('Agents');
    await expect(canvas.getByText('50')).toBeInTheDocument();
    await servesAndCriteria(canvasElement, PAPER, 'Figures committed.');
  },
};

/** A done task. */
export const Complete: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 'd370knsv',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const badge = canvas.getByTestId('status-badge');
    await expect(badge).toHaveTextContent('Done');
    await expect(badge).not.toHaveAttribute('data-critical-path');
    await expect(canvas.getByText('100')).toBeInTheDocument();
    await servesAndCriteria(canvasElement, PAPER, 'Sources listed in the project notes.');
  },
};

/** A critical task (zero float): the status badge carries the critical-path marker. */
export const CriticalPath: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 'kvksfbxw',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const badge = canvas.getByTestId('status-badge');
    await expect(badge).toHaveAttribute('data-critical-path', 'true');
    await expect(badge).toHaveTextContent('Not Started');
    await servesAndCriteria(canvasElement, PAPER, 'Review notes resolved.');
  },
};

/** Predecessors and successors, including a successor in the other project (vzqq7f7r). */
export const WithDependencies: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 's45tvwmk',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const predecessors = canvas.getAllByTestId('dependency-id').map(el => el.textContent);
    await expect(predecessors).toEqual(['jn5w539n']);
    const successors = canvas.getAllByTestId('blocks-item-id').map(el => el.textContent);
    await expect(successors).toEqual(['e3vnz0s7', 'vzqq7f7r']);
    await servesAndCriteria(canvasElement, PAPER, 'Draft compiles and reads end to end.');
  },
};

/** A milestone that is a named deadline. */
export const Milestone: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  args: {
    taskSlug: 'e3vnz0s7',
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('task-description')).toHaveTextContent('Draft submitted to co-authors');
    await expect(canvas.getByTestId('effort-value')).toHaveTextContent('0h');
    await expect(canvas.getAllByTestId('dependency-id').map(el => el.textContent)).toEqual(['s45tvwmk']);
    await servesAndCriteria(canvasElement, PAPER, 'Draft sent.');
  },
};
