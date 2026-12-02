/**
 * A percentage as the views show it: rounded half up to a whole number, with its sign. Only the
 * display rounds; the contract's value stays the engine's. The progress bar's label, the task
 * detail's progress and the Gantt tooltip read it.
 */
export function percentLabel(value: number): string {
  return `${Math.round(value)}%`;
}
