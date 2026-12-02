// useTodayTasks: the tasks named by the file's `today` list, in the engine's order
//. The frontend sorts nothing.

import { describe, it, expect } from 'vitest';
import { renderHook } from '@testing-library/react';
import type { ReactNode } from 'react';
import { DashboardProvider, type DashboardData } from '../../src/context/DashboardContext';
import { useTodayTasks } from '../../src/hooks/useTodayTasks';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

function wrapperFor(data: DashboardData) {
  return ({ children }: { children: ReactNode }) => <DashboardProvider data={data}>{children}</DashboardProvider>;
}

const tasks = [
  makeTask({ id: 'p-1', project: 'p', title: 'First by slug', ready: true }),
  makeTask({ id: 'p-2', project: 'p', title: 'Second by slug', ready: true }),
  makeTask({ id: 'p-3', project: 'p', title: 'Third by slug', ready: true }),
];
const projects = [makeProject({ id: 'p', name: 'P' })];

describe('useTodayTasks', () => {
  it('returns no tasks when today is empty, even when tasks are ready', () => {
    const data = makeDashboardData({ projects, tasks });
    const { result } = renderHook(() => useTodayTasks(), { wrapper: wrapperFor(data) });
    expect(result.current).toEqual([]);
  });

  it('returns the tasks in the order the file gives, not slug order', () => {
    const data = makeDashboardData({ projects, tasks, today: ['p-3', 'p-1'] });
    const { result } = renderHook(() => useTodayTasks(), { wrapper: wrapperFor(data) });
    expect(result.current.map((t) => t.id)).toEqual(['p-3', 'p-1']);
  });

  it('skips a slug that names no task in the file', () => {
    const data = makeDashboardData({ projects, tasks, today: ['p-2', 'p-9'] });
    const { result } = renderHook(() => useTodayTasks(), { wrapper: wrapperFor(data) });
    expect(result.current.map((t) => t.id)).toEqual(['p-2']);
  });
});
