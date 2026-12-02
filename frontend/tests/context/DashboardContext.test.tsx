// DashboardContext.test.tsx
// The context holds the contract's data (contract/dashboard-data.schema.json) keyed by
// slug, derives successors from dependencies, and keeps the views'
// search, expansion, selection and filter state.

import { describe, it, expect, vi } from 'vitest';
import { render, act } from '@testing-library/react';
import {
  DashboardProvider,
  useDashboardContext,
  DEFAULT_FILTER_STATE,
  TASK_STATUSES,
  type DashboardContextValue,
  type DashboardData,
} from '../../src/context/DashboardContext';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';
import minimal from '../../../contract/fixtures/minimal.json';

function renderContext(data: DashboardData): () => DashboardContextValue {
  let ctx: DashboardContextValue | undefined;
  function Consumer() {
    ctx = useDashboardContext();
    return null;
  }
  render(
    <DashboardProvider data={data}>
      <Consumer />
    </DashboardProvider>,
  );
  return () => {
    if (ctx === undefined) throw new Error('context not rendered');
    return ctx;
  };
}

const projA = makeProject({ id: 'pa', name: 'Project Alpha' });
const projB = makeProject({ id: 'pb', name: 'Project Beta', category: 'outreach' });
const parent = makeTask({ id: 'pa-1', project: 'pa', title: 'Analysis', status: 'in_progress' });
const child1 = makeTask({ id: 'pa-2', project: 'pa', title: 'Run analysis', parent: 'pa-1', status: 'in_progress' });
const child2 = makeTask({
  id: 'pa-3', project: 'pa', title: 'Review analysis', parent: 'pa-1',
  dependencies: [{ predecessor: 'pa-2', lagHours: 2 }],
});
const done = makeTask({ id: 'pa-4', project: 'pa', title: 'Gather sources', status: 'done' });
const cancelled = makeTask({ id: 'pa-5', project: 'pa', title: 'Alternative analysis', status: 'cancelled' });
const ready = makeTask({ id: 'pb-1', project: 'pb', title: 'Outline talk', ready: true, type: 'fieldwork', purpose: 'Frame the anomaly result' });
const crossDep = makeTask({
  id: 'pb-2', project: 'pb', title: 'Make slides',
  dependencies: [{ predecessor: 'pa-3', lagHours: 0 }, { predecessor: 'pb-1', lagHours: 0 }],
});
const DATA = makeDashboardData({
  projects: [projA, projB],
  tasks: [parent, child1, child2, done, cancelled, ready, crossDep],
  today: ['pb-1'],
});

describe('DashboardContext', () => {
  describe('provider guard and data', () => {
    it('useDashboardContext throws a descriptive error outside DashboardProvider', () => {
      const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
      function ThrowingConsumer() {
        useDashboardContext();
        return null;
      }
      expect(() => render(<ThrowingConsumer />)).toThrow('useDashboardContext must be used within DashboardProvider');
      consoleSpy.mockRestore();
    });

    it('provides dataDate, tasks, projects and today from the data file', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.dataDate).toBe(DATA.dataDate);
      expect(ctx.tasks).toEqual(DATA.tasks);
      expect(ctx.projects).toEqual([projA, projB]);
      expect(ctx.today).toEqual(['pb-1']);
    });

    it('accepts contract/fixtures/minimal.json as provider data', () => {
      const data: DashboardData = minimal as DashboardData;
      const ctx = renderContext(data)();
      expect(ctx.tasks).toHaveLength(14);
      expect(ctx.getTaskById('s45tvwmk')?.title).toBe('Write draft');
      expect(ctx.today).toEqual(['j8x8j1cf', 'qm4gpp99', 'wv0fmx0q', 'f84kdjss', 'kvksfbxw']);
    });

    it('empty lists stay empty arrays', () => {
      const ctx = renderContext(makeDashboardData())();
      expect(ctx.tasks).toEqual([]);
      expect(ctx.projects).toEqual([]);
      expect(ctx.today).toEqual([]);
    });
  });

  describe('lookups', () => {
    it('getTaskById returns the task, across projects', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getTaskById('pa-2')).toBe(child1);
      expect(ctx.getTaskById('pb-2')).toBe(crossDep);
    });

    it('getTaskById returns null for an unknown slug or null', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getTaskById('pa-99')).toBeNull();
      expect(ctx.getTaskById(null)).toBeNull();
    });

    it('getProjectById returns the project, or null when absent', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getProjectById('pb')).toBe(projB);
      expect(ctx.getProjectById('pz')).toBeNull();
      expect(ctx.getProjectById(null)).toBeNull();
    });
  });

  describe('hierarchy', () => {
    it('getChildren returns the direct children named by parentSlug', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getChildren('pa-1')).toEqual([child1, child2]);
      expect(ctx.getChildren('pa-2')).toEqual([]);
    });

    it('isSummary follows child references, with no flag of its own', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.isSummary('pa-1')).toBe(true);
      expect(ctx.isSummary('pa-2')).toBe(false);
      expect(ctx.isSummary('pa-99')).toBe(false);
    });
  });

  describe('successors (derived from dependencies)', () => {
    it('getSuccessors returns tasks naming the slug as predecessor, across projects', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getSuccessors('pa-2')).toEqual([child2]);
      expect(ctx.getSuccessors('pa-3')).toEqual([crossDep]);
    });

    it('getSuccessors returns an empty array for a task with none', () => {
      const ctx = renderContext(DATA)();
      expect(ctx.getSuccessors('pb-2')).toEqual([]);
    });
  });

  describe('search, expansion and selection state', () => {
    it('search state defaults to an empty, case-insensitive query and updates', () => {
      const get = renderContext(DATA);
      expect(get().searchQuery).toBe('');
      expect(get().searchOptions).toEqual({ caseSensitive: false });
      act(() => get().setSearchQuery('analysis'));
      act(() => get().setSearchOptions({ caseSensitive: true }));
      expect(get().searchQuery).toBe('analysis');
      expect(get().searchOptions).toEqual({ caseSensitive: true });
    });

    it('expandedTaskSlugs starts empty; toggleTaskExpanded adds then removes a slug', () => {
      const get = renderContext(DATA);
      expect([...get().expandedTaskSlugs]).toEqual([]);
      act(() => get().toggleTaskExpanded('pa-1'));
      expect([...get().expandedTaskSlugs]).toEqual(['pa-1']);
      act(() => get().toggleTaskExpanded('pa-1'));
      expect([...get().expandedTaskSlugs]).toEqual([]);
    });

    it('setExpandedTaskSlugs replaces the whole set', () => {
      const get = renderContext(DATA);
      act(() => get().setExpandedTaskSlugs(new Set(['pa-1', 'pb-2'])));
      expect([...get().expandedTaskSlugs].sort()).toEqual(['pa-1', 'pb-2']);
    });

    it('selectedTaskSlug starts null; selectTask sets and clears it', () => {
      const get = renderContext(DATA);
      expect(get().selectedTaskSlug).toBeNull();
      act(() => get().selectTask('pa-3'));
      expect(get().selectedTaskSlug).toBe('pa-3');
      act(() => get().selectTask(null));
      expect(get().selectedTaskSlug).toBeNull();
    });

    it('a selectTask override passed to the provider is used', () => {
      const override = vi.fn();
      let ctx: DashboardContextValue | undefined;
      function Consumer() {
        ctx = useDashboardContext();
        return null;
      }
      render(
        <DashboardProvider data={DATA} selectTask={override}>
          <Consumer />
        </DashboardProvider>,
      );
      act(() => ctx!.selectTask('pa-2'));
      expect(override).toHaveBeenCalledWith('pa-2');
    });
  });

  describe('filters', () => {
    // R9: the category filter applies to tasks on every tab, through the task's project.
    it('turning a category off removes the tasks of its projects', () => {
      const get = renderContext(DATA);
      act(() => get().setFilterState({ ...DEFAULT_FILTER_STATE, categories: { ...DEFAULT_FILTER_STATE.categories, outreach: false } }));
      const slugs = get().filteredTasks.map((t) => t.id);
      expect(slugs.some((s) => s.startsWith('pb-'))).toBe(false);
      expect(slugs.some((s) => s.startsWith('pa-'))).toBe(true);
    });

    // R2, R3, R4: the Show section holds only toggles that act (outline, today marker, slack).
    it('the show filter has exactly criticalPath, today and slack', () => {
      expect(Object.keys(DEFAULT_FILTER_STATE.show).sort()).toEqual(['criticalPath', 'slack', 'today']);
    });

    it('the status filter has one key per contract status; done and cancelled are hidden by default', () => {
      expect(Object.keys(DEFAULT_FILTER_STATE.status).sort()).toEqual([...TASK_STATUSES].sort());
      const slugs = renderContext(DATA)().filteredTasks.map((t) => t.id);
      expect(slugs).not.toContain('pa-4');
      expect(slugs).not.toContain('pa-5');
      expect(slugs).toEqual(expect.arrayContaining(['pa-1', 'pa-2', 'pa-3', 'pb-1', 'pb-2']));
    });

    it('turning a status off removes its tasks (positive control: not_started tasks are shown first)', () => {
      const get = renderContext(DATA);
      expect(get().filteredTasks.map((t) => t.id)).toContain('pa-3');
      act(() => get().setFilterState({ ...DEFAULT_FILTER_STATE, status: { ...DEFAULT_FILTER_STATE.status, not_started: false } }));
      expect(get().filteredTasks.map((t) => t.id)).not.toContain('pa-3');
    });

    it('the ready filter keeps only tasks the engine marked ready', () => {
      const get = renderContext(DATA);
      act(() => get().setReadyFilter(true));
      expect(get().filteredTasks.map((t) => t.id)).toEqual(['pb-1']);
    });

    it('a task type the frontend does not know passes the type filter', () => {
      const slugs = renderContext(DATA)().filteredTasks.map((t) => t.id);
      expect(slugs).toContain('pb-1');
    });

    it('selected projects limit the tasks', () => {
      const get = renderContext(DATA);
      act(() => get().setSelectedProjectIds(['pb']));
      expect(get().filteredTasks.map((t) => t.id)).toEqual(['pb-1', 'pb-2']);
    });

    it('the search query matches title, slug and purpose', () => {
      const get = renderContext(DATA);
      act(() => get().setSearchQuery('anomaly'));
      expect(get().filteredTasks.map((t) => t.id)).toEqual(['pb-1']);
    });

    it('filterBadgeCount counts the filter entries that differ from the defaults', () => {
      const get = renderContext(DATA);
      expect(get().filterBadgeCount).toBe(0);
      act(() => get().setFilterState({ ...DEFAULT_FILTER_STATE, status: { ...DEFAULT_FILTER_STATE.status, done: true } }));
      expect(get().filterBadgeCount).toBe(1);
    });
  });
});
