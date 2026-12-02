import React, { createContext, useContext, useMemo, useState, useCallback, useEffect } from 'react';
import { useDashboardContext, type Task, type Project, type Instant } from '../../context/DashboardContext';
import {
  ZOOM_ORDER,
  zoomPxPerDay,
  zoomPeriod,
  timelinePeriods,
  ZOOM_MIN_BAR_WIDTH,
  isTaskVisible,
  treeOrder,
  computeDependencyChain,
  getVisibleAncestor,
  daysDiff,
} from '../../utils/gantt-utils';
import { dateInNY, dayDiff, dayFractionInNY } from '../../utils/dateUtils';
import { useGanttTooltip } from './useGanttTooltip';
import { type TooltipData, type GanttRow, type ProjectGanttRow, isProjectRow } from './gantt-types';
import { type ProjectPlace, type ProjectTree, buildProjectTree, isBeneath, nestProjectRows } from './projectTree';

const ZOOM_ROW_HEIGHT: Record<string, number> = {
  year: 48,
  quarter: 48,
  month: 48,
  week: 48,
  day: 48,
};

/** A finish-to-start dependency drawn as an arrow. */
export interface ArrowData {
  id: string;
  sourceSlug: string;
  targetSlug: string;
  lagHours: number;
  isCritical: boolean;
  isCrossProject: boolean;
  promotedFrom?: string;
  targetIsMilestone?: boolean;
}

export interface GanttContextValue {
  /** The tasks the Gantt shows: the filtered tasks, without cancelled ones (they have no dates). */
  tasks: Task[];
  /** Any task in the file by slug, filters aside (the binding deadline's task may be filtered out).
   *  Optional: a lone row or tooltip outside a provider finds nothing. */
  findTask?: (slug: string) => Task | null;
  projects: Project[];
  selectedTaskSlug: string | null;
  selectTask: (slug: string | null) => void;
  expandedTaskSlugs: Set<string>;
  toggleTaskExpanded: (slug: string) => void;
  setExpandedTaskSlugs: (slugs: Set<string>) => void;
  effectiveZoom: string;
  /** The scale at which the period holding the focus date fills the chart area's width. */
  effectivePxPerDay: number;
  /** The period holding the focus date (yyyy-MM-dd): its first day, which the chart scrolls to the task
   *  column's edge, and the first day after it, at the chart area's right edge. */
  focusPeriod: { start: string; next: string };
  /** Takes the chart area's width as measured, which sets the scale. Optional: a lone row outside a provider measures nothing. */
  setChartWidth?: (width: number) => void;
  handleZoomIn: () => void;
  handleZoomOut: () => void;
  visibleTasks: GanttRow[];
  chain: Set<string>;
  arrows: ArrowData[];
  isTaskSelected: (slug: string) => boolean;
  /** ID of the arrow currently under the pointer; null when none hovered. */
  hoveredArrowId: string | null;
  tooltipVisible: boolean;
  tooltipData: TooltipData | null;
  showTooltip: (data: TooltipData) => void;
  hideTooltip: () => void;
  showSlack: boolean;
  showCriticalPath: boolean;
  getBarLeft: (rowOrDate: GanttRow | Date) => number;
  getBarWidth: (row: GanttRow) => number;
  /** Pixel position of a calendar date (yyyy-MM-dd). */
  getDateLeft: (date: string) => number;
  /** x of an instant: its New York time of day at day and week zoom, its New York date otherwise. */
  getInstantX: (instant: string) => number;
  /** True at day and week zoom, where bars sit at their instants. */
  hourLevel: boolean;
  getRowY: (visibleIndex: number) => number;
  rowHeight: number;
  /** The date the chart scrolls to (yyyy-MM-dd); defaults to the data date in New York. */
  currentDate: string;
  /** The file's data date: the Gantt's "today". */
  dataDate: Instant;
  globalOriginDate: string;
}

export const GanttContext = createContext<GanttContextValue | undefined>(undefined);

export function useGanttContext(): GanttContextValue {
  const ctx = useContext(GanttContext);
  if (ctx === undefined) {
    throw new Error('useGanttContext must be used within GanttProvider');
  }
  return ctx;
}

export interface GanttProviderProps {
  children: React.ReactNode;
  zoomLevel?: string;
  /** Scroll focus date (yyyy-MM-dd); defaults to the New York date of the data date. */
  currentDate?: string;
  showCriticalPath?: boolean;
  showSlack?: boolean;
}

/** A start and finish, each null when no work shown has one. */
interface Span { start: string | null; finish: string | null }

/** The span of the work the filters show, from the earliest start to the last finish among `work`. */
function spanOf(work: readonly Task[]): Span {
  let start: string | null = null;
  let finish: string | null = null;
  for (const t of work) {
    if (t.start !== null && (start === null || t.start < start)) start = t.start;
    if (t.finish !== null && (finish === null || t.finish > finish)) finish = t.finish;
  }
  return { start, finish };
}

/**
 * The Gantt's own copy of each group among `shown` (the tasks the filters show), its start and finish
 * rolled up over the tasks shown beneath it only, so its bar spans the work in view. The file's
 * rollups count every task beneath, done work the status filter hides included; the other views
 * and the CLI keep those. A group with no task shown beneath it has no dates, and so no bar.
 */
function withShownSpans(shown: Task[], parentOf: ReadonlyMap<string, string | null>): Task[] {
  const beneath = new Map<string, Task[]>();
  for (const t of shown) {
    if (t.kind !== 'task') continue;
    for (let at = parentOf.get(t.id) ?? null; at !== null; at = parentOf.get(at) ?? null) {
      const list = beneath.get(at);
      if (list) list.push(t); else beneath.set(at, [t]);
    }
  }
  return shown.map(t => (t.kind === 'group' ? { ...t, ...spanOf(beneath.get(t.id) ?? []) } : t));
}

/** A project's summary row at its place in the nesting: its dates span the tasks shown beneath it
 *  (`shownWork`), as a group's do; its progress is its rollup; critical when any task beneath it is. */
function projectRowAt(project: Project, place: ProjectPlace, allTasks: Task[], shownWork: Task[], tree: ProjectTree): ProjectGanttRow {
  return {
    rowKind: 'project' as const,
    id: project.id,
    project: project.id,
    parent: null,
    depth: place.depth,
    indent: place.indent,
    title: project.name,
    ...spanOf(shownWork.filter(t => isBeneath(t, project.id, tree))),
    percentComplete: project.percentComplete,
    complete: project.complete,
    critical: allTasks.some(t => t.critical && isBeneath(t, project.id, tree)),
    projectRecord: project,
  };
}

export function GanttProvider({
  children,
  zoomLevel: zoomLevelProp,
  currentDate: currentDateProp,
  showCriticalPath: showCriticalPathProp = false,
  showSlack: showSlackProp = false,
}: GanttProviderProps) {
  const dashboard = useDashboardContext();
  const tooltip = useGanttTooltip();
  const [zoomOverride, setZoomOverride] = useState<string | null>(null);

  const dataDate = dashboard.dataDate;
  const currentDate = currentDateProp ?? dateInNY(dataDate);

  const initialZoom = zoomLevelProp
    ? (ZOOM_ORDER.includes(zoomLevelProp.toLowerCase()) ? zoomLevelProp.toLowerCase() : 'month')
    : 'month';
  // Clear internal override when the dropdown prop changes (prevents desync)
  useEffect(() => { setZoomOverride(null); }, [initialZoom]);
  const effectiveZoom = zoomOverride ?? initialZoom;
  const [chartWidth, setChartWidth] = useState(0);
  const effectivePxPerDay = zoomPxPerDay(effectiveZoom, chartWidth, currentDate);
  const focusPeriod = useMemo(() => zoomPeriod(effectiveZoom, currentDate), [effectiveZoom, currentDate]);
  const rowHeight = ZOOM_ROW_HEIGHT[effectiveZoom]!;

  const handleZoomIn = useCallback(() => {
    const current = zoomOverride ?? initialZoom;
    const idx = ZOOM_ORDER.indexOf(current);
    if (idx < ZOOM_ORDER.length - 1) {
      setZoomOverride(ZOOM_ORDER[idx + 1]!);
    }
  }, [zoomOverride, initialZoom]);

  const handleZoomOut = useCallback(() => {
    const current = zoomOverride ?? initialZoom;
    const idx = ZOOM_ORDER.indexOf(current);
    if (idx > 0) {
      setZoomOverride(ZOOM_ORDER[idx - 1]!);
    }
  }, [zoomOverride, initialZoom]);

  // Cancelled tasks are not scheduled and have no dates: the Gantt does not show them.
  const allTasks = useMemo(
    () => dashboard.tasks.filter(t => t.status !== 'cancelled'),
    [dashboard.tasks],
  );
  // The tasks the filters show, each group spanning only the tasks shown beneath it (withShownSpans).
  const ganttTasks = useMemo(
    () => withShownSpans(
      dashboard.filteredTasks.filter(t => t.status !== 'cancelled'),
      new Map(dashboard.tasks.map(t => [t.id, t.parent])),
    ),
    [dashboard.filteredTasks, dashboard.tasks],
  );
  // The work the summary rows span: the tasks shown, not their groups.
  const shownWork = useMemo(() => ganttTasks.filter(t => t.kind === 'task'), [ganttTasks]);
  const projects = dashboard.projects;
  const selectedProjectIds = dashboard.selectedProjectIds;
  const expandedTaskSlugs = dashboard.expandedTaskSlugs;
  const selectedTaskSlug = dashboard.selectedTaskSlug;
  const effectiveMinBarWidth = ZOOM_MIN_BAR_WIDTH[effectiveZoom]!;

  const projectTree = useMemo(() => buildProjectTree(projects, dashboard.tasks), [projects, dashboard.tasks]);

  // Start from the filtered tasks, then apply the Gantt's display filter: expand/collapse
  // visibility. Project rows nest as the project tree does (projectTree.ts): each project row
  // precedes its own tasks, which show only when the row is expanded, in tree order, and then
  // its sub-projects' rows.
  const visibleTasks = useMemo((): GanttRow[] => {
    // The hierarchy selector sets the expanded rows; it hides no row here.
    const filtered = ganttTasks.filter(t => isTaskVisible(t, ganttTasks, expandedTaskSlugs));
    const shownTasks = new Set(ganttTasks.map(t => t.id));

    const tasksByProject = new Map<string, Task[]>();
    for (const task of filtered) {
      const existing = tasksByProject.get(task.project);
      if (existing) {
        existing.push(task);
      } else {
        tasksByProject.set(task.project, [task]);
      }
    }

    // Project selection and the category filter both apply to project rows.
    const categoryOf = new Map(projects.map(p => [p.id, p.category]));
    const shows = (id: string) =>
      (selectedProjectIds.length === 0 || selectedProjectIds.includes(id)) &&
      dashboard.filterState.categories[categoryOf.get(id) ?? ''] !== false;
    const parentOf = new Map(dashboard.tasks.map(t => [t.id, t.parent]));
    const levelOf = (task: Task): number => {
      let level = 0;
      for (let at = task.parent; at !== null; at = parentOf.get(at) ?? null) level++;
      return level;
    };

    const result: GanttRow[] = nestProjectRows<ProjectGanttRow>({
      tree: projectTree,
      shows,
      expanded: expandedTaskSlugs,
      ownRows: id => treeOrder(tasksByProject.get(id) ?? []),
      taskShown: id => shownTasks.has(id),
      taskLevel: levelOf,
      projectRow: (project, place) => projectRowAt(project, place, allTasks, shownWork, projectTree),
    });

    // Tasks whose project is not in the file still show, after the project rows.
    const known = new Set(projects.map(p => p.id));
    for (const [project, tasks] of tasksByProject) {
      if (!known.has(project)) result.push(...treeOrder(tasks));
    }

    return result;
  }, [ganttTasks, shownWork, expandedTaskSlugs, projectTree, allTasks, selectedProjectIds, projects, dashboard.tasks, dashboard.filterState.categories]);

  // The coordinate origin, where the timeline begins: the start of the period, at this zoom, holding
  // the earliest start among the rows shown, so a filter or a collapse that hides the earliest rows
  // moves it; or the focus period's start when that is earlier, so the chart can scroll it to the task
  // column's edge. A summary row spans only the work the filters show beneath it, so hidden done work
  // does not reach back. The chart keeps the date at the edge when the origin moves.
  const globalOriginDate = useMemo(() => {
    const first = timelinePeriods(effectiveZoom, visibleTasks)?.first.start;
    return first !== undefined && first < focusPeriod.start ? first : focusPeriod.start;
  }, [visibleTasks, focusPeriod, effectiveZoom]);

  // If the selected task is hidden by a collapse, the selection moves
  // to the nearest visible ancestor. Uses allTasks for full tree traversal.
  const effectiveSelectedTaskSlug = useMemo(() => {
    if (!selectedTaskSlug) return null;
    const isVisible = visibleTasks.some(t => t.id === selectedTaskSlug);
    if (isVisible) return selectedTaskSlug;
    return getVisibleAncestor(selectedTaskSlug, allTasks, expandedTaskSlugs);
  }, [selectedTaskSlug, visibleTasks, allTasks, expandedTaskSlugs]);

  // Dependency-chain highlight (display): uses all tasks for full graph traversal.
  const chain = useMemo(() => {
    if (!effectiveSelectedTaskSlug) return new Set<string>();
    return computeDependencyChain(effectiveSelectedTaskSlug, allTasks, expandedTaskSlugs);
  }, [effectiveSelectedTaskSlug, allTasks, expandedTaskSlugs]);

  // Arrows from dependencies (display). Both ends must be tasks the Gantt shows:
  // an arrow from or to a cancelled task is not drawn. An end hidden under a
  // collapsed parent or project row is drawn at its nearest visible ancestor row,
  // so cross-project dependencies stay visible in a collapsed view.
  // A done end hidden by the status filter attaches the same way: done work stays
  // so the dependencies through it hold. When no ancestor of an end
  // is in view (its project not selected or filtered out), the arrow is not drawn.
  const doneHidden = dashboard.filterState.status.done === false;
  const arrows = useMemo(() => {
    const shown = new Set(ganttTasks.map(t => t.id));
    const taskMap = new Map(allTasks.map(t => [t.id, t]));
    const visibleRows = new Map(visibleTasks.map(r => [r.id, r]));
    const drawable = (task: Task) => shown.has(task.id) || (doneHidden && task.status === 'done');

    // The visible row that stands for a task: itself, else its nearest visible
    // ancestor task, else its project's row; null when none of these is shown.
    const everyTask = new Map(dashboard.tasks.map(t => [t.id, t]));
    const visibleEnd = (task: Task): GanttRow | null => {
      let current: Task | undefined = task;
      while (current) {
        const row = visibleRows.get(current.id);
        if (row && !isProjectRow(row)) return row;
        const parentSlug: string | null = current.parent;
        current = parentSlug === null ? undefined : taskMap.get(parentSlug);
      }
      return projectEnd(task.project);
    };
    // A project's row when shown, else, up the project tree from its parent, the first row shown:
    // a collapsed parent stands for its sub-projects, as a collapsed project row does for its tasks.
    const projectEnd = (projectId: string): GanttRow | null => {
      const row = visibleRows.get(projectId);
      if (row && isProjectRow(row)) return row;
      const via = projectTree.via.get(projectId) ?? null;
      if (via === null) return null;
      const group = everyTask.get(via);
      return group ? visibleEnd(group) : projectEnd(via);
    };

    const byPair = new Map<string, ArrowData>();
    for (const task of allTasks) {
      if (!drawable(task)) continue;
      for (const dep of task.dependencies) {
        const sourceTask = taskMap.get(dep.predecessor);
        if (!sourceTask || !drawable(sourceTask)) continue;
        const sourceRow = visibleEnd(sourceTask);
        const targetRow = visibleEnd(task);
        if (!sourceRow || !targetRow || sourceRow.id === targetRow.id) continue;
        const promoted = sourceRow.id !== dep.predecessor || targetRow.id !== task.id;
        const id = `${sourceRow.id}->${targetRow.id}`;
        const isCritical = sourceTask.critical && task.critical;
        const isCrossProject = sourceTask.project !== task.project;
        const existing = byPair.get(id);
        if (existing) {
          // Several dependencies land on the same visible pair: one arrow, styled
          // critical or cross-project when any of them is.
          existing.isCritical = existing.isCritical || isCritical;
          existing.isCrossProject = existing.isCrossProject || isCrossProject;
          if (promoted) {
            existing.lagHours = 0;
            existing.promotedFrom ??= `${dep.predecessor}->${task.id}`;
          }
          continue;
        }
        byPair.set(id, {
          id,
          sourceSlug: sourceRow.id,
          targetSlug: targetRow.id,
          // A promoted arrow stands for a dependency between hidden tasks: its lag
          // belongs to those tasks, so no lag box is drawn between the visible rows.
          lagHours: promoted ? 0 : dep.lagHours,
          isCritical,
          isCrossProject,
          ...(promoted ? { promotedFrom: `${dep.predecessor}->${task.id}` } : {}),
          targetIsMilestone: !isProjectRow(targetRow) && targetRow.milestone,
        });
      }
    }
    return [...byPair.values()];
  }, [ganttTasks, allTasks, visibleTasks, doneHidden, dashboard.tasks, projectTree]);

  const isTaskSelected = useCallback(
    (slug: string) => slug === effectiveSelectedTaskSlug,
    [effectiveSelectedTaskSlug],
  );

  const getDateLeft = useCallback(
    (date: string): number => daysDiff(date, globalOriginDate) * effectivePxPerDay,
    [globalOriginDate, effectivePxPerDay],
  );

  // At day and week zoom bars sit at their instants in New York time;
  // month and coarser zooms stay day-level, a bar running from the New York date of its
  // start to that of its finish. A display derivation.
  const hourLevel = effectiveZoom === 'day' || effectiveZoom === 'week';

  const getInstantX = useCallback(
    (instant: string): number => {
      const days = daysDiff(dateInNY(instant), globalOriginDate);
      return (hourLevel ? days + dayFractionInNY(instant) : days) * effectivePxPerDay;
    },
    [globalOriginDate, effectivePxPerDay, hourLevel],
  );

  // A row's left edge is its start (the instant at day and week zoom, its New York
  // date otherwise); a Date (header boundaries) is placed by its local calendar date and hour.
  const getBarLeft = useCallback(
    (rowOrDate: GanttRow | Date): number => {
      if (rowOrDate instanceof Date) {
        const y = rowOrDate.getFullYear();
        const m = String(rowOrDate.getMonth() + 1).padStart(2, '0');
        const d = String(rowOrDate.getDate()).padStart(2, '0');
        const wholeDays = daysDiff(`${y}-${m}-${d}`, globalOriginDate);
        const fractionalDay = rowOrDate.getHours() / 24;
        return (wholeDays + fractionalDay) * effectivePxPerDay;
      }
      if (rowOrDate.start === null) return 0;
      return getInstantX(rowOrDate.start);
    },
    [globalOriginDate, effectivePxPerDay, getInstantX],
  );

  // Width: start to finish (instants at day and week zoom, whole New York days
  // otherwise), at least the zoom's minimum.
  const getBarWidth = useCallback(
    (row: GanttRow): number => {
      if (row.start === null || row.finish === null) return effectiveMinBarWidth;
      if (hourLevel) {
        return Math.max(getInstantX(row.finish) - getInstantX(row.start), effectiveMinBarWidth);
      }
      const days = dayDiff(dateInNY(row.start), dateInNY(row.finish));
      return Math.max(days * effectivePxPerDay, effectiveMinBarWidth);
    },
    [effectivePxPerDay, effectiveMinBarWidth, hourLevel, getInstantX],
  );

  const getRowY = useCallback(
    (visibleIndex: number) => visibleIndex * rowHeight,
    [rowHeight],
  );

  const value = useMemo<GanttContextValue>(
    () => ({
      tasks: ganttTasks,
      findTask: dashboard.getTaskById,
      projects,
      selectedTaskSlug: effectiveSelectedTaskSlug,
      selectTask: dashboard.selectTask,
      expandedTaskSlugs,
      toggleTaskExpanded: dashboard.toggleTaskExpanded,
      setExpandedTaskSlugs: dashboard.setExpandedTaskSlugs,
      effectiveZoom,
      effectivePxPerDay,
      focusPeriod,
      setChartWidth,
      handleZoomIn,
      handleZoomOut,
      visibleTasks,
      chain,
      arrows,
      isTaskSelected,
      hoveredArrowId: tooltip.hoveredArrowId,
      tooltipVisible: tooltip.tooltipVisible,
      tooltipData: tooltip.tooltipData,
      showTooltip: tooltip.showTooltip,
      hideTooltip: tooltip.hideTooltip,
      showSlack: showSlackProp,
      showCriticalPath: showCriticalPathProp,
      getBarLeft,
      getBarWidth,
      getDateLeft,
      getInstantX,
      hourLevel,
      getRowY,
      rowHeight,
      currentDate,
      dataDate,
      globalOriginDate,
    }),
    [
      ganttTasks,
      dashboard.getTaskById,
      projects,
      effectiveSelectedTaskSlug,
      dashboard.selectTask,
      expandedTaskSlugs,
      dashboard.toggleTaskExpanded,
      dashboard.setExpandedTaskSlugs,
      effectiveZoom,
      effectivePxPerDay,
      focusPeriod,
      handleZoomIn,
      handleZoomOut,
      visibleTasks,
      chain,
      arrows,
      isTaskSelected,
      tooltip.hoveredArrowId,
      tooltip.tooltipVisible,
      tooltip.tooltipData,
      tooltip.showTooltip,
      tooltip.hideTooltip,
      showSlackProp,
      showCriticalPathProp,
      getBarLeft,
      getBarWidth,
      getDateLeft,
      getInstantX,
      hourLevel,
      getRowY,
      rowHeight,
      currentDate,
      dataDate,
      globalOriginDate,
    ],
  );

  return (
    <GanttContext.Provider value={value}>
      {children}
    </GanttContext.Provider>
  );
}

export { isProjectRow };
export type { GanttRow, ProjectGanttRow };
