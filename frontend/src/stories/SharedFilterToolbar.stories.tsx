import React from 'react';
import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, userEvent, within } from 'storybook/test';
import SharedFilterToolbar from '../components/SharedFilterToolbar';
import type { FilterState } from '../components/sft/FilterPanel';
import { DashboardDecorator, defaultMockData } from './DashboardDecorator';
import { DEFAULT_FILTER_STATE } from '../context/DashboardContext';
import { ALL_TASK_TYPES, ALL_PROJECT_TYPES } from '../typeConfig';

// The filter defaults have one home, the dashboard context.
const DEFAULTS = DEFAULT_FILTER_STATE;

const defaultFilterState: FilterState = {
  status: { ...DEFAULTS.status },
  show: { ...DEFAULTS.show },
  taskTypes: { ...DEFAULTS.taskTypes },
  categories: { ...DEFAULTS.categories },
};

const defaultSearchOptions = { caseSensitive: false };

// The contract fixture's projects, and the types and categories present in it.
const projects = defaultMockData.projects.map(({ id, name }) => ({ id, name }));
const fixtureTaskTypes = defaultMockData.tasks.flatMap((t) => (t.type === null ? [] : [t.type]));
const fixtureCategories = defaultMockData.projects.map((p) => p.category);

const defaultArgs = {
  projects,
  selectedProjectIds: [] as string[],
  onProjectChange: fn(),
  zoomLevel: 'Week',
  onZoomChange: fn(),
  zoomLevels: ['Day', 'Week', 'Month', 'Quarter', 'Year'],
  currentDate: '2026-11-16',
  onDateChange: fn(),
  today: '2026-11-16',
  taskTypes: fixtureTaskTypes,
  projectCategories: fixtureCategories,
  filterState: defaultFilterState,
  onFilterChange: fn(),
  filterBadgeCount: 10,
  searchQuery: '',
  onSearchChange: fn(),
  searchOptions: defaultSearchOptions,
  onSearchOptionsChange: fn(),
  onShowShortcuts: fn(),
  hierarchyDepthCap: 'All' as number | string,
  onHierarchyDepthCapChange: fn(),
};

function StatefulToolbar(overrides: Partial<typeof defaultArgs> = {}) {
  const initial = { ...defaultArgs, ...overrides };
  const [currentDate, setCurrentDate] = React.useState(initial.currentDate);
  const [filterState, setFilterState] = React.useState<FilterState>(initial.filterState);
  const [searchQuery, setSearchQuery] = React.useState(initial.searchQuery);
  const [searchOptions, setSearchOptions] = React.useState(initial.searchOptions);
  const [selectedProjectIds, setSelectedProjectIds] = React.useState(initial.selectedProjectIds);
  const [zoomLevel, setZoomLevel] = React.useState(initial.zoomLevel);
  const [readyFilter, setReadyFilter] = React.useState(false);
  const [hierarchyDepthCap, setHierarchyDepthCap] = React.useState<number | string>(initial.hierarchyDepthCap);

  // The badge counts the toggles that differ from their defaults, categories included.
  const diffCount = (current: Record<string, boolean>, defaults: Record<string, boolean>) =>
    Object.keys(defaults).filter(k => current[k] !== defaults[k]).length;
  const filterBadgeCount =
    diffCount(filterState.status, DEFAULTS.status) +
    diffCount(filterState.show, DEFAULTS.show) +
    diffCount(filterState.taskTypes, DEFAULTS.taskTypes) +
    diffCount(filterState.categories, DEFAULTS.categories);

  return (
    <SharedFilterToolbar
      {...initial}
      currentDate={currentDate}
      onDateChange={setCurrentDate}
      filterState={filterState}
      onFilterChange={setFilterState}
      filterBadgeCount={filterBadgeCount}
      searchQuery={searchQuery}
      onSearchChange={setSearchQuery}
      searchOptions={searchOptions}
      onSearchOptionsChange={setSearchOptions}
      selectedProjectIds={selectedProjectIds}
      onProjectChange={setSelectedProjectIds}
      zoomLevel={zoomLevel}
      onZoomChange={setZoomLevel}
      readyFilter={readyFilter}
      onReadyFilterChange={setReadyFilter}
      hierarchyDepthCap={hierarchyDepthCap}
      onHierarchyDepthCapChange={setHierarchyDepthCap}
    />
  );
}

const meta = {
  title: 'SFT/SharedFilterToolbar',
  component: SharedFilterToolbar,
  decorators: [DashboardDecorator()],
  parameters: { layout: 'fullscreen' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: defaultArgs,
} satisfies Meta<typeof SharedFilterToolbar>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the toolbar's order (project selector, Filters, then the
// Gantt's zoom and date), the badge, the selection, the zoom, the date and the query ---

interface ToolbarState {
  badge: string | null;
  project?: string;
  zoom?: string;
  query?: string;
  panel?: boolean;
}

function toolbar(state: ToolbarState): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const bar = canvas.getByTestId('shared-filter-toolbar');
    const order = Array.from(bar.children).map(c => c.getAttribute('data-testid'));
    await expect(order.slice(0, 5)).toEqual(['sft-project-selector', 'sft-filters-button', 'sft-separator', 'sft-zoom-controls', 'sft-time-window']);
    if (state.badge === null) await expect(canvas.queryByTestId('filter-badge')).toBeNull();
    else await expect(canvas.getByTestId('filter-badge').textContent).toBe(state.badge);
    const trigger = canvas.getByTestId('project-dropdown-trigger');
    await expect(within(trigger).getByTestId('mathtext').textContent).toBe(state.project ?? 'All');
    await expect(canvas.getByTestId<HTMLSelectElement>('zoom-dropdown').value).toBe(state.zoom ?? 'Week');
    await expect(canvas.getByTestId('time-display').textContent).toBe('2026-11-16');
    await expect(canvas.getByTestId<HTMLInputElement>('search-input').value).toBe(state.query ?? '');
    if (state.panel) await expect(canvas.getByTestId('sft-filter-panel')).toBeInTheDocument();
    else await expect(canvas.queryByTestId('sft-filter-panel')).toBeNull();
  };
}

/** Opens the filter panel, then asserts the toolbar and the panel's section counts. */
function openPanel(state: ToolbarState, counts: Record<string, string>): Story['play'] {
  return async (context) => {
    const canvas = within(context.canvasElement);
    await userEvent.click(canvas.getByTestId('filter-button'));
    await toolbar({ ...state, panel: true })?.(context);
    for (const [id, text] of Object.entries(counts)) {
      await expect(canvas.getByTestId(`section-count-${id}`).textContent).toBe(text);
    }
  };
}

export const Default: Story = {
  render: () => <StatefulToolbar />,
  play: toolbar({ badge: null }),
};

export const WithStatusFilter: Story = {
  render: () => (
    <StatefulToolbar
      filterState={{
        ...defaultFilterState,
        status: { in_progress: true, not_started: false, done: false, cancelled: false },
      }}
    />
  ),
  play: toolbar({ badge: '1' }),
};

export const WithSearchQuery: Story = {
  render: () => <StatefulToolbar searchQuery="authentication" />,
  play: toolbar({ badge: null, query: 'authentication' }),
};

export const WithMultipleFilters: Story = {
  render: () => (
    <StatefulToolbar
      selectedProjectIds={['0ga8bnxh']}
      filterState={{
        status: { in_progress: true, not_started: false, done: true, cancelled: false },
        show: { criticalPath: true, today: true, slack: false },
        taskTypes: { code: true, papers: false, analysis: true, documentation: false, conference: true, meeting: false, committee: false, review: true, paperwork: false, training: true },
        categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
      }}
      searchQuery="API"
    />
  ),
  play: toolbar({ badge: '7', project: 'Fixture paper', query: 'API' }),
};

export const FilterPanelOpen: Story = {
  render: () => <StatefulToolbar />,
  play: openPanel({ badge: null }, { status: '2 of 4', show: '2 of 3' }),
};

export const MonthZoom: Story = {
  render: () => <StatefulToolbar zoomLevel="Month" />,
  play: toolbar({ badge: null, zoom: 'Month' }),
};

/** Every task type and project category the frontend knows is present in the file, so every chip renders. */
export const AllKnownTypes: Story = {
  name: 'All known types and categories',
  render: () => (
    <StatefulToolbar
      taskTypes={ALL_TASK_TYPES}
      projectCategories={ALL_PROJECT_TYPES}
      filterState={{
        ...defaultFilterState,
        taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
        categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
      }}
    />
  ),
  play: openPanel({ badge: null }, { types: '10 of 10', categories: '8/8' }),
};

export const PartialTypeSelection: Story = {
  name: 'Partial Type Selection (4 of 10)',
  render: () => (
    <StatefulToolbar
      taskTypes={ALL_TASK_TYPES}
      projectCategories={ALL_PROJECT_TYPES}
      filterState={{
        ...defaultFilterState,
        taskTypes: { code: true, papers: false, analysis: false, documentation: false, conference: true, meeting: false, committee: false, review: true, paperwork: false, training: true },
        categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
      }}
    />
  ),
  play: openPanel({ badge: '6' }, { types: '4 of 10', categories: '8/8' }),
};
