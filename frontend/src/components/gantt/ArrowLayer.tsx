import React, { useCallback } from 'react';
import { useGanttContext, type ArrowData } from './GanttProvider';
import { type GanttRow, isProjectRow } from './gantt-types';
import {
  arrowNonCritical,
  criticalPath,
  selection,
} from '../../tokens';
import { computeRoute, waypointsToPath } from './arrowRouting';
import type { TaskBounds, ArrowRoutingInput } from './arrowRouting';
import { getArrowColor, isSelectedAndCritical, resolveGroupStyle } from './arrowColorHelpers';
import { ARROW_LAYER } from './layers';

export default function ArrowLayer() {
  const ctx = useGanttContext();
  const {
    arrows,
    chain,
    effectiveZoom,
    hoveredArrowId,
    isTaskSelected,
    selectTask,
    getRowY,
    rowHeight,
  } = ctx;

  const ctxTasks = ctx.tasks;
  const taskMap = ctxTasks.length ? new Map(ctxTasks.map(t => [t.id, t])) : null;

  // JSDOM returns lowercase 'svg' for SVG-namespace elements.
  // Override tagName to return uppercase 'SVG' per HTML element convention.
  const svgRef = useCallback((node: SVGSVGElement | null) => {
    if (node) {
      Object.defineProperty(node, 'tagName', {
        get() { return 'SVG'; },
        configurable: true,
      });
    }
  }, []);

  if (effectiveZoom === 'year' || effectiveZoom === 'quarter') {
    return null;
  }

  // Identify merge targets (multiple arrows pointing to same target)
  const targetGroups = new Map<string, ArrowData[]>();
  for (const arrow of arrows) {
    const group = targetGroups.get(arrow.targetSlug) || [];
    group.push(arrow);
    targetGroups.set(arrow.targetSlug, group);
  }

  // Identify diverge sources (multiple arrows from same source)
  const sourceGroups = new Map<string, ArrowData[]>();
  for (const arrow of arrows) {
    const group = sourceGroups.get(arrow.sourceSlug) || [];
    group.push(arrow);
    sourceGroups.set(arrow.sourceSlug, group);
  }

  const getBarLeft = ctx.getBarLeft;
  const getBarWidth = ctx.getBarWidth;

  const visibleTasks = ctx.visibleTasks;
  const taskIndexMap = new Map<string, number>(
    visibleTasks.map((t, i) => [t.id, i]),
  );
  const visibleRowMap = new Map<string, GanttRow>(visibleTasks.map(t => [t.id, t]));

  // A row's bounds for computeRoute; null when the row is not visible.
  function makeTaskBounds(id: string): TaskBounds | null {
    // The id must be a task or a visible project row: an arrow promoted to a collapsed
    // ancestor may end at a project row, which is a visible row but not a task. With no
    // tasks at all, the id itself is passed.
    const rowObj = visibleRowMap.get(id);
    const taskObj = taskMap?.get(id);
    const projectRow = rowObj && isProjectRow(rowObj) ? rowObj : undefined;
    if (taskMap && !taskObj && !projectRow) return null;
    const posArg = (taskObj ?? projectRow ?? id) as GanttRow;
    const left = getBarLeft(posArg);
    const width = getBarWidth(posArg);
    const right = left + width;
    // A milestone is a 16px square rotated 45°: arrows meet its left and right vertices.
    const isMilestone = taskObj?.milestone === true;
    const DIAMOND_HALF_DIAGONAL = 8 * Math.sqrt(2); // ≈ 11.31px, half-diagonal of 16px square
    const diamondHalf = isMilestone ? DIAMOND_HALF_DIAGONAL : 0;
    const adjustedLeft = left - diamondHalf;
    const adjustedRight = isMilestone ? left + diamondHalf : right;
    // A collapsed task is not in visibleTasks: GanttProvider promotes its arrows, so it gets
    // no bounds rather than row 0's.
    const idx = taskIndexMap.get(id);
    if (idx === undefined && visibleTasks.length > 0) return null;
    const safeIdx = idx ?? 0;
    const top = getRowY(safeIdx);
    const bottom = top + rowHeight;
    const centerY = top + rowHeight / 2;
    return { id, left: adjustedLeft, right: adjustedRight, centerY, top, bottom };
  }

  // The bars arrows route around: task bars, not project summary bars.
  const allTaskBounds: TaskBounds[] = visibleTasks
    .filter(t => !isProjectRow(t))
    .map(t => makeTaskBounds(t.id))
    .filter((b): b is TaskBounds => b !== null);

  // An arrow's SVG path: out of the source's right end and into the target's left end, each
  // at the vertical centre of its row.
  function buildPath(arrow: ArrowData, trimLastX = 0): string | null {
    const routingInput: ArrowRoutingInput = {
      id: arrow.id,
      sourceSlug: arrow.sourceSlug,
      targetSlug: arrow.targetSlug,
      isCritical: arrow.isCritical,
      isCrossProject: arrow.isCrossProject,
    };
    const source = makeTaskBounds(arrow.sourceSlug);
    const target = makeTaskBounds(arrow.targetSlug);
    if (!source || !target) return null;
    let waypoints = computeRoute(routingInput, source, target, allTaskBounds);
    // trimLastX shortens the last segment, as the overlay path is shortened by the marker's
    // width. Finish-to-start arrows enter from the left, so the trim subtracts.
    if (trimLastX !== 0 && waypoints.length > 0) {
      const last = waypoints[waypoints.length - 1]!;
      const trimmedX = last.x - trimLastX;
      waypoints = [...waypoints.slice(0, -1), { ...last, x: trimmedX }];
    }
    return waypointsToPath(waypoints);
  }

  function getMarkerIdForArrow(arrow: ArrowData, inChain: boolean, selected: boolean, directlyConnected: boolean = false): string {
    if (isSelectedAndCritical(arrow, inChain, selected)) return 'marker-critical-selected';
    const color = getArrowColor(arrow, selected, directlyConnected);
    if (color === criticalPath) return 'marker-critical';
    if (color === selection) return 'marker-selected';
    return 'marker-non-critical';
  }

  // Render shared segments for merge (multiple arrows to same target)
  const mergeSegments: React.ReactNode[] = [];
  for (const [targetId, group] of targetGroups) {
    if (group.length < 2) continue;
    const { highestColor, allCrossProject } = resolveGroupStyle(group, ctx.selectedTaskSlug, isTaskSelected);
    const dashProps: Record<string, string> = allCrossProject ? { 'stroke-dasharray': '6,4' } : {};
    // makeTaskBounds places a milestone's entry at its left vertex.
    const mergeBounds = makeTaskBounds(targetId);
    if (!mergeBounds) continue;
    const entryX = mergeBounds.left;
    const mergeX = entryX - 16;
    const targetIdx = taskIndexMap.get(targetId) ?? 0;
    const targetY = getRowY(targetIdx) + rowHeight / 2;
    mergeSegments.push(
      <path key={`merge-${targetId}`} data-testid={`arrow-merge-${targetId}`}
        d={`M${mergeX},${targetY} L${entryX},${targetY}`}
        stroke={highestColor} strokeWidth="2" fill="none"
        style={{ stroke: highestColor }} {...dashProps} />
    );
  }

  // Render shared segments for diverge (multiple arrows from same source)
  const divergeSegments: React.ReactNode[] = [];
  for (const [sourceId, group] of sourceGroups) {
    if (group.length < 2) continue;
    const { highestColor, allCrossProject } = resolveGroupStyle(group, ctx.selectedTaskSlug, isTaskSelected);
    const dashProps: Record<string, string> = allCrossProject ? { 'stroke-dasharray': '6,4' } : {};
    const divRow = visibleRowMap.get(sourceId);
    const divTask = taskMap?.get(sourceId);
    const divProjectRow = divRow && isProjectRow(divRow) ? divRow : undefined;
    if (taskMap && !divTask && !divProjectRow) continue;
    const divPosArg = (divTask ?? divProjectRow ?? sourceId) as GanttRow;
    const exitX = getBarLeft(divPosArg) + getBarWidth(divPosArg);
    const divergeX = exitX + 16;
    const sourceIdx = taskIndexMap.get(sourceId) ?? 0;
    const sourceY = getRowY(sourceIdx) + rowHeight / 2;
    divergeSegments.push(
      <path key={`shared-${sourceId}`} data-testid={`arrow-shared-${sourceId}`}
        d={`M${exitX},${sourceY} L${divergeX},${sourceY}`}
        stroke={highestColor} strokeWidth="2" fill="none"
        style={{ stroke: highestColor }} {...dashProps} />
    );
  }

  return (
    <div data-testid="arrow-layer-svg" style={{ display: 'contents' }}>
    <svg
      ref={svgRef}
      data-testid="arrow-layer"
      style={{
        position: 'absolute', top: 0, left: 0,
        // Explicit content dimensions so the SVG covers all arrow paths
        // even when the chart area scrolls internally. Using 100% would
        // only cover the viewport, clipping arrows below the fold.
        width: `${Math.max(...allTaskBounds.map(b => b.right), 800) + 100}px`,
        height: `${visibleTasks.length * rowHeight}px`,
        pointerEvents: 'none',
        // Above a project row in its place, whose opaque background would hide the part of an
        // arrow attached to or crossing it, and under a pinned one (layers.ts).
        zIndex: ARROW_LAYER,
      }}
    >
      <defs>
        <marker
          id="marker-non-critical"
          data-testid="marker-non-critical"
          markerWidth="8"
          markerHeight="8"
          refX="8"
          refY="4"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L8,4 L0,8 Z" style={{ fill: arrowNonCritical }} />
        </marker>
        <marker
          id="marker-critical"
          data-testid="marker-critical"
          markerWidth="8"
          markerHeight="8"
          refX="8"
          refY="4"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L8,4 L0,8 Z" style={{ fill: criticalPath }} />
        </marker>
        <marker
          id="marker-selected"
          data-testid="marker-selected"
          markerWidth="8"
          markerHeight="8"
          refX="8"
          refY="4"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L8,4 L0,8 Z" style={{ fill: selection }} />
        </marker>
        <marker
          id="marker-critical-selected"
          data-testid="marker-critical-selected"
          markerWidth="8"
          markerHeight="8"
          refX="8"
          refY="4"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L8,4 L0,8 Z" style={{ fill: criticalPath }} />
        </marker>
      </defs>

      {mergeSegments}

      {divergeSegments}

      {/* Critical arrows sort last, so SVG paints them above the others */}
      {[...arrows].sort((a, b) => {
        const aPriority = a.isCritical ? 1 : 0;
        const bPriority = b.isCritical ? 1 : 0;
        return aPriority - bPriority;
      }).map(arrow => {
        const inChain = chain.has(arrow.sourceSlug) && chain.has(arrow.targetSlug);
        const arrowSelected = isTaskSelected(arrow.sourceSlug) || isTaskSelected(arrow.targetSlug);
        const directlyConnected = arrow.sourceSlug === ctx.selectedTaskSlug || arrow.targetSlug === ctx.selectedTaskSlug;
        const isDualColor = isSelectedAndCritical(arrow, inChain, arrowSelected);
        const color = getArrowColor(arrow, arrowSelected, directlyConnected);
        const isHovered = hoveredArrowId === arrow.id;
        const strokeWidth = isHovered ? '3' : '2';
        const markerId = getMarkerIdForArrow(arrow, inChain, arrowSelected, directlyConnected);
        const pathD = buildPath(arrow);
        if (!pathD) return null;
        // The overlay stops 8px short, the marker's width, so its colour does not show past the head.
        const overlayPathD = buildPath(arrow, 8);

        const promotedAttr = arrow.promotedFrom ? { 'data-promoted': 'true' } : {};
        const milestoneAttr = arrow.targetIsMilestone ? { 'data-target-type': 'milestone' } : {};

        if (isDualColor) {
          // Selected and critical: dashes alternating the critical and selection colours.
          const dashSize = arrow.isCrossProject ? '6,6' : '12,12';
          const dashOffset = arrow.isCrossProject ? '-6' : '-12';

          return (
            <g key={arrow.id} data-testid={`arrow-${arrow.id}`} strokeWidth={strokeWidth} style={{ pointerEvents: 'auto', cursor: 'pointer' }} onClick={() => selectTask(arrow.sourceSlug)} {...promotedAttr} {...milestoneAttr}>
              <path
                data-testid={`arrow-base-${arrow.id}`}
                d={pathD}
                stroke={criticalPath}
                strokeWidth={strokeWidth}
                fill="none"
                markerEnd="url(#marker-critical)"
                strokeDasharray={dashSize}
                style={{ stroke: criticalPath }}
              />
              <path
                data-testid={`arrow-overlay-${arrow.id}`}
                d={overlayPathD ?? undefined}
                stroke={selection}
                strokeWidth={strokeWidth}
                fill="none"
                strokeDasharray={dashSize}
                strokeDashoffset={dashOffset}
                style={{ stroke: selection }}
              />
            </g>
          );
        }

        const dashProps: Record<string, string> = {};
        if (arrow.isCrossProject) {
          dashProps['stroke-dasharray'] = '6,4';
        }

        return (
          <g
            key={arrow.id}
            data-testid={`arrow-${arrow.id}`}
            stroke={color}
            strokeWidth={strokeWidth}
            fill="none"
            style={{ stroke: color, pointerEvents: 'auto', cursor: 'pointer' }}
            onClick={() => selectTask(arrow.sourceSlug)}
            {...dashProps}
            {...promotedAttr}
            {...milestoneAttr}
          >
            {/* SVG draws markers on shapes such as a path, never on a g */}
            <path d={pathD} fill="none" markerEnd={`url(#${markerId})`} style={{ stroke: color }} />
          </g>
        );
      })}
    </svg>
    </div>
  );
}
