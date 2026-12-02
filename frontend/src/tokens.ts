/**
 * The design tokens: the dashboard's colours, its face and its marks. Components and tests import them
 * from here rather than writing hex values or glyphs; styles/variables.css declares the same colours as
 * CSS variables.
 *
 * Structural tokens are pure neutrals (R=G=B). Semantic tokens take the Okabe-Ito palette's values,
 * except the in-progress blue and the link blue. Brand tokens are the mark's own colours.
 */

// --- Type ---
// The one font token: its stack lives in styles/variables.css (--font-ui), read here by name.
export const fontUi = 'var(--font-ui)';

// --- Structural (R=G=B) ---
export const strokeContrast = '#000000';
export const bgDeep = '#0d0d0d';
export const bgPage = '#151515';
export const bgCard = '#1c1c1c';
export const bgRowAlt = '#222222';
export const bgHover = '#262626';
export const bgActiveTint = 'rgba(0, 114, 178, 0.2)';
export const bgSelected = '#2a2a2a';
export const gridMinor = '#2a2a2a';
export const border = '#2e2e2e';
export const gridMajor = '#3a3a3a';
export const arrowNonCritical = '#4d4d4d';
export const textMuted = '#666666';
export const textSecondary = '#999999';
export const textPrimary = '#e6e6e6';

// --- Semantic (Okabe-Ito canonical) ---
// Status colours, one per task status in the contract.
export const done = '#009e73';
// Okabe-Ito's blue #0072b2 darkened along its own hue, so the light text on it reaches WCAG AA's 4.5:1 (4.6:1).
export const inProgress = '#006ba7';
export const notStarted = '#999999';
export const cancelled = '#999999'; // visual distinction via opacity
// Links and the ids that open a task: the in-progress blue lightened (inProgressLight's value), so a link reads at 3:1
// or more on every ground it sits on (the card, hovered, selected), while the fill keeps its own blue.
export const link = '#1a8ac9';
// Deadline kind: red is a hard deadline and orange a soft one, on every view (deadlineKindColors below).
// A missed hard deadline is a failure, a missed soft one a warning.
export const danger = '#d55e00';
export const warning = '#e69f00';
export const criticalPath = '#cc79a7';
export const selection = '#f0e442';
export const slack = '#56b4e9';
export const lag = '#e69f00';

// --- Semantic variants ---
export const inProgressDark = '#005a8c';
export const inProgressLight = '#1a8ac9';
export const doneDark = '#007a5a';
export const doneLight = '#1ab38a';
export const dangerDark = '#a84900';
export const dangerLight = '#e8751a';
export const notStartedDark = '#777777';
export const notStartedLight = '#adadad';
export const cancelledDark = '#777777';
export const cancelledLight = '#adadad';

// --- Brand (identity only) ---
// The mark's colours, from brand/README.md (Colours), their one home; tests/test_brand.py checks them.
// They mark the brand alone and encode nothing in the data: gold means no status, deadline or path.
export const brandNavy = '#0F2836';
export const brandGold = '#D7B56A';
export const brandNeutralLight = '#E6E6E6';

// --- Marks ---
// The milestone's mark on every view; critical is drawn as a criticalPath border, never as this mark.
export const milestoneGlyph = '\u25C6';

// --- Lookup maps (for dynamic resolution) ---
export const statusColors: Record<string, string> = {
  in_progress: inProgress,
  not_started: notStarted,
  done: done,
  cancelled: cancelled,
};

// Deadline kind to its colour: what red and orange mean on every view. The lag token shares the soft
// value, in a form of its own (the Gantt's dashed lag box holding its hours).
export const deadlineKindColors: Record<string, string> = {
  hard: danger,
  soft: warning,
};

// --- Threshold aliases ---
export const thresholdHealthy = done;
export const thresholdWarning = warning;
export const thresholdCritical = danger;
export const thresholdNodata = notStarted;

export const thresholdColors: Record<string, string> = {
  healthy: thresholdHealthy,
  warning: thresholdWarning,
  critical: thresholdCritical,
  nodata: thresholdNodata,
};

// --- CSS variable map (for token_value test resolution) ---
export const tokenMap: Record<string, string> = {
  '--stroke-contrast': strokeContrast,
  '--bg-deep': bgDeep,
  '--bg-page': bgPage,
  '--bg-card': bgCard,
  '--bg-row-alt': bgRowAlt,
  '--bg-hover': bgHover,
  '--bg-active-tint': bgActiveTint,
  '--bg-selected': bgSelected,
  '--grid-minor': gridMinor,
  '--border': border,
  '--grid-major': gridMajor,
  '--arrow-non-critical': arrowNonCritical,
  '--text-muted': textMuted,
  '--text-secondary': textSecondary,
  '--text-primary': textPrimary,
  '--done': done,
  '--in-progress': inProgress,
  '--link': link,
  '--danger': danger,
  '--warning': warning,
  '--not-started': notStarted,
  '--cancelled': cancelled,
  '--critical-path': criticalPath,
  '--selection': selection,
  '--slack': slack,
  '--lag': lag,
  '--in-progress-dark': inProgressDark,
  '--in-progress-light': inProgressLight,
  '--done-dark': doneDark,
  '--done-light': doneLight,
  '--danger-dark': dangerDark,
  '--danger-light': dangerLight,
  '--not-started-dark': notStartedDark,
  '--not-started-light': notStartedLight,
  '--cancelled-dark': cancelledDark,
  '--cancelled-light': cancelledLight,
  '--threshold-healthy': thresholdHealthy,
  '--threshold-warning': thresholdWarning,
  '--threshold-critical': thresholdCritical,
  '--threshold-nodata': thresholdNodata,
  '--brand-navy': brandNavy,
  '--brand-gold': brandGold,
  '--brand-neutral-light': brandNeutralLight,
};
