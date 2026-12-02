import { useState } from 'react';
import {
  border,
  bgCard,
  textSecondary,
} from '../tokens';
import { DEFAULT_FILTER_STATE } from '../context/DashboardContext';
import { DatePicker, SearchBar, ProjectSelector, ShortcutsButton, FilterPanel, FilterButton, SFTZoomControls } from './sft';
import type { FilterState } from './sft/FilterPanel';

/** The Today button's label and test id: beside the date picker, it sets the focus date to today. */
export const TODAY_BUTTON_LABEL = 'Today';
export const TODAY_BUTTON_TEST_ID = 'sft-today-button';

interface SearchOptions {
  caseSensitive: boolean;
}

export interface SharedFilterToolbarProps {
  projects: { id: string; name: string }[];
  selectedProjectIds: string[];
  onProjectChange: (ids: string[]) => void;
  zoomLevel: string;
  onZoomChange: (level: string) => void;
  zoomLevels?: string[];
  currentDate: string;
  onDateChange: (date: string) => void;
  filterState: FilterState;
  onFilterChange: (state: FilterState) => void;
  filterBadgeCount: number;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  searchOptions: SearchOptions;
  onSearchOptionsChange: (options: SearchOptions) => void;
  onShowShortcuts: () => void;
  hierarchyDepthCap?: number | string;
  onHierarchyDepthCapChange?: (value: number | string) => void;
  readyFilter?: boolean;
  onReadyFilterChange?: (value: boolean) => void;
  /** Task types and project categories present in the data file, for the filter chips. */
  taskTypes: string[];
  projectCategories: string[];
  /** "Today" for the date picker: the data date in New York, as yyyy-MM-dd. */
  today: string;
  /** Statuses the active view does not show, so the filter offers no chip for them. */
  hiddenStatuses?: readonly string[];
  /** Zoom and the date picker act only on the Gantt; other tabs hide them. */
  showTimeControls?: boolean;
}

// The filter defaults have one home, the dashboard context.
const DEFAULT_STATUS = DEFAULT_FILTER_STATE.status;
const DEFAULT_SHOW = DEFAULT_FILTER_STATE.show;
const DEFAULT_TASK_TYPES = DEFAULT_FILTER_STATE.taskTypes;
const DEFAULT_CATEGORIES = DEFAULT_FILTER_STATE.categories;

export default function SharedFilterToolbar(props: SharedFilterToolbarProps) {
  const {
    projects,
    selectedProjectIds,
    onProjectChange,
    zoomLevel,
    onZoomChange,
    currentDate,
    onDateChange,
    filterState,
    onFilterChange,
    filterBadgeCount,
    searchQuery,
    onSearchChange,
    searchOptions,
    onSearchOptionsChange,
    onShowShortcuts,
    hierarchyDepthCap = '',
    onHierarchyDepthCapChange,
    readyFilter = false,
    onReadyFilterChange,
    taskTypes,
    projectCategories,
    hiddenStatuses,
    today,
    showTimeControls = true,
  } = props;

  const [filterPanelOpen, setFilterPanelOpen] = useState(false);

  // Turning off the last chip of status, task types or categories restores that section's defaults.
  const handleFilterToggle = (section: keyof FilterState, key: string) => {
    const newSection = { ...filterState[section], [key]: !filterState[section][key] };

    if (section === 'status') {
      if (!Object.values(newSection).some(Boolean)) {
        onFilterChange({ ...filterState, status: { ...DEFAULT_STATUS } });
        return;
      }
    }
    if (section === 'taskTypes') {
      if (!Object.values(newSection).some(Boolean)) {
        onFilterChange({ ...filterState, taskTypes: { ...DEFAULT_TASK_TYPES } });
        return;
      }
    }
    if (section === 'categories') {
      if (!Object.values(newSection).some(Boolean)) {
        onFilterChange({ ...filterState, categories: { ...DEFAULT_CATEGORIES } });
        return;
      }
    }

    onFilterChange({ ...filterState, [section]: newSection });
  };

  const handleClearFilters = () => {
    onFilterChange({
      status: { ...DEFAULT_STATUS },
      show: { ...DEFAULT_SHOW },
      taskTypes: { ...DEFAULT_TASK_TYPES },
      categories: { ...DEFAULT_CATEGORIES },
    });
    onReadyFilterChange?.(false);
    // '' is no level chosen: the rows stay as they are.
    onHierarchyDepthCapChange?.('');
    onSearchChange('');
    onProjectChange([]);
  };

  return (
    <div
      data-testid="shared-filter-toolbar"
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        flexWrap: 'wrap',
        backgroundColor: bgCard,
        borderBottomWidth: '1px',
        borderBottomStyle: 'solid',
        borderBottomColor: border,
        padding: '10px 16px',
      }}
    >
      <div data-testid="sft-project-selector">
        <ProjectSelector
          projects={projects}
          selectedProjectIds={selectedProjectIds}
          onProjectChange={onProjectChange}
        />
      </div>

      {/* Right after the project selector on every tab, so it keeps its place when the Gantt
          adds its time controls. */}
      <FilterButton
        filterBadgeCount={filterBadgeCount}
        filterPanelOpen={filterPanelOpen}
        onToggle={() => setFilterPanelOpen(!filterPanelOpen)}
      />

      {showTimeControls && (
        <>
          <div data-testid="sft-separator" style={{ width: '1px', height: '24px', backgroundColor: border }} />

          <SFTZoomControls zoomLevel={zoomLevel} onZoomChange={onZoomChange} />

          <div data-testid="sft-time-window" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <DatePicker currentDate={currentDate} onDateChange={onDateChange} today={today} zoomLevel={zoomLevel} />
            {/* One click back to today, as the picker's own Today does: the focus date is set and the
                view scrolls to it, even when the date is already today and the view scrolled away.
                Styled as the picker's step buttons. */}
            <button
              type="button"
              data-testid={TODAY_BUTTON_TEST_ID}
              title="Back to today"
              onClick={() => onDateChange(today)}
              style={{
                borderRadius: '4px',
                backgroundColor: bgCard,
                color: textSecondary,
                borderColor: border,
                borderStyle: 'solid',
                borderWidth: '1px',
                cursor: 'pointer',
              }}
            >
              {TODAY_BUTTON_LABEL}
            </button>
          </div>
        </>
      )}

      <div data-testid="sft-spacer" style={{ flex: 1 }} />

      <div data-testid="sft-search-input" style={{ flexGrow: 1 }}>
        <SearchBar
          searchQuery={searchQuery}
          onSearchChange={onSearchChange}
          caseSensitive={searchOptions.caseSensitive}
          onCaseSensitiveChange={(v) => onSearchOptionsChange({ caseSensitive: v })}
        />
      </div>

      <ShortcutsButton onShowShortcuts={onShowShortcuts} />

      {filterPanelOpen && (
      <div data-testid="sft-filter-panel" style={{ width: '100%' }}>
        <FilterPanel
          filterPanelOpen={filterPanelOpen}
          filterState={filterState}
          onFilterToggle={handleFilterToggle}
          onClearFilters={handleClearFilters}
          hierarchyDepthCap={hierarchyDepthCap}
          onHierarchyDepthCapChange={onHierarchyDepthCapChange || (() => {})}
          readyFilter={readyFilter}
          onReadyFilterChange={onReadyFilterChange || (() => {})}
          taskTypes={taskTypes}
          projectCategories={projectCategories}
          hiddenStatuses={hiddenStatuses}
        />
      </div>
      )}
    </div>
  );
}
