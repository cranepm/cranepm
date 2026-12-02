// GanttProvider: the Gantt's display state over contract data.
// Rows, bar geometry and arrows are display derivations from the contract's
// instants and flags; nothing here recomputes a scheduling fact.

import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import React from 'react';
import { GanttProvider, useGanttContext, isProjectRow } from '../../../src/components/gantt/GanttProvider';
import { DashboardProvider, useDashboardContext } from '../../../src/context/DashboardContext';
import type { Task, Project, DashboardData } from '../../../src/context/DashboardContext';
import { makeTask, makeProject, makeDashboardData } from '../../fixtures/factories';
import { UNMEASURED_CHART_WIDTH } from '../../../src/utils/gantt-utils';

// --- Data: two projects; instants are UTC, 14:00Z to 22:00Z is 09:00 to 17:00 New York ---

const PROJECTS: Project[] = [
  makeProject({ id: 'pa', name: 'Project Alpha', start: '2026-11-09T14:00:00Z', finish: '2026-11-20T22:00:00Z', percentComplete: 30 }),
  makeProject({ id: 'pb', name: 'Project Beta', start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z' }),
];

const TASKS: Task[] = [
  makeTask({ id: 'pa-1', project: 'pa', title: 'Alpha one', status: 'in_progress', start: '2026-11-09T14:00:00Z', finish: '2026-11-13T22:00:00Z', lateFinish: '2026-11-16T22:00:00Z' }),
  makeTask({
    id: 'pa-2', project: 'pa', title: 'Alpha two', status: 'in_progress', critical: true,
    dependencies: [{ predecessor: 'pa-1', lagHours: 0 }],
    start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z', lateFinish: '2026-11-18T22:00:00Z',
  }),
  makeTask({ id: 'pa-3', project: 'pa', parent: 'pa-2', title: 'Alpha two child', start: '2026-11-16T14:00:00Z', finish: '2026-11-17T22:00:00Z' }),
  makeTask({
    id: 'pa-4', project: 'pa', title: 'Alpha milestone', milestone: true, hours: 0, critical: true,
    dependencies: [{ predecessor: 'pa-2', lagHours: 2 }],
    start: '2026-11-20T22:00:00Z', finish: '2026-11-20T22:00:00Z', lateFinish: '2026-11-20T22:00:00Z',
  }),
  makeTask({ id: 'pa-5', project: 'pa', title: 'Alpha cancelled', status: 'cancelled', start: null, finish: null, lateFinish: null }),
  makeTask({
    id: 'pb-1', project: 'pb', title: 'Beta one', critical: true,
    dependencies: [{ predecessor: 'pa-2', lagHours: 0 }, { predecessor: 'pa-5', lagHours: 0 }],
    start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z', lateFinish: '2026-11-18T22:00:00Z',
  }),
];

function setup(data: Partial<DashboardData> = {}, providerProps: Record<string, unknown> = {}) {
  const fileData = makeDashboardData({ projects: PROJECTS, tasks: TASKS, ...data });
  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <DashboardProvider data={fileData}>
      <GanttProvider {...providerProps}>{children}</GanttProvider>
    </DashboardProvider>
  );
  return renderHook(() => ({ gantt: useGanttContext(), dashboard: useDashboardContext() }), { wrapper });
}

const slugs = (rows: { id: string }[]) => rows.map(r => r.id);

describe('GanttProvider', () => {
  describe('context shape and access', () => {
    it('throws when useGanttContext is used outside the provider', () => {
      expect(() => renderHook(() => useGanttContext())).toThrow('useGanttContext must be used within GanttProvider');
    });

    it('exposes the data date and defaults the scroll date to its New York date', () => {
      const { result } = setup();
      expect(result.current.gantt.dataDate).toBe('2026-11-16T14:00:00Z');
      expect(result.current.gantt.currentDate).toBe('2026-11-16');
    });

    it('uses the currentDate prop as scroll date when given', () => {
      const { result } = setup({}, { currentDate: '2026-12-01' });
      expect(result.current.gantt.currentDate).toBe('2026-12-01');
    });

    it('carries the show toggles from its props', () => {
      const { result } = setup({}, { showSlack: true, showCriticalPath: true });
      expect(result.current.gantt.showSlack).toBe(true);
      expect(result.current.gantt.showCriticalPath).toBe(true);
    });
  });

  describe('zoom state', () => {
    it('defaults to month zoom', () => {
      const { result } = setup();
      expect(result.current.gantt.effectiveZoom).toBe('month');
      // The month holding the focus date across the chart area's width, which jsdom does not lay out
      // (UNMEASURED_CHART_WIDTH): the days from its first to the next month's first.
      const { start, next } = result.current.gantt.focusPeriod;
      const days = (Date.parse(next) - Date.parse(start)) / 86_400_000;
      expect(start.endsWith('-01')).toBe(true);
      expect(result.current.gantt.effectivePxPerDay).toBeCloseTo(UNMEASURED_CHART_WIDTH / days, 9);
    });

    it('normalizes the zoomLevel prop', () => {
      const { result } = setup({}, { zoomLevel: 'Week' });
      expect(result.current.gantt.effectiveZoom).toBe('week');
    });

    it('zooms in and out through the zoom order', () => {
      const { result } = setup({}, { zoomLevel: 'month' });
      act(() => result.current.gantt.handleZoomIn());
      expect(result.current.gantt.effectiveZoom).toBe('week');
      act(() => result.current.gantt.handleZoomOut());
      act(() => result.current.gantt.handleZoomOut());
      expect(result.current.gantt.effectiveZoom).toBe('quarter');
    });

    it('uses a uniform 48px row height and row Y from the visible index', () => {
      const { result } = setup({}, { zoomLevel: 'day' });
      expect(result.current.gantt.rowHeight).toBe(48);
      expect(result.current.gantt.getRowY(3)).toBe(144);
    });
  });

  describe('rows', () => {
    it('shows one row per project, collapsed, before any task', () => {
      const { result } = setup();
      const rows = result.current.gantt.visibleTasks;
      expect(slugs(rows)).toEqual(['pa', 'pb']);
      expect(rows.every(isProjectRow)).toBe(true);
    });

    it('builds a project row from its rollups and highlights it when a task is critical', () => {
      const { result } = setup();
      const pa = result.current.gantt.visibleTasks[0]!;
      expect(isProjectRow(pa)).toBe(true);
      if (!isProjectRow(pa)) return;
      expect(pa.title).toBe('Project Alpha');
      expect(pa.start).toBe('2026-11-09T14:00:00Z');
      expect(pa.finish).toBe('2026-11-20T22:00:00Z');
      expect(pa.percentComplete).toBe(30);
      expect(pa.critical).toBe(true);
    });

    it('shows a project row without highlight when none of its tasks is critical', () => {
      const tasks = TASKS.map(t => ({ ...t, critical: false }));
      const { result } = setup({ tasks });
      const pa = result.current.gantt.visibleTasks[0]!;
      expect(pa.critical).toBe(false);
    });

    it('shows a project\'s top-level tasks under its row when the row is expanded', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa'])));
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pa', 'pa-1', 'pa-2', 'pa-4', 'pb']);
    });

    it('shows a summary task\'s children when the summary is expanded too', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pa-2'])));
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pa', 'pa-1', 'pa-2', 'pa-3', 'pa-4', 'pb']);
    });

    it('never shows a cancelled task (T3)', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb'])));
      expect(slugs(result.current.gantt.visibleTasks)).not.toContain('pa-5');
      expect(slugs(result.current.gantt.tasks)).not.toContain('pa-5');
    });

    it('hides done tasks by default, through the shared status filter', () => {
      const done = makeTask({ id: 'pa-8', project: 'pa', title: 'Done task', status: 'done', lateFinish: null });
      const { result } = setup({ tasks: [...TASKS, done] });
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa'])));
      expect(slugs(result.current.gantt.visibleTasks)).not.toContain('pa-8');
    });

    it('keeps cancelled tasks out even when the status filter shows them', () => {
      const { result } = setup();
      act(() => {
        result.current.dashboard.setFilterState({
          ...result.current.dashboard.filterState,
          status: { in_progress: true, not_started: true, done: true, cancelled: true },
        });
        result.current.dashboard.setExpandedTaskSlugs(new Set(['pa']));
      });
      expect(slugs(result.current.gantt.visibleTasks)).not.toContain('pa-5');
    });

    it('shows only the selected projects\' rows when a project filter is active', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setSelectedProjectIds(['pb']));
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pb']);
    });

    it('opens rows down to the chosen hierarchy level (R18)', () => {
      const { result } = setup();
      // pa-2 is a level-1 summary task; pa-3, its child, is level 2.
      act(() => result.current.dashboard.setHierarchyDepthCap(1));
      expect(slugs(result.current.gantt.visibleTasks)).toContain('pa-2');
      expect(slugs(result.current.gantt.visibleTasks)).not.toContain('pa-3');
      act(() => result.current.dashboard.setHierarchyDepthCap(2));
      expect(slugs(result.current.gantt.visibleTasks)).toContain('pa-3');
      act(() => result.current.dashboard.setHierarchyDepthCap(1));
      expect(slugs(result.current.gantt.visibleTasks)).not.toContain('pa-3');
      act(() => result.current.dashboard.setHierarchyDepthCap('All'));
      expect(slugs(result.current.gantt.visibleTasks)).toContain('pa-3');
    });

    it('lets the chevrons open deeper rows after a level is chosen (R18)', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setHierarchyDepthCap(1));
      act(() => result.current.dashboard.toggleTaskExpanded('pa-2'));
      expect(slugs(result.current.gantt.visibleTasks)).toContain('pa-3');
    });

    it('shows each task under its parent, siblings by start, whatever the ids\' order', () => {
      // The file lists tasks by id, so children whose ids sort first come before their parent.
      const nested = [
        makeTask({ id: 'pa-a', project: 'pa', parent: 'pa-z', title: 'Late child', start: '2026-11-18T14:00:00Z', finish: '2026-11-18T22:00:00Z' }),
        makeTask({ id: 'pa-b', project: 'pa', parent: 'pa-z', title: 'Early child', start: '2026-11-16T14:00:00Z', finish: '2026-11-16T22:00:00Z' }),
        makeTask({ id: 'pa-c', project: 'pa', parent: 'pa-y', title: 'Other child', start: '2026-11-10T14:00:00Z', finish: '2026-11-10T22:00:00Z' }),
        makeTask({ id: 'pa-y', project: 'pa', title: 'First group', start: '2026-11-10T14:00:00Z', finish: '2026-11-10T22:00:00Z' }),
        makeTask({ id: 'pa-z', project: 'pa', title: 'Second group', start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z' }),
      ];
      const { result } = setup({ tasks: nested });
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pa-y', 'pa-z'])));
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pa', 'pa-y', 'pa-c', 'pa-z', 'pa-b', 'pa-a', 'pb']);
    });

    it('still shows a task whose parent the search filters out', () => {
      const { result } = setup();
      act(() => {
        result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pa-2']));
        result.current.dashboard.setSearchQuery('two child');
      });
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pa', 'pa-3', 'pb']);
    });

    it('shows tasks whose project is not in the file after the project rows', () => {
      const orphan = makeTask({ id: 'px-1', project: 'px', title: 'Orphan' });
      const { result } = setup({ tasks: [...TASKS, orphan] });
      expect(slugs(result.current.gantt.visibleTasks)).toEqual(['pa', 'pb', 'px-1']);
    });
  });

  describe('bar geometry from instants (New York dates)', () => {
    // t4sk0012: the timeline begins with the period holding the earliest start among the rows shown
    // (it began one zoom window before the earliest start of any task, filters aside).
    it('places the origin at the start of the period holding the earliest New York start date shown', () => {
      // Earliest start Monday 2026-11-09, in the data date's month and the week before its week.
      expect(setup().result.current.gantt.globalOriginDate).toBe('2026-11-01');
      expect(setup({}, { zoomLevel: 'week' }).result.current.gantt.globalOriginDate).toBe('2026-11-09');
    });

    // t4sk0008: a project or group row spans the tasks the filters show beneath it, not the file's
    // rollup over every task, done work the status filter hides included; the timeline begins with
    // the rows shown, so hidden done work no longer reaches back. The file's records keep their rollups.
    it('spans each summary row over the work the filters show, and begins the timeline with it', () => {
      // A done task and the group over it start in September; the file's project and group roll it up.
      const project = makeProject({ ...PROJECTS[0]!, start: '2026-09-07T14:00:00Z' });
      const old = [
        makeTask({ id: 'pa-g', project: 'pa', kind: 'group', title: 'Old group', status: 'in_progress', start: '2026-09-07T14:00:00Z', finish: '2026-11-13T22:00:00Z' }),
        makeTask({ id: 'pa-d', project: 'pa', parent: 'pa-g', title: 'Old done', status: 'done', start: '2026-09-07T14:00:00Z', finish: '2026-09-08T22:00:00Z' }),
        makeTask({ id: 'pa-o', project: 'pa', parent: 'pa-g', title: 'Open child', status: 'in_progress', start: '2026-11-10T14:00:00Z', finish: '2026-11-12T22:00:00Z' }),
      ];
      const { result } = setup({ projects: [project, PROJECTS[1]!], tasks: [...TASKS, ...old] }, { zoomLevel: 'week' });
      act(() => { result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pa-g'])); });
      const row = (id: string) => result.current.gantt.visibleTasks.find(r => r.id === id)!;
      // Done hidden: the group spans its open child, the project its earliest open task, Alpha one.
      expect([row('pa-g').start, row('pa-g').finish]).toEqual(['2026-11-10T14:00:00Z', '2026-11-12T22:00:00Z']);
      expect(row('pa').start).toBe('2026-11-09T14:00:00Z');
      expect(result.current.gantt.tasks.find(t => t.id === 'pa-g')!.start).toBe('2026-11-10T14:00:00Z');
      expect(result.current.gantt.globalOriginDate).toBe('2026-11-09');
      // The file's records, which the other views read, keep the engine's rollups.
      expect(result.current.dashboard.tasks.find(t => t.id === 'pa-g')!.start).toBe('2026-09-07T14:00:00Z');
      expect(result.current.dashboard.projects.find(p => p.id === 'pa')!.start).toBe('2026-09-07T14:00:00Z');
      // The done chip on: the done task is shown, and the rows and the timeline reach back to it.
      act(() => {
        const state = result.current.dashboard.filterState;
        result.current.dashboard.setFilterState({ ...state, status: { ...state.status, done: true } });
      });
      expect(row('pa-g').start).toBe('2026-09-07T14:00:00Z');
      expect(row('pa').start).toBe('2026-09-07T14:00:00Z');
      expect(result.current.gantt.globalOriginDate).toBe('2026-09-07');
    });

    it('gives a summary row with no task shown beneath it no dates, and so no bar', () => {
      const tasks = [
        ...TASKS.filter(t => t.project !== 'pb'),
        makeTask({ id: 'pb-1', project: 'pb', title: 'Beta done', status: 'done', start: '2026-11-02T14:00:00Z', finish: '2026-11-03T22:00:00Z' }),
      ];
      const { result } = setup({ tasks });
      const pb = result.current.gantt.visibleTasks.find(r => r.id === 'pb')!;
      expect([pb.start, pb.finish]).toEqual([null, null]);
    });

    it('places a bar at its start date and sizes it in whole New York days at month zoom', () => {
      const { result } = setup({}, { zoomLevel: 'month' });
      const g = result.current.gantt;
      const pa2 = TASKS[1]!;
      expect(g.getBarLeft(pa2)).toBe(g.getDateLeft('2026-11-16'));
      expect(g.getBarWidth(pa2)).toBe(Math.max(2 * g.effectivePxPerDay, 20));
      expect(g.hourLevel).toBe(false);
    });

    it('places a bar at its instants in New York time at week and day zoom (R17)', () => {
      for (const zoom of ['week', 'day']) {
        const { result } = setup({}, { zoomLevel: zoom });
        const g = result.current.gantt;
        const px = g.effectivePxPerDay;
        const pa2 = TASKS[1]!; // 16 November 09:00 to 18 November 17:00, New York
        expect(g.hourLevel).toBe(true);
        expect(g.getBarLeft(pa2)).toBeCloseTo(g.getDateLeft('2026-11-16') + px * 9 / 24, 6);
        expect(g.getBarWidth(pa2)).toBeCloseTo(px * (2 + 8 / 24), 6);
      }
    });

    it('gives a one-day bar the zoom minimum width', () => {
      // At quarter zoom a day is narrower than the 12 px minimum.
      const { result } = setup({}, { zoomLevel: 'quarter' });
      const oneDay = makeTask({ id: 'pa-9', project: 'pa', title: 'One day', start: '2026-11-16T14:00:00Z', finish: '2026-11-16T22:00:00Z' });
      expect(result.current.gantt.effectivePxPerDay).toBeLessThan(12);
      expect(result.current.gantt.getBarWidth(oneDay)).toBe(12);
    });

    it('reads an instant near midnight UTC as its New York date', () => {
      const { result } = setup({}, { zoomLevel: 'month' });
      const g = result.current.gantt;
      // 03:00Z on the 17th is 22:00 on the 16th in New York.
      const late = makeTask({ id: 'pa-9', project: 'pa', title: 'Late', start: '2026-11-17T03:00:00Z', finish: '2026-11-17T03:00:00Z' });
      expect(g.getBarLeft(late)).toBe(g.getDateLeft('2026-11-16'));
    });

    it('reads an instant near midnight UTC as its New York time at week zoom (R17)', () => {
      const { result } = setup({}, { zoomLevel: 'week' });
      const g = result.current.gantt;
      const late = makeTask({ id: 'pa-9', project: 'pa', title: 'Late', start: '2026-11-17T03:00:00Z', finish: '2026-11-17T03:00:00Z' });
      expect(g.getBarLeft(late)).toBeCloseTo(g.getDateLeft('2026-11-16') + g.effectivePxPerDay * 22 / 24, 6);
    });

    it('places a Date by its calendar date and hour', () => {
      const { result } = setup({}, { zoomLevel: 'week' });
      const g = result.current.gantt;
      expect(g.getBarLeft(new Date(2026, 10, 16, 12))).toBeCloseTo(g.getDateLeft('2026-11-16') + g.effectivePxPerDay / 2, 6);
    });

    it('places a row without dates at 0 with the minimum width', () => {
      const { result } = setup({}, { zoomLevel: 'week' });
      const undated = makeProject({ id: 'pz', name: 'No dates', start: null, finish: null });
      const { result: r2 } = setup({ projects: [...PROJECTS, undated] }, { zoomLevel: 'week' });
      const row = r2.current.gantt.visibleTasks.find(r => r.id === 'pz')!;
      expect(r2.current.gantt.getBarLeft(row)).toBe(0);
      expect(r2.current.gantt.getBarWidth(row)).toBe(30);
      expect(result.current.gantt.getBarWidth(row)).toBe(30);
    });

    it('falls back to the start of the period holding the scroll date as origin when nothing has dates', () => {
      // Month zoom: the month holding the data date, 2026-11-16.
      const { result } = setup({ projects: [], tasks: [] });
      expect(result.current.gantt.globalOriginDate).toBe('2026-11-01');
    });
  });

  describe('arrows from dependencies', () => {
    // Both project rows expanded: every task row is shown, so no arrow is promoted.
    const expandedSetup = () => {
      const r = setup();
      act(() => r.result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb'])));
      return r;
    };

    it('draws one arrow per dependency between tasks the Gantt shows', () => {
      const { result } = expandedSetup();
      const ids = result.current.gantt.arrows.map(a => a.id);
      expect(ids).toEqual(['pa-1->pa-2', 'pa-2->pa-4', 'pa-2->pb-1']);
    });

    it('carries the lag in hours', () => {
      const { result } = expandedSetup();
      const arrow = result.current.gantt.arrows.find(a => a.id === 'pa-2->pa-4')!;
      expect(arrow.lagHours).toBe(2);
      expect(arrow.sourceSlug).toBe('pa-2');
      expect(arrow.targetSlug).toBe('pa-4');
    });

    it('marks an arrow critical only when both ends are critical', () => {
      const { result } = expandedSetup();
      const byId = new Map(result.current.gantt.arrows.map(a => [a.id, a]));
      expect(byId.get('pa-1->pa-2')!.isCritical).toBe(false);
      expect(byId.get('pa-2->pa-4')!.isCritical).toBe(true);
    });

    it('marks an arrow between projects as cross-project', () => {
      const { result } = expandedSetup();
      const byId = new Map(result.current.gantt.arrows.map(a => [a.id, a]));
      expect(byId.get('pa-2->pb-1')!.isCrossProject).toBe(true);
      expect(byId.get('pa-1->pa-2')!.isCrossProject).toBe(false);
    });

    it('marks an arrow into a milestone from the milestone flag', () => {
      const { result } = expandedSetup();
      const byId = new Map(result.current.gantt.arrows.map(a => [a.id, a]));
      expect(byId.get('pa-2->pa-4')!.targetIsMilestone).toBe(true);
      expect(byId.get('pa-1->pa-2')!.targetIsMilestone).toBe(false);
    });


    it('attaches a hidden end to its nearest visible ancestor task (T6)', () => {
      // pa-3 sits under pa-2, which is collapsed: an arrow into pa-3 lands on pa-2.
      const data = { tasks: TASKS.map(t => t.id === 'pa-3' ? { ...t, dependencies: [{ predecessor: 'pa-1', lagHours: 1 }] } : t) };
      const r2 = setup(data);
      act(() => r2.result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb'])));
      const arrow = r2.result.current.gantt.arrows.find(a => a.promotedFrom === 'pa-1->pa-3');
      expect(arrow?.id).toBe('pa-1->pa-2');
      expect(arrow?.lagHours).toBe(0);
    });

    it('attaches the ends of a collapsed project to its project row, keeping cross-project styling (T6)', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pb'])));
      const arrow = result.current.gantt.arrows.find(a => a.targetSlug === 'pb-1');
      expect(arrow?.sourceSlug).toBe('pa');
      expect(arrow?.isCrossProject).toBe(true);
      expect(arrow?.promotedFrom).toBe('pa-2->pb-1');
    });

    it('draws one arrow for dependencies that land on the same visible pair (T6)', () => {
      const { result } = setup();
      // Both projects collapsed: pa-2 -> pb-1 is the only dependency between them.
      const ids = result.current.gantt.arrows.map(a => a.id);
      expect(ids).toEqual(['pa->pb']);
      expect(result.current.gantt.arrows[0]!.isCritical).toBe(true);
    });

    it('draws no arrow inside one collapsed row (T6)', () => {
      const { result } = setup();
      expect(result.current.gantt.arrows.some(a => a.sourceSlug === a.targetSlug)).toBe(false);
    });

    describe('a done predecessor hidden by the status filter (R10)', () => {
      // pb-0 is done (hidden by default); pa-1 depends on it across projects.
      const doneData = {
        tasks: [
          makeTask({ id: 'pb-0', project: 'pb', title: 'Beta done', status: 'done', start: '2026-11-02T14:00:00Z', finish: '2026-11-06T22:00:00Z', lateFinish: null }),
          ...TASKS.map(t => t.id === 'pa-1' ? { ...t, dependencies: [{ predecessor: 'pb-0', lagHours: 0 }] } : t),
        ],
      };

      it('attaches the hidden done end to its nearest visible ancestor', () => {
        const { result } = setup(doneData);
        act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb'])));
        expect(result.current.gantt.visibleTasks.some(r => r.id === 'pb-0')).toBe(false);
        const arrow = result.current.gantt.arrows.find(a => a.promotedFrom === 'pb-0->pa-1');
        expect(arrow?.id).toBe('pb->pa-1');
        expect(arrow?.isCrossProject).toBe(true);
      });

      it('draws the arrow from the done task itself when done tasks are shown', () => {
        const { result } = setup(doneData);
        act(() => {
          result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb']));
          const fs = result.current.dashboard.filterState;
          result.current.dashboard.setFilterState({ ...fs, status: { ...fs.status, done: true } });
        });
        expect(result.current.gantt.arrows.some(a => a.id === 'pb-0->pa-1')).toBe(true);
      });

      it('draws no arrow when no ancestor of the done end is in view', () => {
        const { result } = setup(doneData);
        act(() => {
          result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb']));
          result.current.dashboard.setSelectedProjectIds(['pa']);
        });
        expect(result.current.gantt.arrows.some(a => a.promotedFrom === 'pb-0->pa-1' || a.sourceSlug === 'pb-0')).toBe(false);
      });
    });

    it('draws no arrow from or to a cancelled task (T3)', () => {
      const { result } = expandedSetup();
      expect(result.current.gantt.arrows.some(a => a.sourceSlug === 'pa-5' || a.targetSlug === 'pa-5')).toBe(false);
    });

    it('draws no arrow whose predecessor the filters hide', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setSelectedProjectIds(['pb']));
      expect(result.current.gantt.arrows).toEqual([]);
    });
  });

  describe('selection and chain', () => {
    it('reports the selected task and highlights its dependency chain', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa', 'pb'])));
      act(() => result.current.dashboard.selectTask('pa-2'));
      expect(result.current.gantt.selectedTaskSlug).toBe('pa-2');
      expect(result.current.gantt.isTaskSelected('pa-2')).toBe(true);
      // pa-2 is a collapsed summary, so its child pa-3 seeds the chain too.
      expect([...result.current.gantt.chain].sort()).toEqual(['pa-1', 'pa-2', 'pa-3', 'pa-4', 'pa-5', 'pb-1'].sort());
    });

    it('moves the selection to the nearest visible ancestor when the task is collapsed away', () => {
      const { result } = setup();
      act(() => result.current.dashboard.setExpandedTaskSlugs(new Set(['pa'])));
      act(() => result.current.dashboard.selectTask('pa-3'));
      expect(result.current.gantt.selectedTaskSlug).toBe('pa-2');
    });

    it('has an empty chain with no selection', () => {
      const { result } = setup();
      expect(result.current.gantt.chain.size).toBe(0);
      expect(result.current.gantt.selectedTaskSlug).toBeNull();
    });
  });
});
