// R5: every key the KeyboardLegend lists for a tab has an effect on that tab.
// The list is keyboardShortcuts.ts (one home with the legend and the Gantt's wiring);
// each key is pressed on the real view over contract/fixtures/minimal.json and must
// change something. A key nothing handles is reported (the planted check).

import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, fireEvent, cleanup, act } from '@testing-library/react';
import {
  DashboardProvider,
  useDashboardContext,
  type DashboardContextValue,
  type DashboardData,
  type TabId,
} from '../../src/context/DashboardContext';
import GanttChart from '../../src/components/GanttChart';
import TasksTab from '../../src/components/TasksTab';
import KeyboardLegend from '../../src/components/KeyboardLegend';
import { handledKeys } from '../../src/components/keyboardShortcuts';
import minimal from '../../../contract/fixtures/minimal.json';

const FIXTURE = minimal as DashboardData;

afterEach(() => cleanup());

function renderWithContext(tab: TabId, view: React.ReactNode) {
  let ctl: DashboardContextValue | null = null;
  function Grab() {
    ctl = useDashboardContext();
    return null;
  }
  render(
    <DashboardProvider data={FIXTURE} initialZoomLevel="Month">
      <Grab />
      {view}
    </DashboardProvider>,
  );
  act(() => {
    ctl!.setActiveTab(tab);
    ctl!.setExpandedTaskSlugs(new Set(['xbsm4k8p', '0ga8bnxh', 'ta3jcmwy']));
  });
  return () => ctl!;
}

/** True when pressing the key on the Gantt changes selection, zoom or expansion. */
function ganttKeyHasEffect(key: string): boolean {
  const get = renderWithContext('gantt', <GanttChart />);
  // A summary task for the expand keys; a visible task in the middle for the others.
  const start = key === 'ArrowLeft' || key === 'ArrowRight' ? 'hnc9x8q1' : 's45tvwmk';
  act(() => get().selectTask(start));
  const before = JSON.stringify([get().selectedTaskSlug, get().zoomLevel, [...get().expandedTaskSlugs].sort()]);
  act(() => { fireEvent.keyDown(document, { key }); });
  const after = JSON.stringify([get().selectedTaskSlug, get().zoomLevel, [...get().expandedTaskSlugs].sort()]);
  cleanup();
  return before !== after;
}

/** True when the Tasks tree handles the key (it prevents the default) or Esc clears the selection. */
function tasksKeyHasEffect(key: string): boolean {
  const get = renderWithContext('tasks', <TasksTab />);
  act(() => get().selectTask('kvksfbxw'));
  const tree = document.querySelector('[data-testid="task-tree"]')!;
  // fireEvent wraps the dispatch in act; it returns false when a handler prevented the default.
  const handled = !fireEvent.keyDown(tree, { key });
  const cleared = key === 'Escape' && get().selectedTaskSlug === null;
  cleanup();
  return handled || cleared;
}

/** True when the key closes the legend, the only panel on the Projects tab. */
function projectsKeyHasEffect(key: string): boolean {
  const onClose = vi.fn();
  render(<KeyboardLegend open={true} onClose={onClose} tab="projects" />);
  act(() => { fireEvent.keyDown(document, { key }); });
  cleanup();
  return onClose.mock.calls.length > 0;
}

/** True when the key closes the legend, the only panel on the Today and calendar tabs. */
function legendKeyHasEffect(tab: TabId): (key: string) => boolean {
  return (key) => {
    const onClose = vi.fn();
    render(<KeyboardLegend open={true} onClose={onClose} tab={tab} />);
    act(() => { fireEvent.keyDown(document, { key }); });
    cleanup();
    return onClose.mock.calls.length > 0;
  };
}

const EFFECT: Record<TabId, (key: string) => boolean> = {
  gantt: ganttKeyHasEffect,
  tasks: tasksKeyHasEffect,
  projects: projectsKeyHasEffect,
  today: legendKeyHasEffect('today'),
  calendar: legendKeyHasEffect('calendar'),
};

function keysWithoutEffect(tab: TabId, keys: Iterable<string>): string[] {
  return [...keys].filter((key) => !EFFECT[tab](key));
}

describe('keyboard shortcuts (R5)', () => {
  it.each(['gantt', 'tasks', 'projects', 'today', 'calendar'] as TabId[])('every key listed for the %s tab has an effect there', (tab) => {
    expect(keysWithoutEffect(tab, handledKeys(tab))).toEqual([]);
  });

  it.each(['gantt', 'tasks', 'projects', 'today', 'calendar'] as TabId[])('a listed key with no handler on the %s tab is reported (plant)', (tab) => {
    expect(keysWithoutEffect(tab, ['q'])).toEqual(['q']);
  });
});
