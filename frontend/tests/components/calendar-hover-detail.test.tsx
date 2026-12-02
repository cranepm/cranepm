// The calendar view: hovering a task shows its task card; clicking it opens its task
// detail beside the calendar. The hover card is drawn in the Gantt tooltip's frame; the detail is the
// task panel's TaskDetail, following the selection, so its links open other tasks in place.
import { useEffect } from 'react';
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import CalendarView from '../../src/components/CalendarView';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'Paper' });
const draft = makeTask({ id: 'h0000001', project: project.id, title: 'Write the draft', owner: 'human',
  segments: [{ start: '2026-11-16T14:00:00Z', end: '2026-11-16T16:00:00Z' }] });
const review = makeTask({ id: 'h0000002', project: project.id, title: 'Review the draft', owner: 'human',
  dependencies: [{ predecessor: draft.id, lagHours: 0 }], heldUpBy: { task: draft.id, kind: 'dependency' },
  segments: [{ start: '2026-11-16T16:00:00Z', end: '2026-11-16T18:00:00Z' }] });
const blocks = [{ title: 'Group meeting', resource: 'human' as const, start: '2026-11-16T19:00:00Z', end: '2026-11-16T20:00:00Z' }];

/** The calendar as the open view, with the tab the shell would show. */
function OnCalendar({ tab = 'calendar' }: { tab?: 'calendar' | 'gantt' }) {
  const { setActiveTab, activeTab } = useDashboardContext();
  useEffect(() => setActiveTab(tab), [setActiveTab, tab]);
  return <><CalendarView /><span data-testid="active-tab">{activeTab}</span></>;
}

function renderCalendar(tab?: 'calendar' | 'gantt') {
  const data = makeDashboardData({ projects: [project], tasks: [draft, review], fixedBlocks: blocks });
  return render(<DashboardProvider data={data}><OnCalendar tab={tab} /></DashboardProvider>);
}

const item = (testId: string, id: string) => screen.getAllByTestId(testId).find((el) => el.dataset.taskId === id)!;

describe('hovering a task in the calendar', () => {
  it('shows its task card beside the pointer, and leaving hides it', () => {
    renderCalendar();
    fireEvent.mouseEnter(item('grid-segment', review.id), { clientX: 200, clientY: 300 });
    const card = screen.getByTestId('calendar-hover-card');
    expect(within(card).getByTestId(`task-card-${review.id}`)).toBeInTheDocument();
    // The card never sits under the pointer, so a click there reaches the task: it starts 12 px right of
    // the pointer, ends 12 px above it (its top at y - 12, lifted by its own height), and lets clicks through.
    expect(card).toHaveStyle({ position: 'fixed', left: '212px', top: '288px', transform: 'translateY(-100%)', pointerEvents: 'none' });
    expect(card.dataset.placement).toBe('above');
    fireEvent.mouseLeave(item('grid-segment', review.id));
    expect(screen.queryByTestId('calendar-hover-card')).toBeNull();
  });

  it('places the card below the pointer near the top of the window, as the Gantt tooltip does', () => {
    renderCalendar();
    fireEvent.mouseEnter(item('grid-segment', review.id), { clientX: 10, clientY: 40 });
    const card = screen.getByTestId('calendar-hover-card');
    expect(card.dataset.placement).toBe('below');
    // Below, it starts 12 px right of and 12 px below the pointer, never over it.
    expect(card).toHaveStyle({ left: '22px', top: '52px', pointerEvents: 'none' });
    expect(card.style.transform).toBe('');
  });

  it('shows a card in the month too, and none for a fixed block', () => {
    renderCalendar();
    fireEvent.mouseEnter(screen.getAllByTestId('grid-block')[0]!, { clientX: 200, clientY: 300 });
    expect(screen.queryByTestId('calendar-hover-card')).toBeNull();
    fireEvent.click(screen.getByTestId('range-month'));
    fireEvent.mouseEnter(item('month-task', draft.id), { clientX: 200, clientY: 300 });
    expect(within(screen.getByTestId('calendar-hover-card')).getByTestId(`task-card-${draft.id}`)).toBeInTheDocument();
  });
});

describe('clicking a task in the calendar', () => {
  it('opens its task detail beside the calendar, staying on the calendar', () => {
    renderCalendar();
    expect(screen.queryByTestId('calendar-detail')).toBeNull();
    fireEvent.click(item('grid-segment', review.id));
    const detail = screen.getByTestId('calendar-detail');
    expect(within(detail).getByTestId('task-id').textContent).toBe(review.id);
    expect(screen.getByTestId('active-tab').textContent).toBe('calendar');
    expect(screen.queryByTestId('calendar-hover-card')).toBeNull();
  });

  it("follows the detail's links in place, and closes", () => {
    renderCalendar();
    fireEvent.click(item('grid-segment', review.id));
    fireEvent.click(screen.getByTestId('held-up-id'));
    expect(within(screen.getByTestId('calendar-detail')).getByTestId('task-id').textContent).toBe(draft.id);
    fireEvent.click(screen.getByTestId('calendar-detail-close'));
    expect(screen.queryByTestId('calendar-detail')).toBeNull();
  });

  it('shows no detail while another view is open, so the task panel holds the only one', () => {
    renderCalendar('gantt');
    fireEvent.click(item('grid-segment', review.id));
    expect(screen.queryByTestId('calendar-detail')).toBeNull();
  });
});
