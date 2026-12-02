// SharedFilterToolbar assembly tests — compositor wiring validation
// Seams S-24..S-31: real child components, callback spies, no mocking at seam boundaries

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SharedFilterToolbar from '../../src/components/SharedFilterToolbar';

const defaultCategories = {
  software: true, infrastructure: true, research: true, proposal: true,
  service: true, travel: true, admin: true, play: true,
};

const allTypesOn = {
  code: true, papers: true, analysis: true, documentation: true,
  conference: true, meeting: true, committee: true, review: true,
  paperwork: true, training: true,
};

const defaultFilterState = {
  status: { in_progress: true, not_started: true, done: false, cancelled: false },
  show: { criticalPath: true, today: true, slack: false },
  taskTypes: { ...allTypesOn },
  categories: { ...defaultCategories },
};

const defaultProps = {
  projects: [
    { id: 'proj-a', name: 'Project Alpha' },
    { id: 'proj-b', name: 'Project Beta' },
  ],
  selectedProjectIds: ['proj-a'] as string[],
  onProjectChange: vi.fn(),
  zoomLevel: 'Month',
  onZoomChange: vi.fn(),
  currentDate: '2025-06-15',
  onDateChange: vi.fn(),
  filterState: defaultFilterState,
  onFilterChange: vi.fn(),
  filterBadgeCount: 0,
  searchQuery: '',
  onSearchChange: vi.fn(),
  searchOptions: { caseSensitive: false },
  onSearchOptionsChange: vi.fn(),
  onShowShortcuts: vi.fn(),
  hierarchyDepthCap: 'All' as number | string,
  onHierarchyDepthCapChange: vi.fn(),
  readyFilter: false,
  onReadyFilterChange: vi.fn(),
  taskTypes: Object.keys(allTypesOn),
  projectCategories: Object.keys(defaultCategories),
  today: '2025-06-15',
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe('SharedFilterToolbar assembly (S-24..S-31)', () => {

  // --- S-24: ProjectSelector → onProjectChange ---

  describe('S-24: ProjectSelector → onProjectChange', () => {

    it('clicking an unselected project adds its ID to the selection', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.click(screen.getByTestId('project-item-proj-b'));
      expect(defaultProps.onProjectChange).toHaveBeenCalledWith(['proj-a', 'proj-b']);
    });

    it('clicking a selected project removes its ID from the selection', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.click(screen.getByTestId('project-item-proj-a'));
      expect(defaultProps.onProjectChange).toHaveBeenCalledWith([]);
    });

  });

  // --- S-25: ZoomControls → onZoomChange ---

  describe('S-25: ZoomControls → onZoomChange', () => {

    it('changing the zoom dropdown fires onZoomChange with the selected level', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      fireEvent.change(screen.getByTestId('zoom-dropdown'), { target: { value: 'Week' } });
      expect(defaultProps.onZoomChange).toHaveBeenCalledWith('Week');
    });

  });

  // --- S-26: DatePicker → onDateChange ---

  describe('S-26: DatePicker → onDateChange', () => {

    it('clicking a calendar day fires onDateChange with the ISO date', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('time-display'));
      await userEvent.click(screen.getByTestId('cal-day-20'));
      expect(defaultProps.onDateChange).toHaveBeenCalledWith('2025-06-20');
    });

  });

  // --- S-27: FilterButton → FilterPanel visibility ---

  describe('S-27: FilterButton → FilterPanel visibility', () => {

    it('clicking the filter button toggles the filter panel open and closed', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.queryByTestId('sft-filter-panel')).not.toBeInTheDocument();

      await userEvent.click(screen.getByTestId('sft-filters-button'));
      expect(screen.getByTestId('sft-filter-panel')).toBeInTheDocument();

      await userEvent.click(screen.getByTestId('sft-filters-button'));
      expect(screen.queryByTestId('sft-filter-panel')).not.toBeInTheDocument();
    });

  });

  // --- S-28: FilterPanel → onFilterChange ---

  describe('S-28: FilterPanel → onFilterChange', () => {

    it('toggling a filter calls onFilterChange with the updated section', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('filter-toggle-status-done'));
      expect(defaultProps.onFilterChange).toHaveBeenCalledWith({
        ...defaultFilterState,
        status: { in_progress: true, not_started: true, done: true, cancelled: false },
      });
    });

    it('minimum-1 guard reverts to defaults when last status is deselected', async () => {
      const onFilterChange = vi.fn();
      const singleStatusState = {
        ...defaultFilterState,
        status: { in_progress: true, not_started: false, done: false, cancelled: false },
      };
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterState={singleStatusState}
          onFilterChange={onFilterChange}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('filter-toggle-status-in_progress'));
      expect(onFilterChange).toHaveBeenCalledWith({
        ...singleStatusState,
        status: { in_progress: true, not_started: true, done: false, cancelled: false },
      });
    });

    it('Ready toggle fires onReadyFilterChange', async () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('filter-toggle-ready'));
      expect(defaultProps.onReadyFilterChange).toHaveBeenCalledWith(true);
    });

    it('Clear Filters resets all sections to defaults', async () => {
      const onFilterChange = vi.fn();
      const nonDefaultState = {
        status: { in_progress: false, not_started: false, done: true },
        show: { criticalPath: false, today: false, slack: true },
        taskTypes: { ...allTypesOn, code: false, papers: false },
        categories: { ...defaultCategories, software: false, admin: false },
      };
      render(
        <SharedFilterToolbar
          {...defaultProps}
          filterState={nonDefaultState}
          onFilterChange={onFilterChange}
          filterBadgeCount={8}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('clear-filters-button'));
      expect(onFilterChange).toHaveBeenCalledWith({
        status: { in_progress: true, not_started: true, done: false, cancelled: false },
        show: { criticalPath: true, today: true, slack: false },
        taskTypes: allTypesOn,
        categories: defaultCategories,
      });
    });

    // R13: Clear Filters resets every filter, not only the panel's chips.
    it('Clear Filters also clears Ready, hierarchy depth, search and project selection', async () => {
      const onReadyFilterChange = vi.fn();
      const onHierarchyDepthCapChange = vi.fn();
      const onSearchChange = vi.fn();
      const onProjectChange = vi.fn();
      render(
        <SharedFilterToolbar
          {...defaultProps}
          readyFilter={true}
          onReadyFilterChange={onReadyFilterChange}
          hierarchyDepthCap={2}
          onHierarchyDepthCapChange={onHierarchyDepthCapChange}
          searchQuery="draft"
          onSearchChange={onSearchChange}
          selectedProjectIds={['proj-a']}
          onProjectChange={onProjectChange}
        />
      );
      await userEvent.click(screen.getByTestId('sft-filters-button'));
      await userEvent.click(screen.getByTestId('clear-filters-button'));
      expect(onReadyFilterChange).toHaveBeenCalledWith(false);
      // R18: no level chosen; Clear Filters leaves the rows as they are.
      expect(onHierarchyDepthCapChange).toHaveBeenCalledWith('');
      expect(onSearchChange).toHaveBeenCalledWith('');
      expect(onProjectChange).toHaveBeenCalledWith([]);
    });

  });

  // --- S-29: SearchBar → onSearchChange (debounced) ---

  describe('S-29: SearchBar → onSearchChange', () => {

    beforeEach(() => { vi.useFakeTimers(); });
    afterEach(() => { vi.useRealTimers(); });

    it('fires onSearchChange after 300ms debounce, not before', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      fireEvent.change(screen.getByTestId('search-input'), { target: { value: 'design' } });

      expect(defaultProps.onSearchChange).not.toHaveBeenCalled();

      act(() => { vi.advanceTimersByTime(300); });

      expect(defaultProps.onSearchChange).toHaveBeenCalledWith('design');
    });

  });

});
