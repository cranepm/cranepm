// A view that is not showing never changes the selection (the cleanup of 2026-11-26). The Tasks tab stays
// mounted while another tab shows; it used to clear any selection its collapsed tree hid, so a task inside a
// collapsed group never opened its detail from the calendar, nor from a hold's link. The shell is mounted
// whole, with every group in the Tasks tree collapsed, as it starts.
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'Paper' });
const group = makeTask({ id: 'g0000001', project: project.id, kind: 'group', title: 'Analysis', parent: project.id,
  owner: null, segments: [] });
const fit = makeTask({ id: 'a0000001', project: project.id, parent: group.id, title: 'Run the fit', owner: 'agents',
  segments: [{ start: '2026-11-16T14:00:00Z', end: '2026-11-16T16:00:00Z' }] });
const plot = makeTask({ id: 'a0000002', project: project.id, parent: group.id, title: 'Plot the fit', owner: 'agents',
  heldUpBy: { task: fit.id, kind: 'resource', resource: 'agents' },
  segments: [{ start: '2026-11-16T16:00:00Z', end: '2026-11-16T17:00:00Z' }] });

function renderShellOnCalendar() {
  const data = makeDashboardData({ projects: [project], tasks: [group, fit, plot] });
  render(<DashboardProvider data={data}><DashboardShell /></DashboardProvider>);
  fireEvent.click(document.querySelector('[data-tab="calendar"]')!);
}

const segment = (id: string) => screen.getAllByTestId('grid-segment').find((el) => el.dataset.taskId === id)!;
const detailId = () => within(screen.getByTestId('calendar-detail')).getByTestId('task-id').textContent;

describe('the calendar opens a task the collapsed Tasks tree hides', () => {
  it('opens the detail of a task inside a collapsed group', () => {
    renderShellOnCalendar();
    fireEvent.click(segment(plot.id));
    expect(detailId()).toBe(plot.id);
  });

  it("opens the holding task's detail from a hold's link", () => {
    renderShellOnCalendar();
    fireEvent.click(segment(plot.id));
    fireEvent.click(within(screen.getByTestId('calendar-detail')).getByTestId('held-up-id'));
    expect(detailId()).toBe(fit.id);
  });

  it('reveals the selected task when the Tasks tab shows it, expanding its group', () => {
    renderShellOnCalendar();
    fireEvent.click(segment(plot.id));
    fireEvent.click(document.querySelector('[data-tab="tasks"]')!);
    expect(screen.getByTestId(`task-${plot.id}`)).toHaveClass('selected');
  });
});
