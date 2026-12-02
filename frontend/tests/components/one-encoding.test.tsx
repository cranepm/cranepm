// Every view encodes a task alike: its fill colour is its status, its
// border colour marks the selection or the critical path, an icon shows its task type and an icon
// shows who does its work. The calendar and Today keep their border style as a second cue for the
// class of work: solid for the human's, dashed for attended agents', dotted for unattended agents'.
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import CalendarView from '../../src/components/CalendarView';
import TodayView from '../../src/components/TodayView';
import { bgDeep, criticalPath, inProgress, notStarted, selection, textPrimary, textSecondary } from '../../src/tokens';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'Paper' });
const seg = (start: string, end: string) => [{ start, end }];
const critical = makeTask({ id: 'h0000001', project: project.id, title: 'Write the draft', owner: 'human', type: 'papers',
  status: 'in_progress', critical: true, segments: seg('2026-11-16T14:00:00Z', '2026-11-16T16:00:00Z') });
const attended = makeTask({ id: 'a0000001', project: project.id, title: 'Run the fit', owner: 'agents', attended: true,
  type: 'analysis', status: 'not_started', critical: false, segments: seg('2026-11-16T16:00:00Z', '2026-11-16T18:00:00Z') });

function withData(node: React.ReactNode) {
  const data = makeDashboardData({ projects: [project], tasks: [critical, attended], today: [critical.id, attended.id] });
  return render(<DashboardProvider data={data}>{node}</DashboardProvider>);
}

const item = (testId: string, id: string) => screen.getAllByTestId(testId).find((el) => el.dataset.taskId === id)!;

/** The icons on an item: the type's and the owner's, the owner's naming its class. */
function icons(el: HTMLElement) {
  const svgs = within(el).getByTestId('task-icons').querySelectorAll('svg');
  return { count: svgs.length, owner: svgs[1]?.getAttribute('data-work-class') };
}

describe.each([
  ['the calendar grid', 'grid-segment', () => withData(<CalendarView />)],
  ['the Today timeline', 'timeline-segment', () => withData(<TodayView />)],
])('%s encodes a task as every view does', (_name, testId, renderView) => {
  it('fills by status and marks the critical path by border colour', () => {
    renderView();
    expect(item(testId, critical.id)).toHaveStyle({ backgroundColor: inProgress, borderColor: criticalPath });
    expect(item(testId, attended.id)).toHaveStyle({ backgroundColor: notStarted, borderColor: textPrimary });
  });

  it('draws its text and icons in the colour that reads on its fill: light on the dark blue, dark on the grey', () => {
    renderView();
    expect(item(testId, critical.id)).toHaveStyle({ color: textPrimary });
    expect(item(testId, attended.id)).toHaveStyle({ color: bgDeep });
    const owner = (id: string) => within(item(testId, id)).getByTestId('task-icons').querySelectorAll('svg')[1]!;
    expect([owner(critical.id).getAttribute('stroke'), owner(attended.id).getAttribute('stroke')]).toEqual([textPrimary, bgDeep]);
  });

  it('keeps the class as the border style', () => {
    renderView();
    expect(item(testId, critical.id)).toHaveStyle({ borderStyle: 'solid' });
    expect(item(testId, attended.id)).toHaveStyle({ borderStyle: 'dashed' });
  });

  it('shows the task-type icon and the owner icon', () => {
    renderView();
    expect(icons(item(testId, critical.id))).toEqual({ count: 2, owner: 'human' });
    expect(icons(item(testId, attended.id))).toEqual({ count: 2, owner: 'attended' });
  });
});

describe('the selection', () => {
  it("shows in the calendar's border colour, over the critical path's", () => {
    withData(<CalendarView />);
    fireEvent.click(item('grid-segment', critical.id));
    expect(item('grid-segment', critical.id)).toHaveStyle({ borderColor: selection });
    expect(item('grid-segment', attended.id)).toHaveStyle({ borderColor: textPrimary });
  });
});

describe("Today's agendas encode a task as the task card does", () => {
  it('the type icon in the status colour, the owner icon, and the critical path on the border', () => {
    withData(<TodayView />);
    const row = within(screen.getByTestId('agenda-human')).getByTestId('agenda-item');
    const [typeIcon] = Array.from(within(row).getByTestId('task-icons').querySelectorAll('svg'));
    expect(typeIcon).toHaveAttribute('stroke', inProgress);
    expect(icons(row)).toEqual({ count: 2, owner: 'human' });
    expect(row).toHaveStyle({ borderLeftColor: criticalPath, borderLeftStyle: 'solid' });
    const other = within(screen.getByTestId('agenda-attended')).getByTestId('agenda-item');
    expect(other).toHaveStyle({ borderLeftColor: textSecondary, borderLeftStyle: 'dashed' });
  });
});
