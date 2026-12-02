import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, userEvent, within } from 'storybook/test';
import ProjectSelector from '../components/sft/ProjectSelector';
import { bgPage, bgSelected, done, textPrimary } from '../tokens';
import { computed, expectColour } from './play-helpers';

const PROJECTS = [
  { id: 'proj-alpha', name: 'Project Alpha' },
  { id: 'proj-beta', name: 'Project Beta' },
  { id: 'proj-gamma', name: 'Project Gamma' },
];

const meta = {
  title: 'SFT/ProjectSelector',
  component: ProjectSelector,
  decorators: [
    (Story) => (
      <div style={{ padding: '16px', backgroundColor: bgPage, color: textPrimary, minHeight: '100vh' }}>
        <Story />
      </div>
    ),
  ],
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: {
    projects: PROJECTS,
    selectedProjectIds: [],
    onProjectChange: fn(),
  },
} satisfies Meta<typeof ProjectSelector>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the trigger's text, background and clear button, and for an
// open dropdown its items in name order, their checkmarks and the scroll limit ---

interface SelectorState {
  trigger: string;
  active: boolean;
  open?: { items: string[]; checked: string[]; scrolls?: boolean };
}

async function expectSelector(canvasElement: HTMLElement, state: SelectorState): Promise<void> {
  const canvas = within(canvasElement);
  const trigger = canvas.getByTestId('project-dropdown-trigger');
  await expect(within(trigger).getByTestId('mathtext').textContent).toBe(state.trigger);
  await expectColour(trigger, 'background-color', state.active ? bgSelected : bgPage);
  if (state.active) await expect(canvas.getByTestId('project-clear-button')).toBeInTheDocument();
  else await expect(canvas.queryByTestId('project-clear-button')).toBeNull();
  if (state.open === undefined) {
    await expect(canvas.queryByTestId('project-dropdown-menu')).toBeNull();
    return;
  }
  const scroll = canvas.getByTestId('project-items-scroll');
  const items = Array.from(scroll.querySelectorAll('[data-testid^="project-item-"]')).map(i => i.getAttribute('data-testid'));
  await expect(items).toEqual(state.open.items.map(id => `project-item-${id}`));
  const checked = state.open.items.filter(id => within(canvas.getByTestId(`project-item-${id}`)).queryByTestId('project-checkmark') !== null);
  await expect(checked).toEqual(state.open.checked);
  for (const mark of canvas.queryAllByTestId('project-checkmark')) await expectColour(mark, 'color', done);
  await expect(computed(scroll, 'max-height')).toBe('300px');
  if (state.open.scrolls !== undefined) await expect(scroll.scrollHeight > scroll.clientHeight).toBe(state.open.scrolls);
}

function selector(state: SelectorState, open = false): Story['play'] {
  return async ({ canvasElement }) => {
    if (open) await userEvent.click(within(canvasElement).getByTestId('project-dropdown-trigger'));
    await expectSelector(canvasElement, state);
  };
}

const ABC = ['proj-alpha', 'proj-beta', 'proj-gamma'];

/** Default: no project filter active; the trigger shows "All" with the default border. */
export const Default: Story = {
  play: selector({ trigger: 'All', active: false }),
};

/** Single project selected: the trigger shows the project's name on the bg-selected background. */
export const SingleProjectSelected: Story = {
  args: {
    selectedProjectIds: ['proj-alpha'],
  },
  play: selector({ trigger: 'Project Alpha', active: true }),
};

/** Two projects selected: the trigger shows "2" on the bg-selected background. */
export const MultipleProjectsSelected: Story = {
  args: {
    selectedProjectIds: ['proj-alpha', 'proj-beta'],
  },
  play: selector({ trigger: '2', active: true }),
};

/** All three projects selected: the trigger shows "3" on the bg-selected background. */
export const AllProjectsSelected: Story = {
  args: {
    selectedProjectIds: ['proj-alpha', 'proj-beta', 'proj-gamma'],
  },
  play: selector({ trigger: '3', active: true }),
};

/** Dropdown open: a click on the trigger opens the menu with every item. */
export const DropdownOpen: Story = {
  play: selector({ trigger: 'All', active: false, open: { items: ABC, checked: [], scrolls: false } }, true),
};

/** Dropdown open with one project already selected: a checkmark on the selected item. */
export const DropdownOpenWithSelection: Story = {
  args: {
    selectedProjectIds: ['proj-beta'],
  },
  play: selector({ trigger: '1', active: true, open: { items: ABC, checked: ['proj-beta'] } }, true),
};

/** Empty project list: no projects available; the trigger still reads "All". */
export const EmptyProjectList: Story = {
  args: {
    projects: [],
  },
  play: selector({ trigger: 'All', active: false }),
};

/** Single project available: only one option, none selected; the trigger reads "All". */
export const SingleProjectAvailable: Story = {
  args: {
    projects: [{ id: 'proj-solo', name: 'Solo Project' }],
    selectedProjectIds: [],
  },
  play: selector({ trigger: 'All', active: false }),
};

// --- Scroll and clear button ---

const MANY_PROJECTS = Array.from({ length: 20 }, (_, i) => ({
  id: `proj-${i + 1}`,
  name: `Project ${String.fromCharCode(65 + (i % 26))}${i >= 26 ? String(i - 25) : ''}-${['Analysis', 'Research', 'Proposal', 'Infrastructure', 'Admin'][i % 5]}`,
}));

/** 20 projects with the dropdown open: the list scrolls past its maximum height. */
export const ManyProjectsScrollable: Story = {
  args: {
    projects: MANY_PROJECTS,
    selectedProjectIds: [],
  },
  play: selector({ trigger: 'All', active: false, open: { items: Array.from({ length: 20 }, (_, i) => `proj-${i + 1}`), checked: [], scrolls: true } }, true),
};

/** Clear button visible: 1 project selected, and "×" appears on the trigger. */
export const WithClearButton: Story = {
  args: {
    selectedProjectIds: ['proj-alpha'],
  },
  play: selector({ trigger: 'Project Alpha', active: true }),
};

/** 20 projects, 5 selected, dropdown open: the scroll, the checkmarks and the clear button. */
export const ManyProjectsWithSelection: Story = {
  args: {
    projects: MANY_PROJECTS,
    selectedProjectIds: ['proj-1', 'proj-3', 'proj-5', 'proj-7', 'proj-9'],
  },
  play: selector({ trigger: '5', active: true, open: { items: Array.from({ length: 20 }, (_, i) => `proj-${i + 1}`), checked: ['proj-1', 'proj-3', 'proj-5', 'proj-7', 'proj-9'], scrolls: true } }, true),
};
