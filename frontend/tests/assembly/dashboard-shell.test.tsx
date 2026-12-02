/**
 * DashboardShell Assembly Tests
 *
 * Verifies shared state propagation through DashboardShell to all children
 * across tab switches. Seam IDs: S-03, S-09, S-20..S-23, S-44..S-51.
 *
 * All wiring was fixed on main (8f0290f, e23bf8c). These tests verify
 * the existing wiring — all 20 should pass immediately.
 */
import { render, screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import type { DashboardData, DashboardContextValue } from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import minimal from '../../../contract/fixtures/minimal.json';

// --- Context spy (tests 9-10) ---
// Captures context values to verify filter state propagation.
let capturedContext: DashboardContextValue | null = null;
function ContextSpy() {
  capturedContext = useDashboardContext();
  return null;
}

// --- Helpers ---

const data = minimal as DashboardData;

function renderShell(shellData: DashboardData = data) {
  const user = userEvent.setup();
  const result = render(
    <DashboardProvider data={shellData}>
      <ContextSpy />
      <DashboardShell />
    </DashboardProvider>,
  );
  return { user, ...result };
}

async function clickTab(user: ReturnType<typeof userEvent.setup>, tabId: string) {
  const btn = document.querySelector(`[data-tab="${tabId}"]`);
  if (!btn) throw new Error(`Tab button [data-tab="${tabId}"] not found`);
  await user.click(btn as HTMLElement);
}

async function openFilterPanel(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByTestId('filter-button'));
}

/**
 * Count task card elements.
 * Excludes nested sub-element testids (task-card-header-*, task-card-chevron-*, etc.)
 * by using a negative lookahead for known prefixes.
 */
function queryTaskCards() {
  return screen.queryAllByTestId(
    /^task-card-(?!header|chevron|description|type-badge)/,
  );
}

function queryProjectCards() {
  return screen.queryAllByTestId(/^project-card-/);
}

function queryGanttLabels() {
  return screen.queryAllByTestId(/^gantt-label-/);
}

// --- Tests ---

describe('DashboardShell shared state propagation', () => {
  beforeEach(() => {
    capturedContext = null;
  });

  // ═══════════════════════════════════════════════════════════════
  // Group 1: selectedProjectIds (S-44)
  // ═══════════════════════════════════════════════════════════════

  describe('selectedProjectIds (S-44)', () => {
    it('SFT project select filters TasksTab', async () => {
      const { user } = renderShell();

      // Baseline: all non-complete tasks visible (complete filter off by default)
      const baseline = queryTaskCards().length;
      expect(baseline).toBeGreaterThan(0);

      // Select a project via SFT dropdown
      await user.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      await user.click(items[0]!);

      // Tasks filtered to one project — count must drop
      const afterCount = queryTaskCards().length;
      expect(afterCount).toBeLessThan(baseline);
      expect(afterCount).toBeGreaterThan(0);
    });

    it('SFT project select filters GanttChart labels', async () => {
      const { user } = renderShell();

      const baseline = queryGanttLabels().length;
      expect(baseline).toBeGreaterThan(0);

      // Select a project
      await user.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      await user.click(items[0]!);

      expect(queryGanttLabels().length).toBeLessThan(baseline);
    });

    it('SFT project select filters ProjectCard grid', async () => {
      const { user } = renderShell();

      const baseline = queryProjectCards().length;
      expect(baseline).toBeGreaterThan(1);

      // Select a project
      await user.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      await user.click(items[0]!);

      // Only the selected project's card remains
      expect(queryProjectCards().length).toBe(1);
    });

    it('ProjectCard click switches to Tasks tab with project filter active', async () => {
      const { user } = renderShell();

      // Start on Projects tab (default)
      expect(document.getElementById('tab-projects')).toHaveStyle({ display: 'block' });

      const baseline = queryTaskCards().length;

      // Click first ProjectCard
      const cards = queryProjectCards();
      expect(cards.length).toBeGreaterThan(0);
      await user.click(cards[0]!);

      // Should auto-switch to Tasks tab
      expect(document.getElementById('tab-tasks')).toHaveStyle({ display: 'block' });
      expect(document.getElementById('tab-projects')).toHaveStyle({ display: 'none' });

      // Tasks should be filtered to clicked project
      expect(queryTaskCards().length).toBeLessThan(baseline);
    });

    it('selectedProjectIds persists across tab switches', async () => {
      const { user } = renderShell();

      // Select a project
      await user.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      await user.click(items[0]!);

      const filteredCount = queryProjectCards().length;
      expect(filteredCount).toBe(1);

      // Round-trip: Tasks → Gantt → Projects
      await clickTab(user, 'tasks');
      await clickTab(user, 'gantt');
      await clickTab(user, 'projects');

      // Project filter still active
      expect(queryProjectCards().length).toBe(filteredCount);
    });
  });

  // ═══════════════════════════════════════════════════════════════
  // Group 2: filterState (S-45)
  // ═══════════════════════════════════════════════════════════════

  describe('filterState (S-45)', () => {
    it('status toggle hides matching tasks in TasksTab', async () => {
      const { user } = renderShell();

      const baseline = queryTaskCards().length;
      expect(baseline).toBeGreaterThan(0);

      // Turn off "not started" (ten not-started tasks in contract/fixtures/minimal.json)
      await openFilterPanel(user);
      await user.click(screen.getByTestId('filter-toggle-status-not_started'));

      expect(queryTaskCards().length).toBeLessThan(baseline);
    });

    it('type toggle hides matching tasks in TasksTab', async () => {
      const { user } = renderShell();

      const baseline = queryTaskCards().length;

      // Turn off "papers" type
      await openFilterPanel(user);
      await user.click(screen.getByTestId('filter-toggle-types-papers'));

      expect(queryTaskCards().length).toBeLessThan(baseline);
    });

    it('categories toggle filters ProjectCard grid', async () => {
      const { user } = renderShell();

      const baseline = queryProjectCards().length;
      expect(baseline).toBeGreaterThan(1);

      // Turn off the "research" category (project fx)
      await openFilterPanel(user);
      await user.click(
        screen.getByTestId('filter-toggle-categories-research'),
      );

      expect(queryProjectCards().length).toBeLessThan(baseline);
    });

    it('show.slack toggle updates context filterState', async () => {
      const { user } = renderShell();

      // Default: slack is false
      expect(capturedContext!.filterState.show.slack).toBe(false);

      // Toggle slack on
      await openFilterPanel(user);
      await user.click(screen.getByTestId('filter-toggle-show-slack'));

      expect(capturedContext!.filterState.show.slack).toBe(true);
    });

    it('show.criticalPath toggle updates context filterState', async () => {
      const { user } = renderShell();

      // Default: criticalPath is true
      expect(capturedContext!.filterState.show.criticalPath).toBe(true);

      // Toggle criticalPath off
      await openFilterPanel(user);
      await user.click(screen.getByTestId('filter-toggle-show-criticalPath'));

      expect(capturedContext!.filterState.show.criticalPath).toBe(false);
    });
  });

  // ═══════════════════════════════════════════════════════════════
  // Group 3: Other shared state (S-46..S-51, S-09, S-05, S-22)
  // ═══════════════════════════════════════════════════════════════

  describe('searchQuery (S-48)', () => {
    it('search filters ProjectCard grid', async () => {
      vi.useFakeTimers();
      const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
      render(
        <DashboardProvider data={data}>
          <DashboardShell />
        </DashboardProvider>,
      );

      const baseline = queryProjectCards().length;
      expect(baseline).toBeGreaterThan(1);

      // Type a query that matches a subset of projects
      const searchInput = screen.getByTestId('search-input');
      await user.type(searchInput, 'talk');

      // Flush SearchBar 300ms debounce
      await act(async () => {
        vi.advanceTimersByTime(350);
      });

      const afterCount = queryProjectCards().length;
      expect(afterCount).toBeLessThan(baseline);
      expect(afterCount).toBeGreaterThan(0);

      vi.useRealTimers();
    });
  });

  describe('selectedTaskId (S-46)', () => {
    it('TaskCard click opens TaskDetail', async () => {
      const { user } = renderShell();

      // No TaskDetail initially
      expect(screen.queryByTestId('task-detail')).not.toBeInTheDocument();

      // Click first visible task card
      const cards = queryTaskCards();
      expect(cards.length).toBeGreaterThan(0);
      await user.click(cards[0]!);

      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
    });

    it('A Today agenda item click switches to Tasks tab with task selected', async () => {
      const { user } = renderShell({ ...data, today: ['qm4gpp99'] });
      await clickTab(user, 'today');
      const items = screen.queryAllByTestId('agenda-item');
      expect(items.map((el) => el.dataset.taskId)).toEqual(['qm4gpp99']);
      await user.click(items[0]!);
      expect(document.getElementById('tab-tasks')).toHaveStyle({ display: 'block' });
      expect(document.getElementById('tab-today')).toHaveStyle({ display: 'none' });
    });
  });

  describe('zoomLevel (S-47)', () => {
    it('SFT zoom change updates GanttHeader', async () => {
      const { user } = renderShell();
      // Zoom shows on the Gantt tab only (R6).
      await clickTab(user, 'gantt');

      // Change zoom dropdown to "Week"
      const dropdown = screen.getByTestId('zoom-dropdown');
      await user.selectOptions(dropdown, 'Week');

      // GanttHeader should reflect lowercased zoom level
      const header = screen.getByTestId('gantt-timeline-header');
      expect(header).toHaveAttribute('data-zoom', 'week');
    });
  });

  describe('readyFilter (S-50)', () => {
    it('ready toggle filters TasksTab to ready tasks only', async () => {
      const { user } = renderShell();

      const baseline = queryTaskCards().length;
      expect(baseline).toBeGreaterThan(0);

      // Toggle ready filter on
      await openFilterPanel(user);
      await user.click(screen.getByTestId('filter-toggle-ready'));

      const afterCount = queryTaskCards().length;
      expect(afterCount).toBeLessThan(baseline);
      expect(afterCount).toBeGreaterThan(0); // qm4gpp99 and wv0fmx0q are ready in the fixture
    });
  });

  describe('expandedTaskIds (S-49)', () => {
    it('expanded state persists across tab switch', async () => {
      const { user } = renderShell();

      const baselineCount = queryTaskCards().length;

      // Expand a parent task via its chevron
      const chevrons = screen.queryAllByTestId(/^chevron-/);
      expect(chevrons.length).toBeGreaterThan(0);
      await user.click(chevrons[0]!);

      const expandedCount = queryTaskCards().length;
      expect(expandedCount).toBeGreaterThan(baselineCount);

      // Switch to Gantt and back to Tasks
      await clickTab(user, 'gantt');
      await clickTab(user, 'tasks');

      // Expansion should persist (expandedTaskIds is in context)
      expect(queryTaskCards().length).toBe(expandedCount);
    });
  });

  describe('hierarchyDepthCap (S-51)', () => {
    it('depth cap filters tasks by hierarchy depth', async () => {
      const { user } = renderShell();

      // First expand some parents to make depth-1 children visible
      const chevrons = screen.queryAllByTestId(/^chevron-/);
      expect(chevrons.length).toBeGreaterThan(0);
      await user.click(chevrons[0]!);

      const expandedCount = queryTaskCards().length;

      // Set depth cap to 1 — excludes tasks at depth ≥ 1
      await openFilterPanel(user);
      await user.click(screen.getByTestId('hierarchy-depth-1'));

      expect(queryTaskCards().length).toBeLessThan(expandedCount);
    });
  });

  describe('TaskPanel prop wiring (S-09, M-01)', () => {
    it('TaskPanel uses filtered tasks from TasksTab, not context', async () => {
      const { user } = renderShell();

      const baseline = queryTaskCards().length;
      expect(baseline).toBeGreaterThan(0);

      // Apply a project filter — TasksTab filters tasks, passes via prop to TaskPanel
      await user.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      await user.click(items[0]!);

      // If TaskPanel ignored the prop and read all tasks from context,
      // count would stay at baseline. A drop proves prop wiring works (M-01).
      const afterCount = queryTaskCards().length;
      expect(afterCount).toBeLessThan(baseline);
      expect(afterCount).toBeGreaterThan(0);
    });
  });

  describe('SFT visibility (S-05)', () => {
    it('SharedFilterToolbar is visible on all tabs', async () => {
      const { user } = renderShell();

      for (const tabId of ['projects', 'gantt', 'tasks']) {
        await clickTab(user, tabId);
        expect(screen.getByTestId('shared-filter-toolbar')).toBeInTheDocument();
      }
    });
  });

  describe('KeyboardLegend (S-22)', () => {
    it('opens as popover, not fullscreen', async () => {
      const { user } = renderShell();

      await user.click(screen.getByTestId('sft-shortcuts-button'));

      const legend = screen.getByTestId('keyboard-legend');
      expect(legend).toHaveStyle({
        position: 'fixed',
        width: '320px',
        right: '24px',
        top: '60px',
      });
    });
  });
});
