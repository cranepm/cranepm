// Today: the timeline's three lanes, the three agendas, the late, will-miss and slipped
// counts that open their lists, and panels that fold. Which tasks work today, and in what order,
// comes from the file's `today`; the view sorts and computes nothing.

import { describe, it, expect } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import TodayView from '../../src/components/TodayView';
import { workClassOf } from '../../src/utils/workClass';
import { deadlineKindColors, textMuted } from '../../src/tokens';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'Paper' });
const seg = (start: string, end: string) => [{ start, end }];
const tasks = [
  makeTask({ id: 'h0000001', project: project.id, title: 'Write the draft', owner: 'human',
    segments: seg('2026-11-16T14:00:00Z', '2026-11-16T18:00:00Z') }),
  makeTask({ id: 'a0000001', project: project.id, title: 'Run the fit', owner: 'agents', attended: true,
    segments: seg('2026-11-16T15:00:00Z', '2026-11-16T17:00:00Z') }),
  makeTask({ id: 'u0000001', project: project.id, title: 'Sweep the archive', owner: 'agents',
    segments: seg('2026-11-16T14:00:00Z', '2026-11-16T22:00:00Z') }),
  makeTask({ id: 'u0000002', project: project.id, title: 'Late and tomorrow', owner: 'agents', late: true, lateHours: 65,
    deadline: { at: '2026-11-13T22:00:00Z', kind: 'soft' }, segments: seg('2026-11-17T14:00:00Z', '2026-11-17T15:00:00Z') }),
  makeTask({ id: 'h0000002', project: project.id, title: 'Slipped review', owner: 'human', slipped: true,
    baselineFinish: '2026-11-17T20:00:00Z', finish: '2026-11-18T20:00:00Z' }),
  // A deadline still ahead: neither late nor slipped, so a count read from anything but the flags shows.
  makeTask({ id: 'h0000003', project: project.id, title: 'Due Friday', owner: 'human', lateHours: 0,
    deadline: { at: '2026-11-20T22:00:00Z', kind: 'hard' }, baselineFinish: '2026-11-18T20:00:00Z' }),
  // Will miss: its deadline still ahead, the engine places its finish 17 h past it.
  makeTask({ id: 'a0000002', project: project.id, title: 'Collect the dates', owner: 'agents', attended: true, lateHours: 17,
    deadline: { at: '2026-11-16T22:00:00Z', kind: 'soft' }, finish: '2026-11-17T15:00:00Z' }),
  // Its finish lies past its deadline, but the engine gives 0: the view reads lateHours and compares no dates.
  makeTask({ id: 'h0000004', project: project.id, title: 'Read lateHours only', owner: 'human', lateHours: 0,
    deadline: { at: '2026-11-16T15:00:00Z', kind: 'soft' }, finish: '2026-11-16T22:00:00Z' }),
];

function renderToday(today = ['h0000001', 'u0000001', 'a0000001']) {
  const data = makeDashboardData({ projects: [project], tasks, today,
    baseline: { name: 'plan', savedAt: '2026-11-16T14:00:00Z' } });
  return render(<DashboardProvider data={data}><TodayView /></DashboardProvider>);
}

describe('workClassOf', () => {
  it('reads the class from owner and attended, and gives a group none', () => {
    expect(tasks.map(workClassOf)).toEqual(['human', 'attended', 'unattended', 'unattended', 'human', 'human', 'attended',
      'human']);
    expect(workClassOf(makeTask({ id: 'g0000000', project: project.id, title: 'G', kind: 'group', owner: null }))).toBeNull();
  });
});

describe('TodayView', () => {
  it('lays today\'s segments on three lanes, each marked by its class\'s border', () => {
    renderToday();
    for (const [lane, id, style] of [['human', 'h0000001', 'solid'], ['attended', 'a0000001', 'dashed'],
      ['unattended', 'u0000001', 'dotted']] as const) {
      const segment = within(screen.getByTestId(`lane-${lane}`)).getByTestId('timeline-segment');
      expect(segment.dataset.taskId).toBe(id);
      expect(segment.style.borderStyle).toBe(style);
    }
  });

  it('lists each class\'s tasks in the file\'s today order, and leaves out tasks not in today', () => {
    renderToday(['u0000001', 'h0000001', 'a0000001']);
    const ids = (lane: string) =>
      within(screen.getByTestId(`agenda-${lane}`)).queryAllByTestId('agenda-item').map((li) => li.dataset.taskId);
    expect(ids('human')).toEqual(['h0000001']);
    expect(ids('attended')).toEqual(['a0000001']);
    expect(ids('unattended')).toEqual(['u0000001']);
  });

  it('counts late and slipped tasks from their flags, and each count opens its list', () => {
    renderToday();
    expect(screen.getByTestId('late-count').textContent).toBe('1 late · 1 soft');
    expect(screen.getByTestId('slipped-count').textContent).toBe('1 slipped');
    expect(screen.queryByTestId('late-list')).toBeNull();
    fireEvent.click(screen.getByTestId('late-count'));
    expect(screen.getAllByTestId('late-item').map((li) => li.textContent)).toEqual([
      expect.stringContaining('Late and tomorrow'),
    ]);
    fireEvent.click(screen.getByTestId('slipped-count'));
    expect(screen.queryByTestId('late-list')).toBeNull();
    expect(screen.getByTestId('slipped-list').textContent).toContain('Slipped review');
    expect(screen.getByTestId('baseline-name').textContent).toContain('plan');
  });

  it('counts the tasks that will miss their deadline from lateHours, and lists each with its hours past it', () => {
    renderToday();
    expect(screen.getByTestId('will-miss-count').textContent).toBe('2 will miss · 2 soft');
    fireEvent.click(screen.getByTestId('will-miss-count'));
    expect(screen.getByTestId('panel-will-miss-list').textContent).toContain('Tasks that will miss their deadline');
    expect(screen.getAllByTestId('will-miss-item').map((li) => li.textContent)).toEqual([
      expect.stringContaining('Late and tomorrow'),
      expect.stringContaining('Collect the dates'),
    ]);
    expect(screen.getAllByTestId('will-miss-item-detail').map((d) => d.textContent)).toEqual([
      expect.stringMatching(/^65 h past its soft deadline /),
      expect.stringMatching(/^17 h past its soft deadline /),
    ]);
  });

  it('splits late and will-miss by deadline kind after a muted centred dot, hard first, each kind in its colour; slipped names no kind', () => {
    const hardLate = makeTask({ id: 'u0000003', project: project.id, title: 'Hard and late', owner: 'agents', late: true,
      lateHours: 20, deadline: { at: '2026-11-14T22:00:00Z', kind: 'hard' } });
    const data = makeDashboardData({ projects: [project], tasks: [...tasks, hardLate], today: [],
      baseline: { name: 'plan', savedAt: '2026-11-16T14:00:00Z' } });
    render(<DashboardProvider data={data}><TodayView /></DashboardProvider>);
    expect(screen.getByTestId('late-count').textContent).toBe('2 late · 1 hard 1 soft');
    expect(screen.getByTestId('will-miss-count').textContent).toBe('3 will miss · 1 hard 2 soft');
    expect(screen.getByTestId('slipped-count').textContent).toBe('1 slipped');
    const late = within(screen.getByTestId('late-count'));
    expect(late.getByTestId('count-kind-separator')).toHaveStyle({ color: textMuted });
    for (const kind of ['hard', 'soft']) {
      const word = late.getByTestId(`count-kind-${kind}`);
      expect(word.dataset.deadlineKind).toBe(kind);
      expect(word).toHaveStyle({ color: deadlineKindColors[kind] });
    }
    expect(within(screen.getByTestId('slipped-count')).queryByTestId(/^count-kind-/)).toBeNull();
  });

  it('a count of none names no kinds', () => {
    const data = makeDashboardData({ projects: [project], tasks: [tasks[0]!], today: [] });
    render(<DashboardProvider data={data}><TodayView /></DashboardProvider>);
    expect(screen.getByTestId('late-count').textContent).toBe('0 late');
    expect(screen.getByTestId('will-miss-count').textContent).toBe('0 will miss');
  });

  it('folds each panel to its header', () => {
    renderToday();
    for (const id of ['timeline', 'agenda-human', 'agenda-attended', 'agenda-unattended']) {
      fireEvent.click(screen.getByTestId(`panel-${id}-toggle`));
      expect(screen.getByTestId(`panel-${id}`).dataset.open).toBe('false');
    }
    expect(screen.queryByTestId('day-timeline')).toBeNull();
    expect(screen.queryAllByTestId('agenda-item')).toEqual([]);
  });
});
