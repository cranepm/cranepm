// F5: no scheduling computation and no clock in src/. Scheduling facts
// (dates, float, critical, milestone, readiness, ranking order) come from the contract; "now"
// is the file's dataDate. The scan covers every source file in src/ except the generated types
// and the stories (stories are data for review, not the app).

const SOURCES = import.meta.glob('../../src/**/*.{ts,tsx}', {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>;

/** Patterns that mean the frontend computes a scheduling fact or reads the clock. */
const FORBIDDEN: Array<[string, RegExp]> = [
  ['argument-less new Date() reads the clock', /new Date\(\s*\)/],
  ['Date.now reads the clock', /\bDate\.now\b/],
  ['cycle detection (the engine rejects cycles)', /\b(hasCycle|cycleTaskIds|detectCycle)\b/],
  ['critical-path trace-back', /\b(getCriticalPath|getAllCriticalPaths|getProjectCriticalPath|traceBack)\b/],
  ['Ready to Work computed in the frontend', /\b(getReadyTasks|readyToStart)\b/],
  ['ranking order computed in the frontend', /\b(executionPriority|getExecutionPriority)\b/],
  ['day offsets converted to dates', /\bcalendarDaysToISODate\b/],
  ['milestone derived from effort', /\beffort\s*===\s*0\b/],
  ['project-scope criticality', /\bprojectIsCritical\b/],
];

export function findForbidden(source: string): string[] {
  // Comments may name what was removed; only code counts.
  const code = source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  return FORBIDDEN.filter(([, re]) => re.test(code)).map(([why]) => why);
}

const scanned = Object.entries(SOURCES).filter(
  ([path]) => !path.includes('/src/generated/') && !path.includes('/src/stories/'),
);

describe('F5: no scheduling computation and no clock in src/', () => {
  it('scans the source files (positive control: the scan sees files)', () => {
    expect(scanned.length).toBeGreaterThan(20);
    expect(scanned.some(([path]) => path.endsWith('/src/components/gantt/TaskRow.tsx'))).toBe(true);
  });

  it.each(scanned)('%s holds no scheduling computation or clock read', (_path, source) => {
    expect(findForbidden(source)).toEqual([]);
  });

  it('flags a scratch file that reads the clock and derives a milestone (planted error)', () => {
    const scratch = [
      'export function today() { return new Date(); }',
      'export const isMilestone = (t: { effort: number }) => t.effort === 0;',
    ].join('\n');
    expect(findForbidden(scratch)).toEqual([
      'argument-less new Date() reads the clock',
      'milestone derived from effort',
    ]);
  });
});
