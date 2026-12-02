import type { Task } from '../context/DashboardContext';
import OwnerIcon from './OwnerIcon';
import TypeIcon from './TypeIcon';

export interface TaskIconsProps {
  task: Task;
  size?: number;
  /** The type icon's colour: the status colour on a card or a row, the text colour on a status fill. */
  typeColor: string;
  ownerColor: string;
}

/**
 * The two icons every view shows on a task: its task type and who does its work, side by side,
 * ahead of its title.
 */
export default function TaskIcons({ task, size = 12, typeColor, ownerColor }: TaskIconsProps) {
  return (
    <span data-testid="task-icons" style={{ display: 'inline-flex', alignItems: 'center', gap: '2px', flexShrink: 0, verticalAlign: 'middle', marginRight: '3px' }}>
      <TypeIcon domain="task" type={task.type} size={size} color={typeColor} strokeWidth={2.5} />
      <OwnerIcon task={task} size={size} color={ownerColor} />
    </span>
  );
}
