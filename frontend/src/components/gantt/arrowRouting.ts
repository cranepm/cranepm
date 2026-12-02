// Orthogonal routing of the Gantt's dependency arrows.

/** The arrowhead's length in px (ArrowLayer's markers: 8 x 8, tip at the path's end). */
export const ARROWHEAD = 8;
/** Clear run between the last turn and the back of the arrowhead. */
export const HEAD_GAP = 3;
/** Shortest horizontal stub out of the source before the first turn. */
export const MIN_EXIT = 2;
/** Stub out of the source before a close handoff's jog turns down. */
export const JOG = 8;
/** Longest step back a close handoff's jog may take between the rows. */
export const MAX_JOG_BACK = 24;

export interface Waypoint {
  x: number;
  y: number;
}

/** A finish-to-start dependency to route. */
export interface ArrowRoutingInput {
  id: string;
  sourceSlug: string;
  targetSlug: string;
  isCritical: boolean;
  isCrossProject: boolean;
}

export interface TaskBounds {
  id: string;
  left: number;
  right: number;
  centerY: number;
  top: number;
  bottom: number;
}

/** Whether a horizontal or vertical segment crosses a task bar. */
function segmentCollidesWithTask(
  p1: Waypoint, p2: Waypoint, task: TaskBounds,
): boolean {
  if (p1.y === p2.y) {
    // Horizontal segment. The comparisons are strict, so a row boundary, where the channels
    // between rows run, counts as clear, as it does for vertical segments.
    const segLeft = Math.min(p1.x, p2.x);
    const segRight = Math.max(p1.x, p2.x);
    return task.top < p1.y && task.bottom > p1.y &&
      segLeft < task.right && segRight > task.left;
  }
  if (p1.x === p2.x) {
    // Vertical segment: check if task overlaps vertically at this X
    const segTop = Math.min(p1.y, p2.y);
    const segBottom = Math.max(p1.y, p2.y);
    return task.left <= p1.x && task.right >= p1.x &&
      segTop < task.bottom && segBottom > task.top;
  }
  return false;
}

/** Whether any segment of a route crosses a bar other than the source's and the target's. */
function routeCollidesWithAnyTask(
  waypoints: Waypoint[], source: TaskBounds, target: TaskBounds,
  allTasks: TaskBounds[],
): boolean {
  const intermediates = allTasks.filter(t => t.id !== source.id && t.id !== target.id);
  for (let i = 0; i < waypoints.length - 1; i++) {
    for (const task of intermediates) {
      if (segmentCollidesWithTask(waypoints[i]!, waypoints[i + 1]!, task)) {
        return true;
      }
    }
  }
  return false;
}

/**
 * A U-shape candidate for a given channelY.
 * Scopes rightClearX to tasks in the right vertical segment's Y range
 * (sourceY ↔ channelY) and leftClearX to tasks in the left vertical
 * segment's Y range (channelY ↔ targetY). This per-segment scoping
 * allows candidates with channels far from intermediate blockers to
 * produce shorter paths.
 * Returns waypoints and total Manhattan path length.
 */
function buildUShapeCandidate(
  channelY: number,
  exitX: number, sourceY: number,
  entryX: number, targetY: number,
  source: TaskBounds, target: TaskBounds,
  allTasks: TaskBounds[],
  CLEARANCE: number,
): { waypoints: Waypoint[]; totalLength: number; hasCollision: boolean } {
  const intermediates = allTasks.filter(t => t.id !== source.id && t.id !== target.id);

  // Right vertical segment: sourceY ↔ channelY
  const rightMinY = Math.min(sourceY, channelY);
  const rightMaxY = Math.max(sourceY, channelY);
  const rightSpanTasks = intermediates.filter(t =>
    t.top < rightMaxY && t.bottom > rightMinY,
  );
  // Source and target must ALWAYS be cleared because vertical segments
  // can cross through either bar's row (e.g., left vertical at leftClearX
  // spans from channelY to targetY, which may pass through source's row).
  const rightClearX = Math.max(
    source.right, target.right,
    ...rightSpanTasks.map(t => t.right),
  ) + CLEARANCE;

  // Left vertical segment: channelY ↔ targetY
  const leftMinY = Math.min(channelY, targetY);
  const leftMaxY = Math.max(channelY, targetY);
  const leftSpanTasks = intermediates.filter(t =>
    t.top < leftMaxY && t.bottom > leftMinY,
  );
  const leftClearX = Math.min(
    source.left, target.left,
    ...leftSpanTasks.map(t => t.left),
  ) - CLEARANCE;

  const waypoints: Waypoint[] = [
    { x: exitX, y: sourceY },
    { x: rightClearX, y: sourceY },
    { x: rightClearX, y: channelY },
    { x: leftClearX, y: channelY },
    { x: leftClearX, y: targetY },
    { x: entryX, y: targetY },
  ];

  // Manhattan path length
  let totalLength = 0;
  for (let i = 0; i < waypoints.length - 1; i++) {
    totalLength += Math.abs(waypoints[i + 1]!.x - waypoints[i]!.x)
                 + Math.abs(waypoints[i + 1]!.y - waypoints[i]!.y);
  }

  const hasCollision = routeCollidesWithAnyTask(waypoints, source, target, allTasks);

  return { waypoints, totalLength, hasCollision };
}

/**
 * A close handoff's route. Out of the source by JOG, down (or up) into the gutter next
 * to one of the two rows, back to ARROWHEAD + HEAD_GAP before the target, then into the
 * target along a horizontal run that clears the head. The first gutter whose route
 * crosses no other bar is used; null when neither is clear.
 */
function buildCloseHandoffJog(
  exitX: number, sourceY: number,
  approachX: number, entryX: number, targetY: number,
  source: TaskBounds, target: TaskBounds,
  allTasks: TaskBounds[],
): Waypoint[] | null {
  const down = targetY > sourceY;
  const channels = down
    ? [target.top - HEAD_GAP, source.bottom + HEAD_GAP]
    : [target.bottom + HEAD_GAP, source.top - HEAD_GAP];
  const turnX = exitX + JOG;
  for (const channelY of channels) {
    const waypoints: Waypoint[] = [
      { x: exitX, y: sourceY },
      { x: turnX, y: sourceY },
      { x: turnX, y: channelY },
      { x: approachX, y: channelY },
      { x: approachX, y: targetY },
      { x: entryX, y: targetY },
    ];
    if (!routeCollidesWithAnyTask(waypoints, source, target, allTasks)) return waypoints;
  }
  return null;
}

/**
 * The orthogonal route from the source's exit to the target's entry, as waypoints from first
 * to last: an L-shape where there is room for one and it crosses no other bar, a close
 * handoff's jog or a U-shape otherwise.
 */
export function computeRoute(
  _arrow: ArrowRoutingInput,
  source: TaskBounds,
  target: TaskBounds,
  allTasks: TaskBounds[],
): Waypoint[] {
  // Finish-to-start: exit at the source's right edge, enter at the target's left edge.
  const exitX = source.right;
  const entryX = target.left;
  const sourceY = source.centerY;
  const targetY = target.centerY;
  const CLEARANCE = 16;

  // The best U-shape among candidate channels. Local candidates (compact routes near the
  // source and target) are preferred; global fallbacks (below or above all tasks) are added
  // only when they differ, for tasks that surround the source and target on all sides.
  function buildOptimalUShape(): Waypoint[] {
    const betweenY = (source.bottom + target.top) / 2;

    // Local channel candidates: just above/below the source-target pair
    const localBelowY = Math.max(source.bottom, target.bottom) + CLEARANCE;
    const localAboveY = Math.min(source.top, target.top) - CLEARANCE;

    const candidates = [
      { ...buildUShapeCandidate(localBelowY, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE), preference: 0 },
      { ...buildUShapeCandidate(betweenY, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE), preference: 1 },
      { ...buildUShapeCandidate(localAboveY, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE), preference: 2 },
    ];

    // Gutter-based intermediate candidates for cross-group dependencies.
    // Find gaps between consecutive task bars in the source-target Y range.
    // Each gap midpoint is a candidate channelY whose horizontal segment
    // avoids intermediate task bars without routing to global chart boundaries.
    const rangeTop = Math.min(source.top, target.top);
    const rangeBottom = Math.max(source.bottom, target.bottom);
    const intermediates = allTasks.filter(t =>
      t.id !== source.id && t.id !== target.id &&
      t.top < rangeBottom && t.bottom > rangeTop,
    );

    if (intermediates.length > 0) {
      const sorted = [...intermediates].sort((a, b) => a.top - b.top);
      const gutterYs: number[] = [];

      // Leading edge: boundary between source/target bar and first intermediate.
      // Use the intermediate's .top (exact boundary), not the midpoint: midpoints
      // of edge gaps fall inside source/target bars and get filtered out.
      if (sorted[0]!.top > rangeTop) {
        gutterYs.push(sorted[0]!.top);
      }
      // Interior: gaps or boundaries between consecutive intermediate tasks.
      // Use >= to include zero-width boundaries (contiguous rows touching at
      // taskN.bottom = taskN+1.top). With strict horizontal collision detection,
      // these boundary Y values are valid collision-free channel positions.
      for (let i = 0; i < sorted.length - 1; i++) {
        if (sorted[i + 1]!.top >= sorted[i]!.bottom) {
          gutterYs.push((sorted[i]!.bottom + sorted[i + 1]!.top) / 2);
        }
      }
      // Trailing edge: boundary between last intermediate and source/target bar.
      if (sorted[sorted.length - 1]!.bottom < rangeBottom) {
        gutterYs.push(sorted[sorted.length - 1]!.bottom);
      }

      // Deduplicate against existing local candidates (within 1px tolerance)
      // and exclude gutters that fall inside source or target bars
      const existingYs = [localBelowY, betweenY, localAboveY];
      const uniqueGutterYs = gutterYs.filter(gy =>
        !existingYs.some(ey => Math.abs(gy - ey) < 1) &&
        !(gy > source.top && gy < source.bottom) &&
        !(gy > target.top && gy < target.bottom),
      );

      for (let i = 0; i < uniqueGutterYs.length; i++) {
        candidates.push({
          ...buildUShapeCandidate(uniqueGutterYs[i]!, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE),
          preference: 10 + i,
        });
      }
    }

    // Global fallback: guaranteed collision-free horizontal channel (clears ALL tasks).
    // High preference values ensure these are last resort after local + gutter candidates.
    const globalBelowY = Math.max(...allTasks.map(t => t.bottom)) + CLEARANCE;
    const globalAboveY = Math.min(...allTasks.map(t => t.top)) - CLEARANCE;

    if (globalBelowY !== localBelowY) {
      candidates.push(
        { ...buildUShapeCandidate(globalBelowY, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE), preference: 100 },
      );
    }
    if (globalAboveY !== localAboveY) {
      candidates.push(
        { ...buildUShapeCandidate(globalAboveY, exitX, sourceY, entryX, targetY, source, target, allTasks, CLEARANCE), preference: 101 },
      );
    }

    // Prefer collision-free routes; among those, shortest path; tiebreak by preference
    candidates.sort((a, b) => {
      if (a.hasCollision !== b.hasCollision) return a.hasCollision ? 1 : -1;
      return a.totalLength - b.totalLength || a.preference - b.preference;
    });
    return candidates[0]!.waypoints;
  }

  // Exit near or past entry, with no room for an L-shape whose last segment clears the head
  // after a short exit stub.
  const approachX = entryX - ARROWHEAD - HEAD_GAP;
  if (approachX < exitX + MIN_EXIT) {
    // A close handoff (the successor starts at or just before the predecessor's drawn
    // end, e.g. a same-day handoff whose gap is narrower than the arrowhead) drops between
    // the two rows with a short step back, instead of looping around both bars.
    if (exitX + JOG - approachX <= MAX_JOG_BACK && sourceY !== targetY) {
      const jog = buildCloseHandoffJog(exitX, sourceY, approachX, entryX, targetY, source, target, allTasks);
      if (jog) return jog;
    }
    return buildOptimalUShape();
  }

  // L-shape: the vertical run turns at least ARROWHEAD + HEAD_GAP before the target, so the
  // last segment is horizontal and longer than the head, and the head never cuts the tail.
  const turnX = Math.min(exitX + CLEARANCE, entryX - ARROWHEAD - HEAD_GAP);
  const lShape: Waypoint[] = [
    { x: exitX, y: sourceY },
    { x: turnX, y: sourceY },
    { x: turnX, y: targetY },
    { x: entryX, y: targetY },
  ];

  // An L-shape that crosses another bar becomes a U-shape.
  if (routeCollidesWithAnyTask(lShape, source, target, allTasks)) {
    return buildOptimalUShape();
  }

  return lShape;
}

/**
 * Convert an array of waypoints to an SVG path d attribute string.
 * Uses M and L commands only.
 */
export function waypointsToPath(waypoints: Waypoint[]): string {
  if (waypoints.length === 0) return '';
  const [first, ...rest] = waypoints;
  const parts = [`M${first!.x},${first!.y}`];
  for (const wp of rest) {
    parts.push(`L${wp.x},${wp.y}`);
  }
  return parts.join(' ');
}
