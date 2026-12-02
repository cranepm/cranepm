import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import type { FilterState } from '../components/sft/FilterPanel';
import { matchesSearch } from '../utils/searchUtils';
import { ALL_TASK_TYPES, ALL_PROJECT_TYPES } from '../typeConfig';
import type {
  DashboardData,
  Project,
  Task,
  Dependency,
  Deadline,
  Segment,
  FixedBlock,
  AvailabilityInterval,
  Instant,
} from '../generated/dashboard-types';

// The contract's types are generated from contract/dashboard-data.schema.json
// and re-exported here, so views import them from one place.
export type { DashboardData, Project, Task, Dependency, Deadline, Segment, FixedBlock, AvailabilityInterval, Instant };

// Names for the contract's enumerations, taken from the generated types.
export type TaskStatus = Task['status'];
export type Owner = Task['owner'];
export type DeadlineKind = Deadline['kind'];

// The four task statuses in display order.
export const TASK_STATUSES: readonly TaskStatus[] = ['in_progress', 'not_started', 'done', 'cancelled'];

// --- Frontend display types (not part of the contract) ---

export interface SearchOptions {
  caseSensitive: boolean;
}

export type TabId = 'projects' | 'gantt' | 'tasks' | 'today' | 'calendar';

export type { FilterState } from '../components/sft/FilterPanel';

export const DEFAULT_FILTER_STATE: FilterState = {
  status: { in_progress: true, not_started: true, done: false, cancelled: false },
  // The Show toggles that act: the critical bar outline, the today marker, the slack bar.
  show: { criticalPath: true, today: true, slack: false },
  taskTypes: Object.fromEntries(ALL_TASK_TYPES.map(t => [t, true])),
  categories: Object.fromEntries(ALL_PROJECT_TYPES.map(t => [t, true])),
};

export interface DashboardContextValue {
  dataDate: Instant;
  /** The human role's display name, from the data file. */
  humanName: string;
  tasks: Task[];
  projects: Project[];
  /** The ids of the tasks working on the data date's day, in start order. */
  today: string[];
  /** The schedule's span, the stretch the calendar view hatches within. */
  scheduleSpan: DashboardData['scheduleSpan'];
  /** Fixed-block occurrences over the schedule's span, for the calendar view. */
  fixedBlocks: FixedBlock[];
  /** Each role's working intervals over the same span, for the calendar view's shading. */
  availability: AvailabilityInterval[];
  /** The baseline slipped compares against; null when none is saved. */
  baseline: DashboardData['baseline'];
  getTaskById: (id: string | null) => Task | null;
  getProjectById: (id: string | null) => Project | null;
  getChildren: (slug: string) => Task[];
  isSummary: (slug: string) => boolean;
  /** Tasks whose dependencies name this task as predecessor (display: arrows, task detail). */
  getSuccessors: (slug: string) => Task[];
  searchQuery: string;
  searchOptions: SearchOptions;
  setSearchQuery: (query: string) => void;
  setSearchOptions: (options: SearchOptions) => void;
  expandedTaskSlugs: Set<string>;
  toggleTaskExpanded: (slug: string) => void;
  setExpandedTaskSlugs: (slugs: Set<string>) => void;
  selectedTaskSlug: string | null;
  selectTask: (slug: string | null) => void;
  // Filter state
  filterState: FilterState;
  setFilterState: (state: FilterState) => void;
  selectedProjectIds: string[];
  setSelectedProjectIds: (ids: string[]) => void;
  readyFilter: boolean;
  setReadyFilter: (value: boolean) => void;
  zoomLevel: string;
  setZoomLevel: (level: string) => void;
  hierarchyDepthCap: number | string;
  setHierarchyDepthCap: (value: number | string) => void;
  activeTab: TabId;
  setActiveTab: (tab: TabId) => void;
  // Computed from filter state
  filteredTasks: Task[];
  filterBadgeCount: number;
}

const DashboardContext = createContext<DashboardContextValue | undefined>(undefined);

export function useDashboardContext(): DashboardContextValue {
  const ctx = useContext(DashboardContext);
  if (ctx === undefined) {
    throw new Error('useDashboardContext must be used within DashboardProvider');
  }
  return ctx;
}

interface DashboardProviderProps {
  data: DashboardData;
  children: React.ReactNode;
  selectTask?: (taskId: string | null) => void;
  initialZoomLevel?: string;
}

export function DashboardProvider({ data, children, selectTask: selectTaskOverride, initialZoomLevel }: DashboardProviderProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchOptions, setSearchOptions] = useState<SearchOptions>({ caseSensitive: false });
  // A project holding sub-projects starts open, so the Gantt opens on the project tree; every other row starts closed.
  const [expandedTaskSlugs, setExpandedTaskSlugs] = useState<Set<string>>(() => {
    const ids = new Set(data.projects.map(p => p.id));
    return new Set(data.projects.flatMap(p => (p.parent !== null && ids.has(p.parent) ? [p.parent] : [])));
  });
  const [selectedTaskSlug, setSelectedTaskSlug] = useState<string | null>(null);

  // Filter state
  const [filterState, setFilterState] = useState<FilterState>(DEFAULT_FILTER_STATE);
  const [selectedProjectIds, setSelectedProjectIds] = useState<string[]>([]);
  const [readyFilter, setReadyFilter] = useState(false);
  const [zoomLevel, setZoomLevel] = useState(initialZoomLevel ?? 'Month');
  // The hierarchy selector's last chosen level ('' until one is chosen). Choosing a
  // level sets the expanded rows (chooseHierarchyLevel below); it hides no row.
  const [hierarchyDepthCap, setHierarchyLevel] = useState<number | string>('');
  const [activeTab, setActiveTab] = useState<TabId>('projects');

  const { dataDate, humanName, tasks, projects, today, scheduleSpan, fixedBlocks, availability, baseline } = data;

  const { taskMap, projectMap, childrenMap, successorMap } = useMemo(() => {
    const tMap = new Map<string, Task>();
    for (const t of tasks) {
      tMap.set(t.id, t);
    }

    const pMap = new Map<string, Project>();
    for (const p of projects) {
      pMap.set(p.id, p);
    }

    const cMap = new Map<string, Task[]>();
    for (const t of tasks) {
      if (t.parent !== null) {
        const siblings = cMap.get(t.parent);
        if (siblings) {
          siblings.push(t);
        } else {
          cMap.set(t.parent, [t]);
        }
      }
    }

    // Successors are derived from dependencies, never stored.
    const sMap = new Map<string, Task[]>();
    for (const t of tasks) {
      for (const dep of t.dependencies) {
        const successors = sMap.get(dep.predecessor);
        if (successors) {
          successors.push(t);
        } else {
          sMap.set(dep.predecessor, [t]);
        }
      }
    }

    return { taskMap: tMap, projectMap: pMap, childrenMap: cMap, successorMap: sMap };
  }, [tasks, projects]);

  const filteredTasks = useMemo(() => {
    return tasks.filter((t: Task) => {
      if (filterState.status[t.status] === false) return false;
      if (t.type !== null && filterState.taskTypes[t.type] === false) return false;
      // The category filter applies on every tab, through the task's project.
      const category = projectMap.get(t.project)?.category;
      if (category !== undefined && filterState.categories[category] === false) return false;
      if (selectedProjectIds.length > 0 && !selectedProjectIds.includes(t.project)) return false;
      if (readyFilter && !t.ready) return false;
      if (searchQuery && !matchesSearch(t, searchQuery, { caseSensitive: searchOptions.caseSensitive })) return false;
      return true;
    });
  }, [tasks, projectMap, filterState, selectedProjectIds, readyFilter, searchQuery, searchOptions]);

  const filterBadgeCount = useMemo(() => {
    const countDiffs = (current: Record<string, boolean>, defaults: Record<string, boolean>) =>
      Object.entries(current).filter(([k, v]) => v !== defaults[k]).length;
    return (
      countDiffs(filterState.status, DEFAULT_FILTER_STATE.status) +
      countDiffs(filterState.show, DEFAULT_FILTER_STATE.show) +
      countDiffs(filterState.taskTypes, DEFAULT_FILTER_STATE.taskTypes) +
      countDiffs(filterState.categories, DEFAULT_FILTER_STATE.categories)
    );
  }, [filterState]);

  // Choosing level N opens every project row and every summary task above level N
  // (a top-level task is level 1, its children level 2), and closes deeper summaries;
  // 'All' opens every row; '' (no level chosen, as after Clear Filters) changes nothing.
  // Afterwards the chevrons and the keyboard toggle rows one at a time.
  const chooseHierarchyLevel = useCallback((value: number | string) => {
    setHierarchyLevel(value);
    if (value === '') return;
    const all = value === 'All';
    const level = typeof value === 'number' ? value : Number(value);
    if (!all && !(level >= 1)) return;
    const levelOf = (task: Task): number => {
      let depth = 1;
      let current = task;
      while (current.parent !== null) {
        const parent = taskMap.get(current.parent);
        if (!parent) break;
        depth++;
        current = parent;
      }
      return depth;
    };
    const next = new Set<string>(projects.map(p => p.id));
    for (const task of tasks) {
      const isSummaryRow = (childrenMap.get(task.id)?.length ?? 0) > 0;
      if (isSummaryRow && (all || levelOf(task) < level)) next.add(task.id);
    }
    setExpandedTaskSlugs(next);
  }, [projects, tasks, taskMap, childrenMap]);

  const value = useMemo<DashboardContextValue>(() => {
    const getTaskById = (id: string | null): Task | null => {
      if (id === null) return null;
      return taskMap.get(id) ?? null;
    };

    const getProjectById = (id: string | null): Project | null => {
      if (id === null) return null;
      return projectMap.get(id) ?? null;
    };

    const getChildren = (slug: string): Task[] => {
      return childrenMap.get(slug) ?? [];
    };

    const isSummary = (slug: string): boolean => {
      const children = childrenMap.get(slug);
      return children !== undefined && children.length > 0;
    };

    const getSuccessors = (slug: string): Task[] => {
      return successorMap.get(slug) ?? [];
    };

    return {
      dataDate,
      humanName,
      tasks,
      projects,
      today,
      scheduleSpan,
      fixedBlocks,
      availability,
      baseline,
      getTaskById,
      getProjectById,
      getChildren,
      isSummary,
      getSuccessors,
      searchQuery,
      searchOptions,
      setSearchQuery,
      setSearchOptions,
      expandedTaskSlugs,
      toggleTaskExpanded: (slug: string) => {
        setExpandedTaskSlugs((prev: Set<string>) => {
          const next = new Set(prev);
          if (next.has(slug)) {
            next.delete(slug);
          } else {
            next.add(slug);
          }
          return next;
        });
      },
      setExpandedTaskSlugs,
      selectedTaskSlug,
      selectTask: selectTaskOverride ?? setSelectedTaskSlug,
      // Filter state
      filterState,
      setFilterState,
      selectedProjectIds,
      setSelectedProjectIds,
      readyFilter,
      setReadyFilter,
      zoomLevel,
      setZoomLevel,
      hierarchyDepthCap,
      setHierarchyDepthCap: chooseHierarchyLevel,
      activeTab,
      setActiveTab,
      // Computed
      filteredTasks,
      filterBadgeCount,
    };
  }, [dataDate, humanName, tasks, projects, today, scheduleSpan, fixedBlocks, availability, baseline, taskMap, projectMap, childrenMap, successorMap, searchQuery, searchOptions, expandedTaskSlugs, selectedTaskSlug, setSearchQuery, setSearchOptions, setExpandedTaskSlugs, setSelectedTaskSlug, selectTaskOverride, filterState, selectedProjectIds, readyFilter, zoomLevel, hierarchyDepthCap, chooseHierarchyLevel, activeTab, filteredTasks, filterBadgeCount]);

  return (
    <DashboardContext.Provider value={value}>
      {children}
    </DashboardContext.Provider>
  );
}
