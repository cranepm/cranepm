import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import TaskCard from '../components/TaskCard';
import type { Task } from '../context/DashboardContext';
import { bgPage, bgSelected, border, criticalPath, selection } from '../tokens';
import { computed, expectColour } from './play-helpers';
import { DashboardDecorator, mockTasks } from './DashboardDecorator';
import { makeTask } from '../../tests/fixtures/factories';

// TaskCard reads its project and children from the dashboard context. Most stories show a task
// of the contract fixture (contract/fixtures/minimal.json), the decorator's default data.

function fixtureTask(slug: string): Task {
  const task = mockTasks.find((t) => t.id === slug);
  if (task === undefined) throw new Error(`no fixture task ${slug}`);
  return task;
}

const meta = {
  title: 'Components/TaskCard',
  component: TaskCard,
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story) => (
      <div style={{ backgroundColor: bgPage, padding: '24px', minWidth: '360px' }}>
        <Story />
      </div>
    ),
    DashboardDecorator(),
  ],
  args: {
    task: fixtureTask('j8x8j1cf'),
    isSelected: false,
    depth: 0,
  },
} satisfies Meta<typeof TaskCard>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the card state each confirmed story shows, entered by
// hand from contract/fixtures/minimal.json (dates in New York) ---

interface CardState {
  id: string;
  title?: string;
  purpose?: string | null;
  type?: string;
  hours?: string;
  dates?: string | null;
  owner?: string; // the owner icon's aria-label: its class's label, such as Human or Unattended agents
  project?: string;
  icon?: string;
  diamond?: boolean;
  critical?: boolean;
  selected?: boolean;
  indent?: number;
  progress?: number;
  summary?: string;
}

function card(state: CardState): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const id = (part: string) => `task-card-${part}${part ? '-' : ''}${state.id}`;
    const root = canvas.getByTestId(`task-card-${state.id}`);
    const text = async (part: string, value: string | undefined) => {
      if (value !== undefined) await expect(canvas.getByTestId(id(part)).textContent.trim()).toBe(value);
    };
    await text('description', state.title);
    await text('type-badge', state.type);
    await text('duration', state.hours);
    // Who does the work is an icon, named by its class's label.
    if (state.owner !== undefined) {
      await expect(canvas.getByTestId(id('owner-badge')).textContent.trim()).toBe('');
      await expect(canvas.getByTestId(id('owner-badge')).querySelector('svg')).toHaveAttribute('aria-label', state.owner);
    }
    await text('project-badge', state.project);
    if (state.purpose === null) await expect(canvas.queryByTestId(id('purpose'))).toBeNull();
    else await text('purpose', state.purpose);
    if (state.dates === null) await expect(canvas.queryByTestId(id('date-range'))).toBeNull();
    else if (state.dates !== undefined) await expect(canvas.getByTestId(id('date-range')).textContent).toBe(state.dates);
    if (state.diamond) await expect(canvas.getByTestId(id('status-icon'))).toHaveTextContent('\u25C6');
    if (state.icon !== undefined) {
      await expect(canvas.getByTestId(id('header')).querySelector('svg')).toHaveClass(`lucide-${state.icon}`);
    }
    if (state.critical !== undefined) {
      await expectColour(root, 'border-left-color', state.critical ? criticalPath : state.selected ? selection : border);
      await expect(computed(root, 'border-left-width')).toBe(state.critical ? '3px' : '2px');
    }
    if (state.selected !== undefined) {
      await expect(root).toHaveAttribute('data-selected', state.selected ? 'true' : 'false');
      if (state.selected) {
        await expectColour(root, 'border-top-color', selection);
        await expectColour(root, 'background-color', bgSelected);
      }
    }
    if (state.indent !== undefined) {
      // A nested card is indented as a whole; its content keeps the same 12 px gap from its border.
      await expect(computed(root, 'margin-left')).toBe(`${state.indent}px`);
      await expect(computed(root, 'padding-left')).toBe('12px');
    }
    if (state.progress !== undefined) {
      const fill = within(canvas.getByTestId(id('progress-section'))).getByTestId('coverage-fill');
      await expect(fill.style.width).toBe(`${state.progress}%`);
    }
    if (state.summary !== undefined) await expect(canvas.getByTestId(id('meta-row'))).toHaveTextContent(state.summary);
  };
}

const FX3: CardState = {
  id: 'j8x8j1cf', title: 'Run analysis', type: 'code', hours: '8h', dates: 'Nov 13 \u2013 Nov 16',
  owner: 'Unattended agents', project: 'Fixture paper', icon: 'terminal', critical: true, progress: 50,
};
const FX6: CardState = {
  id: 's45tvwmk', title: 'Write draft', type: 'papers', hours: '8h', dates: 'Nov 17 \u2013 Nov 18',
  owner: 'Human', icon: 'pen', critical: true, purpose: 'State the result for co-authors and for the talk.',
};

/** In progress, owned by Agents, half done, with its dates in New York. */
export const Default: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  play: card({ ...FX3, selected: false, indent: 0 }),
};

export const Complete: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('d370knsv') },
  play: card({ id: 'd370knsv', title: 'Gather sources', type: 'papers', hours: '8h', dates: 'Nov 12', owner: 'Human', icon: 'pen', critical: false, progress: 100 }),
};

export const NotStarted: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('wv0fmx0q') },
  play: card({ id: 'wv0fmx0q', title: 'Draft talk outline', type: 'talks', hours: '4h', dates: 'Nov 16', owner: 'Human', project: 'Fixture talk', icon: 'circle-question-mark', critical: false, progress: 0 }),
};

/** A critical task: the left border takes the critical-path accent. */
export const CriticalPath: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('kvksfbxw') },
  play: card({ id: 'kvksfbxw', title: 'Review analysis', type: 'analysis', dates: 'Nov 16 \u2013 Nov 17', owner: 'Human', icon: 'chart-column', critical: true }),
};

export const WithProgress: Story = {
  args: {
    task: makeTask({ id: 'fx000090', project: '0ga8bnxh', title: 'Run sensitivity analysis', status: 'in_progress', owner: 'agents',
      hours: 10, remainingHours: 3, percentComplete: 70, start: '2026-11-13T14:00:00Z', finish: '2026-11-16T17:00:00Z' }),
  },
  play: card({ id: 'fx000090', title: 'Run sensitivity analysis', hours: '10h', dates: 'Nov 13 \u2013 Nov 16', owner: 'Unattended agents', critical: false, progress: 70 }),
};

/** A milestone: the diamond instead of the type icon, and one date. */
export const Milestone: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('e3vnz0s7') },
  play: card({ id: 'e3vnz0s7', title: 'Draft submitted to co-authors', hours: '0h', dates: 'Nov 18', diamond: true }),
};

/** A summary task: the count of its children that are done. */
export const SummaryTask: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('hnc9x8q1') },
  play: card({ id: 'hnc9x8q1', title: 'Analysis', hours: '16h', dates: 'Nov 13 \u2013 Nov 17', summary: '0/2 tasks', progress: 25 }),
};

export const WithDependencies: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('s45tvwmk') },
  play: card(FX6),
};

export const Selected: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { isSelected: true },
  play: card({ ...FX3, selected: true }),
};

export const Indented: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('kvksfbxw'), depth: 2 },
  play: card({ id: 'kvksfbxw', title: 'Review analysis', indent: 40 }),
};

export const DateRange: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('s45tvwmk') },
  play: card({ id: 's45tvwmk', dates: 'Nov 17 \u2013 Nov 18' }),
};

export const MilestoneSingleDate: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('yqkddq13') },
  play: card({ id: 'yqkddq13', title: 'Talk at group meeting', dates: 'Nov 19', diamond: true }),
};

export const DateRangeDeepNested: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('j8x8j1cf'), depth: 3 },
  play: card({ ...FX3, indent: 60 }),
};

/** Every meta-row element: type, hours, dates, owner and project. */
export const FullMetaRow: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('vzqq7f7r') },
  play: card({ id: 'vzqq7f7r', title: 'Make slides', type: 'talks', hours: '6h', dates: 'Nov 18 \u2013 Nov 19', owner: 'Unattended agents', project: 'Fixture talk' }),
};

/** A task type the frontend has no icon for: the neutral CircleQuestionMark icon. */
export const UnknownType: Story = {
  args: {
    task: makeTask({ id: 'fx000091', project: '0ga8bnxh', title: 'Teach the dojo class', type: 'teaching', status: 'not_started' }),
  },
  play: card({ id: 'fx000091', title: 'Teach the dojo class', type: 'teaching', icon: 'circle-question-mark' }),
};

/** Purpose below the title: the fixture's draft-writing task. */
export const WithPurpose: Story = {
  tags: ['!confirmed', 'unconfirmed'], args: { task: fixtureTask('s45tvwmk') },
  play: card(FX6),
};

/** A long purpose wraps below the title instead of being cut. */
export const WithLongPurpose: Story = {
  args: {
    task: makeTask({
      id: 'fx000091', project: '0ga8bnxh', title: 'Reconcile the instrument calibration', status: 'not_started', owner: 'human', hours: 6,
      purpose: 'Bring the two calibration tables into agreement so that the figures in the paper rest on one set of constants, and record which table was chosen and why.',
      start: '2026-11-17T14:00:00Z', finish: '2026-11-17T20:00:00Z',
    }),
  },
  play: card({ id: 'fx000091', title: 'Reconcile the instrument calibration', hours: '6h', dates: 'Nov 17', owner: 'Human', purpose: 'Bring the two calibration tables into agreement so that the figures in the paper rest on one set of constants, and record which table was chosen and why.' }),
};
