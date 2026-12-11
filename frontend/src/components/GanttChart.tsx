import React, { useState, useRef, useMemo, useEffect, useLayoutEffect, useCallback } from 'react';
import { GanttProvider, useGanttContext } from './gantt/GanttProvider';
import GanttHeader from './gantt/GanttHeader';
import TaskRow from './gantt/TaskRow';
import ArrowLayer from './gantt/ArrowLayer';
import MathText from './MathText';
import Legend from './gantt/Legend';
import GanttTooltip from './gantt/GanttTooltip';
import {
  arrowNonCritical,
  textPrimary,
  textMuted,
  textSecondary,
  bgCard,
  bgPage,
  bgRowAlt,
  border,
  selection as selectionToken,
} from '../tokens';
import { dateInNY } from '../utils/dateUtils';
import { useDashboardContext } from '../context/DashboardContext';
import { type GanttRow, isProjectRow } from './gantt/gantt-types';
import { type GanttBlock, buildSections, isPinned, pinnedTop, sectionHeads } from './gantt/sections';
import { ARROW_LAYER, HEADER_LAYER, PROJECT_ROW_LAYER, RESIZE_HANDLE_LAYER, TODAY_LAYER, pinnedRowLayer } from './gantt/layers';
import useGanttKeyboard from './gantt/useGanttKeyboard';
import { handledKeys } from './keyboardShortcuts';
import { ZOOM_ORDER, timelinePeriods } from '../utils/gantt-utils';
import { useWidth } from '../hooks/useWidth';

const LAG_GAP_HEIGHT = 14; // px; the task bar is 24px tall
/** Width of one character of the 9px bold lag label, and the padding it needs inside the box. */
const LAG_LABEL_CHAR_WIDTH = 6;
const LAG_LABEL_PADDING = 4;
/** How far above the lag box a label that does not fit is drawn. */
const LAG_LABEL_ABOVE_OFFSET = 11;
const LABEL_COL_MIN = 120;
const LABEL_COL_DEFAULT = 160;

// The row's level in the hierarchy, which sets its indentation: a project row's indent in the
// project tree, and a task one level in from its project's row, and one more for each group above it.
function getTaskDepth(row: GanttRow, allRows: GanttRow[], projectIndent: Map<string, number>): number {
  if (isProjectRow(row)) return row.indent;
  const indent = projectIndent.get(row.project);
  let depth = indent === undefined ? 0 : indent + 1;
  let current: GanttRow = row;
  while (current.parent !== null) {
    depth++;
    const parentSlug: string = current.parent;
    const parent = allRows.find(t => t.id === parentSlug);
    if (!parent) break;
    current = parent;
  }
  return depth;
}

/** Where a section's head pins, and its layer (layers.ts), which rises over the arrows once it is pinned. */
interface HeadPin { top: number; zIndex: number }

/**
 * Renders the sections, each one container holding its project's row and the rows under it, so
 * the row is sticky only within its section. Both columns render through this, so they hold the
 * same rows in the same order. renderRow gets a section's head's pin, null for other rows.
 */
function renderBlocks(
  blocks: GanttBlock[],
  sectionTestId: string,
  rowHeight: number,
  headLayer: (id: string, depth: number) => number,
  renderRow: (row: GanttRow, index: number, pin: HeadPin | null) => React.ReactNode,
): React.ReactNode[] {
  return blocks.map(block => block.kind === 'row'
    ? renderRow(block.row, block.index, null)
    : (
      // No box, position or stacking context of its own, so the rows keep their y and every head's
      // layer is set against the arrows.
      <div key={block.head.id} data-testid={`${sectionTestId}-${block.head.id}`}>
        {renderRow(block.head, block.index, { top: pinnedTop(block.depth, rowHeight), zIndex: headLayer(block.head.id, block.depth) })}
        {renderBlocks(block.items, sectionTestId, rowHeight, headLayer, renderRow)}
      </div>
    ));
}

export interface GanttChartProps {
  /** Scroll focus date (yyyy-MM-dd); defaults to the data date in New York. */
  currentDate?: string;
  scrollTrigger?: number;
}

export default function GanttChart({ currentDate, scrollTrigger }: GanttChartProps) {
  const {
    zoomLevel,
    filterState,
    activeTab,
  } = useDashboardContext();

  return (
    <GanttProvider
      zoomLevel={zoomLevel}
      showSlack={filterState.show.slack}
      showCriticalPath={filterState.show.criticalPath}
      currentDate={currentDate}
    >
      <GanttChartInner isVisible={activeTab === 'gantt'} scrollTrigger={scrollTrigger} showToday={filterState.show.today !== false} />
    </GanttProvider>
  );
}

function GanttChartInner({ isVisible, scrollTrigger, showToday = true }: { isVisible?: boolean; scrollTrigger?: number; showToday?: boolean }) {
  const ctx = useGanttContext();
  const [legendVisible, setLegendVisible] = useState(false);
  const [labelWidth, setLabelWidth] = useState(LABEL_COL_DEFAULT);
  const chartAreaRef = useRef<HTMLDivElement | null>(null);
  const labelColRef = useRef<HTMLDivElement>(null);
  // The chart area's width sets the scale, so each zoom shows its span on any window and
  // follows the window to a screen of another size.
  const [measureChartArea, chartAreaWidth] = useWidth<HTMLDivElement>();
  const chartAreaRefs = useCallback((element: HTMLDivElement | null) => {
    chartAreaRef.current = element;
    measureChartArea(element);
  }, [measureChartArea]);

  const handleResizeMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = labelWidth;

    const onMouseMove = (moveEvent: MouseEvent) => {
      const delta = moveEvent.clientX - startX;
      const maxWidth = Math.min(350, window.innerWidth * 0.30);
      const newWidth = Math.max(LABEL_COL_MIN, Math.min(maxWidth, startWidth + delta));
      setLabelWidth(newWidth);
    };

    const onMouseUp = () => {
      document.removeEventListener('mousemove', onMouseMove);
      document.removeEventListener('mouseup', onMouseUp);
    };

    document.addEventListener('mousemove', onMouseMove);
    document.addEventListener('mouseup', onMouseUp);
  }, [labelWidth]);

  const { setChartWidth } = ctx;
  useEffect(() => { setChartWidth?.(chartAreaWidth); }, [setChartWidth, chartAreaWidth]);

  const {
    tasks,
    visibleTasks,
    arrows,
    selectTask,
    effectivePxPerDay,
    effectiveZoom,
    getBarLeft,
    getBarWidth,
    rowHeight,
    dataDate,
    getDateLeft,
    getInstantX,
    hourLevel,
    globalOriginDate,
    focusPeriod,
  } = ctx;

  // The Gantt's keyboard: the keys keyboardShortcuts.ts lists for the Gantt, which the
  // legend also shows. Navigation moves over task rows, zoom goes through the shared zoom
  // level so the toolbar follows, and typing in a field is left alone.
  const dashboard = useDashboardContext();
  const taskRows = useMemo(() => visibleTasks.filter(r => !isProjectRow(r)) as { id: string; parent: string | null }[], [visibleTasks]);
  const stepZoom = useCallback((delta: 1 | -1) => {
    const idx = ZOOM_ORDER.indexOf(effectiveZoom);
    const next = ZOOM_ORDER[idx + delta];
    if (idx === -1 || next === undefined) return;
    dashboard.setZoomLevel(next.charAt(0).toUpperCase() + next.slice(1));
  }, [effectiveZoom, dashboard]);
  const { handleKeyDown: handleGanttKey } = useGanttKeyboard({
    visibleTasks: taskRows,
    selectedTaskSlug: dashboard.selectedTaskSlug,
    selectTask: dashboard.selectTask,
    toggleTaskExpanded: dashboard.toggleTaskExpanded,
    handleZoomIn: () => stepZoom(1),
    handleZoomOut: () => stepZoom(-1),
    isSummary: dashboard.isSummary,
  });
  useEffect(() => {
    if (isVisible === false) return;
    const keys = handledKeys('gantt');
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return;
      if (e.ctrlKey || e.altKey || e.metaKey || !keys.has(e.key)) return;
      e.preventDefault();
      handleGanttKey(e);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [isVisible, handleGanttKey]);

  // The date at the task column's edge, as days past a calendar date. The chart keeps it at the edge
  // when the scale or the origin changes (a resize, a drag of the label column, a filter), and moves
  // it only on a step, a zoom, or showing the tab. A ref, so a scroll re-renders nothing.
  const edge = useRef<{ date: string; days: number } | null>(null);
  // Where the chart last scrolled the area to, as the browser holds it. The browser keeps the scroll in
  // whole device pixels, so the scroll event a placement causes reads up to a pixel short of the edge;
  // noted as the edge, that loss would add up over each width a drag or a resize passes through.
  const placed = useRef<number | null>(null);
  const getDateLeftRef = useRef(getDateLeft);
  useLayoutEffect(() => {
    getDateLeftRef.current = getDateLeft;
    const el = chartAreaRef.current;
    if (!el || !edge.current) return;
    el.scrollLeft = getDateLeft(edge.current.date) + edge.current.days * effectivePxPerDay;
    placed.current = el.scrollLeft;
  }, [getDateLeft, effectivePxPerDay]);

  // Scrolls the start of the period holding the focus date to the task column's edge (hour 0 at
  // Day, Monday at Week, the 1st at Month), on a step, a zoom, and when the Gantt tab becomes active.
  useEffect(() => {
    const el = chartAreaRef.current;
    if (!el || isVisible === false) return;
    const scroll = () => {
      edge.current = { date: focusPeriod.start, days: 0 };
      el.scrollLeft = getDateLeftRef.current(focusPeriod.start);
      placed.current = el.scrollLeft;
    };
    scroll();
    // An element shown from display:none has no scroll dimensions until a full frame has
    // passed, and a scrollLeft set before then is silently ignored, so a scroll that did not
    // take runs again two animation frames later. One that took is left alone: run again, it
    // would undo a scroll made in those two frames, a reader's or a test's.
    if (Math.abs(el.scrollLeft - getDateLeftRef.current(focusPeriod.start)) < 1) return;
    let raf2: number;
    const raf1 = requestAnimationFrame(() => { raf2 = requestAnimationFrame(scroll); });
    return () => { cancelAnimationFrame(raf1); cancelAnimationFrame(raf2!); };
  }, [focusPeriod, isVisible, scrollTrigger]);

  /** Notes the date at the task column's edge, from the reader's scroll at the current scale. Two scrolls
   *  are not the reader's and are skipped: the browser's after a resize, before the scale follows the new
   *  width, and the chart's own placement, so the edge it placed stays exact. */
  const noteEdge = (el: HTMLElement) => {
    if (el.clientWidth > 0 && Math.abs(el.clientWidth - chartAreaWidth) >= 1) return;
    if (el.scrollLeft === placed.current) return;
    placed.current = null;
    edge.current = { date: globalOriginDate, days: el.scrollLeft / effectivePxPerDay };
  };

  const sections = useMemo(() => buildSections(visibleTasks), [visibleTasks]);

  // Which project rows are pinned, from the scroll: a pinned row rises over the arrows, and one in
  // its place stays under them (layers.ts). The set changes only as a row pins or unpins.
  const heads = useMemo(() => sectionHeads(sections), [sections]);
  const maxDepth = useMemo(() => heads.reduce((max, head) => Math.max(max, head.depth), 0), [heads]);
  const [pinnedHeads, setPinnedHeads] = useState<ReadonlySet<string>>(() => new Set());
  const updatePinned = useCallback((scrollTop: number) => {
    const next = heads.filter(head => isPinned(head, scrollTop, rowHeight)).map(head => head.id);
    setPinnedHeads(prev => prev.size === next.length && next.every(id => prev.has(id)) ? prev : new Set(next));
  }, [heads, rowHeight]);
  useLayoutEffect(() => { updatePinned(chartAreaRef.current?.scrollTop ?? 0); }, [updatePinned]);
  const headLayer = useCallback((id: string, depth: number) =>
    pinnedHeads.has(id) ? pinnedRowLayer(depth, maxDepth) : PROJECT_ROW_LAYER, [pinnedHeads, maxDepth]);

  const isSummaryTask = (row: GanttRow) => isProjectRow(row) || tasks.some(t => t.parent === row.id);

  const projectIndent = useMemo(() => new Map(visibleTasks.flatMap(r =>
    isProjectRow(r) ? [[r.project, r.indent] as [string, number]] : [])), [visibleTasks]);

  // The today marker sits at the file's data date: at day and week zoom the instant
  // itself, otherwise mid-day of its New York date.
  const todayLeft = hourLevel
    ? getInstantX(dataDate)
    : getDateLeft(dateInNY(dataDate)) + effectivePxPerDay / 2;

  // Where the timeline ends, the width of everything in the chart area: the end of the period, at
  // this zoom, holding the last finish among the rows shown, or as far past that period's start as
  // the area is wide, so it can scroll to the task column's edge and fill the area; and as far past
  // the focus period's start, so a step past the last task still brings its period to the edge.
  const chartContentWidth = useMemo(() => {
    const areaWidth = chartAreaWidth > 0 ? chartAreaWidth : 800;
    let maxX = getDateLeft(focusPeriod.start) + areaWidth;
    for (const task of visibleTasks) {
      const right = getBarLeft(task) + getBarWidth(task);
      if (right > maxX) maxX = right;
    }
    const last = timelinePeriods(effectiveZoom, visibleTasks)?.last;
    if (last !== undefined) {
      maxX = Math.max(maxX, getDateLeft(last.next), getDateLeft(last.start) + areaWidth);
    }
    return maxX;
  }, [visibleTasks, getBarLeft, getBarWidth, getDateLeft, effectiveZoom, chartAreaWidth, focusPeriod]);

  // The chart area's horizontal scrollbar, where the system draws one in the layout: the label column
  // ends in a spacer as tall, so both columns scroll the same height and the last rows stay aligned.
  const [hScrollbarHeight, setHScrollbarHeight] = useState(0);
  useEffect(() => {
    const el = chartAreaRef.current;
    if (el) setHScrollbarHeight(el.offsetHeight - el.clientHeight);
  }, [chartAreaWidth, chartContentWidth]);

  // Lag hours drawn at 8 working hours to a day (display only)
  const lagHoursToPx = (hours: number) => (hours / 8) * effectivePxPerDay;

  return (
    <div
      data-testid="gantt-chart"
      style={{
        display: 'grid',
        gridTemplateColumns: `${labelWidth}px 1fr`,
        gridTemplateRows: '1fr auto',
        position: 'relative',
        height: '100%',
      }}
    >
      <div
        ref={labelColRef}
        onWheel={(e) => {
          if (chartAreaRef.current) {
            chartAreaRef.current.scrollTop += e.deltaY;
            chartAreaRef.current.scrollLeft += e.deltaX;
          }
        }}
        style={{
          position: 'relative',
          overflow: 'hidden',
          minHeight: 0,
          borderRightColor: border,
          borderRightWidth: '1px',
          borderRightStyle: 'solid',
        }}
      >
        <div
          data-testid="gantt-corner-cell"
          style={{
            position: 'sticky',
            top: 0,
            left: 0,
            zIndex: HEADER_LAYER,
            height: '32px',
            display: 'flex',
            alignItems: 'center',
            paddingLeft: '8px',
            fontSize: '10px',
            fontWeight: 600,
            color: textMuted,
            backgroundColor: bgCard,
            borderBottomColor: border,
            borderBottomWidth: '1px',
            borderBottomStyle: 'solid',
          }}
        >
          TASK
        </div>
        {/* The rows paint in their own stacking context, under the corner cell (layers.ts). */}
        <div data-testid="gantt-labels" style={{ isolation: 'isolate' }}>
        {renderBlocks(sections, 'gantt-section-label', rowHeight, headLayer, (row, _idx, pin) => {
          const projectRow = isProjectRow(row);
          const depth = getTaskDepth(row, tasks, projectIndent);
          const paddingLeft = depth * 12 + 8;
          return (
            <div
              key={row.id}
              data-testid={`gantt-label-${row.id}`}
              title={row.title}
              style={{
                height: `${rowHeight}px`,
                display: 'flex',
                alignItems: 'center',
                paddingLeft: `${paddingLeft}px`,
                fontSize: '12px',
                color: projectRow ? textSecondary : textPrimary,
                fontWeight: projectRow ? 600 : undefined,
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                // Sticky below the header within its section, as the project's row in the chart area is.
                ...(pin !== null ? {
                  position: 'sticky' as const,
                  top: `${pin.top}px`,
                  zIndex: pin.zIndex,
                  backgroundColor: bgRowAlt,
                } : {}),
              }}
            >
              {isSummaryTask(row) && (
                <span
                  data-testid={`gantt-chevron-${row.id}`}
                  onClick={() => ctx.toggleTaskExpanded(row.id)}
                  style={{ width: '16px', flexShrink: 0, cursor: 'pointer' }}
                >
                  {ctx.expandedTaskSlugs.has(row.id) ? '\u25BC' : '\u25B6'}
                </span>
              )}
              {/* Long titles are cut with an ellipsis by the cell's CSS; the full title is the cell's title attribute */}
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                <MathText>{row.title}</MathText>
              </span>
            </div>
          );
        })}
        </div>
        <div data-testid="gantt-scrollbar-spacer" aria-hidden style={{ height: `${hScrollbarHeight}px` }} />
        <div
          data-testid="gantt-label-resize-handle"
          onMouseDown={handleResizeMouseDown}
          style={{
            position: 'absolute',
            right: 0,
            top: 0,
            width: '4px',
            height: '100%',
            cursor: 'col-resize',
            zIndex: RESIZE_HANDLE_LAYER,
            backgroundColor: 'transparent',
          }}
          onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.backgroundColor = border; }}
          onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.backgroundColor = 'transparent'; }}
        />
      </div>

      <div
        data-testid="gantt-chart-area"
        ref={chartAreaRefs}
        onClick={(e) => {
          // A click on empty chart area deselects; a click on a bar, arrow or lag is left to it.
          const t = e.target as HTMLElement;
          if (t.closest('[data-testid^="gantt-taskbar-"], [data-testid^="gantt-milestone-"], [data-testid^="arrow-"], [data-testid^="gantt-slack-"], [data-testid^="gantt-overrun-"], [data-testid^="lag-"]')) return;
          selectTask(null);
        }}
        onScroll={(e) => {
          const el = e.currentTarget;
          if (labelColRef.current) labelColRef.current.scrollTop = el.scrollTop;
          updatePinned(el.scrollTop);
          noteEdge(el);
        }}
        style={{
          overflow: 'auto',
          minHeight: 0,
        }}
      >
        {/* The header is sticky inside this scroll container */}
        <GanttHeader contentWidth={chartContentWidth} />

        {/* The content paints in its own stacking context, under the date header (layers.ts), and
            is cut at the timeline's end, so nothing drawn in it scrolls the area further. */}
        <div
          data-testid="gantt-chart-content"
          style={{ position: 'relative', isolation: 'isolate', width: chartContentWidth, overflowX: 'clip' }}
        >
        <div
          data-testid="gantt-grid-lines"
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: `${visibleTasks.length * rowHeight}px`,
            zIndex: ARROW_LAYER,
            pointerEvents: 'none',
          }}
        >
          {(() => {
            // Vertical dashed lines every seven days. Where the header shows weeks or days (month,
            // week and day zoom) they fall on the week splits, every Monday, so the grid continues
            // the header's weeks and its "U | M" line; coarser zooms keep their lines from the origin.
            const interval = effectivePxPerDay * 7;
            if (interval <= 0) return null;
            const totalRows = visibleTasks.length;
            const totalHeight = totalRows * rowHeight;
            const [oy, om, od] = globalOriginDate.split('-').map(Number) as [number, number, number];
            const originDow = new Date(Date.UTC(oy, om - 1, od)).getUTCDay();
            const showsWeeks = effectiveZoom === 'month' || effectiveZoom === 'week' || effectiveZoom === 'day';
            const firstMondayX = showsWeeks ? ((8 - originDow) % 7) * effectivePxPerDay : 0;
            const lines = [];
            for (let x = firstMondayX === 0 ? interval : firstMondayX; x < chartContentWidth + interval; x += interval) {
              lines.push(
                <div
                  key={`grid-${x}`}
                  data-testid="gantt-grid-line"
                  style={{
                    position: 'absolute',
                    left: x,
                    top: 0,
                    width: '1px',
                    height: totalHeight || '100%',
                    borderLeft: `1px dashed ${border}`,
                  }}
                />
              );
            }
            return lines;
          })()}
        </div>

        {showToday && <div
          data-testid="today-marker"
          style={{
            position: 'absolute',
            left: todayLeft,
            top: 0,
            width: '2px',
            height: `${visibleTasks.length * rowHeight}px`,
            backgroundColor: selectionToken,
            zIndex: TODAY_LAYER,
            pointerEvents: 'none',
          }}
        />}

        {renderBlocks(sections, 'gantt-section-chart', rowHeight, headLayer, (row, idx, pin) => {
          const projectRow = isProjectRow(row);
          return (
            <div
              key={row.id}
              data-testid={`task-row-${row.id}`}
              style={{
                backgroundColor: projectRow ? bgRowAlt : (idx % 2 === 0 ? bgPage : bgRowAlt),
                minWidth: chartContentWidth,
                ...(pin !== null ? {
                  position: 'sticky' as const,
                  top: `${pin.top}px`,
                  zIndex: pin.zIndex,
                  borderLeftWidth: '3px',
                  borderLeftStyle: 'solid' as const,
                  borderLeftColor: border,
                } : {}),
              }}
            >
              <TaskRow
                task={row}
                rowIndex={idx}
                isSummary={isSummaryTask(row)}
                suppressBarLabel={projectRow}
              />
            </div>
          );
        })}

        <div data-testid="gantt-arrow-layer">
          <ArrowLayer />
        </div>

        {/* Lag gaps: finish-to-start only, from the predecessor's finish */}
        {arrows.map((arrow) => {
          if (arrow.lagHours === 0) return null;

          const sourceTask = tasks.find((t) => t.id === arrow.sourceSlug);
          const targetTask = tasks.find((t) => t.id === arrow.targetSlug);
          if (!sourceTask || !targetTask) return null;
          const targetRowIndex = visibleTasks.indexOf(targetTask);
          if (targetRowIndex === -1) return null;

          const sourceRight = getBarLeft(sourceTask) + getBarWidth(sourceTask);

          return (
            <LagGap
              key={`lag-${arrow.id}`}
              arrowId={arrow.id}
              sourceSlug={arrow.sourceSlug}
              selectedTaskSlug={ctx.selectedTaskSlug}
              lagHours={arrow.lagHours}
              left={sourceRight}
              width={lagHoursToPx(arrow.lagHours)}
              topOffset={targetRowIndex * rowHeight}
              rowHeight={rowHeight}
              selectTask={selectTask}
            />
          );
        })}

        </div>{/* end content wrapper */}
      </div>{/* end chart area */}

      <div style={{ gridColumn: '1 / -1' }}>
        <Legend
          visible={legendVisible}
          onToggle={() => setLegendVisible(!legendVisible)}
        />
      </div>

      {/* Renders nothing while no tooltip is shown */}
      <GanttTooltip />
    </div>
  );
}

interface LagGapProps {
  arrowId: string;
  sourceSlug: string;
  selectedTaskSlug: string | null;
  lagHours: number;
  left: number;
  width: number;
  topOffset: number;
  rowHeight: number;
  selectTask: (slug: string | null) => void;
}

function LagGap({
  arrowId,
  sourceSlug,
  selectedTaskSlug,
  lagHours,
  left,
  width,
  topOffset,
  rowHeight,
  selectTask,
}: LagGapProps) {
  const [hovered, setHovered] = useState(false);

  const handleClick = () => {
    if (selectedTaskSlug === sourceSlug) selectTask(null);
    else selectTask(sourceSlug);
  };

  const handleMouse = (e: React.MouseEvent) => {
    setHovered(e.type === 'mouseenter');
  };

  const borderColor = hovered ? selectionToken : arrowNonCritical;
  const borderWidth = hovered ? '2px' : '1px';

  const label = `+${lagHours}h`;
  // The label sits inside the box when it fits; a narrow box (short lag or a wide zoom)
  // would clip it, so it then sits above the box, centred on it, and stays whole.
  const labelFits = width >= label.length * LAG_LABEL_CHAR_WIDTH + LAG_LABEL_PADDING;
  const boxTop = topOffset + (rowHeight - LAG_GAP_HEIGHT) / 2;

  return (
    <>
    <div
      data-testid={`lag-gap-${arrowId}`}
      onClick={handleClick}
      onMouseEnter={handleMouse}
      onMouseLeave={handleMouse}
      style={{
        position: 'absolute',
        left,
        top: boxTop,
        width,
        height: '14px',
        borderColor,
        borderWidth,
        borderStyle: 'solid',
        overflow: 'hidden',
        cursor: 'pointer',
        // The arrows' layer and later in the page, so the label stays readable where an arrow
        // passes through the box, and under a pinned project row.
        zIndex: ARROW_LAYER,
      }}
    >
      <svg
        width="100%"
        height="100%"
        style={{ position: 'absolute', left: 0, top: 0 }}
      >
        <defs>
          <pattern
            id={`lag-hatching-${arrowId}`}
            width="6"
            height="6"
            patternUnits="userSpaceOnUse"
          >
            <rect width="6" height="6" fill={arrowNonCritical} opacity={0.15} />
            <path
              d="M0,6 L6,0"
              stroke={arrowNonCritical}
              strokeWidth="1"
              opacity={0.3}
            />
          </pattern>
        </defs>
        <rect
          width="100%"
          height="100%"
          fill={`url(#lag-hatching-${arrowId})`}
        />
      </svg>

      {/* The lag in hours, as the file carries it */}
      {labelFits && (
        <span
          data-testid={`lag-label-${arrowId}`}
          data-placement="inside"
          style={{
            position: 'absolute',
            left: '50%',
            top: '50%',
            transform: 'translate(-50%, -50%)',
            fontWeight: '700',
            fontSize: '9px',
            color: textPrimary,
            whiteSpace: 'nowrap',
          }}
        >
          {label}
        </span>
      )}
    </div>
    {!labelFits && (
      <span
        data-testid={`lag-label-${arrowId}`}
        data-placement="above"
        style={{
          position: 'absolute',
          left: left + width / 2,
          top: boxTop - LAG_LABEL_ABOVE_OFFSET,
          transform: 'translateX(-50%)',
          fontWeight: '700',
          fontSize: '9px',
          lineHeight: '10px',
          color: textPrimary,
          whiteSpace: 'nowrap',
          pointerEvents: 'none',
          zIndex: ARROW_LAYER,
        }}
      >
        {label}
      </span>
    )}
    </>
  );
}
