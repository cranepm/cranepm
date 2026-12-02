// FilterPanel.test.tsx
// Generated from sft-filterpanel-test-specs.yaml
// Decision document: decisions-sharedfiltertoolbar.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FilterPanel from '../../../src/components/sft/FilterPanel';
import { resolveToken } from '../../test-utils/tokens';

const defaultFilterState = {
  status: { in_progress: true, not_started: true, done: false, cancelled: false },
  show: { criticalPath: true, today: true, slack: false },
  taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
  categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
};

const defaultProps = {
  filterPanelOpen: true,
  filterState: defaultFilterState,
  onFilterToggle: vi.fn(),
  onClearFilters: vi.fn(),
  hierarchyDepthCap: 2 as number | string,
  onHierarchyDepthCapChange: vi.fn(),
  readyFilter: false,
  onReadyFilterChange: vi.fn(),
  // The values present in the data file; chips are built from these.
  taskTypes: Object.keys(defaultFilterState.taskTypes),
  projectCategories: Object.keys(defaultFilterState.categories),
};

describe('FilterPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- VISIBILITY: OPEN/CLOSED (2 tests) ---

  describe('visibility: open/closed', () => {
    // id: fp_renders_nothing_when_closed
    // Decisions: [SFT-121]
    it('Returns null when filterPanelOpen is false', () => {
      const closedProps = { ...defaultProps, filterPanelOpen: false };
      render(
        <div data-testid="filter-panel-wrapper">
          <FilterPanel {...closedProps} />
        </div>
      );
      expect(screen.getByTestId('filter-panel-wrapper')).toBeInTheDocument();
      expect(screen.getByTestId('filter-panel-wrapper').innerHTML).toBe('');
    });

    // id: fp_renders_panel_when_open
    // Decisions: [SFT-16, SFT-121]
    it('Renders filter panel container when filterPanelOpen is true', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-panel')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
    });
  });

  // --- SECTION RENDERING (6 tests) ---

  describe('section rendering', () => {
    // id: fp_renders_status_section
    // Decisions: [SFT-16, SFT-85]
    it('Renders Status section with 4 toggle buttons', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-section-status')).toBeInTheDocument();
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByText('Not Started')).toBeInTheDocument();
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByText('Canceled')).toBeInTheDocument();
    });

    // id: fp_renders_show_section
    // Decisions: [SFT-62, SFT-16]
    // R3, R4, R12: Dependencies and Cross-Project had no effect and are gone;
    // Critical Path is named for what it does, the bar outline.
    it('Renders Show section with 3 toggle buttons', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-section-show')).toBeInTheDocument();
      expect(screen.getByText('Critical outline')).toBeInTheDocument();
      expect(screen.getByText('Today')).toBeInTheDocument();
      expect(screen.getByText('Slack')).toBeInTheDocument();
      expect(screen.queryByText('Critical Path')).toBeNull();
      expect(screen.queryByText('Dependencies')).toBeNull();
      expect(screen.queryByText('Cross-Project')).toBeNull();
      expect(screen.getByTestId('toggle-group-show').querySelectorAll('button')).toHaveLength(3);
    });

    // id: fp_renders_types_section
    // Decisions: [SFT-86, SFT-16]
    it('Renders Types section with 10 toggle buttons per DMS-46', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-section-types')).toBeInTheDocument();
      expect(screen.getByText('Code')).toBeInTheDocument();
      expect(screen.getByText('Papers')).toBeInTheDocument();
      expect(screen.getByText('Analysis')).toBeInTheDocument();
      expect(screen.getByText('Documentation')).toBeInTheDocument();
      expect(screen.getByText('Conference')).toBeInTheDocument();
      expect(screen.getByText('Meeting')).toBeInTheDocument();
      expect(screen.getByText('Committee')).toBeInTheDocument();
      expect(screen.getByText('Review')).toBeInTheDocument();
      expect(screen.getByText('Paperwork')).toBeInTheDocument();
      expect(screen.getByText('Training')).toBeInTheDocument();
    });

    // id: fp_renders_hierarchy_section
    // Decisions: [SFT-56, SFT-102, SFT-145]
    it('Renders Hierarchy section with FilterSection wrapper, depth selector, chevron, and count', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-section-hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('section-header-hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('section-count-hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-selector')).toBeInTheDocument();
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
    });

    // id: fp_section_order
    // Decisions: [SFT-16, SFT-104, SFT-116, SFT-141]
    it('Sections render in correct order: Status, Task Types, Project Types, Show, Hierarchy', () => {
      render(<FilterPanel {...defaultProps} />);
      // Ready is on section-header-status, always visible
      const statusHeader = screen.getByTestId('section-header-status');
      expect(statusHeader.querySelector('[data-testid="filter-toggle-ready"]')).toBeInTheDocument();
      const status = screen.getByTestId('filter-section-status');
      const types = screen.getByTestId('filter-section-types');
      const categories = screen.getByTestId('filter-section-categories');
      const show = screen.getByTestId('filter-section-show');
      const hierarchy = screen.getByTestId('filter-section-hierarchy');

      expect(status.compareDocumentPosition(types) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(types.compareDocumentPosition(categories) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(categories.compareDocumentPosition(show) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(show.compareDocumentPosition(hierarchy) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(screen.getByText('Status')).toBeInTheDocument();
    });

    // id: fp_section_header_count_status
    // Decisions: [SFT-18]
    it('Status section header shows \'X of Y\' active count', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('filter-section-status')).toHaveTextContent('2 of 4');
    });
  });

  // --- ERROR: EMPTY AND MISSING DATA (2 tests) ---

  describe('error: empty and missing data', () => {
    describe('edge cases', () => {
      // id: fp_empty_status_renders_section
      // Decisions: [SFT-16, SFT-18]
      it('Renders empty Status section when status record has no keys', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            status: {},
          },
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-status')).toBeInTheDocument();
        expect(screen.getByTestId('filter-section-status')).toHaveTextContent('0 of 0');
      });

      // id: fp_empty_types_renders_no_toggles
      // Decisions: [SFT-16, SFT-86]
      it('Renders Types section header but no toggles when types record is empty', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            taskTypes: {},
          },
          taskTypes: [],
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-types')).toBeInTheDocument();
        expect(screen.getByText('Status')).toBeInTheDocument();
        expect(screen.queryByTestId('filter-toggle-types-code')).not.toBeInTheDocument();
      });
    });
  });

  // --- TOGGLE INTERACTIONS (5 tests) ---

  describe('toggle interactions', () => {
    // id: fp_status_toggle_calls_onfiltertoggle
    // Decisions: [SFT-121, SFT-85]
    it('Clicking a status toggle calls onFilterToggle with (\'status\', key)', () => {
      const onFilterToggle = vi.fn();
      render(<FilterPanel {...defaultProps} onFilterToggle={onFilterToggle} />);
      expect(screen.getByText('Done')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('filter-toggle-status-done'));
      expect(onFilterToggle).toHaveBeenCalledWith('status', 'done');
    });

    // id: fp_show_toggle_calls_onfiltertoggle
    // Decisions: [SFT-121, SFT-62]
    it('Clicking a show toggle calls onFilterToggle with (\'show\', key)', () => {
      const onFilterToggle = vi.fn();
      render(<FilterPanel {...defaultProps} onFilterToggle={onFilterToggle} />);
      expect(screen.getByText('Slack')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('filter-toggle-show-slack'));
      expect(onFilterToggle).toHaveBeenCalledWith('show', 'slack');
    });

    // id: fp_type_toggle_calls_onfiltertoggle
    // Decisions: [SFT-121, SFT-86]
    it('Clicking a type toggle calls onFilterToggle with (\'taskTypes\', key)', () => {
      const onFilterToggle = vi.fn();
      render(<FilterPanel {...defaultProps} onFilterToggle={onFilterToggle} />);
      expect(screen.getByText('Analysis')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('filter-toggle-types-analysis'));
      expect(onFilterToggle).toHaveBeenCalledWith('taskTypes', 'analysis');
    });

    // id: fp_clear_filters_calls_callback
    // Decisions: [SFT-79, SFT-121]
    it('Clicking clear filters button calls onClearFilters', () => {
      const onClearFilters = vi.fn();
      const props = {
        ...defaultProps,
        onClearFilters,
        filterState: {
          status: { in_progress: true, not_started: false, done: false },
          show: { criticalPath: false, today: false, slack: false },
          taskTypes: { code: true, papers: false, analysis: false, documentation: false, conference: false, meeting: false, committee: false, review: false, paperwork: false, training: false },
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
        },
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('clear-filters-button'));
      expect(onClearFilters).toHaveBeenCalled();
    });

    // id: fp_hierarchy_depth_change
    // Decisions: [SFT-56, SFT-121]
    it('Changing hierarchy depth selector calls onHierarchyDepthCapChange', () => {
      const onHierarchyDepthCapChange = vi.fn();
      render(<FilterPanel {...defaultProps} onHierarchyDepthCapChange={onHierarchyDepthCapChange} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('hierarchy-depth-3'));
      expect(onHierarchyDepthCapChange).toHaveBeenCalledWith(3);
    });
  });

  // --- TOGGLE ACTIVE/INACTIVE STATE (4 tests) ---

  describe('toggle active/inactive state', () => {
    // id: fp_status_toggle_active_attribute
    // Decisions: [SFT-75, SFT-85]
    it('Active status toggle has data-active=\'true\'', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('filter-toggle-status-done')).toHaveAttribute('data-active', 'false');
    });

    // id: fp_show_toggle_active_attribute
    // Decisions: [SFT-62, SFT-75]
    it('Active show toggle has data-active=\'true\', inactive has \'false\'', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-toggle-show-criticalPath')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('filter-toggle-show-slack')).toHaveAttribute('data-active', 'false');
    });

    // id: fp_type_toggle_active_attribute
    // Decisions: [SFT-86, SFT-75]
    it('Active type toggle has data-active=\'true\'', () => {
      const props = {
        ...defaultProps,
        filterState: {
          ...defaultFilterState,
          taskTypes: { code: true, papers: false, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
        },
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByTestId('filter-toggle-types-code')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('filter-toggle-types-papers')).toHaveAttribute('data-active', 'false');
    });

    // id: fp_hierarchy_active_segment
    // Decisions: [SFT-56, SFT-102]
    it('Active hierarchy depth segment is visually marked', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('hierarchy-depth-1')).toHaveAttribute('data-active', 'false');
    });
  });

  // --- BOUNDARY: EDGE CASES (5 tests) ---

  describe('boundary: edge cases', () => {
    describe('edge cases', () => {
      // id: fp_all_status_on
      // Decisions: [SFT-18, SFT-85]
      it('All 4 status toggles active shows \'4 of 4\' count', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            status: { in_progress: true, not_started: true, done: true, cancelled: true },
          },
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-status')).toHaveTextContent('4 of 4');
      });

      // id: fp_all_show_off
      // Decisions: [SFT-18, SFT-62]
      it('All show toggles inactive shows \'0 of 3\' count', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            show: { criticalPath: false, today: false, slack: false },
          },
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-show')).toHaveTextContent('0 of 3');
      });

      // id: fp_single_type_on
      // Decisions: [SFT-18, SFT-86]
      it('Single type toggle active shows \'1 of 10\' count', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            taskTypes: { code: true, papers: false, analysis: false, documentation: false, conference: false, meeting: false, committee: false, review: false, paperwork: false, training: false },
          },
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-types')).toHaveTextContent('1 of 10');
      });

      // id: fp_hierarchy_depth_all
      // Decisions: [SFT-56]
      it('Hierarchy depth \'All\' segment active when hierarchyDepthCap=\'All\'', () => {
        const props = { ...defaultProps, hierarchyDepthCap: 'All' as number | string };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('hierarchy-depth-All')).toHaveAttribute('data-active', 'true');
        expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      });

      // id: fp_hierarchy_depth_1
      // Decisions: [SFT-56]
      it('Hierarchy depth 1 shows top level only', () => {
        const props = { ...defaultProps, hierarchyDepthCap: 1 as number | string };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('hierarchy-depth-1')).toHaveAttribute('data-active', 'true');
        expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      });
    });
  });

  // --- READY TOGGLE (4 tests) ---

  describe('ready toggle', () => {
    // id: fp_renders_ready_toggle
    // Decisions: [SFT-116]
    it('Renders Ready toggle on the Status section header row', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Ready')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-ready')).toBeInTheDocument();
    });

    // id: fp_ready_toggle_position
    // Decisions: [SFT-116]
    it('Ready toggle renders on Status header row (always visible)', () => {
      render(<FilterPanel {...defaultProps} />);
      const statusHeader = screen.getByTestId('section-header-status');
      expect(statusHeader.querySelector('[data-testid="filter-toggle-ready"]')).toBeInTheDocument();
      expect(screen.getByText('Ready')).toBeInTheDocument();
    });

    // id: fp_ready_toggle_fires_callback
    // Decisions: [SFT-116]
    it('Clicking Ready toggle fires onReadyFilterChange(true) when inactive', async () => {
      const onReadyFilterChange = vi.fn();
      const props = {
        ...defaultProps,
        filterPanelOpen: true,
        filterState: {
          status: { in_progress: true, not_started: true, done: false },
          show: { criticalPath: true, today: true, slack: false },
          taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
        },
        onFilterToggle: vi.fn(),
        onClearFilters: vi.fn(),
        hierarchyDepthCap: 2,
        onHierarchyDepthCapChange: vi.fn(),
        readyFilter: false,
        onReadyFilterChange,
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByTestId('filter-toggle-ready')).toBeInTheDocument();
      await userEvent.click(screen.getByTestId('filter-toggle-ready'));
      expect(onReadyFilterChange).toHaveBeenCalledWith(true);
    });

    // id: fp_ready_toggle_active_styling
    // Decisions: [SFT-116, SFT-75]
    it('Active Ready toggle uses --in-progress background at 20% alpha', () => {
      const props = {
        ...defaultProps,
        filterPanelOpen: true,
        filterState: {
          status: { in_progress: true, not_started: true, done: false },
          show: { criticalPath: true, today: true, slack: false },
          taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
        },
        onFilterToggle: vi.fn(),
        onClearFilters: vi.fn(),
        hierarchyDepthCap: 2,
        onHierarchyDepthCapChange: vi.fn(),
        readyFilter: true,
        onReadyFilterChange: vi.fn(),
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByTestId('filter-toggle-ready')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-ready')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('filter-toggle-ready')).toHaveStyle({
        backgroundColor: resolveToken('--bg-active-tint'),
      });
    });
  });

  // --- SECTION CHEVRONS AND COLLAPSE (2 tests) ---

  describe('section chevrons and collapse', () => {
    // id: fp_section_chevron_renders
    // Decisions: [SFT-92, SFT-104]
    it('Each section header renders a chevron indicator', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-chevron-status')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-types')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-categories')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-show')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
    });

    // id: fp_section_collapse_toggle
    // Decisions: [SFT-17]
    it('Clicking section header toggles section content visibility', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('section-header-status'));
      expect(screen.queryByTestId('filter-toggle-status-in_progress')).not.toBeInTheDocument();
    });
  });

  // --- STATUS DOTS AND TYPE ICONS (4 tests) ---

  describe('status dots and type icons', () => {
    // id: fp_status_toggle_dot_in_progress
    // Decisions: [SFT-93]
    it('In Progress toggle shows colored dot with --in-progress token', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('status-dot-in_progress')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
    });

    // id: fp_type_toggle_icon_code
    // Decisions: [SFT-142]
    it('Code toggle shows neutral gray TypeIcon (Terminal)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Code')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-task-code')).toBeInTheDocument();
    });

    // id: fp_type_toggle_icon_paperwork
    // Decisions: [SFT-142]
    it('Paperwork toggle shows neutral gray TypeIcon (Signature)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Paperwork')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-task-paperwork')).toBeInTheDocument();
    });
  });

  // --- DMS-46: TYPE ENUM MIGRATION (3 tests) ---

  describe('DMS-46: type enum migration', () => {
    // id: fp_type_toggle_count_10
    // Decisions: [SFT-86, SFT-24]
    it('Types section renders exactly 10 type toggle buttons per DMS-46', () => {
      render(<FilterPanel {...defaultProps} />);
      const toggleGroup = screen.getByTestId('toggle-group-types');
      const buttons = toggleGroup.querySelectorAll('button');
      expect(buttons).toHaveLength(10);
      expect(screen.getByTestId('section-count-types')).toHaveTextContent('10 of 10');
    });

    // id: fp_type_labels_from_task_type_labels
    // Decisions: [SFT-86]
    it('Type toggle labels match TASK_TYPE_LABELS capitalization', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Analysis')).toBeInTheDocument();
      expect(screen.getByText('Documentation')).toBeInTheDocument();
      expect(screen.getByText('Conference')).toBeInTheDocument();
      expect(screen.getByText('Committee')).toBeInTheDocument();
      expect(screen.getByText('Training')).toBeInTheDocument();
    });

    // id: fp_type_icon_engagement_group
    // Decisions: [SFT-142]
    it('Engagement group types (conference, meeting) show neutral gray TypeIcons', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Conference')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-task-conference')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-task-meeting')).toBeInTheDocument();
    });
  });

  // --- PROJECT TYPES SECTION (8 tests, cycle 6) ---

  describe('project types section', () => {
    // id: fp_renders_project_types_section
    // Decisions: [SFT-141]
    it('Renders Project Types section with 7 toggle buttons', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-section-categories')).toBeInTheDocument();
      expect(screen.getByText('Software')).toBeInTheDocument();
      expect(screen.getByText('Infrastructure')).toBeInTheDocument();
      expect(screen.getByText('Research')).toBeInTheDocument();
      expect(screen.getByText('Proposal')).toBeInTheDocument();
      expect(screen.getByText('Service')).toBeInTheDocument();
      expect(screen.getByText('Travel')).toBeInTheDocument();
      expect(screen.getByText('Admin')).toBeInTheDocument();
    });

    // id: fp_project_types_section_count
    // Decisions: [SFT-18, SFT-141]
    it('Project Types section header shows X/7 compact count', () => {
      const props = {
        ...defaultProps,
        filterState: {
          ...defaultFilterState,
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: false, admin: true },
        },
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByTestId('filter-section-categories')).toBeInTheDocument();
      expect(screen.getByTestId('filter-section-categories')).toHaveTextContent('6/7');
    });

    // id: fp_project_type_toggle_icon
    // Decisions: [SFT-141, SFT-142]
    it('Each project type toggle shows a neutral gray TypeIcon', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Software')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-project-software')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-project-research')).toBeInTheDocument();
      expect(screen.getByTestId('type-icon-project-admin')).toBeInTheDocument();
    });

    // id: fp_project_type_toggle_calls_onFilterToggle
    // Decisions: [SFT-121, SFT-140]
    it('Clicking a project type toggle calls onFilterToggle(categories, key)', () => {
      const onFilterToggle = vi.fn();
      render(<FilterPanel {...defaultProps} onFilterToggle={onFilterToggle} />);
      expect(screen.getByText('Research')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('filter-toggle-categories-research'));
      expect(onFilterToggle).toHaveBeenCalledWith('categories', 'research');
    });

    // id: fp_project_type_toggle_active_styling
    // Decisions: [SFT-75, SFT-86]
    it('Active project type toggle has --in-progress border, --bg-active-tint background, and data-active', () => {
      const props = {
        ...defaultProps,
        filterState: {
          ...defaultFilterState,
          categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: false, admin: true },
        },
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByText('Software')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-categories-software')).toHaveStyle({
        borderColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('filter-toggle-categories-software')).toHaveStyle({
        backgroundColor: resolveToken('--bg-active-tint'),
      });
      expect(screen.getByTestId('filter-toggle-categories-software')).toHaveAttribute('data-active', 'true');
      expect(screen.getByTestId('filter-toggle-categories-travel')).toHaveAttribute('data-active', 'false');
    });

    // id: fp_project_type_toggle_with_some_off
    // Decisions: [SFT-141, SFT-75]
    it('Project type toggles reflect filterState.categories values', () => {
      const props = {
        ...defaultProps,
        filterState: {
          ...defaultFilterState,
          categories: { software: true, infrastructure: false, research: true, proposal: true, service: true, travel: false, admin: true },
        },
      };
      render(<FilterPanel {...props} />);
      expect(screen.getByTestId('filter-section-categories')).toHaveTextContent('5/7');
      expect(screen.getByTestId('filter-toggle-categories-infrastructure')).toHaveAttribute('data-active', 'false');
      expect(screen.getByTestId('filter-toggle-categories-travel')).toHaveAttribute('data-active', 'false');
    });

    // id: fp_project_type_toggle_count_7
    // Decisions: [SFT-141]
    it('Project Types section renders exactly 7 toggle buttons', () => {
      render(<FilterPanel {...defaultProps} />);
      const toggleGroup = screen.getByTestId('toggle-group-categories');
      const buttons = toggleGroup.querySelectorAll('button');
      expect(buttons).toHaveLength(7);
      expect(screen.getByTestId('section-count-categories')).toHaveTextContent('7/7');
    });

    describe('edge cases', () => {
      // id: fp_empty_project_types_renders_no_toggles
      // Decisions: [SFT-16, SFT-141]
      it('Renders Project Types section header but no toggles when categories is empty', () => {
        const props = {
          ...defaultProps,
          filterState: {
            ...defaultFilterState,
            categories: {},
          },
          projectCategories: [],
        };
        render(<FilterPanel {...props} />);
        expect(screen.getByTestId('filter-section-categories')).toBeInTheDocument();
        expect(screen.getByText('Status')).toBeInTheDocument();
        expect(screen.queryByTestId('filter-toggle-categories-software')).not.toBeInTheDocument();
      });
    });
  });

  // --- VISUAL: CONTAINER STYLING (3 tests) ---

  describe('visual: container styling', () => {
    // id: fp_visual_panel_background
    // Decisions: [SFT-72]
    it('Filter panel container uses --bg-card background', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('filter-panel')).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
      });
    });

    // id: fp_visual_panel_border_top
    // Decisions: [SFT-72 revised]
    it('Filter panel has border-top only (flush panel per SFT-72 revised)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      const panel = screen.getByTestId('filter-panel');
      expect(panel).toHaveStyle({ borderTopColor: resolveToken('--border') });
      expect(panel).toHaveStyle({ borderTopWidth: '1px' });
    });

    // id: fp_visual_panel_no_border_radius
    // Decisions: [SFT-72 revised]
    it('Filter panel has no border-radius (flush panel per SFT-72 revised)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('filter-panel')).toHaveStyle({ borderRadius: '0px' });
    });
  });

  // --- VISUAL: TOGGLE STYLING (5 tests) ---

  describe('visual: toggle styling', () => {
    // id: fp_visual_toggle_pill_shape
    // Decisions: [SFT-65, SFT-74]
    it('Toggle buttons use 16px border-radius (pill shape)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        borderRadius: '16px',
      });
    });

    // id: fp_visual_toggle_inactive_background
    // Decisions: [SFT-74]
    it('Inactive toggle uses --bg-page background', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-done')).toHaveStyle({
        backgroundColor: resolveToken('--bg-page'),
      });
    });

    // id: fp_visual_toggle_active_border_status
    // Decisions: [SFT-75, SFT-85]
    it('Active status toggle has semantic color border', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        borderColor: resolveToken('--in-progress'),
      });
    });

    // id: fp_visual_toggle_active_border_type
    // Decisions: [SFT-75, SFT-86]
    it('Active type toggle has uniform --in-progress border (XC-03)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Conference')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-types-conference')).toHaveStyle({
        borderColor: resolveToken('--in-progress'),
      });
    });

    // id: fp_visual_toggle_active_bg_status
    // Decisions: [SFT-75, SFT-85]
    it('Active status toggle has backgroundColor at 20% alpha of per-status semantic color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        backgroundColor: 'rgba(0, 107, 167, 0.2)',
      });
    });

    // id: fp_visual_toggle_active_bg_type
    // Decisions: [SFT-75, SFT-86]
    it('Active task type toggle has backgroundColor at 20% alpha of --in-progress', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Code')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-types-code')).toHaveStyle({
        backgroundColor: resolveToken('--bg-active-tint'),
      });
    });

    // id: fp_visual_toggle_active_border_show
    // Decisions: [SFT-75, SFT-66]
    it('Active show toggle has --in-progress border at full opacity', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Critical outline')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-show-criticalPath')).toHaveStyle({
        borderColor: resolveToken('--in-progress'),
      });
    });

    // id: fp_visual_toggle_active_bg_show
    // Decisions: [SFT-66, SFT-75]
    it('Active show toggle has backgroundColor at 15% alpha of --in-progress (distinct from 20%)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Critical outline')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-show-criticalPath')).toHaveStyle({
        backgroundColor: 'rgba(0, 114, 178, 0.15)',
      });
    });

    // id: fp_visual_toggle_button_dimensions
    // Decisions: [SFT-74]
    it('Toggle button uses 4px 12px padding, 13px font-size, cursor pointer', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        padding: '4px 12px',
      });
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        fontSize: '13px',
      });
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        cursor: 'pointer',
      });
    });

    // id: fp_visual_toggle_inactive_border
    // Decisions: [SFT-74]
    it('Inactive toggle uses --border border color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-done')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
    });
  });

  // --- VISUAL: LAYOUT AND HIERARCHY (4 tests) ---

  describe('visual: layout and hierarchy', () => {
    // id: fp_visual_toggle_group_layout
    // Decisions: [SFT-84] - Toggle group uses flex wrap with 6px gap
    it('Toggle group uses flex wrap with 6px gap', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('toggle-group-status')).toHaveStyle({ display: 'flex' });
      expect(screen.getByTestId('toggle-group-status')).toHaveStyle({ gap: '6px' });
    });

    // id: fp_visual_section_label_color
    // Decisions: [SFT-77]
    it('Section labels use --text-secondary color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('section-label-status')).toHaveStyle({
        color: resolveToken('--text-secondary'),
      });
    });

    // id: fp_visual_clear_button_color
    // Decisions: [SFT-79]
    it('Clear filters button uses --text-muted color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('clear-filters-button')).toBeInTheDocument();
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        color: resolveToken('--text-muted'),
      });
    });

    // id: fp_visual_clear_button_bc04_contract
    // Decisions: [SFT-79, BC-04, BC-01] - Clear filters button has transparent background, no border, 4px radius, cursor pointer, 13px font per BC-04/SFT-79
    it('Clear filters button has transparent background, no border, 4px radius, cursor pointer, 13px font per BC-04', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('clear-filters-button')).toBeInTheDocument();
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        backgroundColor: 'transparent',
      });
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        border: 'none',
      });
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        borderRadius: '4px',
      });
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        cursor: 'pointer',
      });
      expect(screen.getByTestId('clear-filters-button')).toHaveStyle({
        fontSize: '13px',
      });
    });

    // id: fp_visual_hierarchy_active_segment
    // Decisions: [SFT-102]
    it('Active hierarchy segment uses --in-progress border tint', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        borderColor: resolveToken('--in-progress'),
      });
    });

    // id: fp_visual_hierarchy_segment_dimensions
    // Decisions: [SFT-102]
    it('Hierarchy segment buttons use 4px 10px padding, 12px font-size, cursor pointer', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        padding: '4px 10px',
      });
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        fontSize: '12px',
      });
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        cursor: 'pointer',
      });
    });

    // id: fp_visual_hierarchy_segment_border_radius
    // Decisions: [SFT-102]
    it('Hierarchy segments have joined border-radius: first 4px 0 0 4px, last 0 4px 4px 0', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-1')).toHaveStyle({
        borderRadius: '4px 0 0 4px',
      });
      expect(screen.getByTestId('hierarchy-depth-All')).toHaveStyle({
        borderRadius: '0 4px 4px 0',
      });
    });

    // id: fp_visual_hierarchy_inactive_segment_bg
    // Decisions: [SFT-102]
    it('Inactive hierarchy segment has --bg-page background', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-1')).toHaveStyle({
        backgroundColor: resolveToken('--bg-page'),
      });
    });

    // id: fp_visual_hierarchy_active_segment_bg
    // Decisions: [SFT-102]
    it('Active hierarchy segment has --bg-active-tint background', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        backgroundColor: resolveToken('--bg-active-tint'),
      });
    });

    // id: fp_visual_hierarchy_segment_text_color
    // Decisions: [SFT-102]
    it('Hierarchy segment buttons use --text-primary color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-2')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // id: fp_hierarchy_section_collapse
    // Decisions: [SFT-17, SFT-145]
    it('Clicking hierarchy section header collapses the depth selector', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Hierarchy')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('section-header-hierarchy'));
      expect(screen.queryByTestId('hierarchy-depth-selector')).not.toBeInTheDocument();
    });

    // id: fp_hierarchy_section_count
    // Decisions: [SFT-145, SFT-18]
    it('Hierarchy section count shows selected depth value', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-count-hierarchy')).toBeInTheDocument();
      expect(screen.getByTestId('section-count-hierarchy')).toHaveTextContent('2');
    });
  });

  // --- VISUAL: SECTION SEPARATORS AND ELEMENTS (3 tests) ---

  describe('visual: section separators and elements', () => {
    // id: fp_visual_section_separator
    // Decisions: [SFT-104]
    it('Sections separated by --border bottom border', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('filter-section-status')).toHaveStyle({
        borderBottomColor: resolveToken('--border'),
      });
    });

    // id: fp_visual_section_count_color
    // Decisions: [SFT-104]
    it('Section count text uses --text-muted color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('section-count-status')).toHaveStyle({
        color: resolveToken('--text-muted'),
      });
    });

    // id: fp_visual_section_chevron_color
    // Decisions: [SFT-92]
    it('Section chevron uses --text-muted color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-status')).toHaveStyle({
        color: resolveToken('--text-muted'),
      });
    });

    // id: fp_visual_section_chevron_font_size
    // Decisions: [SFT-92]
    it('Section chevron uses 10px font-size per SFT-92', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('section-chevron-status')).toHaveStyle({
        fontSize: '10px',
      });
    });
  });

  // --- VISUAL: REMEDIATION ADDITIONS (3 tests) ---
  // fp_visual_future_badge_styling removed — SFT-61 descoped cycle 3

  describe('visual: remediation additions', () => {
    // id: fp_visual_status_dot_dimensions
    // Decisions: [SFT-93]
    it('Status toggle dot is 8px circle with border-radius 50%', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('status-dot-in_progress')).toHaveStyle({ width: '8px' });
      expect(screen.getByTestId('status-dot-in_progress')).toHaveStyle({ height: '8px' });
      expect(screen.getByTestId('status-dot-in_progress')).toHaveStyle({ borderRadius: '50%' });
    });

    // id: fp_visual_status_dot_opacity_active
    // Decisions: [SFT-134]
    it('Active status toggle dot has opacity 1', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('status-dot-in_progress')).toHaveStyle({ opacity: '1' });
    });

    // id: fp_visual_status_dot_opacity_inactive
    // Decisions: [SFT-134]
    it('Inactive status toggle dot has opacity 0.5', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByTestId('status-dot-done')).toHaveStyle({ opacity: '0.5' });
    });

    // id: fp_visual_toggle_inactive_text_color
    // Decisions: [SFT-130, SFT-74]
    it('Inactive toggle button uses --text-secondary text color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-done')).toHaveStyle({
        color: resolveToken('--text-secondary'),
      });
    });

    // id: fp_visual_toggle_active_text_color
    // Decisions: [SFT-75, SFT-130] - Active toggle button uses --text-primary text color
    it('Active toggle button uses --text-primary text color', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('In Progress')).toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-in_progress')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // id: fp_visual_panel_padding
    // Decisions: [SFT-72]
    it('Filter panel container uses 12px padding per SFT-72', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByTestId('filter-panel')).toHaveStyle({ padding: '12px 16px' });
    });
  });

  // --- VISUAL: TYPOGRAPHY AND SPACING FIXES (5 tests) ---

  describe('visual: typography and spacing fixes', () => {
    // id: fp_visual_section_label_typography
    // Decisions: [SFT-77] - Section labels are uppercase, bold, 12px per SFT-77
    it('Section labels are uppercase, bold, 12px per SFT-77', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-label-status')).toBeInTheDocument();
      expect(screen.getByTestId('section-label-status')).toHaveStyle({ fontSize: '12px' });
      expect(screen.getByTestId('section-label-status')).toHaveStyle({ fontWeight: '600' });
      expect(screen.getByTestId('section-label-status')).toHaveStyle({ textTransform: 'uppercase' });
    });

    // id: fp_visual_section_header_layout
    // Decisions: [SFT-104] - Section header row has space-between layout and 8px vertical padding per SFT-104
    it('Section header row has space-between layout and 8px vertical padding per SFT-104', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-header-status')).toBeInTheDocument();
      expect(screen.getByTestId('section-header-status')).toHaveStyle({ justifyContent: 'space-between' });
      expect(screen.getByTestId('section-header-status')).toHaveStyle({ padding: '8px 0' });
    });

    // id: fp_visual_section_content_spacing
    // Decisions: [SFT-104] - Section content area has 8px padding and 12px bottom margin per SFT-104
    it('Section content area has 8px padding and 12px bottom margin per SFT-104', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-content-status')).toBeInTheDocument();
      expect(screen.getByTestId('section-content-status')).toHaveStyle({ padding: '8px 0' });
      expect(screen.getByTestId('section-content-status')).toHaveStyle({ marginBottom: '12px' });
    });

    // id: fp_visual_section_count_font_size
    // Decisions: [SFT-104] - Section count label uses 11px font size per SFT-104
    it('Section count label uses 11px font size per SFT-104', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('section-count-status')).toBeInTheDocument();
      expect(screen.getByTestId('section-count-status')).toHaveStyle({ fontSize: '11px' });
    });

    // id: fp_visual_panel_flush_no_gap
    // Decisions: [SFT-72] - Filter panel container has 8px top margin per SFT-72
    it('Filter panel has no top margin (flush with toolbar per SFT-72 revised)', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-panel')).toBeInTheDocument();
      expect(screen.getByTestId('filter-panel')).toHaveStyle({ marginTop: '0px' });
    });
  });

  // --- BC TOKEN COMPLIANCE (1 test) ---

  describe('bc token compliance', () => {
    // id: bc_broken_filter_panel_hierarchy_buttons_have_bg
    // Decisions: [BC-08, BC-03, SFT-102] - FilterPanel hierarchy buttons have explicit backgroundColor per BC-08/SFT-102
    it('FilterPanel hierarchy buttons have explicit backgroundColor per BC-08', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-panel')).toBeInTheDocument();
      expect(screen.getByTestId('hierarchy-depth-1')).toHaveStyle({
        backgroundColor: resolveToken('--bg-page'),
      });
      expect(screen.getByTestId('hierarchy-depth-1')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });
  });

  // T3: the Gantt draws no cancelled task, so its status filter has no cancelled chip.
  describe('hidden statuses', () => {
    it('offers no chip for a hidden status and leaves it out of the count', () => {
      render(<FilterPanel {...defaultProps} hiddenStatuses={['cancelled']} />);
      expect(screen.queryByTestId('filter-toggle-status-cancelled')).not.toBeInTheDocument();
      expect(screen.getByTestId('filter-toggle-status-done')).toBeInTheDocument();
      expect(screen.getByTestId('filter-section-status')).toHaveTextContent('2 of 3');
    });

    it('offers every status when none is hidden', () => {
      render(<FilterPanel {...defaultProps} />);
      expect(screen.getByTestId('filter-toggle-status-cancelled')).toBeInTheDocument();
    });
  });
});
