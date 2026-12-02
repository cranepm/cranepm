import { Bot, BotMessageSquare, User } from 'lucide-react';
import type { Task } from '../context/DashboardContext';
import { textMuted } from '../tokens';
import { WORK_CLASS_ROLE, workClassOf, type WorkClass } from '../utils/workClass';

/**
 * The icon for who does a task's work: a person for the human, a bot for unattended agents, a bot
 * with a speech bubble for attended agents. Every view shows who does the work by this icon, never
 * by a name or an initial; the class's role is its accessible name.
 */
export const OWNER_ICONS: Record<WorkClass, typeof User> = {
  human: User,
  unattended: Bot,
  attended: BotMessageSquare,
};

export interface OwnerIconProps {
  /** The task whose class of work the icon shows; a group, which occupies no role, shows none. */
  task: Pick<Task, 'owner' | 'attended'>;
  size?: number;
  color?: string;
  strokeWidth?: number;
  testId?: string;
}

export default function OwnerIcon({ task, size = 14, color = textMuted, strokeWidth = 2, testId }: OwnerIconProps) {
  const workClass = workClassOf(task);
  if (workClass === null) return null;
  const Icon = OWNER_ICONS[workClass];
  return (
    <Icon
      data-testid={testId}
      data-work-class={workClass}
      role="img"
      aria-label={WORK_CLASS_ROLE[workClass]}
      size={size}
      color={color}
      strokeWidth={strokeWidth}
      style={{ flexShrink: 0 }}
    />
  );
}
