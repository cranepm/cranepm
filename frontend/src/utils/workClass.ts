import type { Task } from '../context/DashboardContext';

/**
 * The three classes of work: the human's, attended agents' and unattended agents'. A task's class
 * is read from two contract fields, `owner` and `attended`; a group, which occupies no role, has none.
 */
export type WorkClass = 'human' | 'attended' | 'unattended';

/** The classes in the order the views lay them out: the human's lane first. */
export const WORK_CLASSES: readonly WorkClass[] = ['human', 'attended', 'unattended'];

/** The border that marks each class: solid for the human's, dashed for attended, dotted for unattended. */
export const WORK_CLASS_BORDER: Record<WorkClass, 'solid' | 'dashed' | 'dotted'> = {
  human: 'solid',
  attended: 'dashed',
  unattended: 'dotted',
};

export function workClassOf(task: Pick<Task, 'owner' | 'attended'>): WorkClass | null {
  if (task.owner === null) return null;
  if (task.owner === 'human') return 'human';
  return task.attended ? 'attended' : 'unattended';
}

/** Each class by its role, as the class key names it: an encoding never carries a person's name. */
export const WORK_CLASS_ROLE: Record<WorkClass, string> = {
  human: 'Human',
  attended: 'Attended agents',
  unattended: 'Unattended agents',
};

/** How the views name a class where they name whose work it is: the human by the display name the file carries. */
export function workClassLabel(workClass: WorkClass, humanName: string): string {
  return workClass === 'human' ? humanName : WORK_CLASS_ROLE[workClass];
}
