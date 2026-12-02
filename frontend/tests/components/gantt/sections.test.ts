// The Gantt's sections: each project row heads one container with the visible rows under it.
import { buildSections, isPinned, pinnedTop, sectionHeads, DATE_HEADER_HEIGHT, type GanttBlock } from '../../../src/components/gantt/sections';
import { ARROW_LAYER, PROJECT_ROW_LAYER, TODAY_LAYER, pinnedRowLayer } from '../../../src/components/gantt/layers';
import type { GanttRow } from '../../../src/components/gantt/gantt-types';
import { makeTask } from '../../fixtures/factories';

const projectRow = (id: string, depth = 0, project = id) =>
  ({ rowKind: 'project', id, project, parent: null, title: id, depth }) as unknown as GanttRow;
const task = (id: string, project: string) => makeTask({ id, project, title: id });

/** A block as its ids: a row's id, or a section's head with its items. */
const shape = (blocks: GanttBlock[]): unknown[] => blocks.map(b => b.kind === 'row'
  ? `${b.row.id}@${b.index}`
  : { head: `${b.head.id}@${b.index}`, depth: b.depth, items: shape(b.items) });

describe('buildSections', () => {
  it('puts each project row and the tasks after it of that project in one section, keeping the row indices', () => {
    const rows = [projectRow('a'), task('a-1', 'a'), task('a-2', 'a'), projectRow('b'), projectRow('c'), task('c-1', 'c')];
    expect(shape(buildSections(rows))).toEqual([
      { head: 'a@0', depth: 0, items: ['a-1@1', 'a-2@2'] },
      { head: 'b@3', depth: 0, items: [] },
      { head: 'c@4', depth: 0, items: ['c-1@5'] },
    ]);
  });

  it('keeps a task whose project has no row outside every section, even after a project row', () => {
    const rows = [projectRow('a'), task('a-1', 'a'), task('x-1', 'x'), task('a-2', 'a')];
    // a-2 follows a row outside the section, so it stays outside too: the display order holds.
    expect(shape(buildSections(rows))).toEqual([
      { head: 'a@0', depth: 0, items: ['a-1@1'] },
      'x-1@2',
      'a-2@3',
    ]);
  });

  it('nests a sub-project\'s section in its parent\'s, and a later task of the parent closes it', () => {
    // r holds a, a holds c; a's task after c's section is a's again; b is r's second child.
    const rows = [projectRow('r'), projectRow('a', 1), task('a-1', 'a'), projectRow('c', 2), task('c-1', 'c'),
      task('a-2', 'a'), projectRow('b', 1), projectRow('s@b', 2, 's')];
    expect(shape(buildSections(rows))).toEqual([
      { head: 'r@0', depth: 0, items: [
        { head: 'a@1', depth: 1, items: ['a-1@2', { head: 'c@3', depth: 2, items: ['c-1@4'] }, 'a-2@5'] },
        { head: 'b@6', depth: 1, items: [{ head: 's@b@7', depth: 2, items: [] }] },
      ] },
    ]);
  });

  it('gives no sections for no rows', () => {
    expect(buildSections([])).toEqual([]);
  });
});

describe('pinnedTop', () => {
  it('pins a top-level head under the date header, and each nested head one row lower', () => {
    expect(pinnedTop(0, 48)).toBe(DATE_HEADER_HEIGHT);
    expect(pinnedTop(2, 48)).toBe(DATE_HEADER_HEIGHT + 96);
  });
});

describe('sectionHeads and isPinned', () => {
  // r holds a and b; a holds c; b is collapsed, its row alone.
  const rows = [projectRow('r'), projectRow('a', 1), task('a-1', 'a'), projectRow('c', 2), task('c-1', 'c'),
    task('a-2', 'a'), projectRow('b', 1)];
  const heads = sectionHeads(buildSections(rows));
  const head = (id: string) => heads.find(h => h.id === id)!;

  it('lists each head, outer first, with its index, depth and its section\'s rows', () => {
    expect(heads).toEqual([
      { id: 'r', index: 0, depth: 0, rows: 7 },
      { id: 'a', index: 1, depth: 1, rows: 5 },
      { id: 'c', index: 3, depth: 2, rows: 2 },
      { id: 'b', index: 6, depth: 1, rows: 1 },
    ]);
  });

  it('pins a head once the scroll moves it from its place, under the header and the heads holding it', () => {
    expect(isPinned(head('r'), 0, 48)).toBe(false);
    expect(isPinned(head('r'), 1, 48)).toBe(true);
    // c's place is row 3, and it pins two rows down, under r and a: from one row's scroll.
    expect(isPinned(head('c'), 48, 48)).toBe(false);
    expect(isPinned(head('c'), 49, 48)).toBe(true);
  });

  it('never pins a head whose section is its row alone, which scrolls off like any row', () => {
    expect(isPinned(head('b'), 1000, 48)).toBe(false);
  });
});

describe('pinnedRowLayer', () => {
  it('puts a pinned row over the arrows and the today marker, an outer one over the rows it holds', () => {
    const maxDepth = 2;
    expect(PROJECT_ROW_LAYER).toBeLessThan(ARROW_LAYER);
    expect(pinnedRowLayer(maxDepth, maxDepth)).toBeGreaterThan(TODAY_LAYER);
    expect(pinnedRowLayer(0, maxDepth)).toBeGreaterThan(pinnedRowLayer(1, maxDepth));
    expect(pinnedRowLayer(1, maxDepth)).toBeGreaterThan(pinnedRowLayer(2, maxDepth));
  });
});
