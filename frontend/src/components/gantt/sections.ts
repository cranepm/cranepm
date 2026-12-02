// The Gantt's sections: each project row heads a section holding the visible rows under it.
// A project row is sticky inside its section's container, so it stays pinned under the date
// header only while its section scrolls past, and scrolls off with it. The label column and the
// chart area render the same sections, so their rows stay aligned.

import { type GanttRow, type ProjectGanttRow, isProjectRow } from './gantt-types';

/** The date header's height in px, above which the project rows pin. */
export const DATE_HEADER_HEIGHT = 32;

/** A row in display order, with its index in the visible rows, which sets its stripe and its y. */
export interface GanttRowBlock {
  kind: 'row';
  row: GanttRow;
  index: number;
}

/** A project's row and the blocks under it, in display order, in one container. */
export interface GanttSectionBlock {
  kind: 'section';
  head: ProjectGanttRow;
  /** The head row's index in the visible rows. */
  index: number;
  /** How many sections hold this one; sets where its head pins. */
  depth: number;
  /** The rows under the head, and any sections nested in this one, in display order. */
  items: GanttBlock[];
}

export type GanttBlock = GanttRowBlock | GanttSectionBlock;

/**
 * Groups the visible rows into sections, keeping their order. Each project row heads a section,
 * nested in the section open above it at one less depth, so a sub-project's section sits inside
 * its parent's and its head pins one row below the parent's. A task joins the innermost open
 * section of its own project, closing any opened since; a task whose project has no open
 * section stays outside every section.
 */
export function buildSections(visibleRows: GanttRow[]): GanttBlock[] {
  const blocks: GanttBlock[] = [];
  const open: GanttSectionBlock[] = [];
  const into = (block: GanttBlock): void => {
    const holder = open[open.length - 1];
    (holder ? holder.items : blocks).push(block);
  };
  visibleRows.forEach((row, index) => {
    if (isProjectRow(row)) {
      const depth = Math.min(row.depth, open.length);
      open.length = depth;
      const section: GanttSectionBlock = { kind: 'section', head: row, index, depth, items: [] };
      into(section);
      open.push(section);
      return;
    }
    while (open.length > 0 && open[open.length - 1]!.head.project !== row.project) open.pop();
    into({ kind: 'row', row, index });
  });
  return blocks;
}

/** The top a section's head pins at: under the date header and the heads of the sections holding it. */
export function pinnedTop(depth: number, rowHeight: number): number {
  return DATE_HEADER_HEIGHT + depth * rowHeight;
}

/** A section's head, with what sets whether it is pinned: its index, its depth and its section's rows. */
export interface SectionHead {
  id: string;
  index: number;
  depth: number;
  /** The visible rows the section holds, its head among them. */
  rows: number;
}

/** Every section's head, outer before inner, in display order. */
export function sectionHeads(blocks: GanttBlock[]): SectionHead[] {
  const heads: SectionHead[] = [];
  const walk = (items: GanttBlock[]): number => {
    let rows = 0;
    for (const block of items) {
      if (block.kind === 'row') { rows += 1; continue; }
      const head: SectionHead = { id: block.head.id, index: block.index, depth: block.depth, rows: 0 };
      heads.push(head);
      head.rows = 1 + walk(block.items);
      rows += head.rows;
    }
    return rows;
  };
  walk(blocks);
  return heads;
}

/**
 * Whether a section's head is pinned at this scroll: moved from its place to stay under the date
 * header and the heads holding it. Each row is rowHeight tall, so its place follows from its index;
 * a head whose section is its row alone never moves.
 */
export function isPinned(head: SectionHead, scrollTop: number, rowHeight: number): boolean {
  return head.rows > 1 && scrollTop > (head.index - head.depth) * rowHeight;
}
