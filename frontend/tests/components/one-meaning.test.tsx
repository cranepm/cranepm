// Each mark means one thing on every view. The diamond is a milestone, never critical (critical is the
// criticalPath border); red is a hard deadline and orange a soft one, from deadlineKindColors, never
// nearness, lateness or emphasis. The test renders every view on data that holds both kinds, near and
// far, late and on time, and scans the whole page: each element drawn in red or orange sits inside an
// element that names its deadline's kind, and each diamond inside an element marked a milestone.
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import TaskCard from '../../src/components/TaskCard';
import TaskDetail from '../../src/components/TaskDetail';
import Legend from '../../src/components/gantt/Legend';
import { criticalPath, deadlineKindColors, milestoneGlyph } from '../../src/tokens';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

// The Gantt's lag box keeps the lag token, which has the soft deadline's orange as its value, in a form of
// its own (a dashed box holding its hours). Whether it keeps that colour is still open, so the scan
// leaves it out by name until that is decided.
const LAG_EXEMPT = '[data-testid^="lag-"], [data-testid="legend-item-lag"]';

const paper = makeProject({ id: 'p0000001', name: 'Paper' });
const toolkit = makeProject({ id: 'p0000002', name: 'Toolkit' });
const today = (from: string, to: string) => [{ start: `2026-11-16T${from}:00Z`, end: `2026-11-16T${to}:00Z` }];

// A hard deadline 10 days out, which nearness would colour orange; it will miss it, so it overruns.
const submit = makeTask({
  id: 'h0000001', project: paper.id, title: 'Submit the draft', critical: true,
  acceptanceCriteria: 'Given the draft When it is sent Then the journal acknowledges it',
  deadline: { at: '2026-11-26T22:00:00Z', kind: 'hard' },
  start: '2026-11-16T14:00:00Z', finish: '2026-11-27T22:00:00Z', lateFinish: '2026-11-26T22:00:00Z',
  bindingDeadline: 'h0000001', lateHours: 24, segments: today('14', '16'),
});
// A soft deadline already past, which nearness would colour red; it is late and works today.
const outline = makeTask({
  id: 's0000001', project: toolkit.id, title: 'Send the outline', status: 'in_progress',
  deadline: { at: '2026-11-13T22:00:00Z', kind: 'soft' }, late: true, slipped: true,
  start: '2026-11-16T16:00:00Z', finish: '2026-11-16T18:00:00Z', lateFinish: '2026-11-13T22:00:00Z',
  bindingDeadline: 's0000001', lateHours: 68, segments: today('16', '18'),
});
const release = makeTask({
  id: 'm0000001', project: paper.id, title: 'Release', milestone: true, critical: true, hours: 0,
  start: '2026-11-27T22:00:00Z', finish: '2026-11-27T22:00:00Z', lateFinish: '2026-11-27T22:00:00Z',
});

const data = makeDashboardData({
  projects: [paper, toolkit],
  tasks: [submit, outline, release],
  today: [submit.id, outline.id],
});

/** Every view, the task detail, a milestone's card and the Gantt's legend, with Today's lists open. */
function renderEveryView() {
  render(
    <DashboardProvider data={data}>
      <DashboardShell />
      <TaskDetail taskSlug={submit.id} onClose={() => {}} />
      <TaskCard task={release} isSelected={false} depth={0} />
      <Legend visible={true} onToggle={() => {}} />
    </DashboardProvider>,
  );
  fireEvent.click(screen.getByTestId('late-count'));
}

const hexOf = (r: string, g: string, b: string) => '#' + [r, g, b].map((v) => Number(v).toString(16).padStart(2, '0')).join('');

/** The red and orange an element draws in, from its style and its SVG paint, as the kinds they mean. */
function kindsDrawn(el: Element): Set<string> {
  const style = (el as HTMLElement).style;
  const paints = [
    style?.color, style?.backgroundColor, style?.backgroundImage, style?.borderColor, style?.borderTopColor,
    style?.borderLeftColor, style?.stroke, style?.fill, el.getAttribute('stroke'), el.getAttribute('fill'),
  ].filter((p): p is string => !!p).join(' ').toLowerCase();
  const hexes = [
    ...Array.from(paints.matchAll(/rgba?\((\d+),\s*(\d+),\s*(\d+)/g), (m) => hexOf(m[1]!, m[2]!, m[3]!)),
    ...Array.from(paints.matchAll(/#[0-9a-f]{6}/g), (m) => m[0]),
  ];
  const kinds = new Set<string>();
  for (const [kind, colour] of Object.entries(deadlineKindColors)) {
    if (hexes.includes(colour.toLowerCase())) kinds.add(kind);
  }
  return kinds;
}

describe('each mark means one thing on every view', () => {
  it('red and orange are drawn only where a deadline of that kind is named', () => {
    renderEveryView();
    // Today's counts name their kinds: the scan below must find these, each inside its kind.
    expect(screen.getByTestId('late-count')).toHaveTextContent('1 late · 1 soft');
    expect(screen.getByTestId('will-miss-count')).toHaveTextContent('2 will miss · 1 hard 1 soft');
    const seen: Record<string, number> = { hard: 0, soft: 0 };
    const strays: string[] = [];
    for (const el of Array.from(document.body.querySelectorAll('*'))) {
      if (el.closest(LAG_EXEMPT)) continue;
      for (const kind of kindsDrawn(el)) {
        seen[kind]! += 1;
        if (el.closest('[data-deadline-kind]')?.getAttribute('data-deadline-kind') !== kind) {
          strays.push(`${kind}: ${el.getAttribute('data-testid') ?? el.tagName} "${el.textContent?.slice(0, 40)}"`);
        }
      }
    }
    expect(strays).toEqual([]);
    // The positive control: the scan found both colours, so an empty list of strays means something.
    expect(seen.hard).toBeGreaterThan(0);
    expect(seen.soft).toBeGreaterThan(0);
  });

  it('the diamond marks milestones alone; the critical count is the critical border', () => {
    renderEveryView();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const diamonds: Element[] = [];
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.textContent?.includes(milestoneGlyph)) diamonds.push(node.parentElement!);
    }
    expect(diamonds.length).toBeGreaterThan(0);
    expect(diamonds.filter((el) => !el.closest('[data-mark="milestone"]'))).toEqual([]);
    const critical = screen.getByTestId('inline-status-item-critical');
    expect(critical).toHaveTextContent('2 critical');
    expect(critical).toHaveStyle({ borderLeftColor: criticalPath, borderLeftStyle: 'solid', borderLeftWidth: '3px' });
    expect(critical.style.borderTopStyle).toBe('');
  });
});
