// The Gantt's paint order, bottom to top: one home for every z-index in its two columns.
//
// The chart's content (its rows, grid lines, today marker, arrows and lag boxes) and the label
// column's rows each paint in a stacking context of their own (isolation: isolate), so nothing in
// them paints over the date header or the corner cell, which sit above them in the column. Inside
// the content, a project row in its place lies under the arrows, so an arrow that crosses or ends
// on it shows; once pinned, it rises over everything else there, so the content scrolls beneath
// it as beneath the header. Pinned rows stack by depth, an outer project's over a sub-project's,
// so a sub-project's row scrolls off under its parent's.

/** A project row in its place among the rows. */
export const PROJECT_ROW_LAYER = 1;
/** The grid lines, the arrows and the lag boxes, in that page order, above the rows and bars they link. */
export const ARROW_LAYER = 2;
/** The today marker, above the arrows. */
export const TODAY_LAYER = 3;
/** The date header over the chart's content, and the corner cell over the label column's rows. */
export const HEADER_LAYER = 2;
/** The handle that resizes the label column, over the corner cell. */
export const RESIZE_HANDLE_LAYER = 3;

/** A pinned project row's layer, over the today marker: the shallower the row, the higher. */
export function pinnedRowLayer(depth: number, maxDepth: number): number {
  return TODAY_LAYER + 1 + maxDepth - depth;
}
