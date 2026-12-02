// A project card's selected state follows the project selection (selectedProjectIds),
// which a card click and the project selector both set.

import { describe, it, expect, vi } from 'vitest';
import { render, screen, act, fireEvent } from '@testing-library/react';
import DashboardShell from '../../src/components/DashboardShell';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import { makeDashboardData, makeProject } from '../fixtures/factories';

vi.mock('../../src/components/ProjectCard', () => ({
  default: vi.fn((props: { project: { id: string; name: string }; isSelected: boolean; onSelect: (id: string) => void }) => (
    <button
      data-testid={`card-${props.project.id}`}
      data-selected={props.isSelected ? 'yes' : 'no'}
      onClick={() => props.onSelect(props.project.id)}
    >
      {props.project.name}
    </button>
  )),
}));
vi.mock('../../src/components/GanttChart', () => ({ default: vi.fn(() => <div />) }));
vi.mock('../../src/components/TasksTab', () => ({ default: vi.fn(() => <div />) }));
vi.mock('../../src/components/SharedFilterToolbar', () => ({ default: vi.fn(() => <div />) }));

function renderWithControl() {
  let ctl: ReturnType<typeof useDashboardContext> | null = null;
  function Grab() { ctl = useDashboardContext(); return null; }
  const data = makeDashboardData({
    tasks: [],
    projects: [
      makeProject({ id: 'sw', name: 'Solar Wind paper', category: 'research' }),
      makeProject({ id: 'dj', name: 'Dojo schedule', category: 'admin' }),
    ],
  });
  render(
    <DashboardProvider data={data} initialZoomLevel="month">
      <Grab />
      <DashboardShell />
    </DashboardProvider>,
  );
  return () => ctl!;
}

const selected = (id: string) => screen.getByTestId(`card-${id}`).getAttribute('data-selected');

describe('DashboardShell project card selection', () => {
  it('shows no card selected when no project is selected', () => {
    renderWithControl();
    expect(selected('sw')).toBe('no');
    expect(selected('dj')).toBe('no');
  });

  it('shows a clicked card as selected', () => {
    const ctl = renderWithControl();
    fireEvent.click(screen.getByTestId('card-sw'));
    expect(ctl().selectedProjectIds).toEqual(['sw']);
    expect(selected('sw')).toBe('yes');
  });

  it('shows every selected project card as selected', () => {
    const ctl = renderWithControl();
    act(() => { ctl().setSelectedProjectIds(['sw', 'dj']); });
    expect(selected('sw')).toBe('yes');
    expect(selected('dj')).toBe('yes');
  });
});
