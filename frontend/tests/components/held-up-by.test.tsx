// The task card and the task detail show what held the task up: "Dependency (<id>)
// <title>", the id opening that task, or "Resource (<resource>) <title>", the resource's name opening
// the task that was using it and the title that task's, so the link is always the part in parentheses;
// nothing when no task held it up. heldUpBy, its resource included, is computed by the engine.
import { describe, it, expect } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import TaskCard from '../../src/components/TaskCard';
import TaskDetail from '../../src/components/TaskDetail';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';
import { link } from '../../src/tokens';

const project = makeProject({ id: 'p0000001', name: 'Paper' });
const draft = makeTask({ id: 'd0000001', project: project.id, title: 'Write the draft' });
const fit = makeTask({ id: 'f0000001', project: project.id, title: 'Run the fit', owner: 'agents' });
const byDependency = makeTask({ id: 'r0000001', project: project.id, title: 'Review the draft',
  dependencies: [{ predecessor: draft.id, lagHours: 0 }], heldUpBy: { task: draft.id, kind: 'dependency' } });
const byResource = makeTask({ id: 'r0000002', project: project.id, title: 'Plot the fit', owner: 'agents',
  heldUpBy: { task: fit.id, kind: 'resource', resource: 'agents' } });
const byBen = makeTask({ id: 'r0000004', project: project.id, title: 'Read the fit',
  heldUpBy: { task: draft.id, kind: 'resource', resource: 'human' } });
const byCategory = makeTask({ id: 'r0000005', project: project.id, title: 'Model the wind',
  heldUpBy: { task: fit.id, kind: 'resource', resource: 'category:research' } });
const free = makeTask({ id: 'r0000003', project: project.id, title: 'Read the referee report' });
const all = [draft, fit, byDependency, byResource, free, byBen, byCategory];

function withData(node: React.ReactNode) {
  return render(<DashboardProvider data={makeDashboardData({ projects: [project], tasks: all })}>{node}</DashboardProvider>);
}

function SelectedId() {
  return <span data-testid="selected">{useDashboardContext().selectedTaskSlug}</span>;
}

describe('the task card shows what held the task up', () => {
  it('reads "Dependency (<id>) <title>" for a dependency, its title beside its id', () => {
    withData(<TaskCard task={byDependency} isSelected={false} depth={0} />);
    const held = screen.getByTestId('task-card-held-up-r0000001');
    expect(held.dataset.kind).toBe('dependency');
    expect(screen.getByTestId('task-card-held-up-id-r0000001').textContent).toBe('d0000001');
    expect(screen.getByTestId('task-card-held-up-title-r0000001')).toHaveTextContent('Write the draft');
    expect(held.textContent).toBe('Held up byDependency (d0000001) Write the draft');
    // The link takes the link colour, which reads on the card; the in-progress fill keeps its own blue.
    expect(screen.getByTestId('task-card-held-up-id-r0000001')).toHaveStyle({ color: link });
  });

  it('reads "Resource (<resource>) <title>" for a resource, named as the views name it, then the holding task', () => {
    for (const [task, text, name, title] of [[byResource, 'Resource (Agents) Run the fit', 'Agents', 'Run the fit'],
                                             [byBen, 'Resource (Alex) Write the draft', 'Alex', 'Write the draft'],
                                             [byCategory, 'Resource (research) Run the fit', 'research', 'Run the fit']] as const) {
      const { unmount } = withData(<TaskCard task={task} isSelected={false} depth={0} />);
      const held = screen.getByTestId(`task-card-held-up-${task.id}`);
      expect(held.dataset.kind).toBe('resource');
      expect(held.textContent).toBe(`Held up by${text}`);
      // The link is the resource's name in parentheses; the title beside it is plain text.
      expect(screen.getByTestId(`task-card-held-up-id-${task.id}`).textContent).toBe(name);
      const titled = screen.getByTestId(`task-card-held-up-title-${task.id}`);
      expect(titled).toHaveTextContent(title);
      expect(titled.closest('[role="link"]')).toBeNull();
      unmount();
    }
  });

  it("opens the holding task from the id, not the card's own task", () => {
    withData(<><TaskCard task={byDependency} isSelected={false} depth={0} onClick={() => undefined} /><SelectedId /></>);
    fireEvent.click(screen.getByTestId('task-card-held-up-id-r0000001'));
    expect(screen.getByTestId('selected').textContent).toBe('d0000001');
  });

  it("opens the task that was using the resource from the resource's name", () => {
    let clicked = '';
    withData(<><TaskCard task={byCategory} isSelected={false} depth={0} onClick={(id) => { clicked = id; }} /><SelectedId /></>);
    fireEvent.click(screen.getByTestId('task-card-held-up-id-r0000005'));
    expect(screen.getByTestId('selected').textContent).toBe('f0000001');
    expect(clicked).toBe('');
  });

  it('shows nothing when no task held it up', () => {
    withData(<TaskCard task={free} isSelected={false} depth={0} />);
    expect(screen.queryByTestId('task-card-held-up-r0000003')).toBeNull();
    expect(screen.getByTestId('task-card-r0000003').textContent).not.toContain('Held up by');
  });
});

describe('the task detail shows what held the task up', () => {
  it('reads "Resource (<resource>) <title>", and the resource\'s name opens the task that was using it', () => {
    withData(<><TaskDetail taskSlug="r0000002" onClose={() => undefined} /><SelectedId /></>);
    expect(screen.getByTestId('held-up-value').dataset.kind).toBe('resource');
    expect(screen.getByTestId('held-up-value').textContent).toBe('Resource (Agents) Run the fit');
    expect(screen.getByTestId('held-up-id').textContent).toBe('Agents');
    expect(screen.getByTestId('held-up-title').closest('[role="link"]')).toBeNull();
    fireEvent.click(screen.getByTestId('held-up-id'));
    expect(screen.getByTestId('selected').textContent).toBe('f0000001');
  });

  it('reads "Dependency (<id>) <title>", and the id opens that task', () => {
    withData(<><TaskDetail taskSlug="r0000001" onClose={() => undefined} /><SelectedId /></>);
    expect(screen.getByTestId('held-up-value').textContent).toBe('Dependency (d0000001) Write the draft');
    expect(screen.getByTestId('held-up-id')).toHaveStyle({ color: link });
    fireEvent.click(screen.getByTestId('held-up-id'));
    expect(screen.getByTestId('selected').textContent).toBe('d0000001');
  });

  it('shows nothing when no task held it up', () => {
    withData(<TaskDetail taskSlug="r0000003" onClose={() => undefined} />);
    expect(screen.queryByTestId('held-up-value')).toBeNull();
  });
});
