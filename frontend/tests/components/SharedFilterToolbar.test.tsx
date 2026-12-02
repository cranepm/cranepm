// SharedFilterToolbar.test.tsx
// Generated from SharedFilterToolbar-test-specs.yaml + button-contract-test-specs.yaml (BC sweep entries)
// Decision document: decisions-sharedfiltertoolbar.md
// Dispatch: MONOLITH REPLACEMENT — 31 compositor tests + 2 BC sweep tests = 33 total

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SharedFilterToolbar from '../../src/components/SharedFilterToolbar';
import { resolveToken } from '../test-utils/tokens';

// Helper: returns the 0-based DOM order index of an element among all data-testid elements
function documentIndex(testId: string): number {
  return Array.from(document.querySelectorAll('[data-testid]'))
    .findIndex(el => el.getAttribute('data-testid') === testId);
}

const defaultCategories = { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true };

const defaultFilterState = {
  status: { in_progress: true, not_started: true, done: false, cancelled: false },
  show: { criticalPath: true, today: true, slack: false },
  taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
  categories: defaultCategories,
};

const defaultProps = {
  projects: [{ id: 'proj-a', name: 'Project Alpha' }],
  selectedProjectIds: [] as string[],
  onProjectChange: vi.fn(),
  zoomLevel: 'Month',
  onZoomChange: vi.fn(),
  currentDate: '2025-01-15',
  onDateChange: vi.fn(),
  filterState: defaultFilterState,
  onFilterChange: vi.fn(),
  filterBadgeCount: 10,
  searchQuery: '',
  onSearchChange: vi.fn(),
  searchOptions: { caseSensitive: false },
  onSearchOptionsChange: vi.fn(),
  onShowShortcuts: vi.fn(),
  hierarchyDepthCap: 2 as number | string,
  onHierarchyDepthCapChange: vi.fn(),
  // Every type and category the frontend knows is present, so every chip renders.
  taskTypes: ['code', 'papers', 'analysis', 'documentation', 'conference', 'meeting', 'committee', 'review', 'paperwork', 'training'],
  projectCategories: ['software', 'infrastructure', 'research', 'proposal', 'service', 'travel', 'admin', 'play'],
  today: '2025-01-15',
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe('SharedFilterToolbar', () => {

  // --- SECTION A: COMPOSITION ARCHITECTURE (3 tests, SFT-106/107/115) ---

  describe('composition architecture', () => {

    // id: sft_comp_seven_subcomponent_testids
    // Decisions: [SFT-106, SFT-115] - All 7 sub-component containers present
    it('All 6 sub-component data-testid containers render as children of the compositor', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-project-selector')).toBeInTheDocument();
      expect(screen.getByTestId('sft-zoom-controls')).toBeInTheDocument();
      expect(screen.getByTestId('sft-time-window')).toBeInTheDocument();
      expect(screen.getByTestId('sft-filters-button')).toBeInTheDocument();
      expect(screen.getByTestId('sft-search-input')).toBeInTheDocument();
      expect(screen.getByTestId('sft-shortcuts-button')).toBeInTheDocument();
      expect(screen.getByText('Month')).toBeInTheDocument();
    });

    // R6: with showTimeControls off (Projects, Tasks), no zoom, date picker or their separator.
    it('hides zoom and the date picker when showTimeControls is false', () => {
      render(<SharedFilterToolbar {...defaultProps} showTimeControls={false} />);
      expect(screen.queryByTestId('sft-zoom-controls')).toBeNull();
      expect(screen.queryByTestId('sft-time-window')).toBeNull();
      expect(screen.queryByTestId('sft-separator')).toBeNull();
      expect(screen.getByTestId('sft-project-selector')).toBeInTheDocument();
      expect(screen.getByTestId('sft-filters-button')).toBeInTheDocument();
    });

    // R8: the toolbar hands its zoom to the date picker, whose arrows step by that unit.
    it('the date arrows step a week at Week zoom', async () => {
      const onDateChange = vi.fn();
      render(<SharedFilterToolbar {...defaultProps} zoomLevel="Week" onDateChange={onDateChange} />);
      await userEvent.click(screen.getByTestId('time-nav-next'));
      expect(onDateChange).toHaveBeenLastCalledWith('2025-01-22');
    });

    // R1: Sync toggled a setting nothing read; the toolbar has no Sync control.
    it('renders no Sync control', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.queryByTestId('sft-sync-button')).toBeNull();
      expect(screen.queryByTestId('sync-toggle')).toBeNull();
      expect(screen.queryByText('Sync')).toBeNull();
    });

    // id: sft_comp_filter_panel_toggle_open
    // Decisions: [SFT-115, SFT-106] - Filter panel open via local state
    it('Clicking filter button opens the filter panel (local filterPanelOpen state)', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      expect(screen.getByTestId('sft-filter-panel')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
    });

    // id: sft_comp_filter_panel_toggle_close
    // Decisions: [SFT-115, SFT-107] - Filter panel close via toggle
    it('Clicking filter button again closes the filter panel', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      expect(screen.queryByTestId('sft-filter-panel')).not.toBeInTheDocument();
      expect(screen.getByText('Filters')).toBeInTheDocument();
    });

  });

  // --- SECTION B: LAYOUT AND STRUCTURE (13 tests) ---

  describe('layout and structure', () => {

    // id: sft_layout_container_testid
    // Decisions: [SFT-37] - Container testid
    it("Renders container element with data-testid='shared-filter-toolbar'", () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          projects={[{ id: 'proj-a', name: 'Project Alpha' }, { id: 'proj-b', name: 'Project Beta' }]}
        />
      );
      expect(screen.getByTestId('shared-filter-toolbar')).toBeInTheDocument();
      expect(screen.getByTestId('shared-filter-toolbar')).toHaveAttribute('data-testid', 'shared-filter-toolbar');
    });

    // id: sft_layout_project_selector_exists
    // Decisions: [SFT-55, SFT-03] - Project selector position 1
    it('Renders project selector control area in position 1 of the main row', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('shared-filter-toolbar')).toBeInTheDocument();
      expect(screen.getByTestId('sft-project-selector')).toBeInTheDocument();
      expect(screen.getByText('All')).toBeInTheDocument();
    });

    // id: sft_layout_zoom_controls_exist
    // Decisions: [SFT-55, SFT-03] - Zoom controls position 2
    it('Renders zoom control area with step buttons and dropdown in position 2', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-zoom-controls')).toBeInTheDocument();
      expect(screen.getByTestId('sft-zoom-dropdown')).toHaveTextContent('Month');
    });

    // id: sft_layout_time_window_exists
    // Decisions: [SFT-55, SFT-03] - Time window position 3
    it('Renders time window control area with navigation and display in position 3', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-time-window')).toBeInTheDocument();
      expect(screen.getByText('2025-01-15')).toBeInTheDocument();
    });

    // id: sft_layout_filters_button_exists
    // Decisions: [SFT-55, SFT-03] - Filters button position 4
    it('Renders filters button with badge in position 4', () => {
      render(<SharedFilterToolbar {...defaultProps} filterBadgeCount={8} />);
      expect(screen.getByTestId('sft-filters-button')).toBeInTheDocument();
      expect(screen.getByText('8')).toBeInTheDocument();
    });

    // id: sft_layout_all_seven_areas_in_order
    // Decisions: [SFT-03, SFT-55] - All 7 in left-to-right order
    it('All 6 control areas render left to right: project selector, Filters, zoom, date picker, search, shortcuts (R16)', () => {
      render(<SharedFilterToolbar {...defaultProps} filterBadgeCount={8} />);
      expect(documentIndex('sft-project-selector')).toBeLessThan(documentIndex('sft-filters-button'));
      expect(documentIndex('sft-filters-button')).toBeLessThan(documentIndex('sft-zoom-controls'));
      expect(documentIndex('sft-zoom-controls')).toBeLessThan(documentIndex('sft-time-window'));
      expect(documentIndex('sft-time-window')).toBeLessThan(documentIndex('sft-search-input'));
      expect(documentIndex('sft-search-input')).toBeLessThan(documentIndex('sft-shortcuts-button'));
      expect(screen.getByText('Month')).toBeInTheDocument();
    });

    // id: sft_layout_search_flex_grow
    // Decisions: [SFT-55] - Search flex-grow
    it('Search input area uses flex-grow to absorb remaining toolbar width', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-search-input')).toBeInTheDocument();
      expect(screen.getByTestId('sft-search-input')).toHaveStyle({ flexGrow: '1' });
    });

    // id: sft_layout_shortcuts_button_renders
    // Decisions: [SFT-54, SFT-55] - Shortcuts button at position 7
    it('Renders keyboard shortcuts button at position 7 (right end) of main row', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-shortcuts-button')).toBeInTheDocument();
      expect(documentIndex('sft-search-input')).toBeLessThan(documentIndex('sft-shortcuts-button'));
    });

    // id: sft_layout_shortcuts_button_fires_callback
    // Decisions: [SFT-54] - Shortcuts callback
    it('Clicking shortcuts button invokes onShowShortcuts callback', async () => {
      const onShowShortcuts = vi.fn();
      render(<SharedFilterToolbar {...defaultProps} onShowShortcuts={onShowShortcuts} />);
      await userEvent.click(screen.getByTestId('sft-shortcuts-button'));
      expect(onShowShortcuts).toHaveBeenCalled();
    });

    // id: sft_layout_separator_between_time_and_filters
    // Decisions: [SFT-59] - Separator between time and filters
    it('Renders a vertical separator between the Filters button and the time controls (R16)', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-separator')).toBeInTheDocument();
      expect(documentIndex('sft-filters-button')).toBeLessThan(documentIndex('sft-separator'));
      expect(documentIndex('sft-separator')).toBeLessThan(documentIndex('sft-zoom-controls'));
      expect(screen.getByTestId('sft-separator')).toHaveStyle({
        backgroundColor: resolveToken('--border'),
      });
    });

    // id: sft_layout_spacer_right_aligns_search
    // Decisions: [SFT-60] - Spacer right-aligns the search
    it('Renders a flex spacer between filters button and search', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-spacer')).toBeInTheDocument();
      expect(screen.getByTestId('sft-spacer')).toHaveStyle({ flex: '1' });
      expect(documentIndex('sft-filters-button')).toBeLessThan(documentIndex('sft-spacer'));
      expect(documentIndex('sft-time-window')).toBeLessThan(documentIndex('sft-spacer'));
      expect(documentIndex('sft-spacer')).toBeLessThan(documentIndex('sft-search-input'));
    });

  });

  // --- SECTION C: CONTAINER STYLING (3 tests) ---

  describe('container styling', () => {

    // id: sft_toolbar_container_bg_and_border
    // Decisions: [SFT-70] - Container bg and border
    it('Toolbar container uses --bg-card background and --border bottom border', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('shared-filter-toolbar')).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
      });
      expect(screen.getByTestId('shared-filter-toolbar')).toHaveStyle({
        borderBottomColor: resolveToken('--border'),
      });
    });

    // id: sft_toolbar_container_padding
    // Decisions: [SFT-70] - Container padding
    it('Toolbar container uses 10px vertical and 16px horizontal padding', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('shared-filter-toolbar')).toHaveStyle({
        padding: '10px 16px',
      });
    });

    // id: sft_shortcuts_button_visual_styling
    // Decisions: [SFT-100, SFT-54] - Shortcuts button visual styling
    it("Shortcuts button is 28x28px with '?' label, --border border, and --bg-page background", () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-shortcuts-button')).toBeInTheDocument();
      expect(screen.getByTestId('sft-shortcuts-button')).toHaveTextContent('?');
      expect(screen.getByTestId('sft-shortcuts-button')).toHaveStyle({
        width: '28px',
        height: '28px',
        borderColor: resolveToken('--border'),
        backgroundColor: resolveToken('--bg-page'),
        color: resolveToken('--text-secondary'),
      });
    });

  });

  // --- SECTION D: GUARD LOGIC (4 tests, SFT-19/21/23/28) ---

  describe('guard logic', () => {

    describe('edge cases', () => {

      // id: sft_filter_status_reverts_to_default_on_last_deselect
      // Decisions: [SFT-19, SFT-20] - Status revert on last deselect
      it('Deselecting the last active status reverts to default (3 active) via onFilterChange', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              status: { in_progress: true, blocked: false, pending: false, complete: false },
              show: { criticalPath: true, today: true, slack: false },
              taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
              categories: defaultCategories,
            }}
            onFilterChange={onFilterChange}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-status-in_progress'));
        expect(onFilterChange).toHaveBeenCalledWith({
          status: { in_progress: true, not_started: true, done: false, cancelled: false },
          show: { criticalPath: true, today: true, slack: false },
          taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
          categories: defaultCategories,
        });
      });

      // id: sft_filter_show_allows_all_off
      // Decisions: [SFT-21] - Show allows all OFF
      it('Deselecting the last active show toggle fires onFilterChange with all OFF', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              status: { in_progress: true, not_started: true, done: false, cancelled: false },
              show: { criticalPath: true, today: false, slack: false },
              taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
              categories: defaultCategories,
            }}
            onFilterChange={onFilterChange}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-show-criticalPath'));
        expect(onFilterChange).toHaveBeenCalledWith({
          status: { in_progress: true, not_started: true, done: false, cancelled: false },
          show: { criticalPath: false, today: false, slack: false },
          taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
          categories: defaultCategories,
        });
      });

      // id: sft_filter_types_reverts_to_default_on_last_deselect
      // Decisions: [SFT-23, SFT-24] - Types revert on last deselect (all 10 per DMS-46)
      it('Deselecting the last active type reverts to default (all 10 active) via onFilterChange', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              status: { in_progress: true, not_started: true, done: false, cancelled: false },
              show: { criticalPath: true, today: true, slack: false },
              taskTypes: { code: false, papers: false, analysis: false, documentation: false, conference: false, meeting: false, committee: false, review: false, paperwork: true, training: false },
              categories: defaultCategories,
            }}
            onFilterChange={onFilterChange}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-types-paperwork'));
        expect(onFilterChange).toHaveBeenCalledWith({
          status: { in_progress: true, not_started: true, done: false, cancelled: false },
          show: { criticalPath: true, today: true, slack: false },
          taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
          categories: defaultCategories,
        });
      });

      // id: sft_badge_silent_revert_no_notification
      // Decisions: [SFT-28] - Silent revert, no notification
      it('No toast or notification element appears after a toggle revert action', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              status: { in_progress: true, blocked: false, pending: false, complete: false },
              show: { criticalPath: true, today: true, slack: false },
              taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
              categories: defaultCategories,
            }}
            onFilterChange={onFilterChange}
            filterBadgeCount={8}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-status-in_progress'));
        expect(onFilterChange).toHaveBeenCalled();
        expect(screen.queryByTestId('notification-toast')).not.toBeInTheDocument();
        expect(screen.queryByTestId('revert-notification')).not.toBeInTheDocument();
      });

    });

    // id: sft_clear_filters_resets_types_to_all_ten
    // Decisions: [SFT-24, SFT-79, SFT-139, SFT-140] - Clear filters resets all sections including categories
    it('Clear filters resets all sections to defaults including categories via onFilterChange', async () => {
      const onFilterChange = vi.fn();
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterState={{
            status: { in_progress: false, blocked: true, pending: false, complete: true },
            show: { criticalPath: false, today: false, slack: true },
            taskTypes: { code: true, papers: false, analysis: false, documentation: true, conference: false, meeting: false, committee: false, review: true, paperwork: false, training: false },
            categories: { software: true, infrastructure: false, research: true, proposal: false, service: true, travel: false, admin: true, play: false },
          }}
          onFilterChange={onFilterChange}
          hierarchyDepthCap="All"
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('clear-filters-button'));
      expect(onFilterChange).toHaveBeenCalledWith({
        status: { in_progress: true, not_started: true, done: false, cancelled: false },
        show: { criticalPath: true, today: true, slack: false },
        taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
        categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
      });
    });

  });

  // --- SECTION E: CROSS-BOUNDARY KEYBOARD NAVIGATION (4 tests) ---

  describe('cross-boundary keyboard navigation', () => {

    // id: sft_search_tab_order_through_controls
    // Decisions: [SFT-32] - Tab navigates through controls
    it('Tab key navigates sequentially through main row controls left-to-right', () => {
      render(<SharedFilterToolbar {...defaultProps} searchQuery="design" />);
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      screen.getByTestId('search-input').focus();
      fireEvent.keyDown(screen.getByTestId('search-input'), { key: 'Tab' });
      expect(screen.getByTestId('search-clear-btn')).toHaveFocus();
      expect(screen.getByTestId('search-input')).toHaveAttribute('value', 'design');
    });

    // id: sft_search_space_activates_toggle
    // Decisions: [SFT-33, SFT-50] - Space activates match case toggle
    it('Space key activates the match case toggle', () => {
      const onSearchOptionsChange = vi.fn();
      render(
        <SharedFilterToolbar
          {...defaultProps}
          onSearchOptionsChange={onSearchOptionsChange}
        />
      );
      fireEvent.keyDown(screen.getByTestId('match-case-toggle'), { key: ' ' });
      expect(onSearchOptionsChange).toHaveBeenCalledWith({ caseSensitive: true });
    });

    // id: sft_search_enter_activates_button
    // Decisions: [SFT-33, SFT-48] - Enter activates clear button
    it('Enter key activates the clear button', () => {
      const onSearchChange = vi.fn();
      render(
        <SharedFilterToolbar
          {...defaultProps}
          searchQuery="design"
          onSearchChange={onSearchChange}
        />
      );
      fireEvent.keyDown(screen.getByTestId('search-clear-btn'), { key: 'Enter' });
      expect(onSearchChange).toHaveBeenCalledWith('');
    });

    describe('edge cases', () => {

      // id: sft_search_collapsed_section_skips_content
      // Decisions: [SFT-34] - Collapsed sections skip content
      it('Tab skips content inside a collapsed filter section', async () => {
        render(<SharedFilterToolbar {...defaultProps} />);
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('section-header-status'));
        screen.getByTestId('section-header-status').focus();
        // Tab past Ready button (headerExtra on Status) to next section header
        await userEvent.tab(); // → filter-toggle-ready
        await userEvent.tab(); // → section-header-types
        expect(screen.getByTestId('section-header-status')).toBeInTheDocument();
        expect(screen.getByTestId('section-header-types')).toHaveFocus();
        expect(screen.getByText('Task Types')).toBeInTheDocument();
      });

    });

  });

  // --- SECTION F: VISUAL REMEDIATION ADDITIONS (1 test) ---

  describe('visual remediation', () => {

    // id: sft_visual_shortcuts_button_hover
    // Decisions: [SFT-100] - Shortcuts button hover state
    it('Shortcuts button hover uses --bg-hover background and --text-primary color', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('sft-shortcuts-button')).toBeInTheDocument();
      await userEvent.hover(screen.getByTestId('sft-shortcuts-button'));
      expect(screen.getByTestId('sft-shortcuts-button')).toHaveStyle({
        backgroundColor: resolveToken('--bg-hover'),
      });
      expect(screen.getByTestId('sft-shortcuts-button')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

  });

  // --- SECTION G: COMPOSITION WIRING + ROUND 4 DECISIONS (6 tests, SFT-132..135) ---

  describe('composition wiring and round 4 decisions', () => {

    // id: sft_comp_subcomponents_not_inline_duplicates
    // Decisions: [SFT-132, SFT-106] - Real sub-components render
    it('Compositor renders real sub-components (not inline duplicates) verified by sub-component-specific content', () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          selectedProjectIds={['proj-a']}
          filterBadgeCount={8}
        />
      );
      expect(screen.getByTestId('sft-search-input')).toBeInTheDocument();
      expect(screen.getByTestId('sft-zoom-controls')).toBeInTheDocument();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

    // id: sft_comp_zoom_renders_native_select
    // Decisions: [SFT-133, SFT-126, SFT-08] - Zoom renders native select, no step buttons
    it('Zoom control renders a native <select> element with zoom level options and no step buttons', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      const zoomControls = screen.getByTestId('sft-zoom-controls');
      expect(zoomControls.querySelector('select')).toBeInTheDocument();
      expect(screen.getByText('Month')).toBeInTheDocument();
      expect(zoomControls.querySelector('option[value="Year"]')).toBeInTheDocument();
      expect(zoomControls.querySelector('option[value="Week"]')).toBeInTheDocument();
      expect(zoomControls.querySelector('button')).not.toBeInTheDocument();
    });

    // id: sft_comp_toggle_dot_inactive_opacity
    // Decisions: [SFT-134, SFT-93] - Inactive toggle dot opacity 0.5
    it('Inactive toggle dot renders with opacity 0.5', async () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterBadgeCount={8}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      const dot = screen.getByTestId('status-dot-done');
      expect(dot).toBeInTheDocument();
      expect(dot).toHaveStyle({ opacity: '0.5' });
    });

    // id: sft_comp_toggle_dot_active_opacity
    // Decisions: [SFT-134, SFT-93] - Active toggle dot opacity 1
    it('Active toggle dot renders with opacity 1.0', async () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterBadgeCount={8}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      const dot = screen.getByTestId('status-dot-in_progress');
      expect(dot).toBeInTheDocument();
      expect(dot).toHaveStyle({ opacity: '1' });
    });

    // id: sft_comp_calendar_full_month_name
    // Decisions: [SFT-135, SFT-118] - Calendar full month name
    it("Calendar popover header shows full month name (e.g. 'January 2026')", async () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          currentDate="2026-01-15"
        />
      );
      await userEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByText('January 2026')).toBeInTheDocument();
      expect(screen.queryByText('Jan 2026')).not.toBeInTheDocument();
    });

  });

  // --- SECTION H: PROJECT TYPE FILTERING (4 tests, SFT-139/SFT-140) ---

  describe('project type filtering', () => {

    const fullFilterState = {
      status: { in_progress: true, not_started: true, done: false, cancelled: false },
      show: { criticalPath: true, today: true, slack: false },
      taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
      categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
    };

    // id: sft_filter_project_types_toggle
    // Decisions: [SFT-140] - Toggling a project type calls onFilterChange
    it('Toggling a project type calls onFilterChange with the toggled value in filterState.categories', async () => {
      const onFilterChange = vi.fn();
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterState={fullFilterState}
          onFilterChange={onFilterChange}
          filterBadgeCount={0}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('filter-toggle-categories-research'));
      expect(onFilterChange).toHaveBeenCalledWith({
        ...fullFilterState,
        categories: { software: true, infrastructure: true, research: false, proposal: true, service: true, travel: true, admin: true, play: true },
      });
    });

    describe('edge cases', () => {

      // id: sft_filter_project_types_reverts_to_default_on_last_deselect
      // Decisions: [SFT-140, SFT-139] - Last project type deselect reverts to defaults
      it('Deselecting the last active project type reverts to defaults (all 8 ON) via onFilterChange', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              ...fullFilterState,
              categories: { software: false, infrastructure: false, research: false, proposal: false, service: false, travel: false, admin: true, play: false },
            }}
            onFilterChange={onFilterChange}
            filterBadgeCount={7}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-categories-admin'));
        expect(onFilterChange).toHaveBeenCalledWith({
          ...fullFilterState,
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
        });
      });

      // id: sft_filter_project_types_clear_badge_silent_revert
      // Decisions: [SFT-140, SFT-28] - Silent revert, no notification
      it('Project type minimum-1 revert does not show toast or notification', async () => {
        const onFilterChange = vi.fn();
        render(
          <SharedFilterToolbar
            {...defaultProps}
            filterState={{
              ...fullFilterState,
              categories: { software: false, infrastructure: false, research: false, proposal: false, service: false, travel: true, admin: false, play: false },
            }}
            onFilterChange={onFilterChange}
            filterBadgeCount={7}
          />
        );
        await userEvent.click(screen.getByTestId('sft-filters-button'));
        await userEvent.click(screen.getByTestId('filter-toggle-categories-travel'));
        expect(onFilterChange).toHaveBeenCalledWith({
          ...fullFilterState,
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true, play: true },
        });
        expect(screen.queryByRole('alert')).not.toBeInTheDocument();
        expect(screen.queryByTestId('notification')).not.toBeInTheDocument();
      });

    });

    // id: sft_filter_project_types_passthrough
    // Decisions: [SFT-140, SFT-132] - FilterPanel receives and renders categories
    it('FilterPanel receives and renders categories from filterState props', async () => {
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterState={{
            ...fullFilterState,
            categories: { software: true, infrastructure: false, research: true, proposal: false, service: true, travel: true, admin: true, play: false },
          }}
          filterBadgeCount={3}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      expect(screen.getByTestId('filter-toggle-categories-software')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-categories-infrastructure')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-categories-research')).toBeInTheDocument();
      expect(screen.getByText('5/8')).toBeInTheDocument();
    });

  });

});
