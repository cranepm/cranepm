import type { Task } from '../context/DashboardContext';
import { WORK_CLASS_ROLE } from './workClass';

/**
 * Each role by its name, where a view labels the role itself rather than whose work a task is: the
 * calendar's hatch and its key. The human's role reads as the class key names it, never a person.
 */
export const ROLE_NAME: Record<NonNullable<Task['owner']>, string> = {
  human: WORK_CLASS_ROLE.human,
  agents: 'Agents',
};

/**
 * How the views name a task's owner. The two roles are `human` and `agents`; the human shows by the
 * display name the data file carries (`humanName`, an input the user configures), the agents as
 * Agents. A group occupies no role, so it shows none.
 */
export function ownerLabel(owner: Task['owner'], humanName: string): string {
  if (owner === null) return '';
  return owner === 'agents' ? ROLE_NAME.agents : humanName;
}

/** The prefix the contract gives a category held one at a time when it names a resource. */
const CATEGORY_PREFIX = 'category:';

/**
 * How the views name a resource a task waited for (the contract's HeldUp.resource): a role as
 * ownerLabel names it, a category held one at a time by its name.
 */
export function resourceLabel(resource: string, humanName: string): string {
  if (resource.startsWith(CATEGORY_PREFIX)) return resource.slice(CATEGORY_PREFIX.length);
  return resource === 'human' || resource === 'agents' ? ownerLabel(resource, humanName) : resource;
}
