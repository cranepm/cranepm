// The project tree the Gantt nests its project rows by, from each project's parent in the file.
// Every project but the root has one parent (docs/SPEC.md section 3, Parents), so each project shows
// once, under its parent, holding its own tasks and its sub-projects.

import type { Project, Task } from '../../context/DashboardContext';

/** A project hanging from its parent: `via` is the parent as the project names it, its parent project or a group in it. */
export interface ProjectChild {
  project: Project;
  via: string;
}

export interface ProjectTree {
  /** Each project's children, in the file's order: the projects naming it, or a group in it, as their parent. */
  children: Map<string, ProjectChild[]>;
  /** The projects with no parent in the file, in the file's order: the root. */
  top: Project[];
  /** Each project's parent as it names it, its parent project or a group in it; null for a top project. */
  via: Map<string, string | null>;
  /** The projects above each project, on its one line up to the top. */
  above: Map<string, Set<string>>;
}

/**
 * The project tree from each project's parent. A parent that is a group stands for the group's
 * nearest project, `tasks` giving each group's project; a parent that is neither is not in the
 * file and is passed over, so a project whose parent is absent is at the top.
 */
export function buildProjectTree(projects: Project[], tasks: Task[]): ProjectTree {
  const byId = new Map(projects.map(p => [p.id, p]));
  const groupProject = new Map(tasks.filter(t => t.kind === 'group').map(t => [t.id, t.project]));
  const parentOf = new Map<string, { parent: string; via: string }>();
  for (const project of projects) {
    const via = project.parent;
    const parent = via === null ? undefined : byId.has(via) ? via : groupProject.get(via);
    if (via !== null && parent !== undefined && byId.has(parent)) parentOf.set(project.id, { parent, via });
  }

  const children = new Map<string, ProjectChild[]>();
  const top: Project[] = [];
  const viaOf = new Map<string, string | null>();
  for (const project of projects) {
    const up = parentOf.get(project.id);
    viaOf.set(project.id, up?.via ?? null);
    if (up === undefined) {
      top.push(project);
      continue;
    }
    const list = children.get(up.parent);
    if (list) list.push({ project, via: up.via });
    else children.set(up.parent, [{ project, via: up.via }]);
  }

  const above = new Map<string, Set<string>>();
  for (const project of projects) {
    const line = new Set<string>();
    for (let at = parentOf.get(project.id); at !== undefined && !line.has(at.parent); at = parentOf.get(at.parent)) {
      line.add(at.parent);
    }
    above.set(project.id, line);
  }

  return { children, top, via: viaOf, above };
}

/** True when `task` is beneath `projectId`: its nearest project is it or a project under it. */
export function isBeneath(task: Task, projectId: string, tree: ProjectTree): boolean {
  return task.project === projectId || (tree.above.get(task.project)?.has(projectId) ?? false);
}

/** Where a project row stands in the nesting. */
export interface ProjectPlace {
  /** How many project rows hold this one. */
  depth: number;
  /** The label's indent level. */
  indent: number;
}

export interface NestInput<Row> {
  tree: ProjectTree;
  /** Whether a project's row passes the filters; a project that does not gives its place to its children. */
  shows: (projectId: string) => boolean;
  expanded: Set<string>;
  /** A project's own visible rows (its groups and tasks), in tree order. */
  ownRows: (projectId: string) => Task[];
  /** Whether a group passes the filters, so a hidden group row means a collapsed one. */
  taskShown: (taskId: string) => boolean;
  /** A task's level under its project: 0 for a direct child of the project. */
  taskLevel: (task: Task) => number;
  projectRow: (project: Project, place: ProjectPlace) => Row;
}

/**
 * The project rows and their visible tasks in display order: each project's row, then its own
 * rows in tree order, a project under a group of it after that group's rows when the group is
 * open, then its sub-projects, each nested one level deeper. A collapsed row hides everything
 * beneath it.
 */
export function nestProjectRows<Row>(input: NestInput<Row>): (Row | Task)[] {
  const { tree, shows, expanded, ownRows, taskShown, taskLevel, projectRow } = input;
  const out: (Row | Task)[] = [];
  const shownTask = new Map<string, Task>();
  const isUnder = (task: Task, groupId: string): boolean => {
    for (let at = task.parent; at !== null; at = shownTask.get(at)?.parent ?? null) {
      if (at === groupId) return true;
    }
    return false;
  };

  const visit = (project: Project, depth: number, indent: number): void => {
    if (!shows(project.id)) {
      for (const child of tree.children.get(project.id) ?? []) visit(child.project, depth, indent);
      return;
    }
    out.push(projectRow(project, { depth, indent }));
    if (!expanded.has(project.id)) return;

    const rows = ownRows(project.id);
    for (const row of rows) shownTask.set(row.id, row);
    const kids = tree.children.get(project.id) ?? [];
    const after = new Map<number, ProjectChild[]>();
    const last: ProjectChild[] = [];
    for (const child of kids) {
      if (child.via === project.id) { last.push(child); continue; }
      const at = rows.findIndex(r => r.id === child.via);
      if (at === -1) {
        // A group row hidden by a collapse hides the project under it; one the filters hide does not.
        if (!taskShown(child.via)) last.push(child);
        continue;
      }
      if (!expanded.has(child.via)) continue;
      let end = at;
      while (end + 1 < rows.length && isUnder(rows[end + 1]!, child.via)) end++;
      const list = after.get(end);
      if (list) list.push(child);
      else after.set(end, [child]);
    }
    rows.forEach((row, i) => {
      out.push(row);
      for (const child of after.get(i) ?? []) {
        const group = rows.find(r => r.id === child.via)!;
        // At the indent of the group's own children: tasks sit one level in from their project's row.
        visit(child.project, depth + 1, indent + taskLevel(group) + 2);
      }
    });
    for (const child of last) visit(child.project, depth + 1, indent + 1);
  };

  for (const project of tree.top) visit(project, 0, 0);
  return out;
}
