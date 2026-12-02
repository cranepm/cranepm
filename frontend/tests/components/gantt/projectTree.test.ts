// The project tree the Gantt nests its project rows by: each project once, under its one parent,
// with its tasks and its sub-projects.
import { buildProjectTree, isBeneath, nestProjectRows, type ProjectPlace } from '../../../src/components/gantt/projectTree';
import type { Project, Task } from '../../../src/context/DashboardContext';
import { makeProject, makeTask } from '../../fixtures/factories';

// Made-up ids: r the root, a and b under it, c and s under a, x under a group of b.
const project = (id: string, parent: string | null = null): Project => makeProject({ id, name: `P ${id}`, parent });
const task = (id: string, projectId: string, extra: Partial<Task> = {}): Task =>
  makeTask({ id, project: projectId, title: id, ...extra });

const PROJECTS = [
  project('r0000000'),
  project('a0000000', 'r0000000'),
  project('b0000000', 'r0000000'),
  project('c0000000', 'a0000000'),
  project('s0000000', 'a0000000'),
  project('x0000000', 'g0000000'),
];
const TASKS = [
  task('a0000001', 'a0000000'),
  task('g0000000', 'b0000000', { kind: 'group' }),
  task('g0000001', 'b0000000', { parent: 'g0000000' }),
  task('b0000001', 'b0000000'),
  task('s0000001', 's0000000', { critical: true }),
  task('x0000001', 'x0000000'),
];
const TREE = buildProjectTree(PROJECTS, TASKS);

/** The rows nestProjectRows gives, as `id/depth/indent` for project rows and the id for tasks. */
function shape(options: { expanded?: string[]; shows?: (id: string) => boolean; shown?: (id: string) => boolean } = {}): string[] {
  const expanded = new Set(options.expanded ?? ['r0000000', 'a0000000', 'b0000000', 'g0000000', 's0000000', 'c0000000', 'x0000000']);
  const shown = options.shown ?? (() => true);
  const visible = (t: Task) => shown(t.id) && (t.parent === null || expanded.has(t.parent));
  return nestProjectRows<string>({
    tree: TREE,
    shows: options.shows ?? (() => true),
    expanded,
    ownRows: id => TASKS.filter(t => t.project === id && visible(t)),
    taskShown: shown,
    taskLevel: t => (t.parent === null ? 0 : 1),
    projectRow: (p: Project, place: ProjectPlace) => `${p.id}/${place.depth}/${place.indent}`,
  }).map(row => (typeof row === 'string' ? row : row.id));
}

describe('buildProjectTree', () => {
  it('finds the root, each project\'s children in the file\'s order and the parent each names', () => {
    expect(TREE.top.map(p => p.id)).toEqual(['r0000000']);
    expect(TREE.children.get('a0000000')!.map(c => c.project.id)).toEqual(['c0000000', 's0000000']);
    // A project under a group hangs from the group's project, by way of the group.
    expect(TREE.children.get('b0000000')!.map(c => [c.project.id, c.via])).toEqual([['x0000000', 'g0000000']]);
    expect(TREE.via.get('s0000000')).toBe('a0000000');
    expect(TREE.via.get('x0000000')).toBe('g0000000');
    expect(TREE.via.get('r0000000')).toBeNull();
  });

  it('finds the projects above each project on its one line up, and the tasks beneath each', () => {
    expect([...TREE.above.get('s0000000')!].sort()).toEqual(['a0000000', 'r0000000']);
    expect([...TREE.above.get('x0000000')!].sort()).toEqual(['b0000000', 'r0000000']);
    const beneathRoot = TASKS.filter(t => t.kind === 'task' && isBeneath(t, 'r0000000', TREE));
    expect(beneathRoot.map(t => t.id)).toEqual(['a0000001', 'g0000001', 'b0000001', 's0000001', 'x0000001']);
    expect(TASKS.filter(t => t.critical && isBeneath(t, 'a0000000', TREE)).map(t => t.id)).toEqual(['s0000001']);
    expect(TASKS.filter(t => t.critical && isBeneath(t, 'b0000000', TREE))).toEqual([]);
    expect(TASKS.filter(t => t.critical && isBeneath(t, 'c0000000', TREE))).toEqual([]);
  });

  it('puts a project whose parent is absent at the top', () => {
    const tree = buildProjectTree([project('r0000000'), project('q0000000', 'zz000000')], []);
    expect(tree.top.map(p => p.id)).toEqual(['r0000000', 'q0000000']);
  });
});

describe('nestProjectRows', () => {
  it('nests each project under its parent, its own tasks first, a project under a group after the group\'s rows', () => {
    expect(shape()).toEqual([
      'r0000000/0/0',
      'a0000000/1/1', 'a0000001',
      'c0000000/2/2',
      's0000000/2/2', 's0000001',
      'b0000000/1/1', 'g0000000', 'g0000001',
      'x0000000/2/3', 'x0000001',
      'b0000001',
    ]);
  });

  it('gives each project one row and each task one row', () => {
    const rows = shape();
    for (const p of PROJECTS) expect(rows.filter(r => r.startsWith(`${p.id}/`))).toHaveLength(1);
    expect(new Set(rows).size).toBe(rows.length);
  });

  it('hides everything beneath a collapsed row, sub-projects and a project under a collapsed group too', () => {
    expect(shape({ expanded: ['r0000000', 'b0000000'] })).toEqual([
      'r0000000/0/0', 'a0000000/1/1', 'b0000000/1/1', 'g0000000', 'b0000001',
    ]);
    expect(shape({ expanded: [] })).toEqual(['r0000000/0/0']);
  });

  it('gives a filtered-out project\'s place to its children', () => {
    expect(shape({ shows: id => id !== 'a0000000' })).toEqual([
      'r0000000/0/0',
      'c0000000/1/1',
      's0000000/1/1', 's0000001',
      'b0000000/1/1', 'g0000000', 'g0000001', 'x0000000/2/3', 'x0000001', 'b0000001',
    ]);
  });

  it('puts a project under a group the filters hide after its parent\'s own rows', () => {
    const shown = (id: string) => id !== 'g0000000' && id !== 'g0000001';
    expect(shape({ shown })).toContain('x0000000/2/2');
    expect(shape({ shown }).slice(6, 9)).toEqual(['b0000000/1/1', 'b0000001', 'x0000000/2/2']);
  });
});
