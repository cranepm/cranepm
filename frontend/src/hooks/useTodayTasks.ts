// The tasks of the file's `today` list, the tasks working on the data date's day, in the order
// the file lists them: the engine's start order, which the frontend keeps as it is.

import { useMemo } from 'react';
import { useDashboardContext, type Task } from '../context/DashboardContext';

export function useTodayTasks(): Task[] {
  const { today, getTaskById } = useDashboardContext();
  return useMemo(() => {
    const tasks: Task[] = [];
    for (const id of today) {
      const task = getTaskById(id);
      if (task !== null) tasks.push(task);
    }
    return tasks;
  }, [today, getTaskById]);
}
