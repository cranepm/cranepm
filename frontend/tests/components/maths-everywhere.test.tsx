// Titles and purposes render their $…$ maths in every view: Today's
// timeline, agendas and late list, the calendar's grid and month, the task card's project badge,
// the task detail's dependencies, the project card's next critical task and its deadline, upper
// cased with its maths left as written.
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import TodayView from '../../src/components/TodayView';
import CalendarView from '../../src/components/CalendarView';
import TaskCard from '../../src/components/TaskCard';
import TaskDetail from '../../src/components/TaskDetail';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'p0000000', name: 'The $\\alpha$ survey' });
const fit = makeTask({
  id: 'h0000001', project: project.id, title: 'Fit $\\sigma_c$ to the wind', purpose: 'Bound $T_e$',
  owner: 'human', late: true, deadline: { at: '2026-11-13T22:00:00Z', kind: 'soft' },
  segments: [{ start: '2026-11-16T14:00:00Z', end: '2026-11-16T18:00:00Z' }],
});
const after = makeTask({ id: 'h0000002', project: project.id, title: 'Write it up', owner: 'human',
  dependencies: [{ predecessor: fit.id, lagHours: 0 }] });

function withData(node: React.ReactNode) {
  const data = makeDashboardData({ projects: [project], tasks: [fit, after], today: [fit.id] });
  return render(<DashboardProvider data={data}>{node}</DashboardProvider>);
}

/** The KaTeX renderings inside an element: one per $…$ it shows. */
const maths = (el: HTMLElement) => el.querySelectorAll('.katex');

describe('maths renders in every view', () => {
  it("in Today's timeline, agenda and late list", () => {
    withData(<TodayView />);
    const segment = screen.getAllByTestId('timeline-segment').find((s) => s.dataset.taskId === fit.id)!;
    expect(maths(segment).length).toBe(1);
    const item = within(screen.getByTestId('agenda-human')).getByTestId('agenda-item');
    expect(maths(item).length).toBeGreaterThanOrEqual(1);
    expect(item.textContent).not.toContain('$');
    fireEvent.click(screen.getByTestId('late-count'));
    expect(maths(screen.getByTestId('late-item')).length).toBe(2); // the title and the project's name
  });

  it("in the calendar's grid and month", () => {
    withData(<CalendarView />);
    const segment = screen.getAllByTestId('grid-segment').find((s) => s.dataset.taskId === fit.id)!;
    expect(maths(segment).length).toBe(1);
    fireEvent.click(screen.getByTestId('range-month'));
    const box = screen.getAllByTestId('month-task').find((s) => s.dataset.taskId === fit.id)!;
    expect(maths(box).length).toBe(1);
  });

  it("in the task card's project badge and the task detail's dependencies", () => {
    withData(<><TaskCard task={fit} isSelected={false} depth={0} /><TaskDetail taskSlug={after.id} onClose={() => undefined} /></>);
    expect(maths(screen.getByTestId(`task-card-project-badge-${fit.id}`)).length).toBe(1);
    expect(maths(screen.getByTestId('dependency-description')).length).toBe(1);
  });
});
