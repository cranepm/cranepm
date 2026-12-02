import React, { useState } from 'react';
import {
  bgCard,
  bgPage,
  border,
  textPrimary,
  textSecondary,
  textMuted,
  inProgress,
  bgActiveTint,
  statusColors,
} from '../../tokens';
import { ALL_TASK_TYPES, ALL_PROJECT_TYPES, taskTypeLabel, projectCategoryLabel } from '../../typeConfig';
import TypeIcon from '../TypeIcon';
import { STATUS_LABELS } from '../../utils/statusLabels';

export interface FilterState {
  status: Record<string, boolean>;
  show: Record<string, boolean>;
  taskTypes: Record<string, boolean>;
  categories: Record<string, boolean>;
}

export interface FilterPanelProps {
  filterPanelOpen: boolean;
  filterState: FilterState;
  onFilterToggle: (section: keyof FilterState, key: string) => void;
  onClearFilters: () => void;
  hierarchyDepthCap: number | string;
  onHierarchyDepthCapChange: (value: number | string) => void;
  readyFilter: boolean;
  onReadyFilterChange: (value: boolean) => void;
  /** Task types present in the data file; chips are built from these (task type is an open string). */
  taskTypes: string[];
  /** Project categories present in the data file (an open string). */
  projectCategories: string[];
  /** Statuses with no chip in the current view: the Gantt draws no cancelled task. */
  hiddenStatuses?: readonly string[];
}

/**
 * The chips for an open-string filter: the values present in the file, those the
 * frontend knows first in their configured order, then the others alphabetically.
 */
export function chipValues(present: readonly string[], known: readonly string[]): string[] {
  const unique = new Set(present);
  const knownPresent = known.filter((v) => unique.has(v));
  const unknown = [...unique].filter((v) => !known.includes(v)).sort();
  return [...knownPresent, ...unknown];
}

// The critical toggle outlines critical bars; arrows and cards always show critical.
const SHOW_LABELS: Record<string, string> = {
  criticalPath: 'Critical outline',
  today: 'Today',
  slack: 'Slack',
};

const HIERARCHY_OPTIONS: (number | string)[] = [1, 2, 3, 'All'];

function hexToRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function getActiveCount(record: Record<string, boolean>): { active: number; total: number } {
  const entries = Object.values(record);
  return {
    active: entries.filter(Boolean).length,
    total: entries.length,
  };
}

interface FilterSectionProps {
  id: string;
  label: string;
  count: { active: number; total: number };
  countFormat?: 'verbose' | 'compact';
  countDisplay?: string;
  headerExtra?: React.ReactNode;
  children: React.ReactNode;
}

function FilterSection({ id, label, count, countFormat = 'verbose', countDisplay, headerExtra, children }: FilterSectionProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div
      data-testid={`filter-section-${id}`}
      style={{
        borderBottomWidth: '1px',
        borderBottomStyle: 'solid',
        borderBottomColor: border,
      }}
    >
      <div
        data-testid={`section-header-${id}`}
        role="button"
        tabIndex={0}
        onClick={() => setCollapsed((prev) => !prev)}
        style={{ display: 'flex', alignItems: 'center', cursor: 'pointer', justifyContent: 'space-between', padding: '8px 0' }}
      >
        <span
          data-testid={`section-chevron-${id}`}
          style={{ color: textMuted, marginRight: '6px', fontSize: '10px' }}
        >
          {collapsed ? '\u25B6' : '\u25BC'}
        </span>
        <span
          data-testid={`section-label-${id}`}
          style={{ color: textSecondary, fontSize: '12px', fontWeight: '600', textTransform: 'uppercase' }}
        >
          {label}
        </span>
        {headerExtra}
        <span
          data-testid={`section-count-${id}`}
          style={{ color: textMuted, marginLeft: 'auto', fontSize: '11px' }}
        >
          {countDisplay ?? (countFormat === 'compact' ? `${count.active}/${count.total}` : `${count.active} of ${count.total}`)}
        </span>
      </div>
      {!collapsed && (
        <div data-testid={`section-content-${id}`} style={{ padding: '8px 0', marginBottom: '12px' }}>
          {children}
        </div>
      )}
    </div>
  );
}

// A chip's test id names its section's DOM id, which for task types stays 'types'.
const SECTION_TEST_ID: Record<keyof FilterState, string> = {
  status: 'status',
  show: 'show',
  taskTypes: 'types',
  categories: 'categories',
};

interface ToggleButtonProps {
  section: keyof FilterState;
  filterKey: string;
  label: string;
  active: boolean;
  dotColor?: string;
  dotTestId?: string;
  icon?: React.ReactNode;
  semanticColor?: string;
  onToggle: (section: keyof FilterState, key: string) => void;
}

function ToggleButton({
  section,
  filterKey,
  label,
  active,
  dotColor,
  dotTestId,
  icon,
  semanticColor,
  onToggle,
}: ToggleButtonProps) {
  const activeBorderColor = semanticColor || border;
  const activeBg = section === 'show'
    ? 'rgba(0, 114, 178, 0.15)'
    : section === 'status' && semanticColor
      ? hexToRgba(semanticColor, 0.2)
      : bgActiveTint;
  return (
    <button
      data-testid={`filter-toggle-${SECTION_TEST_ID[section]}-${filterKey}`}
      data-active={active ? 'true' : 'false'}
      onClick={() => onToggle(section, filterKey)}
      style={{
        borderRadius: '16px',
        backgroundColor: active ? activeBg : bgPage,
        borderColor: active ? activeBorderColor : border,
        borderWidth: '1px',
        borderStyle: 'solid',
        cursor: 'pointer',
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        color: active ? textPrimary : textSecondary,
        fontSize: '13px',
        padding: '4px 12px',
      }}
    >
      {dotColor && dotTestId && (
        <span
          data-testid={dotTestId}
          style={{
            backgroundColor: dotColor,
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            display: 'inline-block',
            opacity: active ? 1 : 0.5,
          }}
        />
      )}
      {icon}
      {label}
    </button>
  );
}

export default function FilterPanel({
  filterPanelOpen,
  filterState,
  onFilterToggle,
  onClearFilters,
  hierarchyDepthCap,
  onHierarchyDepthCapChange,
  readyFilter,
  onReadyFilterChange,
  taskTypes,
  projectCategories,
  hiddenStatuses = [],
}: FilterPanelProps) {
  if (!filterPanelOpen) {
    return null;
  }

  // A value without an entry in the filter state is shown (only an explicit false hides it).
  const typeChips = chipValues(taskTypes, ALL_TASK_TYPES).map((key) => [key, filterState.taskTypes[key] !== false] as const);
  const categoryChips = chipValues(projectCategories, ALL_PROJECT_TYPES).map((key) => [key, filterState.categories[key] !== false] as const);

  const statusEntries = Object.entries(filterState.status).filter(([key]) => !hiddenStatuses.includes(key));
  const statusCount = getActiveCount(Object.fromEntries(statusEntries));
  const showCount = getActiveCount(filterState.show);
  const typesCount = getActiveCount(Object.fromEntries(typeChips));
  const categoriesCount = getActiveCount(Object.fromEntries(categoryChips));

  return (
    <div
      data-testid="filter-panel"
      style={{
        backgroundColor: bgCard,
        borderTop: `1px solid ${border}`,
        borderLeft: 'none',
        borderRight: 'none',
        borderBottom: 'none',
        borderRadius: '0px',
        padding: '12px 16px',
        marginTop: '0px',
      }}
    >
      <FilterSection
        id="status"
        label="Status"
        count={statusCount}
        headerExtra={
          <button
            data-testid="filter-toggle-ready"
            data-active={readyFilter ? 'true' : 'false'}
            onClick={(e) => { e.stopPropagation(); onReadyFilterChange(!readyFilter); }}
            style={{
              borderRadius: '16px',
              backgroundColor: readyFilter ? bgActiveTint : bgPage,
              borderColor: readyFilter ? inProgress : border,
              borderWidth: '1px',
              borderStyle: 'solid',
              cursor: 'pointer',
              color: readyFilter ? textPrimary : textSecondary,
              display: 'inline-flex',
              alignItems: 'center',
              marginLeft: '8px',
              fontSize: '12px',
              padding: '2px 10px',
            }}
          >
            Ready
          </button>
        }
      >
        <div
          data-testid="toggle-group-status"
          style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}
        >
          {statusEntries.map(([key, active]) => (
            <ToggleButton
              key={key}
              section="status"
              filterKey={key}
              label={STATUS_LABELS[key]!}
              active={active}
              dotColor={statusColors[key]}
              dotTestId={`status-dot-${key}`}
              semanticColor={statusColors[key]}
              onToggle={onFilterToggle}
            />
          ))}
        </div>
      </FilterSection>

      <FilterSection id="types" label="Task Types" count={typesCount}>
        <div
          data-testid="toggle-group-types"
          style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}
        >
          {typeChips.map(([key, active]) => (
            <ToggleButton
              key={key}
              section="taskTypes"
              filterKey={key}
              label={taskTypeLabel(key)}
              active={active}
              icon={<span data-testid={`type-icon-task-${key}`}><TypeIcon domain="task" type={key} size={13} /></span>}
              semanticColor={inProgress}
              onToggle={onFilterToggle}
            />
          ))}
        </div>
      </FilterSection>

      <FilterSection id="categories" label="Project Categories" count={categoriesCount} countFormat="compact">
        <div
          data-testid="toggle-group-categories"
          style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}
        >
          {categoryChips.map(([key, active]) => (
            <ToggleButton
              key={key}
              section="categories"
              filterKey={key}
              label={projectCategoryLabel(key)}
              active={active}
              icon={<span data-testid={`type-icon-project-${key}`}><TypeIcon domain="project" type={key} size={13} /></span>}
              semanticColor={inProgress}
              onToggle={onFilterToggle}
            />
          ))}
        </div>
      </FilterSection>

      <FilterSection id="show" label="Show" count={showCount}>
        <div
          data-testid="toggle-group-show"
          style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}
        >
          {Object.entries(filterState.show).map(([key, active]) => (
            <ToggleButton
              key={key}
              section="show"
              filterKey={key}
              label={SHOW_LABELS[key]!}
              active={active}
              semanticColor={inProgress}
              onToggle={onFilterToggle}
            />
          ))}
        </div>
      </FilterSection>

      <FilterSection
        id="hierarchy"
        label="Hierarchy"
        count={{ active: 0, total: 0 }}
        countDisplay={String(hierarchyDepthCap)}
      >
        <div data-testid="hierarchy-depth-selector" style={{ display: 'flex', gap: '4px' }}>
          {HIERARCHY_OPTIONS.map((option, idx) => {
            const isActive =
              String(hierarchyDepthCap) === String(option);
            const isFirst = idx === 0;
            const isLast = idx === HIERARCHY_OPTIONS.length - 1;
            return (
              <button
                key={String(option)}
                data-testid={`hierarchy-depth-${option}`}
                data-active={isActive ? 'true' : 'false'}
                onClick={() => onHierarchyDepthCapChange(option)}
                style={{
                  borderColor: isActive ? inProgress : border,
                  borderWidth: '1px',
                  borderStyle: 'solid',
                  cursor: 'pointer',
                  backgroundColor: isActive ? bgActiveTint : bgPage,
                  color: textPrimary,
                  fontSize: '12px',
                  padding: '4px 10px',
                  borderRadius: isFirst ? '4px 0 0 4px' : isLast ? '0 4px 4px 0' : '0',
                }}
              >
                {option}
              </button>
            );
          })}
        </div>
      </FilterSection>

      <button
        data-testid="clear-filters-button"
        onClick={onClearFilters}
        style={{
          color: textMuted,
          cursor: 'pointer',
          backgroundColor: 'transparent',
          border: 'none',
          borderRadius: '4px',
          fontSize: '13px',
        }}
      >
        Clear Filters
      </button>
    </div>
  );
}
