// Task purpose on the task card and in the Gantt tooltip,
// project goal on the project card. Purpose also heads the task detail.
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import TaskCard from '../../src/components/TaskCard';
import ProjectCard from '../../src/components/ProjectCard';
import TaskDetail from '../../src/components/TaskDetail';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

const project = makeProject({ id: 'pg', name: 'Purpose and goal', goal: 'Show why the work exists.' });
const task = makeTask({ id: 'pg-1', project: 'pg', title: 'Write the card', purpose: 'Carry intent into execution.' });

function withData(
  node: React.ReactNode,
  overrides: { tasks?: ReturnType<typeof makeTask>[]; projects?: ReturnType<typeof makeProject>[] } = {},
) {
  const data = makeDashboardData({ projects: overrides.projects ?? [project], tasks: overrides.tasks ?? [task] });
  return render(<DashboardProvider data={data}>{node}</DashboardProvider>);
}

describe('task purpose', () => {
  it('shows on the task card below the title', () => {
    withData(<TaskCard task={task} isSelected={false} depth={0} />);
    expect(screen.getByTestId('task-card-purpose-pg-1')).toHaveTextContent('Carry intent into execution.');
  });

  it('shows nothing on the task card when the purpose is empty', () => {
    const noPurpose = { ...task, purpose: '' };
    withData(<TaskCard task={noPurpose} isSelected={false} depth={0} />, { tasks: [noPurpose] });
    expect(screen.queryByTestId('task-card-purpose-pg-1')).not.toBeInTheDocument();
  });

  it('wraps a long purpose on the task card instead of cutting it', () => {
    const long = { ...task, purpose: 'A purpose long enough to wrap across lines. '.repeat(6).trim() };
    withData(<TaskCard task={long} isSelected={false} depth={0} />, { tasks: [long] });
    const el = screen.getByTestId('task-card-purpose-pg-1');
    expect(el).toHaveTextContent(long.purpose);
    expect(el.style.whiteSpace).not.toBe('nowrap');
  });

  it('heads the task detail before the acceptance criteria', () => {
    withData(<TaskDetail taskSlug="pg-1" onClose={() => undefined} />);
    const purpose = screen.getByTestId('purpose-section');
    expect(purpose).toHaveTextContent('Carry intent into execution.');
    const criteria = screen.getByTestId('requirement-section');
    expect(purpose.compareDocumentPosition(criteria) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});

describe('project goal', () => {
  it('shows on the project card below the name', () => {
    withData(<ProjectCard project={project} isSelected={false} />);
    expect(screen.getByTestId('project-goal')).toHaveTextContent('Show why the work exists.');
    expect(screen.getByTestId('project-name')).toHaveStyle({ marginBottom: '4px' });
  });

  it('shows nothing when the goal is unread, its project not on this machine', () => {
    const noGoal = { ...project, goal: null };
    withData(<ProjectCard project={noGoal} isSelected={false} />, { projects: [noGoal] });
    expect(screen.queryByTestId('project-goal')).not.toBeInTheDocument();
  });

  it('wraps a long goal', () => {
    const long = { ...project, goal: 'A goal long enough to wrap across several lines of the card. '.repeat(4).trim() };
    withData(<ProjectCard project={long} isSelected={false} />, { projects: [long] });
    const el = screen.getByTestId('project-goal');
    expect(el).toHaveTextContent(long.goal);
    expect(el.style.whiteSpace).not.toBe('nowrap');
  });
});

// R22: task detail names the project goal the task serves, read from the
// task's own project: the goal has one home, the project.
describe('the goal a task serves, in task detail', () => {
  const other = makeProject({ id: 'ot', name: 'Other project', goal: 'A different reason.' });
  const otherTask = makeTask({ id: 'ot-1', project: 'ot', title: 'Other work', purpose: 'Other purpose.' });

  it('shows the project name and goal below the purpose', () => {
    withData(<TaskDetail taskSlug="pg-1" onClose={() => undefined} />, { projects: [project, other], tasks: [task, otherTask] });
    expect(screen.getByTestId('serves-project')).toHaveTextContent('Purpose and goal');
    expect(screen.getByTestId('serves-goal')).toHaveTextContent('Show why the work exists.');
    const purpose = screen.getByTestId('purpose-section');
    const serves = screen.getByTestId('serves-section');
    expect(purpose.compareDocumentPosition(serves) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("takes the goal of the task's own project, not another's", () => {
    withData(<TaskDetail taskSlug="ot-1" onClose={() => undefined} />, { projects: [project, other], tasks: [task, otherTask] });
    expect(screen.getByTestId('serves-goal')).toHaveTextContent('A different reason.');
    expect(screen.getByTestId('serves-goal')).not.toHaveTextContent('Show why the work exists.');
  });

  it('omits the goal line when the project has no goal', () => {
    const noGoal = { ...project, goal: '' };
    withData(<TaskDetail taskSlug="pg-1" onClose={() => undefined} />, { projects: [noGoal] });
    expect(screen.getByTestId('serves-project')).toHaveTextContent('Purpose and goal');
    expect(screen.queryByTestId('serves-goal')).not.toBeInTheDocument();
  });
});
