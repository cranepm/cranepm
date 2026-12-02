// The keyboard shortcuts each tab handles. One home: the KeyboardLegend lists
// these, the Gantt wires exactly its own, and a test checks that every listed key
// has an effect on its tab.

import type { TabId } from '../context/DashboardContext';

export interface Shortcut {
  /** Key caps as shown in the legend. */
  keys: readonly string[];
  /** For each key cap, true when it is a separator such as "/" or "+". */
  sep?: readonly boolean[];
  description: string;
  /** The KeyboardEvent.key values the shortcut stands for. */
  eventKeys: readonly string[];
}

export interface ShortcutGroup {
  category: string;
  items: readonly Shortcut[];
}

const ESCAPE_CLOSES: Shortcut = { keys: ['Esc'], description: 'Close this panel', eventKeys: ['Escape'] };

export const SHORTCUTS_BY_TAB: Record<TabId, readonly ShortcutGroup[]> = {
  projects: [
    { category: 'General', items: [ESCAPE_CLOSES] },
  ],
  gantt: [
    {
      category: 'Navigation',
      items: [
        { keys: ['↑', '↓'], description: 'Previous / next task', eventKeys: ['ArrowUp', 'ArrowDown'] },
        { keys: ['Home', '/', 'End'], sep: [false, true, false], description: 'First / last task', eventKeys: ['Home', 'End'] },
      ],
    },
    {
      category: 'Selection',
      items: [
        { keys: ['Space'], description: 'Toggle selection', eventKeys: [' '] },
        { keys: ['Esc'], description: 'Clear selection', eventKeys: ['Escape'] },
      ],
    },
    {
      category: 'Zoom',
      items: [
        { keys: ['+', '/', '−'], sep: [false, true, false], description: 'Zoom in / out', eventKeys: ['+', '-'] },
      ],
    },
    {
      category: 'Expand / Collapse',
      items: [
        { keys: ['←', '→'], description: 'Collapse / expand the selected summary task', eventKeys: ['ArrowLeft', 'ArrowRight'] },
      ],
    },
  ],
  today: [
    { category: 'General', items: [ESCAPE_CLOSES] },
  ],
  calendar: [
    { category: 'General', items: [ESCAPE_CLOSES] },
  ],
  tasks: [
    {
      category: 'Navigation',
      items: [
        { keys: ['↑', '↓'], description: 'Previous / next task', eventKeys: ['ArrowUp', 'ArrowDown'] },
        { keys: ['Home', '/', 'End'], sep: [false, true, false], description: 'First / last task', eventKeys: ['Home', 'End'] },
      ],
    },
    {
      category: 'Selection',
      items: [
        { keys: ['Enter'], description: 'Select the focused task', eventKeys: ['Enter'] },
        { keys: ['Esc'], description: 'Clear selection', eventKeys: ['Escape'] },
      ],
    },
    {
      category: 'Expand / Collapse',
      items: [
        { keys: ['←', '→'], description: 'Collapse / expand a summary task', eventKeys: ['ArrowLeft', 'ArrowRight'] },
      ],
    },
  ],
};

/** The KeyboardEvent.key values a tab handles. */
export function handledKeys(tab: TabId): Set<string> {
  return new Set(SHORTCUTS_BY_TAB[tab].flatMap((group) => group.items.flatMap((item) => item.eventKeys)));
}
