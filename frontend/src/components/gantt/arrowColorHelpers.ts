// Colour resolution for ArrowLayer.

import type { ArrowData } from './GanttProvider';
import {
  arrowNonCritical,
  criticalPath,
  selection,
} from '../../tokens';

// Colour precedence:
// 1 (lowest): non-critical, not selected -> arrowNonCritical
// 2: critical, not selected -> criticalPath
// 3: selected, non-critical -> selection
// 4 (highest): selected + critical -> dual-color dash

export function getArrowColor(
  arrow: ArrowData,
  isSelected: boolean = false,
  isDirectlyConnected: boolean = false,
): string {
  if ((isDirectlyConnected || isSelected) && !arrow.isCritical) return selection;
  if (arrow.isCritical) return criticalPath;
  return arrowNonCritical;
}

// The rank of each colour token where arrows share a segment; the highest is drawn.
export const COLOR_RANK: Record<string, number> = {
  [arrowNonCritical]: 1,
  [criticalPath]: 2,
  [selection]: 3,
};

export function isSelectedAndCritical(
  arrow: ArrowData,
  isInChain: boolean,
  isSelected: boolean = false,
): boolean {
  return (isInChain || isSelected) && arrow.isCritical;
}

/** Resolve highest-priority color and cross-project dashing for a group of arrows. */
export function resolveGroupStyle(
  group: ArrowData[],
  selectedTaskSlug: string | null,
  isTaskSelected: (slug: string) => boolean,
): { highestColor: string; allCrossProject: boolean } {
  let highestRank = 0;
  let highestColor = arrowNonCritical;
  let allCrossProject = true;
  for (const arrow of group) {
    const sel = isTaskSelected(arrow.sourceSlug) || isTaskSelected(arrow.targetSlug);
    const dc = arrow.sourceSlug === selectedTaskSlug || arrow.targetSlug === selectedTaskSlug;
    const color = getArrowColor(arrow, sel, dc);
    const rank = COLOR_RANK[color] ?? 0;
    if (rank > highestRank) { highestRank = rank; highestColor = color; }
    if (!arrow.isCrossProject) { allCrossProject = false; }
  }
  return { highestColor, allCrossProject };
}
