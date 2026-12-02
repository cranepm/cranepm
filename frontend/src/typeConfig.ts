/**
 * Type configuration: colour groups, labels and icons for the task types and
 * project categories the frontend knows. In the contract both are open strings,
 * so every lookup goes through the helpers at the end, which give a value the
 * frontend does not know a neutral label, colour and icon.
 */

import { inProgress, lag, done, notStarted, textMuted } from './tokens';

interface TypeGroup {
  color: string;
  types: string[];
}

export const TASK_TYPE_GROUPS = {
  Creation: {
    color: inProgress, // Blue #006ba7
    types: ['code', 'papers', 'analysis', 'documentation'],
  },
  Engagement: {
    color: lag, // Orange #e69f00
    types: ['conference', 'meeting', 'committee'],
  },
  Evaluation: {
    color: done, // Teal #009e73
    types: ['review'],
  },
  Administration: {
    color: notStarted, // Gray #999999
    types: ['paperwork', 'training'],
  },
} as const satisfies Record<string, TypeGroup>;

export const PROJECT_TYPE_GROUPS = {
  Technical: {
    color: inProgress, // Blue #006ba7
    types: ['software', 'infrastructure'],
  },
  Research: {
    color: lag, // Orange #e69f00
    types: ['research', 'proposal'],
  },
  Service: {
    color: done, // Teal #009e73
    types: ['service'],
  },
  Operations: {
    color: notStarted, // Gray #999999
    types: ['travel', 'admin', 'play'],
  },
} as const satisfies Record<string, TypeGroup>;

function buildColorMap(groups: Record<string, TypeGroup>): Record<string, string> {
  const map: Record<string, string> = {};
  for (const group of Object.values(groups)) {
    for (const type of group.types) {
      map[type] = group.color;
    }
  }
  return map;
}

function buildAllTypes(groups: Record<string, TypeGroup>): string[] {
  return Object.values(groups).flatMap(g => g.types);
}

export const TASK_TYPE_COLOR: Record<string, string> = buildColorMap(TASK_TYPE_GROUPS);
export const PROJECT_CATEGORY_COLOR: Record<string, string> = buildColorMap(PROJECT_TYPE_GROUPS);

export const ALL_TASK_TYPES: string[] = buildAllTypes(TASK_TYPE_GROUPS);
export const ALL_PROJECT_TYPES: string[] = buildAllTypes(PROJECT_TYPE_GROUPS);

export const TASK_TYPE_LABELS: Record<string, string> = Object.fromEntries(
  ALL_TASK_TYPES.map(t => [t, t.charAt(0).toUpperCase() + t.slice(1)])
);

export const PROJECT_TYPE_LABELS: Record<string, string> = Object.fromEntries(
  ALL_PROJECT_TYPES.map(t => [t, t.charAt(0).toUpperCase() + t.slice(1)])
);

export const PROJECT_TYPE_ICON: Record<string, string> = {
  software: 'CodeXml',
  infrastructure: 'Layers',
  research: 'ChartLine',
  proposal: 'LetterText',
  service: 'Handshake',
  travel: 'Plane',
  admin: 'ClipboardCheck',
  play: 'PartyPopper',
};

// Icon names are lucide-react's.
export const TASK_TYPE_ICON: Record<string, string> = {
  code: 'Terminal',
  papers: 'Pen',
  analysis: 'BarChart3',
  documentation: 'FileText',
  conference: 'Presentation',
  meeting: 'Users',
  committee: 'Scale',
  review: 'CheckSquare',
  paperwork: 'ClipboardPen',
  training: 'MonitorPlay',
};

// --- Lookups for open strings ---

/** Neutral style for a task type or project category the frontend does not know. */
export const NEUTRAL_TYPE_COLOR = textMuted;
/** Icon for a task type the frontend has no icon for. */
export const NEUTRAL_TASK_TYPE_ICON = 'CircleQuestionMark';
/** Icon for a project category the frontend has no icon for; distinct from the task-type one. */
export const NEUTRAL_CATEGORY_ICON = 'FileQuestionMark';

function capitalize(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export function taskTypeLabel(type: string): string {
  return TASK_TYPE_LABELS[type] ?? capitalize(type);
}

export function taskTypeColor(type: string): string {
  return TASK_TYPE_COLOR[type] ?? NEUTRAL_TYPE_COLOR;
}

export function taskTypeIcon(type: string | null): string {
  // A group carries no type: it takes the neutral icon, as an unknown type does.
  return (type === null ? undefined : TASK_TYPE_ICON[type]) ?? NEUTRAL_TASK_TYPE_ICON;
}

export function projectCategoryLabel(category: string): string {
  return PROJECT_TYPE_LABELS[category] ?? capitalize(category);
}

export function projectCategoryColor(category: string): string {
  return PROJECT_CATEGORY_COLOR[category] ?? NEUTRAL_TYPE_COLOR;
}

export function projectCategoryIcon(category: string): string {
  return PROJECT_TYPE_ICON[category] ?? NEUTRAL_CATEGORY_ICON;
}
