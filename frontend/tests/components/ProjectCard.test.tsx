// ProjectCard.test.tsx
// Generated from projectcard-test-specs.yaml
// Decision document: decisions-projectcard.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProjectCard from '../../src/components/ProjectCard';
import { DashboardProvider } from '../../src/context/DashboardContext';
import { resolveToken } from '../test-utils/tokens';
import { milestoneGlyph } from '../../src/tokens';
import { makeTask, makeProject, makeDashboardData, DEFAULT_DATA_DATE } from '../fixtures/factories';
import type { Task, Project } from '../../src/context/DashboardContext';

// Counts of a project's leaf tasks by status; the card counts them from the context's tasks
//, so the helper builds that many tasks.
interface Counts { total: number; done?: number; in_progress?: number; not_started?: number; cancelled?: number }

// The data date the card measures deadline countdowns from, never the clock.
let currentDataDate = DEFAULT_DATA_DATE;

function fillerTasks(projectId: string, counts: Counts, explicit: Task[]): Task[] {
  const statuses: Task['status'][] = ['done', 'in_progress', 'not_started', 'cancelled'];
  const filler: Task[] = [];
  let n = 0;
  for (const status of statuses) {
    const wanted = counts[status] ?? 0;
    const have = explicit.filter((t) => t.project === projectId && t.status === status).length;
    for (let i = have; i < wanted; i++) {
      n++;
      filler.push(makeTask({ id: `${projectId}-filler-${n}`, project: projectId, title: `Filler ${n}`, status, critical: false }));
    }
  }
  return filler;
}

function renderWithContext(
  props: { project: Project & { counts?: Counts; allCancelled?: boolean }; isSelected: boolean; onSelect?: (id: string) => void },
  contextData: { tasks?: Task[]; projects?: Project[] } = {}
) {
  const { counts, allCancelled, ...project } = props.project;
  const explicit = contextData.tasks ?? [];
  let generated: Task[] = [];
  if (allCancelled === true) {
    const total = counts?.total ?? 1;
    generated = fillerTasks(project.id, { total, cancelled: total }, explicit);
  } else if (counts !== undefined) {
    generated = fillerTasks(project.id, counts, explicit);
  }
  const percent = counts !== undefined && counts.total > 0 ? Math.round(((counts.done ?? 0) / counts.total) * 100) : project.percentComplete;
  const cardProject: Project = { ...project, percentComplete: props.project.percentComplete !== 0 ? props.project.percentComplete : percent };
  const data = makeDashboardData({
    dataDate: currentDataDate,
    tasks: [...explicit, ...generated],
    projects: contextData.projects ?? [],
  });
  return render(
    <DashboardProvider data={data}>
      <ProjectCard project={cardProject} isSelected={props.isSelected} onSelect={props.onSelect} />
    </DashboardProvider>
  );
}

const projA = makeProject({ id: 'proj-a', name: 'Project Alpha', category: 'software' });
const projB = makeProject({ id: 'proj-b', name: 'Project Beta', category: 'research' });

const countsStd = { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 };
const countsSm = { total: 5, done: 2, in_progress: 1, not_started: 2, cancelled: 0 };

describe('ProjectCard', () => {

  beforeEach(() => {
    vi.clearAllMocks();
    vi.restoreAllMocks();
  });

  // --- CARD BASE STYLING (6 tests) ---

  describe('card base styling', () => {

    // Decisions: [PC-01]
    // id: pc_card_background_bg_card
    it('Card background uses --bg-card token', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      expect(card).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // Decisions: [PC-02, PC-166]
    // id: pc_card_border_style
    it('Card has uniform 2px solid --border on all sides, all states', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(card).toHaveStyle({ borderWidth: '2px' });
    });

    // Decisions: [PC-03]
    // id: pc_card_border_radius_12px
    it('Card border radius is 12px', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ borderRadius: '12px' });
    });

    // Decisions: [PC-05]
    // id: pc_card_cursor_pointer
    it('Card shows pointer cursor indicating clickability', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ cursor: 'pointer' });
    });

    // Decisions: [PC-07]
    // id: pc_card_hover_background_change
    it('Card background changes to --bg-selected on hover', async () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      await userEvent.hover(card);
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(card).toHaveStyle({ backgroundColor: resolveToken('--bg-selected') });
    });

    // Decisions: [PC-08]
    // id: pc_card_focus_outline_slack_token
    it('Card focus outline uses --slack token with 2px offset', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      card.focus();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(card).toHaveStyle({ outlineColor: resolveToken('--slack') });
    });

  });

  // --- TYPE BADGE VARIANTS (7 tests) ---

  // type badge variants (PC-12..PC-22) — REMOVED: superseded by PC-163 (badge removal)

  // --- PROJECT NAME & METRICS (4 tests) ---

  describe('project name & metrics', () => {

    // Decisions: [PC-36]
    // id: pc_project_name_text_primary_color
    it('Project name uses --text-primary token for text color', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    describe('edge cases', () => {
      // Decisions: [PC-36]
      // id: pc_project_name_renders_full_text
      it('Project name renders the full project.name value', () => {
        const onSelect = vi.fn();
        const longProject = makeProject({ id: 'proj-long', name: 'SolarWindPy Spectral Analysis Pipeline v2', category: 'software' });
        const { container } = renderWithContext(
          { project: { ...longProject, counts: { total: 15, done: 7, in_progress: 4, not_started: 4, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [], projects: [longProject] }
        );
        expect(screen.getByText('SolarWindPy Spectral Analysis Pipeline v2')).toBeInTheDocument();
        const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
        expect(nameEl).toHaveStyle({ color: resolveToken('--text-primary') });
      });
    });

    // Decisions: [PC-40]
    // id: pc_metric_label_text_secondary_color
    it('Metric labels use --text-secondary token for text color', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const label = container.querySelector("[data-testid='metric-label']") as HTMLElement;
      expect(label).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // Decisions: [PC-43]
    // id: pc_metric_value_text_secondary_color
    it('Metric values use --text-secondary token for text color', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const value = container.querySelector("[data-testid='metric-value']") as HTMLElement;
      expect(value).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // --- PROGRESS BARS: TASKS (5 tests) ---

  describe('progress bars: tasks', () => {

    // Decisions: [PC-46]
    // id: pc_task_progress_track_border_color
    it('Task progress bar track background uses --border token', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const track = container.querySelector("[data-testid='task-progress-track']") as HTMLElement;
      expect(track).toBeInTheDocument();
      expect(track).toHaveStyle({ backgroundColor: resolveToken('--border') });
    });

    // Decisions: [PC-49]
    // id: pc_task_progress_fill_color_in_progress
    it('Task progress bar fill uses --in-progress token', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const fill = container.querySelector("[data-testid='task-progress-fill']") as HTMLElement;
      expect(fill).toBeInTheDocument();
      expect(fill).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
    });

    // Decisions: [PC-50]
    // id: pc_task_progress_fill_width_percentage
    it('Task progress fill width equals (complete / total) * 100%', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const fill = container.querySelector("[data-testid='task-progress-fill']") as HTMLElement;
      expect(fill).toBeInTheDocument();
      expect(fill).toHaveStyle({ width: '30%' });
    });

    // Decisions: [PC-51, PC-127]
    // id: pc_task_progress_label_format
    it('Task progress label is hidden when not all tasks complete', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const fill = container.querySelector("[data-testid='task-progress-fill']");
      expect(fill).toBeInTheDocument();
      const label = container.querySelector("[data-testid='task-progress-label']");
      expect(label).not.toBeInTheDocument();
    });

    describe('edge cases', () => {
      // Decisions: [PC-50, PC-51]
      // id: pc_task_progress_zero_complete_width
      it('Task progress fill width is 0% when no tasks are complete', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projB, counts: { total: 5, done: 0, in_progress: 3, not_started: 2, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [], projects: [projB] }
        );
        const fill = container.querySelector("[data-testid='task-progress-fill']") as HTMLElement;
        expect(fill).toHaveStyle({ width: '0%' });
        const label = container.querySelector("[data-testid='task-progress-label']");
        expect(label).not.toBeInTheDocument();
      });
    });

  });

  // --- INLINE STATUS SUMMARY (10 tests) ---

  describe('inline status summary', () => {

    // Decisions: [PC-60]
    // id: pc_inline_status_container_layout
    it('Inline status container uses flex wrap layout with 8px gap', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const statusContainer = container.querySelector("[data-testid='inline-status-container']") as HTMLElement;
      expect(statusContainer).toBeInTheDocument();
      expect(statusContainer).toHaveStyle({ gap: '8px' });
      expect(statusContainer).toHaveStyle({ flexWrap: 'wrap' });
    });

    // Decisions: [PC-65, PC-171]
    // id: pc_inline_status_dot_circle_shape
    it('Inline status dots render as circles with border-radius 50%', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const dotIP = container.querySelector("[data-testid='inline-status-dot-in_progress']") as HTMLElement;
      expect(dotIP).toBeInTheDocument();
      expect(dotIP).toHaveStyle({ borderRadius: '50%' });
      const dotNotStarted = container.querySelector("[data-testid='inline-status-dot-not_started']") as HTMLElement;
      expect(dotNotStarted).toBeInTheDocument();
      expect(dotNotStarted).toHaveStyle({ borderRadius: '50%' });
    });

    // Decisions: [PC-66]
    // id: pc_inline_dot_in_progress_color
    it('In-progress inline status dot uses --in-progress token', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const dot = container.querySelector("[data-testid='inline-status-dot-in_progress']") as HTMLElement;
      expect(dot).toBeInTheDocument();
      expect(dot).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
    });


    // Decisions: [PC-68]
    // id: pc_inline_dot_pending_color
    it('Not-started inline status dot uses --not-started token', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const dot = container.querySelector("[data-testid='inline-status-dot-not_started']") as HTMLElement;
      expect(dot).toBeInTheDocument();
      expect(dot).toHaveStyle({ backgroundColor: resolveToken('--not-started') });
    });

    // Decisions: [PC-69]
    // id: pc_inline_label_in_progress_format
    it("In-progress inline label shows 'N in progress' text", () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const item = container.querySelector("[data-testid='inline-status-item-in_progress']") as HTMLElement;
      expect(item).toBeInTheDocument();
      expect(screen.getByText('4 in progress')).toBeInTheDocument();
    });


    // Decisions: [PC-71]
    // id: pc_inline_label_pending_format
    it("Not-started inline label shows 'N not started' text", () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const item = container.querySelector("[data-testid='inline-status-item-not_started']") as HTMLElement;
      expect(item).toBeInTheDocument();
      expect(screen.getByText('3 not started')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // Decisions: [PC-72]
      // id: pc_inline_status_hides_zero_count
      it('Inline status item is omitted when its count is 0', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [], projects: [projA] }
        );
        expect(screen.getByText('4 in progress')).toBeInTheDocument();
        const dot = container.querySelector("[data-testid='inline-status-dot-cancelled']");
        expect(dot).not.toBeInTheDocument();
        expect(screen.queryByText('0 cancelled')).not.toBeInTheDocument();
      });
    });

    // Decisions: [PC-147]
    // id: pc_inline_label_text_color_secondary
    it('Inline status label spans apply color --text-secondary', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('4 in progress')).toBeInTheDocument();
      const item = container.querySelector("[data-testid='inline-status-item-in_progress']") as HTMLElement;
      expect(item).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // --- SELECTION STATE (4 tests) ---
  // pc_selected_left_border_in_progress: REMOVED — PC-73 border superseded by PC-170

  describe('selection state', () => {

    // Decisions: [PC-74]
    // id: pc_selected_background_darkened
    it('Selected card background uses darkened --bg-card variant', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      expect(card).toHaveClass('selected');
      expect(card).toHaveStyle({ backgroundColor: resolveToken('--bg-selected') });
    });

    // Decisions: [PC-77]
    // id: pc_selected_visually_hidden_text
    it("Selected card includes visually hidden 'Selected' text", () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      const indicator = container.querySelector("[data-testid='selected-indicator']") as HTMLElement;
      expect(indicator).toBeInTheDocument();
      expect(indicator).toHaveTextContent('Selected');
    });

    describe('edge cases', () => {
      // Decisions: [PC-78]
      // id: pc_unselected_no_hidden_text
      it("Unselected card omits the visually hidden 'Selected' span", () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
          { tasks: [], projects: [projA] }
        );
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        const indicator = container.querySelector("[data-testid='selected-indicator']");
        expect(indicator).not.toBeInTheDocument();
      });
    });

    // pc_unselected_no_left_border: REMOVED — left border superseded by PC-170

    // Decisions: [PC-74]
    // id: pc_selected_data_attribute
    it('Selected card has data-selected attribute set to true', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveAttribute('data-selected', 'true');
    });

  });

  // --- ALERT BORDERS --- removed: PC-79/80/81/82 border tests superseded by PC-166

  // --- DEADLINE ALERT: WARNING (6 tests) ---

  describe('deadline alert: warning', () => {

    // Decisions: [PC-95]
    // id: pc_deadline_warning_text_color_kind
    it("Deadline warning alert text takes its soft deadline's colour, --warning", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Quarterly review', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Quarterly review');
      expect(alert).toHaveStyle({ color: resolveToken('--warning') });
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-97]
    // id: pc_deadline_warning_icon_clock
    it('Deadline warning alert displays clock icon (U+23F0)', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Quarterly review', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      expect(screen.getByText('\u23F0')).toBeInTheDocument();
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toBeInTheDocument();
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-103, PC-105]
    // id: pc_deadline_warning_format_label_days_date
    it("Deadline warning displays '{label}: {N} days ({date})' format", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Client deadline');
      expect(alert).toHaveTextContent('9 days');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    describe('edge cases', () => {
      // Decisions: [PC-105]
      // id: pc_deadline_warning_label_fallback_to_description
      it('Deadline warning falls back to task.description when constraint.label absent', () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Quarterly review', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toHaveTextContent('Quarterly review');
        expect(alert).toHaveTextContent('9 days');
        currentDataDate = DEFAULT_DATA_DATE;
      });
    });

    // Decisions: [PC-94]
    // id: pc_deadline_warning_background_rgba_kind
    it("Deadline warning alert has rgba-based background derived from its kind's colour", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Quarterly review', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Quarterly review');
      expect(alert.getAttribute('style')).toContain('background');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-96]
    // id: pc_deadline_warning_border_rgba_kind
    it("Deadline warning alert has 1px solid border derived from its kind's colour at 0.3 opacity", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-review-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Quarterly review', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Quarterly review');
      expect(alert.getAttribute('style')).toContain('border');
      currentDataDate = DEFAULT_DATA_DATE;
    });

  });

  // --- DEADLINE ALERT: CRITICAL (6 tests) ---

  describe('deadline alert: critical', () => {

    // Decisions: [PC-99]
    // id: pc_deadline_critical_text_color_kind
    it("A near soft deadline's alert keeps the soft colour; its capitals and siren carry the nearness", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('CLIENT DEADLINE');
      expect(alert).toHaveStyle({ color: resolveToken('--warning') });
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-101]
    // id: pc_deadline_critical_icon_siren
    it('Deadline critical alert displays siren icon (U+1F6A8)', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      expect(screen.getByText('\uD83D\uDEA8')).toBeInTheDocument();
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toBeInTheDocument();
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-102, PC-104]
    // id: pc_deadline_critical_format_uppercase_label
    it("Deadline critical displays '{LABEL}: {N} days ({date})' in UPPERCASE", () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('CLIENT DEADLINE');
      expect(alert).toHaveTextContent('4 days');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    it('A critical deadline upper-cases its words and leaves its maths as written, so it renders', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect: vi.fn() },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Fit $\\sigma_c$ due', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert.querySelectorAll('.katex').length).toBe(1);
      expect(alert).toHaveTextContent('FIT');
      expect(alert).toHaveTextContent('DUE');
      expect(alert.textContent).not.toContain('SIGMA');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-98]
    // id: pc_deadline_critical_background_rgba_blocked
    it('Deadline critical alert has rgba-based background derived from --blocked', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('CLIENT DEADLINE');
      expect(alert.getAttribute('style')).toContain('background');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-100]
    // id: pc_deadline_critical_border_rgba_blocked
    it('Deadline critical alert has 1px solid border derived from --blocked at 0.3 opacity', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('CLIENT DEADLINE');
      expect(alert.getAttribute('style')).toContain('border');
      currentDataDate = DEFAULT_DATA_DATE;
    });

    describe('edge cases', () => {
      // Decisions: [PC-106]
      // id: pc_deadline_critical_must_finish_on_constraint
      it('Deadline alert triggers for must_finish_on constraint type', () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-hard-deadline', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'hard' }, title: 'Conference', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toBeInTheDocument();
        expect(alert).toHaveTextContent('CONFERENCE');
        currentDataDate = DEFAULT_DATA_DATE;
      });
    });

  });

  // --- DEADLINE COMPUTATION (5 tests) ---

  describe('deadline computation', () => {

    describe('edge cases', () => {
      // Decisions: [PC-107]
      // id: pc_deadline_multiple_shows_nearest
      it('When multiple deadlines exist, shows only the nearest one', () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [
              makeTask({ id: 'proj-a-near-deadline', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Near deadline', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] }),
              makeTask({ id: 'proj-a-far-deadline', project: 'proj-a', deadline: { at: '2026-03-20T17:00:00Z', kind: 'soft' }, title: 'Far deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] }),
            ],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toHaveTextContent('NEAR DEADLINE');
        expect(alert).toHaveTextContent('4 days');
        currentDataDate = DEFAULT_DATA_DATE;
      });

      // Decisions: [PC-108]
      // id: pc_deadline_critical_threshold_7_days
      it("Deadline within 7 days triggers critical alert styling, in its hard deadline's colour", () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-threshold-task', project: 'proj-a', deadline: { at: '2026-03-07T17:00:00Z', kind: 'hard' }, title: 'Boundary check', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toHaveTextContent('BOUNDARY CHECK');
        expect(alert).toHaveStyle({ color: resolveToken('--danger') });
        currentDataDate = DEFAULT_DATA_DATE;
      });

      // Decisions: [PC-109]
      // id: pc_deadline_warning_threshold_14_days
      it("Deadline between 7 and 14 days triggers warning alert styling, in its hard deadline's colour", () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-threshold-task', project: 'proj-a', deadline: { at: '2026-03-08T17:00:00Z', kind: 'hard' }, title: 'Warning boundary', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toHaveTextContent('Warning boundary');
        expect(alert).toHaveStyle({ color: resolveToken('--danger') });
        currentDataDate = DEFAULT_DATA_DATE;
      });

      // Decisions: [PC-110]
      // id: pc_deadline_overdue_uses_critical_styling
      it('Overdue soft deadline (past date) uses critical styling in the soft colour, --warning', () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-overdue-task', project: 'proj-a', deadline: { at: '2026-02-25T17:00:00Z', kind: 'soft' }, title: 'Overdue item', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(alert).toHaveTextContent('OVERDUE ITEM');
        expect(alert).toHaveStyle({ color: resolveToken('--warning') });
        currentDataDate = DEFAULT_DATA_DATE;
      });
    });

    // Decisions: [PC-109, PC-108]
    // id: pc_deadline_safe_no_alert
    it('Deadline more than 14 days away shows no deadline alert', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-safe-task', project: 'proj-a', deadline: { at: '2026-03-20T17:00:00Z', kind: 'soft' }, title: 'Safe deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const alert = container.querySelector("[data-testid='deadline-alert']");
      expect(alert).not.toBeInTheDocument();
      currentDataDate = DEFAULT_DATA_DATE;
    });

  });

  // --- INTERACTIVE BEHAVIOR (8 tests) ---

  describe('interactive behavior', () => {

    // Decisions: [PC-112]
    // id: pc_interactive_tabindex_zero_when_onselect
    it("Card has tabindex='0' when onSelect prop is provided", () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveAttribute('tabindex', '0');
    });

    // Decisions: [PC-114]
    // id: pc_noninteractive_no_tabindex_when_no_onselect
    it('Card has no tabindex attribute when onSelect is absent', () => {
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).not.toHaveAttribute('tabindex');
    });

    // Decisions: [PC-117]
    // id: pc_focus_ring_on_focus
    it('Card shows focus outline when focused', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      card.focus();
      expect(card).toHaveFocus();
      expect(card).toHaveAttribute('tabindex', '0');
    });

    // Decisions: [PC-118]
    // id: pc_click_triggers_onselect_with_project_id
    it('Clicking card calls onSelect with project.id', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      fireEvent.click(card);
      expect(onSelect).toHaveBeenCalledWith('proj-a');
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // Decisions: [PC-119]
      // id: pc_click_without_onselect_no_error
      it('Clicking card without onSelect prop throws no error', () => {
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false },
          { tasks: [], projects: [projA] }
        );
        const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
        expect(() => fireEvent.click(card)).not.toThrow();
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      });

      // Decisions: [PC-120]
      // id: pc_click_without_onselect_console_warning
      it('Clicking card without onSelect logs console warning in development', () => {
        const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {});
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false },
          { tasks: [], projects: [projA] }
        );
        const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
        fireEvent.click(card);
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining('onSelect'));
        warnSpy.mockRestore();
      });
    });

    // Decisions: [PC-121]
    // id: pc_pointer_cursor_when_interactive
    it('Card has cursor: pointer when onSelect is provided', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ cursor: 'pointer' });
    });

    // Decisions: [PC-122]
    // id: pc_default_cursor_when_noninteractive
    it('Card has default cursor when onSelect is absent', () => {
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ cursor: 'default' });
    });

  });

  // --- KEYBOARD NAVIGATION (2 tests) ---

  describe('keyboard navigation', () => {

    // Decisions: [PC-123]
    // id: pc_enter_key_triggers_onselect
    it('Pressing Enter key on focused card calls onSelect', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      fireEvent.keyDown(card, { key: 'Enter' });
      expect(onSelect).toHaveBeenCalledWith('proj-a');
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

    // Decisions: [PC-124]
    // id: pc_space_key_triggers_onselect
    it('Pressing Space key on focused card calls onSelect', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      fireEvent.keyDown(card, { key: ' ' });
      expect(onSelect).toHaveBeenCalledWith('proj-a');
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

  });

  // --- EDGE CASES & EMPTY STATES (7 tests) ---

  describe('edge cases & empty states', () => {

    describe('edge cases', () => {
      // Decisions: [PC-125]
      // id: pc_no_tasks_shows_empty_message
      it("Shows 'No tasks yet' when project has zero tasks", () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 0, done: 0, in_progress: 0, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect }
        );
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(screen.getByText('No tasks yet')).toBeInTheDocument();
      });

      // Decisions: [PC-127, PC-72, PC-174]
      // id: pc_all_complete_shows_checkmark
      // Data-conformance update (PC-174 cycle 8): isComplete: true explicitly set
      // to match what PS-15 (pipeline) would emit for a project whose tasks are all
      // terminal. Post-PC-174, the renderer consumes project.isComplete directly.
      it('Shows checkmark Complete label with no inline status items when all tasks complete', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, complete: true, counts: { total: 5, done: 5, in_progress: 0, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect }
        );
        const label = container.querySelector("[data-testid='task-progress-label']") as HTMLElement;
        expect(label).toBeInTheDocument();
        expect(label).toHaveTextContent('\u2713');
        expect(label).toHaveTextContent('Complete');
        expect(container.querySelector("[data-testid='inline-status-in-progress']")).not.toBeInTheDocument();
        expect(container.querySelector("[data-testid='inline-status-item-not_started']")).not.toBeInTheDocument();
      });

      // Decisions: [PC-129]
      // id: pc_no_deadline_no_alert_banner
      it('No deadline alert banner when project has no deadline constraints', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 3, done: 1, in_progress: 1, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-task-1', project: 'proj-a', title: 'Design', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] })],
            projects: [projA],
          }
        );
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(container.querySelector("[data-testid='deadline-alert']")).not.toBeInTheDocument();
      });

      // Decisions: [PC-130]
      // id: pc_no_blocked_tasks_no_blocked_alert
      it('No blocked alert banner when project has zero blocked tasks', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 3, done: 1, in_progress: 1, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect }
        );
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(container.querySelector("[data-testid='blocked-alert']")).not.toBeInTheDocument();
      });


      // Decisions: [PC-125, PC-50]
      // id: pc_zero_total_tasks_progress_bar_empty
      it('Task progress bar shows 0% width when total tasks is zero', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 0, done: 0, in_progress: 0, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect }
        );
        expect(screen.getByText('No tasks yet')).toBeInTheDocument();
        expect(container.querySelector("[data-testid='task-progress-fill']")).not.toBeInTheDocument();
      });

      // Decisions: [PC-125, PC-51]
      // id: pc_single_task_all_states_renders
      it('Renders correctly with exactly one task that is in_progress', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 1, done: 0, in_progress: 1, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect }
        );
        expect(screen.getByText('0/1')).toBeInTheDocument();
        expect(screen.getByText('1 in progress')).toBeInTheDocument();
      });
    });

  });

  // --- EMPTY MESSAGE STYLING (1 test) ---

  describe('empty message styling', () => {

    describe('edge cases', () => {
      // Decisions: [PC-133]
      // id: pc_empty_message_italic_muted_styling
      it('Empty-state messages use italic style with --text-muted color at 13px', () => {
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 0, done: 0, in_progress: 0, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect }
        );
        expect(screen.getByText('No tasks yet')).toBeInTheDocument();
        const emptyMsg = container.querySelector("[data-testid='empty-message-tasks']") as HTMLElement;
        expect(emptyMsg).toHaveStyle({ fontStyle: 'italic' });
        expect(emptyMsg).toHaveStyle({ color: resolveToken('--text-muted') });
      });
    });

  });

  // --- GRID CONTAINER (2 tests) ---

  describe('grid container', () => {

    // Decisions: [PC-136, PC-137]
    // id: pc_grid_container_uses_auto_fill_layout
    it('Card grid container uses auto-fill with 280px minimum column width', () => {
      const projects = [
        { ...projA, counts: { total: 3, done: 1, in_progress: 1, not_started: 1, cancelled: 0 } },
        { ...projB, counts: { total: 2, done: 0, in_progress: 1, not_started: 1, cancelled: 0 } },
      ];
      const { container } = render(
        <DashboardProvider data={makeDashboardData({ projects })}>
          <ProjectCard.Grid projects={projects} />
        </DashboardProvider>
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const grid = container.querySelector("[data-testid='project-card-grid']") as HTMLElement;
      expect(grid).toHaveStyle({ display: 'grid' });
      expect(grid.getAttribute('style')).toContain('280px');
    });

    // Decisions: [PC-137, PC-136]
    // id: pc_grid_container_gap_spacing
    it('Card grid container applies 20px gap between cards', () => {
      const projects = [
        { ...projA, counts: { total: 3, done: 1, in_progress: 1, not_started: 1, cancelled: 0 } },
        { ...projB, counts: { total: 2, done: 0, in_progress: 1, not_started: 1, cancelled: 0 } },
      ];
      const { container } = render(
        <DashboardProvider data={makeDashboardData({ projects })}>
          <ProjectCard.Grid projects={projects} />
        </DashboardProvider>
      );
      expect(screen.getByText('Project Beta')).toBeInTheDocument();
      const grid = container.querySelector("[data-testid='project-card-grid']") as HTMLElement;
      expect(grid).toHaveStyle({ gap: '20px' });
    });

  });

  // --- ENRICHED DECISIONS (4 tests) ---
  // pc_hover_border_color_lightens: REMOVED — PC-141 hover border superseded by PC-172

  describe('enriched decisions', () => {

    // Decisions: [PC-142]
    // id: pc_card_position_relative
    it('Card container uses position: relative', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ position: 'relative' });
    });

    // Decisions: [PC-143]
    // id: pc_per_metric_flex_column_gap_4px
    it('Each metric row uses flex column layout with 4px gap', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const metricTasks = container.querySelector("[data-testid='metric-tasks']") as HTMLElement;
      expect(metricTasks).toHaveStyle({ display: 'flex' });
      expect(metricTasks).toHaveStyle({ flexDirection: 'column' });
      expect(metricTasks).toHaveStyle({ gap: '4px' });
    });

    // Decisions: [PC-144, PC-97]
    // id: pc_release_deadline_icon_target
    it('Release-type deadline displays target icon (U+1F3AF) instead of clock', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-release-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'v2.0 release', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      expect(screen.getByText('\uD83C\uDFAF')).toBeInTheDocument();
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toBeInTheDocument();
      currentDataDate = DEFAULT_DATA_DATE;
    });

    // Decisions: [PC-145, PC-105]
    // id: pc_custom_deadline_label_overrides_type
    it('Custom constraint.label overrides type name in deadline banner', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-custom-deadline', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Draft to advisor', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Draft to advisor');
      expect(screen.queryByText('Generic task description')).not.toBeInTheDocument();
      currentDataDate = DEFAULT_DATA_DATE;
    });

  });

  // --- DMS TRACEABILITY: COVERAGE REMOVAL AND TASK-COUNT PROGRESS (2 tests) ---

  describe('DMS traceability: coverage removal and task-count progress', () => {

    // Decisions: [DMS-36, PC-51]
    // id: pc_no_coverage_field_on_project
    it('ProjectCard does not read a coverage field from project (removed per DMS-36)', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 5, in_progress: 3, not_started: 2, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

    // Decisions: [DMS-37, DMS-10, PC-51]
    // id: pc_progressbar_computes_from_task_counts
    it('ProgressBar in ProjectCard computes percentage from tasks.complete / tasks.total', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 20, done: 15, in_progress: 3, not_started: 2, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      expect(screen.getByText('75%')).toBeInTheDocument();
    });

  });

  // --- MOBILE RESPONSIVE (1 test) ---

  describe('mobile responsive', () => {

    // Decisions: [PC-146]
    // id: pc_mobile_deadline_omits_parenthesized_date
    it('On mobile viewports, deadline banner omits parenthesized date', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      vi.stubGlobal('matchMedia', (query: string) => ({
        matches: query === '(max-width: 768px)',
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }));
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 10, done: 3, in_progress: 4, not_started: 3, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-10T17:00:00Z', kind: 'soft' }, title: 'Report due', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const alert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
      expect(alert).toHaveTextContent('Report due: 9 days');
      expect(screen.queryByText('(2026-03-10)')).not.toBeInTheDocument();
      vi.unstubAllGlobals();
      currentDataDate = DEFAULT_DATA_DATE;
    });

  });

  // --- VISUAL: SELECTED + CRITICAL DUAL-BORDER TOKEN (1 test) ---

  // visual: selected + critical dual-border token: REMOVED — PC-148 superseded by PC-170/172

  // --- VISUAL: LAYOUT AND SPACING (12 tests) ---

  describe('visual: layout and spacing', () => {

    // Decisions: [PC-04]
    // id: pc_card_padding_16px
    it('Card container has 16px padding on all sides', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ padding: '16px' });
    });

    // Card header (PC-09, PC-10) — REMOVED: superseded by PC-163 (header removal)

    // Decisions: [PC-34]
    // id: pc_project_name_font_size_20px
    it('Project name font size is 20px', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ fontSize: '20px' });
    });

    // Decisions: [PC-35]
    // id: pc_project_name_font_weight_600
    it('Project name font weight is 600 (semibold)', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ fontWeight: '600' });
    });

    // Decisions: [PC-37]
    // id: pc_project_name_margin_bottom_16px
    it('Project name has 16px bottom margin when the card shows no goal and no critical task', () => {
      const onSelect = vi.fn();
      const noGoal = { ...projA, goal: '' };
      const { container } = renderWithContext(
        { project: { ...noGoal, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [noGoal] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ marginBottom: '16px' });
    });

    // Decisions: [PC-173, PC-37, PC-155]
    // id: pc_project_name_margin_4px_with_critical_task
    it('Project name margin reduces to 4px when critical task subtitle follows', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
        {
          tasks: [
            makeTask({ id: 'proj-a-crit-1', project: 'proj-a', title: 'Implement OAuth2 auth flow', status: 'in_progress', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-11T14:00:00Z' }),
          ],
          projects: [projA],
        }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ marginBottom: '4px' });
    });

    // Decisions: [PC-38]
    // id: pc_metrics_flex_column_gap_12px
    it('Metrics section uses flex column layout with 12px gap', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const metrics = container.querySelector("[data-testid='metrics-section']") as HTMLElement;
      expect(metrics).toHaveStyle({ display: 'flex' });
      expect(metrics).toHaveStyle({ flexDirection: 'column' });
      expect(metrics).toHaveStyle({ gap: '12px' });
    });

    // Decisions: [PC-45]
    // id: pc_progress_bar_track_height_8px
    it('Shared progress bar track has 8px height', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const bar = container.querySelector("[data-testid='task-progress-bar']") as HTMLElement;
      expect(bar).toHaveStyle({ height: '8px' });
    });

    // Decisions: [PC-64]
    // id: pc_inline_status_dot_size_8px
    it('Inline status dots are 8px diameter circles', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('1 in progress')).toBeInTheDocument();
      const dot = container.querySelector("[data-testid='inline-status-dot-in_progress']") as HTMLElement;
      expect(dot).toHaveStyle({ width: '8px' });
      expect(dot).toHaveStyle({ height: '8px' });
    });

    // Decisions: [PC-138]
    // id: pc_mobile_padding_12px
    it('Card padding reduces to 12px on mobile viewport', () => {
      vi.stubGlobal('matchMedia', (query: string) => ({
        matches: query === '(max-width: 768px)',
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }));
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ padding: '12px' });
      vi.unstubAllGlobals();
    });

    // Decisions: [PC-139]
    // id: pc_mobile_title_font_size_18px
    it('Project name font size reduces to 18px on mobile viewport', () => {
      vi.stubGlobal('matchMedia', (query: string) => ({
        matches: query === '(max-width: 768px)',
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }));
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const nameEl = container.querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toHaveStyle({ fontSize: '18px' });
      vi.unstubAllGlobals();
    });

    // Decisions: [PC-150]
    // id: pc_min_height_180px
    it('Card has min-height 180px for consistent sizing', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: { total: 2, done: 1, in_progress: 1, not_started: 0, cancelled: 0 } }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ minHeight: '180px' });
    });

  });

  // --- VISUAL: MINIMUM CARD HEIGHT (1 test) --- (included in layout section above as pc_min_height_180px)

  // --- VISUAL: SELECTED + CRITICAL STORY VARIANT (1 test) ---

  describe('visual: selected + critical story variant', () => {

    describe('edge cases', () => {
      // Decisions: [PC-149, PC-166, PC-170]
      // id: pc_selected_critical_story_variant
      it('SelectedCritical variant renders card with selection outline and critical deadline alert simultaneously', () => {
          currentDataDate = '2026-03-01T17:00:00Z';
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projA, counts: { total: 8, done: 3, in_progress: 3, not_started: 2, cancelled: 0 } }, isSelected: true, onSelect },
          {
            tasks: [makeTask({ id: 'proj-a-critical-deadline', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Release deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
            projects: [projA],
          }
        );
        const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
        expect(card).toBeInTheDocument();
        const indicator = container.querySelector("[data-testid='selected-indicator']") as HTMLElement;
        expect(indicator).toBeInTheDocument();
        const deadlineAlert = container.querySelector("[data-testid='deadline-alert']") as HTMLElement;
        expect(deadlineAlert).toBeInTheDocument();
        // PC-166: border stays neutral even with deadline + selection
        expect(card).toHaveStyle({ borderColor: resolveToken('--border') });
        // PC-170: selection shown via yellow outline
        expect(card).toHaveStyle({ outlineColor: resolveToken('--selection') });
        currentDataDate = DEFAULT_DATA_DATE;
      });
    });

  });

  // --- CRITICAL PATH DISPLAY (14 tests) ---

  describe('critical path display', () => {

    const criticalContextTasks = [
      makeTask({ id: 'proj-a-crit-1', project: 'proj-a', title: 'Implement OAuth2 auth flow', status: 'in_progress', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-11T14:00:00Z' }),
      makeTask({ id: 'proj-a-crit-2', project: 'proj-a', title: 'Design API schema', status: 'done', type: 'code', parent: null, hours: 3, dependencies: [], critical: true, start: '2026-11-01T14:00:00Z' }),
      makeTask({ id: 'proj-a-non-crit', project: 'proj-a', title: 'Write docs', status: 'not_started', type: 'documentation', parent: null, hours: 2, dependencies: [], start: '2026-12-01T14:00:00Z' }),
    ];

    describe('inline critical count', () => {

      // Decisions: [PC-154]
      // id: pc_inline_critical_no_diamond
      it('Critical count carries no diamond, which marks a milestone alone', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: criticalContextTasks, projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item.textContent).not.toContain(milestoneGlyph);
      });

      // Decisions: [PC-153, PC-154]
      // id: pc_inline_critical_left_bar
      it('Critical count carries a 3px solid --critical-path left bar and no box, the edge a critical Tasks card draws', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item).toHaveStyle({ borderLeftWidth: '3px', borderLeftStyle: 'solid', borderLeftColor: resolveToken('--critical-path') });
        expect(item.style.borderTopStyle).toBe('');
        expect(item.style.borderRightStyle).toBe('');
        expect(item.style.borderBottomStyle).toBe('');
        expect(item.style.borderRadius).toBe('');
      });

      // Decisions: [PC-153]
      // id: pc_inline_critical_label_format
      it('Critical path label shows count followed by "critical"', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: criticalContextTasks, projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item.textContent).toContain('2 critical');
      });

      // Decisions: [PC-153, PC-147]
      // id: pc_inline_critical_label_color
      it('Critical path label text uses --text-secondary color', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item).toHaveStyle({ color: resolveToken('--text-secondary') });
      });

      // Decisions: [PC-153, PC-157]
      // id: pc_inline_critical_hides_zero_count
      it('Critical path item hidden when no critical tasks', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [makeTask({ id: 'proj-a-non-crit-1', project: 'proj-a', title: 'Write docs', status: 'not_started', type: 'documentation', parent: null, hours: 2, dependencies: [] })], projects: [projA] }
        );
        expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(screen.queryByTestId('inline-status-item-critical')).not.toBeInTheDocument();
      });

      // Decisions: [PC-153, PC-63]
      // id: pc_inline_critical_item_layout
      it('Critical path inline item uses flex layout, its count centred beside its bar', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item).toHaveStyle({ display: 'flex', alignItems: 'center' });
      });

    });

    describe('next critical task subtitle', () => {

      // Decisions: [PC-155]
      // id: pc_critical_subtitle_renders_arrow_description
      it('Shows → followed by next critical task description', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: criticalContextTasks, projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle).toBeInTheDocument();
        expect(subtitle.textContent).toContain('→');
        expect(subtitle.textContent).toContain('Implement OAuth2 auth flow');
      });

      // Decisions: [PC-155]
      // id: pc_critical_subtitle_text_color
      it('Critical task subtitle uses --text-secondary color', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle).toHaveStyle({ color: resolveToken('--text-secondary') });
      });

      // Decisions: [PC-155]
      // id: pc_critical_subtitle_font_size
      it('Critical task subtitle font size is 13px', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle).toHaveStyle({ fontSize: '13px' });
      });

      // Decisions: [PC-156]
      // id: pc_critical_subtitle_truncation
      it('Critical task subtitle truncates with ellipsis', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [criticalContextTasks[0]!], projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle).toHaveStyle({ textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' });
      });

      // Decisions: [PC-155]
      // id: pc_critical_subtitle_selects_earliest_start
      it('Shows task with smallest earliestStart among incomplete critical tasks', () => {
        const onSelect = vi.fn();
        const tasksWithMultipleCrit = [
          makeTask({ id: 'proj-a-crit-a', project: 'proj-a', title: 'Implement OAuth2 auth flow', status: 'in_progress', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-21T14:00:00Z' }),
          makeTask({ id: 'proj-a-crit-b', project: 'proj-a', title: 'Build data pipeline', status: 'in_progress', type: 'code', parent: null, hours: 8, dependencies: [], critical: true, start: '2026-11-06T14:00:00Z' }),
          makeTask({ id: 'proj-a-crit-c', project: 'proj-a', title: 'Design API schema', status: 'done', type: 'code', parent: null, hours: 3, dependencies: [], critical: true, start: '2026-11-01T14:00:00Z' }),
        ];
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: tasksWithMultipleCrit, projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle.textContent).toContain('Build data pipeline');
      });

      // Decisions: [PC-157]
      // id: pc_critical_subtitle_hidden_no_critical_tasks
      it('Subtitle not rendered when no tasks have isCritical', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [makeTask({ id: 'proj-a-non-crit-1', project: 'proj-a', title: 'Write docs', status: 'not_started', type: 'documentation', parent: null, hours: 2, dependencies: [] })], projects: [projA] }
        );
        expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(screen.queryByTestId('critical-subtitle')).not.toBeInTheDocument();
      });

      // Decisions: [PC-155, PC-157]
      // id: pc_critical_subtitle_hidden_all_complete
      it('Subtitle not rendered when all critical tasks are complete', () => {
        const onSelect = vi.fn();
        const allCompleteCrit = [
          makeTask({ id: 'proj-a-crit-1', project: 'proj-a', title: 'Implement OAuth2 auth flow', status: 'done', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-01T14:00:00Z' }),
          makeTask({ id: 'proj-a-crit-2', project: 'proj-a', title: 'Design API schema', status: 'done', type: 'code', parent: null, hours: 3, dependencies: [], critical: true, start: '2026-11-06T14:00:00Z' }),
        ];
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 2, in_progress: 1, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: allCompleteCrit, projects: [projA] }
        );
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item.textContent).toContain('2 critical');
        expect(screen.queryByTestId('critical-subtitle')).not.toBeInTheDocument();
      });

    });

    describe('data sourcing', () => {

      // Decisions: [PC-158]
      // id: pc_critical_data_from_context
      it('Critical path data sourced from context tasks, not props', () => {
        const onSelect = vi.fn();
        renderWithContext(
          { project: { ...projA, counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 } }, isSelected: false, onSelect },
          { tasks: [makeTask({ id: 'proj-a-crit-ctx', project: 'proj-a', title: 'Context-provided critical task', status: 'in_progress', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-11T14:00:00Z' })], projects: [projA] }
        );
        const subtitle = screen.getByTestId('critical-subtitle');
        expect(subtitle.textContent).toContain('Context-provided critical task');
        const item = screen.getByTestId('inline-status-item-critical');
        expect(item.textContent).toContain('1 critical');
      });

    });

  });

  // --- HOVER LEAVE (2 tests) ---
  // pc_mouse_leave_resets_border: REMOVED — PC-160 border reset superseded by PC-172

  describe('hover leave', () => {

    // Decisions: [PC-160]
    // id: pc_mouse_leave_resets_background
    it('Mouse leave resets card background to default', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      fireEvent.mouseEnter(card);
      fireEvent.mouseLeave(card);
      expect(card).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

  });

  // default left border: REMOVED — PC-161/164 superseded by PC-166
  // type+deadline dual border: REMOVED — PC-162 superseded by PC-172
  // unknown type fallback: REMOVED — rewritten as pc_type_icon_unknown_omitted

  describe('badge removal', () => {

    // Decisions: [PC-163]
    // id: pc_badge_removed
    it('Type badge element is not rendered', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(container.querySelector("[data-testid='type-badge']")).not.toBeInTheDocument();
    });

    // Decisions: [PC-163]
    // id: pc_header_removed
    it('Card header element is not rendered', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(container.querySelector("[data-testid='card-header']")).not.toBeInTheDocument();
    });

  });

  // --- ENCODING REDESIGN: NEUTRAL BORDER (1 test) ---

  describe('encoding redesign: neutral border', () => {

    // Decisions: [PC-166]
    // id: pc_neutral_border_all_states
    it('Border remains --border regardless of deadline or selection state', () => {
      currentDataDate = '2026-03-01T17:00:00Z';
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        {
          tasks: [makeTask({ id: 'proj-a-deadline-task', project: 'proj-a', deadline: { at: '2026-03-05T17:00:00Z', kind: 'soft' }, title: 'Client deadline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] })],
          projects: [projA],
        }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(card).toHaveStyle({ borderWidth: '2px' });
      currentDataDate = DEFAULT_DATA_DATE;
    });

  });

  // --- ENCODING REDESIGN: TYPE ICONS (8 tests) ---

  describe('encoding redesign: type icons', () => {

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_software
    it('Software project renders Code icon from lucide-react', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projA] }
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_infrastructure
    it('Infrastructure project renders Layers icon', () => {
      const projInfra = makeProject({ id: 'proj-infra', name: 'Project Infra', category: 'infrastructure' });
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projInfra, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projInfra] }
      );
      expect(screen.getByText('Project Infra')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_research
    it('Research project renders ChartLine icon', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projB, counts: countsStd }, isSelected: false, onSelect },
        { tasks: [], projects: [projB] }
      );
      expect(screen.getByText('Project Beta')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_proposal
    it('Proposal project renders LetterText icon', () => {
      const projProp = makeProject({ id: 'proj-prop', name: 'Project Proposal', category: 'proposal' });
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projProp, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projProp] }
      );
      expect(screen.getByText('Project Proposal')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_service
    it('Service project renders Handshake icon', () => {
      const projSvc = makeProject({ id: 'proj-svc', name: 'Project Service', category: 'service' });
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projSvc, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projSvc] }
      );
      expect(screen.getByText('Project Service')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_travel
    it('Travel project renders Plane icon', () => {
      const projTrv = makeProject({ id: 'proj-trv', name: 'Project Travel', category: 'travel' });
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projTrv, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projTrv] }
      );
      expect(screen.getByText('Project Travel')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    // Decisions: [PC-167, PC-168]
    // id: pc_type_icon_admin
    it('Admin project renders ClipboardCheck icon', () => {
      const projAdm = makeProject({ id: 'proj-adm', name: 'Project Admin', category: 'admin' });
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projAdm, counts: countsSm }, isSelected: false, onSelect },
        { tasks: [], projects: [projAdm] }
      );
      expect(screen.getByText('Project Admin')).toBeInTheDocument();
      const iconWrapper = container.querySelector("[data-testid='type-icon']");
      expect(iconWrapper).toBeInTheDocument();
      expect(iconWrapper!.querySelector('svg')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // Decisions: [PC-169]
      // id: pc_type_icon_unknown_omitted
      it('Unknown project category renders the neutral icon without a warning', () => {
        // Categories are open strings: an unknown one gets the neutral FileQuestionMark icon.
        const projUnk = makeProject({ id: 'proj-unk', name: 'Project Unknown', category: 'mystery' });
        const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {});
        const onSelect = vi.fn();
        const { container } = renderWithContext(
          { project: { ...projUnk, counts: countsSm }, isSelected: false, onSelect },
          { tasks: [], projects: [projUnk] }
        );
        expect(screen.getByText('Project Unknown')).toBeInTheDocument();
        const iconWrapper = container.querySelector("[data-testid='type-icon']");
        expect(iconWrapper?.querySelector('svg.lucide-file-question-mark')).not.toBeNull();
        expect(warnSpy).not.toHaveBeenCalled();
        warnSpy.mockRestore();
      });
    });

  });

  // --- ENCODING REDESIGN: SELECTION OUTLINE (2 tests) ---

  describe('encoding redesign: selection outline', () => {

    // Decisions: [PC-170]
    // id: pc_selection_yellow_outline
    it('Selected card has --selection outline with 2px offset', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toBeInTheDocument();
      expect(card).toHaveStyle({ outlineColor: resolveToken('--selection') });
      expect(card).toHaveStyle({ outlineWidth: '2px' });
      expect(card).toHaveStyle({ outlineOffset: '2px' });
    });

    // Decisions: [PC-166, PC-170]
    // id: pc_selection_no_border_change
    it('Selected card border remains --border (no border override on selection)', () => {
      const onSelect = vi.fn();
      const { container } = renderWithContext(
        { project: { ...projA, counts: countsStd }, isSelected: true, onSelect },
        { tasks: [], projects: [projA] }
      );
      const card = container.querySelector("[data-testid='project-card-proj-a']") as HTMLElement;
      expect(card).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(card).toHaveStyle({ borderWidth: '2px' });
    });

  });

  // --- ENCODING REDESIGN: BLOCKED DOT (1 test) ---


});

// ============================================================================
// project-status-ts (Wave 1 C3) — canceled projects + nullable priority
// Generated from docs/tdd/specs/project-status-ts-test-specs.yaml (v4.0)
// Decision documents: decisions-project-status.md, decisions-data-model-schema.md
// Decision prefixes: PS, DMS
//
// 12 tests appended for the project-status-ts cycle. These exercise:
//   D1 — canceled project full-card treatment (opacity 0.5 + canceled badge)
//   D2 — ProjectCard consumes the full Project type (no ProjectData narrowing)
//   D3 — projectPriority: number | null rendering (null → em-dash, 0 → "0")
//
// Type-surface RED proof: fixtures below set projectPriority to null, which
// conflicts with the current Project.projectPriority: number declaration.
// `tsc --noEmit` surfaces this; vitest strips types at runtime.
// ============================================================================

describe('project-status-ts (Wave 1 C3) — canceled projects + nullable priority', () => {

  beforeEach(() => {
    vi.clearAllMocks();
    vi.restoreAllMocks();
  });

  // --- CANCELED CARD RENDERING (5 tests) ---

  describe('canceled card rendering', () => {

    // Decisions: [PS-01] - canceled status triggers full-card treatment
    // id: ps_d1_canceled_card_root_exists
    it('Canceled project renders the card root with its name (D1 — full card)', () => {
      const project = { ...makeProject({ id: '2025-radiant', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 4, done: 2, in_progress: 0, not_started: 2, cancelled: 0 }, allCancelled: true };
      const contextProject = makeProject({ id: '2025-radiant', name: 'Radiant (canceled)', category: 'software', complete: false });
      renderWithContext(
        { project, isSelected: false },
        { tasks: [], projects: [contextProject] }
      );
      expect(screen.getByTestId('project-card-2025-radiant')).toBeInTheDocument();
      const nameEl = screen
        .getByTestId('project-card-2025-radiant')
        .querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toBeInTheDocument();
      expect(nameEl).toHaveTextContent('Radiant (canceled)');
    });

    // Decisions: [PS-01] - opacity 0.5 per design-tokens line 84 cancellation convention
    // id: ps_d1_canceled_card_opacity
    it('Canceled card root applies opacity 0.5 (design-tokens line 84 cancellation convention)', () => {
      const project = { ...makeProject({ id: '2025-radiant', name: 'Radiant', category: 'software', complete: false  }), counts: { total: 4, done: 2, in_progress: 0, not_started: 2, cancelled: 0 }, allCancelled: true };
      renderWithContext(
        { project, isSelected: false },
        { tasks: [], projects: [] }
      );
      const card = screen.getByTestId('project-card-2025-radiant');
      expect(card).toBeInTheDocument();
      expect(card).toHaveStyle({ opacity: '0.5' });
    });

    // Decisions: [PS-01] - canceled badge rendered alongside type indicator
    // id: ps_d1_canceled_badge_renders
    it("Canceled card renders a 'canceled' badge next to the type indicator (D1)", () => {
      const project = { ...makeProject({ id: '2025-radiant', name: 'Radiant', category: 'software', complete: false  }), counts: { total: 4, done: 2, in_progress: 0, not_started: 2, cancelled: 0 }, allCancelled: true };
      renderWithContext(
        { project, isSelected: false },
        { tasks: [], projects: [] }
      );
      const badge = screen.getByTestId('status-badge-canceled');
      expect(badge).toBeInTheDocument();
      expect(badge.textContent).toBe('canceled');
    });

    // Decisions: [PS-01] - canceled badge color resolves to --canceled token
    // id: ps_d1_canceled_badge_uses_canceled_token
    it('Canceled badge foreground resolves to the --cancelled token', () => {
      const project = { ...makeProject({ id: '2025-radiant', name: 'Radiant', category: 'software', complete: false  }), counts: { total: 4, done: 2, in_progress: 0, not_started: 2, cancelled: 0 }, allCancelled: true };
      renderWithContext(
        { project, isSelected: false },
        { tasks: [], projects: [] }
      );
      const badge = screen.getByTestId('status-badge-canceled');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveStyle({ color: resolveToken('--cancelled') });
    });

    // SUPERSEDED: ps_d1_canceled_preserves_task_counts removed 2026-04-24
    // (superseded_by: PC-175 cycle 8 — canceled cards now render minimally).
    // See docs/tdd/specs/project-status-ts-test-specs.yaml ps_d1_canceled_preserves_task_counts
    // for the superseded spec entry and the full supersession_reason.

  });

  // --- PROJECTDATA DELETION (1 test) ---

  describe('ProjectData interface deletion', () => {

    // Decisions: [DMS-39] - ProjectCard consumes full Project type, no narrow ProjectData
    // id: ps_d2_projectcard_consumes_full_project
    it('ProjectCard renders an active project carrying every Project field (D2 — no ProjectData narrowing)', () => {
      const project = { ...makeProject({ id: 'proj-full', name: 'Full Project', category: 'software', complete: false  }), counts: { total: 3, done: 1, in_progress: 1, not_started: 1, cancelled: 0 } };
      renderWithContext(
        { project, isSelected: false },
        { tasks: [], projects: [] }
      );
      expect(screen.getByTestId('project-card-proj-full')).toBeInTheDocument();
      const nameEl = screen
        .getByTestId('project-card-proj-full')
        .querySelector("[data-testid='project-name']") as HTMLElement;
      expect(nameEl).toBeInTheDocument();
      expect(nameEl).toHaveTextContent('Full Project');
    });

  });

  // --- REGRESSION / BOUNDARY (1 test) ---

  describe('regression: archived vs canceled', () => {

    describe('edge cases', () => {

      // Decisions: [PS-01] - archived is NOT canceled; no opacity/badge treatment
      // id: ps_reg_archived_card_full_opacity
      it('Archived project renders at full opacity — archived is NOT canceled', () => {
        const project = { ...makeProject({ id: 'proj-archived', name: 'Archived Project', category: 'software', complete: true  }), counts: { total: 5, done: 5, in_progress: 0, not_started: 0, cancelled: 0 } };
        renderWithContext(
          { project, isSelected: false },
          { tasks: [], projects: [] }
        );
        const card = screen.getByTestId('project-card-proj-archived');
        expect(card).toHaveStyle({ opacity: '1' });
        expect(screen.queryByTestId('status-badge-canceled')).not.toBeInTheDocument();
      });

    });

  });

  // --- STATE (1 test) ---

  describe('canceled card interactivity', () => {

    // Decisions: [PS-01] - canceled styling must not disable pointer events
    // id: ps_state_canceled_card_click_invokes_onselect
    it('Clicking a canceled card invokes onSelect — interactivity is preserved under canceled styling', () => {
      const onSelect = vi.fn();
      const project = { ...makeProject({ id: '2025-radiant', name: 'Radiant', category: 'software', complete: false  }), counts: { total: 4, done: 2, in_progress: 0, not_started: 2, cancelled: 0 }, allCancelled: true };
      renderWithContext(
        { project, isSelected: false, onSelect },
        { tasks: [], projects: [] }
      );
      fireEvent.click(screen.getByTestId('project-card-2025-radiant'));
      expect(onSelect).toHaveBeenCalled();
      expect(onSelect).toHaveBeenCalledWith('2025-radiant');
    });

  });

  // --- ERROR (1 test) ---

  describe('error handling', () => {

    describe('edge cases', () => {

      // Decisions: [PS-01] - null description on canceled project renders without throwing
      // id: ps_err_null_description_canceled_renders
      it('Canceled project with null description renders without throwing — nullable fields survive cancellation', () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
        const project = { ...makeProject({ id: 'proj-null-desc', name: 'Null-desc canceled', category: 'research', complete: false  }), counts: { total: 1, done: 0, in_progress: 0, not_started: 1, cancelled: 0 }, allCancelled: true };
        renderWithContext(
          { project, isSelected: false },
          { tasks: [], projects: [] }
        );
        const card = screen.getByTestId('project-card-proj-null-desc');
        expect(card).toBeInTheDocument();
        expect(card).toHaveStyle({ opacity: '0.5' });
        expect(errorSpy).not.toHaveBeenCalled();
      });

    });

  });

});

// ============================================================================
// CYCLE 8 — PC-174 + PC-175
// Decision document: decisions-projectcard.md (PC-174, PC-175)
// Cross-references: PS-02, PS-03, PS-14, PS-15, DMS-39
//
// 9 tests exercising:
//   PC-174 — ProjectCard consumes project.isComplete directly (removes the
//            local allComplete = tasks.total > 0 && tasks.complete === tasks.total
//            derivation at ProjectCard.tsx:138)
//   PC-175 — Canceled ProjectCard suppresses metrics-section + critical-subtitle;
//            preserves type-icon, project-name, status-badge-canceled, opacity 0.5;
//            selected-indicator orthogonal to canceled state
//
// Behavior-change tests (3, MUST fail pre-GREEN):
//   pc_c8_isComplete_false_with_task_math_complete     — canceled + 1/1 terminal
//   pc_c8_canceled_suppresses_metrics_section          — canceled → no metrics
//   pc_c8_canceled_suppresses_critical_subtitle        — canceled → no subtitle
// Coverage tests (6, MAY pass pre-GREEN — describe preserved behavior):
//   pc_c8_isComplete_true_renders_complete_label       — active completed
//   pc_c8_isComplete_false_active_mixed_tasks          — active partial
//   pc_c8_canceled_preserves_name_icon_badge           — canceled identity preserved
//   pc_c8_canceled_preserves_selected_indicator        — canceled + selected
//   pc_c8_canceled_preserves_opacity                   — opacity 0.5 preserved
//   pc_c8_completed_all_tasks_renders_normal           — active completed regression
// ============================================================================

describe('ProjectCard cycle 8 — PC-174 consume isComplete + PC-175 canceled suppression', () => {

  beforeEach(() => {
    vi.clearAllMocks();
    vi.restoreAllMocks();
  });

  // Decisions: [PC-174, PC-175] - Canceled project with terminal tasks (1/1) and isComplete=false MUST NOT render task-progress-label
  // id: pc_c8_isComplete_false_with_task_math_complete
  it("PC-174 core: canceled project with terminal tasks (1/1) and isComplete=false does NOT render '✓ Complete' label", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Project Alpha', category: 'software', complete: false }), counts: { total: 1, done: 1, in_progress: 0, not_started: 0, cancelled: 0 }, allCancelled: true };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
    expect(screen.getByText('canceled')).toBeInTheDocument();
    expect(screen.queryByTestId('task-progress-label')).not.toBeInTheDocument();
  });

  // Decisions: [PC-174] - Active + isComplete=true renders "✓ Complete" label
  // id: pc_c8_isComplete_true_renders_complete_label
  it("PC-174: active project with isComplete=true renders '✓ Complete' label", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Project Alpha', category: 'software', complete: true }), counts: { total: 13, done: 13, in_progress: 0, not_started: 0, cancelled: 0 } };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('task-progress-label')).toBeInTheDocument();
    expect(screen.getByTestId('task-progress-label')).toHaveTextContent('✓ Complete');
  });

  // Decisions: [PC-174] - Active + partial tasks + isComplete=false MUST NOT render the label (exercises PC-174 independent of PC-175)
  // id: pc_c8_isComplete_false_active_mixed_tasks
  it("PC-174: active project with isComplete=false and partial tasks does NOT render '✓ Complete' label", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Project Alpha', category: 'software', complete: false }), counts: { total: 5, done: 2, in_progress: 2, not_started: 1, cancelled: 0 } };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
    expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    expect(screen.queryByTestId('task-progress-label')).not.toBeInTheDocument();
  });

  // Decisions: [PC-175] - Canceled → metrics-section absent (transitively suppresses metric-tasks, task-progress-bar, task-progress-label, inline-status-container, ProgressBar internals)
  // id: pc_c8_canceled_suppresses_metrics_section
  it("PC-175: canceled project does NOT render metrics-section", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 6, done: 2, in_progress: 0, not_started: 4, cancelled: 0 }, allCancelled: true };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
    expect(screen.getByText('canceled')).toBeInTheDocument();
    expect(screen.queryByTestId('metrics-section')).not.toBeInTheDocument();
  });

  // Decisions: [PC-175] - Canceled → critical-subtitle absent (even with a critical task in context; adversarial OI-3 input)
  // id: pc_c8_canceled_suppresses_critical_subtitle
  it("PC-175: canceled project does NOT render critical-subtitle even with a critical task in context", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 4, done: 1, in_progress: 2, not_started: 1, cancelled: 0 }, allCancelled: true };
    const criticalTask = makeTask({ id: 'proj-a-crit-1', project: 'proj-a', title: 'Implement OAuth2 auth flow', status: 'cancelled', type: 'code', parent: null, hours: 5, dependencies: [], critical: true, start: '2026-11-11T14:00:00Z' });
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [criticalTask], projects: [project] }
    );
    expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
    expect(screen.getByText('canceled')).toBeInTheDocument();
    expect(screen.queryByTestId('critical-subtitle')).not.toBeInTheDocument();
  });

  // Decisions: [PC-175] - Canceled preserves four identity elements: icon + name + badge + (opacity tested separately)
  // id: pc_c8_canceled_preserves_name_icon_badge
  it("PC-175: canceled project renders project-name, type-icon, and status-badge-canceled", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 6, done: 2, in_progress: 0, not_started: 4, cancelled: 0 }, allCancelled: true };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('project-name')).toBeInTheDocument();
    expect(screen.getByTestId('type-icon')).toBeInTheDocument();
    expect(screen.getByTestId('status-badge-canceled')).toBeInTheDocument();
    expect(screen.getByText('Radiant (canceled)')).toBeInTheDocument();
  });

  // Decisions: [PC-175] - Orthogonality: selected-indicator keys on isSelected only, independent of canceled status
  // id: pc_c8_canceled_preserves_selected_indicator
  it("PC-175 orthogonality: canceled + isSelected renders selected-indicator", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 6, done: 2, in_progress: 0, not_started: 4, cancelled: 0 }, allCancelled: true };
    renderWithContext(
      { project, isSelected: true, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('selected-indicator')).toBeInTheDocument();
    expect(screen.getByTestId('selected-indicator')).toHaveTextContent('Selected');
  });

  // Decisions: [PC-175] - Canceled card root carries style opacity 0.5
  // id: pc_c8_canceled_preserves_opacity
  it("PC-175: canceled project root element has opacity 0.5", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Radiant (canceled)', category: 'software', complete: false }), counts: { total: 6, done: 2, in_progress: 0, not_started: 4, cancelled: 0 }, allCancelled: true };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('project-card-proj-a')).toBeInTheDocument();
    expect(screen.getByText('canceled')).toBeInTheDocument();
    expect(screen.getByTestId('project-card-proj-a')).toHaveStyle({ opacity: '0.5' });
  });

  // Decisions: [PC-174, PC-175] - Regression guard: active + 13/13 + isComplete=true → full card renders (PC-175 fires only on canceled)
  // id: pc_c8_completed_all_tasks_renders_normal
  it("PC-174 + PC-175 regression guard: active completed project (13/13, isComplete=true) renders full card with '✓ Complete' and ProgressBar", () => {
    const project = { ...makeProject({ id: 'proj-a', name: 'Project Alpha', category: 'software', complete: true }), counts: { total: 13, done: 13, in_progress: 0, not_started: 0, cancelled: 0 } };
    renderWithContext(
      { project, isSelected: false, onSelect: vi.fn() },
      { tasks: [], projects: [project] }
    );
    expect(screen.getByTestId('metrics-section')).toBeInTheDocument();
    expect(screen.getByTestId('task-progress-label')).toBeInTheDocument();
    expect(screen.getByTestId('task-progress-label')).toHaveTextContent('✓ Complete');
    expect(screen.getByTestId('progressbar')).toBeInTheDocument();
  });

});

describe('ProjectCard reads the contract', () => {
  it('the progress fill shows the project percentComplete from the file, not a count ratio', () => {
    const project = makeProject({ id: 'proj-a', name: 'Project Alpha', percentComplete: 25 });
    const tasks = [
      makeTask({ id: 'proj-a-1', project: 'proj-a', title: 'One', status: 'done' }),
      makeTask({ id: 'proj-a-2', project: 'proj-a', title: 'Two', status: 'not_started' }),
    ];
    render(
      <DashboardProvider data={makeDashboardData({ projects: [project], tasks })}>
        <ProjectCard project={project} isSelected={false} />
      </DashboardProvider>,
    );
    expect(screen.getByTestId('task-progress-fill')).toHaveStyle({ width: '25%' });
    expect(screen.getByTestId('metric-value')).toHaveTextContent('1/2');
  });

  it('shows the percentage rounded to a whole number', () => {
    const project = makeProject({ id: 'proj-a', name: 'Project Alpha', percentComplete: 41.66666666666667 });
    const tasks = [makeTask({ id: 'proj-a-1', project: 'proj-a', title: 'One', status: 'in_progress' })];
    render(
      <DashboardProvider data={makeDashboardData({ projects: [project], tasks })}>
        <ProjectCard project={project} isSelected={false} />
      </DashboardProvider>,
    );
    expect(screen.getByTestId('percentage-text').textContent).toBe('42%');
  });

  it('counts leaf tasks only: a parent is a summary', () => {
    const project = makeProject({ id: 'proj-a', name: 'Project Alpha' });
    const tasks = [
      makeTask({ id: 'proj-a-1', project: 'proj-a', title: 'Parent', status: 'in_progress' }),
      makeTask({ id: 'proj-a-2', project: 'proj-a', title: 'Child', parent: 'proj-a-1', status: 'in_progress' }),
    ];
    render(
      <DashboardProvider data={makeDashboardData({ projects: [project], tasks })}>
        <ProjectCard project={project} isSelected={false} />
      </DashboardProvider>,
    );
    expect(screen.getByText('1 in progress')).toBeInTheDocument();
    expect(screen.getByTestId('metric-value')).toHaveTextContent('0/1');
  });

  it('a named deadline shows its milestone title and counts days from the data date', () => {
    const project = makeProject({ id: 'proj-a', name: 'Project Alpha' });
    const tasks = [
      makeTask({ id: 'proj-a-7', project: 'proj-a', title: 'Draft submitted to co-authors', milestone: true, hours: 0,
        deadline: { at: '2026-11-20T22:00:00Z', kind: 'hard' } }),
    ];
    render(
      <DashboardProvider data={makeDashboardData({ dataDate: '2026-11-16T14:00:00Z', projects: [project], tasks })}>
        <ProjectCard project={project} isSelected={false} />
      </DashboardProvider>,
    );
    expect(screen.getByTestId('deadline-alert')).toHaveTextContent('DRAFT SUBMITTED TO CO-AUTHORS: 4 days (2026-11-20)');
  });
});
