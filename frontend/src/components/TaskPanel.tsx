import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { useDashboardContext, TASK_STATUSES } from '../context/DashboardContext';
import type { Task } from '../context/DashboardContext';
import TaskCard from './TaskCard';
import TaskDetail from './TaskDetail';
import { textMuted, inProgress, textPrimary, textSecondary, bgPage, border, bgCard, bgHover } from '../tokens';
import { STATUS_LABELS } from '../utils/statusLabels';
import { matchesSearch } from '../utils/searchUtils';
import { useWidth } from '../hooks/useWidth';

export interface TaskPanelProps {
  projectId?: string | null;
  isLoading?: boolean;
  statusFilter?: string;
  tasks?: Task[];
}

// The width a status group needs to stand as its own column: a card at its widest (400 px)
// and its gutter. The groups stand side by side when the panel's width, less an open detail beside
// them, holds every group shown at this width; otherwise they stack in one column.
export const MIN_COLUMN_WIDTH = 420;

const EMPTY_ICONS: Record<string, string> = {
  loading: '\u231B',       // Hourglass
  noProjectTasks: '\uD83D\uDCCB', // Clipboard
  noMatches: '\uD83D\uDD0D',     // Magnifying glass
  noTasks: '\uD83D\uDCCB',       // Clipboard
};

export const TaskPanel: React.FC<TaskPanelProps> = ({
  projectId,
  isLoading = false,
  statusFilter: statusFilterProp,
  tasks: propTasks,
}) => {
  const ctx = useDashboardContext();
  const {
    tasks: contextTasks,
    projects,
    selectedTaskSlug,
    selectTask,
    searchQuery,
    searchOptions,
    expandedTaskSlugs,
    toggleTaskExpanded,
    setExpandedTaskSlugs,
  } = ctx;

  // The tasks prop, when given, holds the tasks TasksTab has filtered, even when the filters
  // let none through; the context's tasks stand in only when no prop is given.
  const tasks = propTasks ?? contextTasks;

  const [internalStatusFilter, setInternalStatusFilter] = useState('all');
  const [focusedTaskId, setFocusedTaskId] = useState<string | null>(null);
  const [isNarrow, setIsNarrow] = useState(window.innerWidth < 768);
  const [panelRef, panelWidth] = useWidth<HTMLDivElement>();
  const [detailRef, detailWidth] = useWidth<HTMLDivElement>();
  const [collapsedGroups, setCollapsedGroups] = useState<Set<string>>(new Set());

  const treeRef = useRef<HTMLDivElement>(null);
  const taskRefs = useRef<Map<string, HTMLDivElement>>(new Map());

  const showAllGroups = statusFilterProp === 'all';

  useEffect(() => {
    const handleResize = () => {
      setIsNarrow(window.innerWidth < 768);
    };
    window.addEventListener('resize', handleResize);
    handleResize();
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const projectTasks = useMemo(() => {
    if (projectId == null) return tasks;
    return tasks.filter((t) => t.project === projectId);
  }, [tasks, projectId]);

  // The file's tasks in scope, before filtering: tells "no tasks yet" from "no match".
  const fileTasksInScope = useMemo(() => {
    if (projectId == null) return contextTasks;
    return contextTasks.filter((t) => t.project === projectId);
  }, [contextTasks, projectId]);

  const childrenMap = useMemo(() => {
    const map = new Map<string | null, Task[]>();
    for (const t of projectTasks) {
      const parentSlug = t.parent;
      if (!map.has(parentSlug)) map.set(parentSlug, []);
      map.get(parentSlug)!.push(t);
    }
    return map;
  }, [projectTasks]);

  const summaryTaskIds = useMemo(() => {
    const ids = new Set<string>();
    for (const t of projectTasks) {
      if (t.parent) ids.add(t.parent);
    }
    return ids;
  }, [projectTasks]);

  const hasSummaryTasks = summaryTaskIds.size > 0;

  const hasDescendantWithStatus = useCallback(
    (taskId: string, status: string): boolean => {
      const children = childrenMap.get(taskId) || [];
      for (const child of children) {
        if (child.status === status || hasDescendantWithStatus(child.id, status)) {
          return true;
        }
      }
      return false;
    },
    [childrenMap]
  );

  const taskMatchesSearch = useCallback(
    (task: Task): boolean => {
      // One matcher for every view: title, id and purpose (searchUtils).
      return matchesSearch(task, searchQuery, { caseSensitive: searchOptions.caseSensitive });
    },
    [searchQuery, searchOptions.caseSensitive]
  );

  const taskOrDescendantMatchesSearch = useCallback(
    (task: Task): boolean => {
      if (taskMatchesSearch(task)) return true;
      const children = childrenMap.get(task.id) || [];
      return children.some((child) => taskOrDescendantMatchesSearch(child));
    },
    [taskMatchesSearch, childrenMap]
  );

  const topLevelTasks = useMemo(() => {
    return projectTasks.filter(
      (t) => t.parent === null || !projectTasks.some((p) => p.id === t.parent)
    );
  }, [projectTasks]);

  // Within a status group, tasks keep the file's order.
  const sortTasks = useCallback(
    (tasksToSort: Task[]): Task[] => tasksToSort,
    []
  );

  const effectiveStatusFilter =
    statusFilterProp !== undefined ? statusFilterProp : internalStatusFilter;

  const isTaskVisibleForStatus = useCallback(
    (task: Task, statusFilter: string): boolean => {
      if (statusFilter === 'all') return true;
      if (task.status === statusFilter) return true;
      if (summaryTaskIds.has(task.id)) {
        return hasDescendantWithStatus(task.id, statusFilter);
      }
      return false;
    },
    [summaryTaskIds, hasDescendantWithStatus]
  );

  const filteredTopLevel = useMemo(() => {
    return topLevelTasks.filter((t) => {
      if (!isTaskVisibleForStatus(t, effectiveStatusFilter)) return false;
      if (searchQuery && !taskOrDescendantMatchesSearch(t)) return false;
      return true;
    });
  }, [
    topLevelTasks,
    effectiveStatusFilter,
    searchQuery,
    isTaskVisibleForStatus,
    taskOrDescendantMatchesSearch,
  ]);

  const groupedTasks = useMemo(() => {
    const groups: Record<string, Task[]> = {};
    for (const status of TASK_STATUSES) {
      groups[status] = [];
    }
    for (const task of filteredTopLevel) {
      const status = task.status;
      groups[status]?.push(task);
    }
    for (const status of TASK_STATUSES) {
      groups[status] = sortTasks(groups[status]!);
    }
    return groups;
  }, [filteredTopLevel, sortTasks]);

  const getVisibleChildren = useCallback(
    (parentSlug: string): Task[] => {
      const children = childrenMap.get(parentSlug) || [];
      const filtered = children.filter((child) => {
        if (effectiveStatusFilter !== 'all' && !summaryTaskIds.has(child.id)) {
          if (child.status !== effectiveStatusFilter && !hasDescendantWithStatus(child.id, effectiveStatusFilter)) {
            return false;
          }
        }
        if (searchQuery && !taskOrDescendantMatchesSearch(child)) return false;
        return true;
      });
      return sortTasks(filtered);
    },
    [childrenMap, effectiveStatusFilter, summaryTaskIds, hasDescendantWithStatus, searchQuery, taskOrDescendantMatchesSearch, sortTasks]
  );

  // The visible task ids, depth-first: the order the arrow keys move through.
  const getVisibleTaskIds = useCallback((): string[] => {
    const result: string[] = [];
    const addTask = (task: Task) => {
      result.push(task.id);
      if (summaryTaskIds.has(task.id) && expandedTaskSlugs.has(task.id)) {
        for (const child of getVisibleChildren(task.id)) {
          addTask(child);
        }
      }
    };

    for (const status of TASK_STATUSES) {
      const statusTasks = groupedTasks[status]!;
      for (const task of statusTasks) {
        addTask(task);
      }
    }
    return result;
  }, [
    groupedTasks,
    summaryTaskIds,
    expandedTaskSlugs,
    getVisibleChildren,
  ]);

  // Every task the filters let through, whether or not its group is expanded (depth-first).
  const filteredTaskIds = useMemo(() => {
    const result = new Set<string>();
    const addTask = (task: Task) => {
      result.add(task.id);
      for (const child of getVisibleChildren(task.id)) addTask(child);
    };
    for (const status of TASK_STATUSES) for (const task of groupedTasks[status]!) addTask(task);
    return result;
  }, [groupedTasks, getVisibleChildren]);

  // A view that is not showing never changes the selection: the Tasks tab acts on it only while active.
  const showing = ctx.activeTab === 'tasks';

  // Showing a selected task that sits in a collapsed group, the tab expands its groups to reveal it.
  useEffect(() => {
    if (!showing || !selectedTaskSlug || !filteredTaskIds.has(selectedTaskSlug)) return;
    const byId = new Map(projectTasks.map((t) => [t.id, t] as const));
    const ancestors: Task[] = [];
    for (let p = byId.get(selectedTaskSlug)?.parent ?? null; p !== null && byId.has(p); p = byId.get(p)!.parent) {
      ancestors.push(byId.get(p)!);
    }
    const collapsed = ancestors.filter((a) => !expandedTaskSlugs.has(a.id));
    if (collapsed.length > 0) setExpandedTaskSlugs(new Set([...expandedTaskSlugs, ...collapsed.map((a) => a.id)]));
    const topStatus = (ancestors[ancestors.length - 1] ?? byId.get(selectedTaskSlug))?.status;
    if (topStatus && collapsedGroups.has(topStatus)) {
      setCollapsedGroups((prev) => { const next = new Set(prev); next.delete(topStatus); return next; });
    }
  }, [showing, selectedTaskSlug, filteredTaskIds, projectTasks, expandedTaskSlugs, setExpandedTaskSlugs, collapsedGroups]);

  // The user's own filter on the Tasks tab, changed while it is active, clears a selection it excludes.
  // The selection is read, not watched, so selecting a task never clears it.
  const selectedRef = useRef(selectedTaskSlug);
  selectedRef.current = selectedTaskSlug;
  const filterKey = useRef(filteredTaskIds);
  useEffect(() => {
    if (filterKey.current === filteredTaskIds) return;
    filterKey.current = filteredTaskIds;
    const selected = selectedRef.current;
    if (showing && selected && !filteredTaskIds.has(selected)) selectTask(null);
  }, [showing, filteredTaskIds, selectTask]);

  const projectName = useMemo(() => {
    if (!projectId) return undefined;
    return projects.find((p) => p.id === projectId)?.name;
  }, [projects, projectId]);

  const renderChildren = (parentSlug: string, parentDepth: number): React.ReactNode => {
    if (!expandedTaskSlugs.has(parentSlug)) return null;

    const childDepth = parentDepth + 1;
    return getVisibleChildren(parentSlug).map((child) => (
      <React.Fragment key={child.id}>
        {renderTaskItem(child, childDepth)}
        {summaryTaskIds.has(child.id) && renderChildren(child.id, childDepth)}
      </React.Fragment>
    ));
  };

  const handleTaskClick = (taskId: string) => {
    if (selectedTaskSlug === taskId) {
      selectTask(null);
    } else {
      selectTask(taskId);
    }
  };

  const handleChevronClick = (e: React.MouseEvent, taskId: string) => {
    e.stopPropagation();
    toggleTaskExpanded(taskId);
  };

  const handleDetailClose = () => {
    const prevSelectedId = selectedTaskSlug;
    selectTask(null);
    if (prevSelectedId) {
      taskRefs.current.get(prevSelectedId)!.focus();
    }
  };

  const focusTask = (taskId: string) => {
    taskRefs.current.get(taskId)?.focus();
    setFocusedTaskId(taskId);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    const visibleIds = getVisibleTaskIds();

    if (e.key === 'Escape') {
      if (selectedTaskSlug) {
        e.nativeEvent.stopImmediatePropagation();
        selectTask(null);
        treeRef.current?.focus();
      }
      return;
    }

    if (visibleIds.length === 0) return;

    const activeEl = document.activeElement;
    let currentId: string | null = null;

    const isTreeFocused = activeEl === treeRef.current;

    if (!isTreeFocused) {
      for (const id of visibleIds) {
        if (taskRefs.current.get(id) === activeEl) {
          currentId = id;
          break;
        }
      }
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (isTreeFocused) {
        const firstId = visibleIds[0];
        if (firstId) focusTask(firstId);
        return;
      }
      if (currentId !== null) {
        const idx = visibleIds.indexOf(currentId);
        if (idx < visibleIds.length - 1) {
          focusTask(visibleIds[idx + 1]!);
        }
      }
      return;
    }

    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (currentId !== null) {
        const idx = visibleIds.indexOf(currentId);
        if (idx > 0) {
          focusTask(visibleIds[idx - 1]!);
        }
      }
      return;
    }

    if (e.key === 'ArrowRight') {
      e.preventDefault();
      if (currentId && summaryTaskIds.has(currentId) && !expandedTaskSlugs.has(currentId)) {
        toggleTaskExpanded(currentId);
      }
      return;
    }

    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      if (currentId) {
        if (summaryTaskIds.has(currentId) && expandedTaskSlugs.has(currentId)) {
          toggleTaskExpanded(currentId);
        } else {
          const task = projectTasks.find((t) => t.id === currentId);
          if (task?.parent) {
            focusTask(task.parent);
          }
        }
      }
      return;
    }

    if (e.key === 'Enter') {
      e.preventDefault();
      if (currentId) {
        selectTask(currentId);
      }
      return;
    }

    if (e.key === 'Home') {
      e.preventDefault();
      focusTask(visibleIds[0]!);
      return;
    }

    if (e.key === 'End') {
      e.preventDefault();
      focusTask(visibleIds[visibleIds.length - 1]!);
      return;
    }
  };

  const handleTaskKeyDown = (e: React.KeyboardEvent, _taskId: string) => {
    if (e.key === 'Tab' && selectedTaskSlug) {
      e.preventDefault();
      const detailEl = document.querySelector('[data-testid="task-detail"]');
      if (detailEl) {
        const focusable = detailEl.querySelector<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        const target = focusable ?? detailEl as HTMLElement;
        if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
        target.focus();
      }
    }
  };

  const summaryDepths = useMemo(() => {
    const depths = new Map<string, number>();
    const getDepth = (taskId: string): number => {
      if (depths.has(taskId)) return depths.get(taskId)!;
      const task = projectTasks.find((t) => t.id === taskId);
      if (!task?.parent) {
        depths.set(taskId, 0);
        return 0;
      }
      const d = getDepth(task.parent) + 1;
      depths.set(taskId, d);
      return d;
    };
    for (const id of summaryTaskIds) {
      getDepth(id);
    }
    return depths;
  }, [summaryTaskIds, projectTasks]);

  // Expands one level: the shallowest depth with a collapsed summary task.
  const handleExpandAll = () => {
    let minCollapsedDepth = Infinity;
    for (const id of summaryTaskIds) {
      if (!expandedTaskSlugs.has(id)) {
        const d = summaryDepths.get(id)!;
        if (d < minCollapsedDepth) minCollapsedDepth = d;
      }
    }
    if (minCollapsedDepth === Infinity) return;
    const newSet = new Set(expandedTaskSlugs);
    for (const id of summaryTaskIds) {
      if (summaryDepths.get(id)! === minCollapsedDepth) newSet.add(id);
    }
    setExpandedTaskSlugs(newSet);
  };

  // Collapses one level: the deepest depth with an expanded summary task.
  const handleCollapseAll = () => {
    let maxExpandedDepth = -1;
    for (const id of summaryTaskIds) {
      if (expandedTaskSlugs.has(id)) {
        const d = summaryDepths.get(id)!;
        if (d > maxExpandedDepth) maxExpandedDepth = d;
      }
    }
    if (maxExpandedDepth === -1) return;
    const newSet = new Set(expandedTaskSlugs);
    for (const id of summaryTaskIds) {
      if (summaryDepths.get(id)! === maxExpandedDepth) newSet.delete(id);
    }
    setExpandedTaskSlugs(newSet);
  };

  const renderTaskItem = (task: Task, depth: number = 0): React.ReactNode => {
    const isSummary = summaryTaskIds.has(task.id);
    const isSelected = selectedTaskSlug === task.id;
    const isFocused = focusedTaskId === task.id;
    const isExpanded = expandedTaskSlugs.has(task.id);

    const parts: string[] = [];
    if (isSelected) parts.push('selected');
    if (isFocused) parts.push('focus-visible');
    const classNames = parts.length > 0 ? parts.join(' ') : undefined;

    return (
      <div
        key={task.id}
        data-testid={`task-${task.id}`}
        ref={(el) => {
          if (el) taskRefs.current.set(task.id, el);
          else taskRefs.current.delete(task.id);
        }}
        className={classNames}
        tabIndex={0}
        onClick={() => handleTaskClick(task.id)}
        onKeyDown={(e) => handleTaskKeyDown(e, task.id)}
        role="treeitem"
        aria-selected={isSelected}
      >
        {isSummary && (
          <span
            data-testid={`chevron-${task.id}`}
            onClick={(e) => handleChevronClick(e, task.id)}
            role="button"
            aria-label={isExpanded ? 'Collapse' : 'Expand'}
          >
            {isExpanded ? '\u25BC' : '\u25B6'}
          </span>
        )}
        <TaskCard
          task={task}
          isSelected={isSelected}
          onClick={handleTaskClick}
          depth={depth}
        />
      </div>
    );
  };

  const toggleGroupCollapsed = useCallback((status: string) => {
    setCollapsedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(status)) next.delete(status);
      else next.add(status);
      return next;
    });
  }, []);

  const selectedTask = projectTasks.find((t) => t.id === selectedTaskSlug);

  const flexDir = isNarrow ? 'column' : 'row';

  const totalFilteredVisible = filteredTopLevel.length;
  const hasNoMatches = fileTasksInScope.length > 0 && totalFilteredVisible === 0;
  // The status groups stand side by side when the room beside an open detail holds each one shown.
  const shownGroups = TASK_STATUSES.filter((s) => groupedTasks[s]!.length > 0 || showAllGroups).length;
  const room = panelWidth - (selectedTask && !isNarrow ? detailWidth : 0);
  const columns = !hasNoMatches && shownGroups > 1 && room >= shownGroups * MIN_COLUMN_WIDTH;

  if (isLoading) {
    return (
      <div
        data-testid="task-panel"
        style={{ display: 'flex', flexDirection: flexDir }}
      >
        <div style={{ flex: 1 }}>
          {/* The control bar's place, empty while loading. */}
          <div />
          <div
            data-testid="loading-indicator"
            style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', padding: '24px' }}
          >
            <div data-testid="empty-icon" style={{ fontSize: '48px', opacity: 0.5, marginBottom: '16px' }}>
              {EMPTY_ICONS.loading}
            </div>
            Loading...
            <div data-testid="empty-submessage" style={{ color: textMuted, fontSize: '13px' }}>
              Please wait...
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (fileTasksInScope.length === 0) {
    const emptyMessage = projectName
      ? `No tasks in ${projectName}`
      : 'No tasks';
    const submessage = projectName
      ? "This project doesn't have any tasks yet."
      : 'No tasks have been created yet.';
    const iconKey = projectName ? 'noProjectTasks' : 'noTasks';
    return (
      <div
        data-testid="task-panel"
        style={{ display: 'flex', flexDirection: flexDir }}
      >
        <div data-testid="task-tree" role="tree" tabIndex={0} ref={treeRef} onKeyDown={handleKeyDown}>
          <div data-testid="empty-state">
            <div data-testid="empty-icon" style={{ fontSize: '48px', opacity: 0.5, marginBottom: '16px' }}>
              {EMPTY_ICONS[iconKey]}
            </div>
            {emptyMessage}
            <div data-testid="empty-submessage" style={{ color: textMuted, fontSize: '13px' }}>
              {submessage}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      data-testid="task-panel"
      ref={panelRef}
      style={{ display: 'flex', flexDirection: flexDir, gap: 0, backgroundColor: bgCard, borderRadius: '8px', overflow: 'hidden', height: isNarrow ? undefined : '100%' }}
    >
      <div style={{ flex: selectedTask && !columns ? '0 1 auto' : 1, minWidth: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div>
          {hasSummaryTasks && (
            <>
              <button data-testid="expand-all" onClick={handleExpandAll} style={{ backgroundColor: 'transparent', color: textSecondary, border: 'none', cursor: 'pointer', fontSize: '13px', padding: '4px 8px' }}>
                Expand All
              </button>
              <button data-testid="collapse-all" onClick={handleCollapseAll} style={{ backgroundColor: 'transparent', color: textSecondary, border: 'none', cursor: 'pointer', fontSize: '13px', padding: '4px 8px' }}>
                Collapse All
              </button>
            </>
          )}
        </div>

        <div
          data-testid="task-tree"
          role="tree"
          tabIndex={0}
          ref={treeRef}
          onKeyDown={handleKeyDown}
          data-layout={columns ? 'columns' : 'list'}
          style={columns
            ? { display: 'flex', flexDirection: 'row', overflow: 'hidden', flex: 1, minHeight: 0 }
            : { overflowY: 'auto', flex: 1 }}
        >
          {hasNoMatches ? (
            <div data-testid="empty-state" style={{ color: textMuted, padding: '24px', textAlign: 'center' }}>
              <div data-testid="empty-icon" style={{ fontSize: '48px', opacity: 0.5, marginBottom: '16px' }}>
                {EMPTY_ICONS.noMatches}
              </div>
              No tasks match the current filters
              <div data-testid="empty-submessage" style={{ color: textMuted, fontSize: '13px' }}>
                {(() => {
                  const parts: string[] = [];
                  if (effectiveStatusFilter !== 'all') parts.push(`Status: ${STATUS_LABELS[effectiveStatusFilter as keyof typeof STATUS_LABELS]}`);
                  if (searchQuery) parts.push(`Search: "${searchQuery}"`);
                  return parts.length > 0 ? parts.join(', ') : 'No active filters';
                })()}
              </div>
              <button
                data-testid="clear-filters-button"
                onClick={() => {
                  setInternalStatusFilter('all');
                }}
                style={{
                  background: inProgress,
                  border: 'none',
                  borderRadius: '4px',
                  padding: '8px 16px',
                  color: textPrimary,
                  cursor: 'pointer',
                }}
              >
                Clear filters
              </button>
            </div>
          ) : (
            TASK_STATUSES.map((status) => {
              const tasksInGroup = groupedTasks[status]!;
              if (tasksInGroup.length === 0 && !showAllGroups) return null;

              const isGroupCollapsed = collapsedGroups.has(status);

              return (
                <div
                  key={status}
                  data-testid={`group-${status}`}
                  style={columns
                    ? { flex: '1 1 0', minWidth: 0, overflowY: 'auto', borderRight: `1px solid ${border}` }
                    : undefined}
                >
                  <h3
                    data-testid={`group-header-${status}`}
                    onClick={() => toggleGroupCollapsed(status)}
                    style={{
                      fontSize: '13px',
                      fontWeight: 600,
                      color: textSecondary,
                      textTransform: 'uppercase' as const,
                      padding: '8px 12px',
                      borderBottom: `1px solid ${border}`,
                      backgroundColor: bgPage,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      marginBottom: isGroupCollapsed ? 0 : '8px',
                      marginTop: 0,
                      cursor: 'pointer',
                      userSelect: 'none',
                      ...(columns ? { position: 'sticky' as const, top: 0, zIndex: 1 } : {}),
                    }}
                  >
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '10px', color: textMuted }}>{isGroupCollapsed ? '\u25B6' : '\u25BC'}</span>
                      {STATUS_LABELS[status]}
                      <span style={{ color: textMuted, backgroundColor: bgHover, borderRadius: '4px', fontSize: '11px', fontWeight: 'normal', padding: '2px 8px', marginLeft: '8px' }}>{tasksInGroup.length}</span>
                    </span>
                    <span style={{ position: 'absolute', width: 0, height: 0, overflow: 'hidden' }}>{status.toUpperCase()}</span>
                  </h3>
                  {!isGroupCollapsed && tasksInGroup.map((task) => (
                    <React.Fragment key={task.id}>
                      {renderTaskItem(task, 0)}
                      {summaryTaskIds.has(task.id) && renderChildren(task.id, 0)}
                    </React.Fragment>
                  ))}
                </div>
              );
            })
          )}
        </div>
      </div>

      {selectedTask && (
        <div ref={detailRef} data-testid="task-detail-pane" style={{ flexShrink: 0, overflowY: 'auto', height: isNarrow ? undefined : '100%' }}>
          <TaskDetail taskSlug={selectedTask.id} onClose={handleDetailClose} />
        </div>
      )}
    </div>
  );
};

export default TaskPanel;
