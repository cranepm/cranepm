import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import FilterPanel from '../components/sft/FilterPanel';
import { bgActiveTint, bgPage, inProgress, textPrimary } from '../tokens';
import { computed, expectColour } from './play-helpers';

const fullFilterState = {
  status: { in_progress: true, not_started: true, done: true, cancelled: true },
  show: { criticalPath: true, today: true, slack: true },
  taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
  categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
};

const partialFilterState = {
  status: { in_progress: true, not_started: true, done: false, cancelled: false },
  show: { criticalPath: true, today: true, slack: false },
  taskTypes: { code: true, papers: true, analysis: false, documentation: false, conference: true, meeting: false, committee: false, review: false, paperwork: false, training: false },
  categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
};

const allOffFilterState = {
  status: { in_progress: false, not_started: false, done: false, cancelled: false },
  show: { criticalPath: false, today: false, slack: false },
  taskTypes: { code: false, papers: false, analysis: false, documentation: false, conference: false, meeting: false, committee: false, review: false, paperwork: false, training: false },
  categories: { software: false, infrastructure: false, research: false, proposal: false, service: false, travel: false, admin: false },
};

const meta = {
  title: 'SFT/FilterPanel',
  component: FilterPanel,
  decorators: [
    (Story) => (
      <div style={{ padding: '16px', backgroundColor: bgPage, color: textPrimary, minHeight: '100vh', maxWidth: '360px' }}>
        <Story />
      </div>
    ),
  ],
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: {
    filterPanelOpen: true,
    filterState: fullFilterState,
    onFilterToggle: fn(),
    onClearFilters: fn(),
    hierarchyDepthCap: 'All' as number | string,
    onHierarchyDepthCapChange: fn(),
    readyFilter: false,
    onReadyFilterChange: fn(),
    // The types and categories present in the data file: chips are built from these.
    taskTypes: ['code', 'papers', 'analysis', 'documentation', 'conference', 'meeting', 'committee', 'review', 'paperwork', 'training'],
    projectCategories: ['software', 'infrastructure', 'research', 'proposal', 'service', 'travel', 'admin'],
  },
} satisfies Meta<typeof FilterPanel>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: each section's count, the chips in order with their
// on/off state, the Ready toggle and the hierarchy level ---

const TYPES = ['code', 'papers', 'analysis', 'documentation', 'conference', 'meeting', 'committee', 'review', 'paperwork', 'training'];
const CATEGORIES = ['software', 'infrastructure', 'research', 'proposal', 'service', 'travel', 'admin'];

interface PanelState {
  counts: { status: string; types: string; categories: string; show: string; hierarchy: string };
  types?: { chips: string[]; on: string[] };
  categories?: { chips: string[]; on: string[] };
  ready?: boolean;
  level?: string;
}

async function expectChips(canvasElement: HTMLElement, section: string, chips: string[], on: string[]): Promise<void> {
  const group = within(canvasElement).getByTestId(`toggle-group-${section}`);
  const buttons = Array.from(group.querySelectorAll(`[data-testid^="filter-toggle-${section}-"]`));
  await expect(buttons.map(b => b.getAttribute('data-testid'))).toEqual(chips.map(c => `filter-toggle-${section}-${c}`));
  await expect(buttons.filter(b => b.getAttribute('data-active') === 'true').map(b => b.getAttribute('data-testid')))
    .toEqual(chips.filter(c => on.includes(c)).map(c => `filter-toggle-${section}-${c}`));
}

function panel(state: PanelState): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    for (const [id, text] of Object.entries(state.counts)) {
      await expect(canvas.getByTestId(`section-count-${id}`).textContent).toBe(text);
    }
    if (state.types) await expectChips(canvasElement, 'types', state.types.chips, state.types.on);
    if (state.categories) await expectChips(canvasElement, 'categories', state.categories.chips, state.categories.on);
    if (state.ready !== undefined) {
      const ready = canvas.getByTestId('filter-toggle-ready');
      await expect(ready).toHaveAttribute('data-active', String(state.ready));
      if (state.ready) {
        await expectColour(ready, 'border-top-color', inProgress);
        await expect(computed(ready, 'background-color')).toBe(bgActiveTint);
      }
    }
    if (state.level !== undefined) {
      const active = Array.from(canvas.getByTestId('hierarchy-depth-selector').querySelectorAll('[data-active="true"]'));
      await expect(active.map(b => b.textContent)).toEqual([state.level]);
    }
  };
}

const FULL = { status: '4 of 4', types: '10 of 10', categories: '7/7', show: '3 of 3', hierarchy: 'All' };
const OFF = { status: '0 of 4', types: '0 of 10', categories: '0/7', show: '0 of 3', hierarchy: 'All' };

/** All filters active, panel open. Shows all 4 sections with full active counts. */
export const Default: Story = {
  play: panel({ counts: FULL, types: { chips: TYPES, on: TYPES }, categories: { chips: CATEGORIES, on: CATEGORIES }, ready: false, level: 'All' }),
};

/** Panel closed: nothing renders. */
export const Closed: Story = {
  args: {
    filterPanelOpen: false,
  },
  play: async ({ canvasElement }) => {
    await expect(within(canvasElement).queryByTestId('filter-panel')).toBeNull();
  },
};

/** Some filters toggled off. Badge counts should show partial (e.g., "2 of 4"). */
export const PartialFilters: Story = {
  args: {
    filterState: partialFilterState,
  },
  play: panel({ counts: { status: '2 of 4', types: '3 of 10', categories: '7/7', show: '2 of 3', hierarchy: 'All' }, types: { chips: TYPES, on: ['code', 'papers', 'conference'] } }),
};

/** All toggles off. Section headers show "0 of N". */
export const AllFiltersOff: Story = {
  args: {
    filterState: allOffFilterState,
  },
  play: panel({ counts: OFF, types: { chips: TYPES, on: [] }, categories: { chips: CATEGORIES, on: [] }, ready: false }),
};

/** Hierarchy depth cap set to 2. The "2" segment should be active. */
export const HierarchyDepth2: Story = {
  args: {
    hierarchyDepthCap: 2,
  },
  play: panel({ counts: { ...FULL, hierarchy: '2' }, level: '2' }),
};

/** Hierarchy depth cap set to "All". The "All" segment should be active. */
export const HierarchyDepthAll: Story = {
  args: {
    hierarchyDepthCap: 'All',
  },
  play: panel({ counts: FULL, level: 'All' }),
};

/** Ready filter active: only the tasks that can start now. */
export const ReadyFilterActive: Story = {
  args: {
    readyFilter: true,
  },
  play: panel({ counts: FULL, ready: true }),
};

/** Ready selected with all other filters off: Ready works on its own. */
export const ReadyOnly: Story = {
  args: {
    filterState: allOffFilterState,
    readyFilter: true,
  },
  play: panel({ counts: OFF, ready: true }),
};

/** A type and a category the frontend does not know: their chips come after the known ones, with the neutral icon. */
export const UnknownTypeAndCategory: Story = {
  args: {
    taskTypes: ['code', 'papers', 'teaching'],
    projectCategories: ['research', 'dojo'],
  },
  play: async (context) => {
    await panel({
      counts: { ...FULL, types: '3 of 3', categories: '2/2' },
      types: { chips: ['code', 'papers', 'teaching'], on: ['code', 'papers', 'teaching'] },
      categories: { chips: ['research', 'dojo'], on: ['research', 'dojo'] },
    })?.(context);
    const canvas = within(context.canvasElement);
    await expect(canvas.getByTestId('type-icon-task-teaching').querySelector('svg')).toHaveClass('lucide-circle-question-mark');
    await expect(canvas.getByTestId('type-icon-project-dojo').querySelector('svg')).toHaveClass('lucide-file-question-mark');
  },
};
