import React from 'react';
import { useDashboardContext } from '../context/DashboardContext';
import TaskPanel from './TaskPanel';

interface TasksTabProps {
  className?: string;
}

// The hierarchy selector sets the expanded rows (DashboardContext); the Tasks tab shows the
// filtered tasks and TaskPanel nests them by expansion.
const TasksTab: React.FC<TasksTabProps> = ({ className }) => {
  const { filteredTasks } = useDashboardContext();

  return (
    <div data-testid="tasks-tab" className={className} style={{ height: '100%' }}>
      <TaskPanel tasks={filteredTasks} isLoading={false} />
    </div>
  );
};

export default TasksTab;
