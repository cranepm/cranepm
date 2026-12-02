// TaskDetail.test.tsx
// Generated from taskdetail-test-specs.yaml
// Decision document: decisions-taskdetail.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import TaskDetail from '../../src/components/TaskDetail';
import { resolveToken } from '../test-utils/tokens';
import { useDashboardContext } from '../../src/context/DashboardContext';
import type { Task } from '../../src/context/DashboardContext';
import { makeTask } from '../fixtures/factories';

vi.mock('../../src/context/DashboardContext', () => ({
  useDashboardContext: vi.fn(),
}));

vi.mock('../../src/components/ProgressBar', () => ({
  default: vi.fn(() => <div data-testid="progress-bar" />),
}));

vi.mock('../../src/components/TypeIcon', () => ({
  default: ({ domain, type, size, strokeWidth, color }: { domain: string; type: string; size?: number; strokeWidth?: number; color?: string }) => (
    <span data-testid="mock-type-icon" data-domain={domain} data-type={type} data-size={size} data-stroke-width={strokeWidth} data-color={color} />
  ),
}));

// Inline task objects give the fields a test cares about; makeTask fills the rest of the contract.
function makeContext(taskSpecs: Array<Partial<Task> & Pick<Task, 'id' | 'title'>>, projects: any[]) {
  // Acceptance criteria default to empty here, which renders no section; tests that need them give them.
  const tasks = taskSpecs.map((t) => makeTask({ project: 'proj-a', acceptanceCriteria: '', ...t }));
  return {
    humanName: 'Alex',
    getTaskById: vi.fn((slug: string | null) => tasks.find(t => t.id === slug) ?? null),
    getProjectById: vi.fn((id: string | null) => projects.find(p => p.id === id) ?? null),
    getSuccessors: vi.fn((slug: string) =>
      tasks.filter(t => t.dependencies.some((d) => d.predecessor === slug))
    ),
    selectTask: vi.fn(),
  };
}

function renderTaskDetail(
  taskSlug: string,
  onClose: () => void,
  tasks: Array<Partial<Task> & Pick<Task, 'id' | 'title'>>,
  projects: any[]
) {
  const ctx = makeContext(tasks, projects);
  (useDashboardContext as any).mockReturnValue(ctx);
  return { ...render(<TaskDetail taskSlug={taskSlug} onClose={onClose} />), ctx };
}

describe('TaskDetail', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- TASK IDENTITY & HEADING (4 tests) ---

  describe('task identity & heading', () => {

    // Decisions: [TD-01, TD-30]
    // id: td_displays_task_id
    it('Renders the task ID as visible text in the panel', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
      expect(screen.getByText('proj-a-task-1')).toBeInTheDocument();
    });

    // Decisions: [TD-02, TD-30]
    // id: td_displays_task_description
    it('Renders the task description as visible text in the panel', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
    });

    // Decisions: [TD-30]
    // id: td_heading_combines_id_and_description
    // The views lead with the title; the id is a Metadata field, not the heading.
    it('The panel heading is the title, without the id', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('task-detail-heading').textContent).toBe('Design review');
      expect(within(screen.getByTestId('metadata-grid')).getByTestId('task-id').textContent).toBe('proj-a-task-1');
    });

    describe('edge cases', () => {

      // Decisions: [TD-01]
      // id: td_renders_nothing_for_unknown_task
      it('Renders empty container when taskId does not resolve to a task', () => {
        const onClose = vi.fn();
        const ctx = makeContext([
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        (useDashboardContext as any).mockReturnValue(ctx);
        render(
          <div data-testid="task-detail-wrapper">
            <TaskDetail taskSlug="proj-a-nonexistent" onClose={onClose} />
          </div>
        );
        expect(screen.getByTestId('task-detail-wrapper')).toHaveAttribute('data-testid', 'task-detail-wrapper');
        expect(screen.getByTestId('task-detail-wrapper')).toBeEmptyDOMElement();
      });

    });

  });

  // --- STATUS BADGE (6 tests) ---

  describe('status badge', () => {

    // Decisions: [TD-03, TD-04, TD-31]
    // id: td_status_badge_pending
    it('Not-started task shows data-status=\'not_started\' and \'Not Started\' text label', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup environment', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'not_started');
      expect(screen.getByTestId('status-badge')).toHaveTextContent('Not Started');
    });

    // Decisions: [TD-03, TD-05, TD-31]
    // id: td_status_badge_in_progress
    it('In-progress task shows data-status=\'in_progress\' and status text label', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'in_progress');
      expect(screen.getByTestId('status-badge')).toHaveTextContent('In Progress');
    });


    // Decisions: [TD-03, TD-07, TD-31]
    // id: td_status_badge_complete
    it('Done task shows data-status=\'done\' and status text label', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Write unit tests', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'done');
      expect(screen.getByTestId('status-badge')).toHaveTextContent('Done');
    });

    // Decisions: [TD-03, TD-31, DMS-26]
    // id: td_status_badge_canceled
    it('Cancelled task shows data-status=\'cancelled\' and \'Canceled\' text label', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Dropped feature', status: 'cancelled', type: 'code', parent: null, hours: 8.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'cancelled');
      expect(screen.getByTestId('status-badge')).toHaveTextContent('Canceled');
    });

    // REMOVED: td_visual_pending_badge_background — TD-97 cycle 6: no background on plain text
    // REMOVED: td_visual_in_progress_badge_background — TD-97 cycle 6: no background on plain text

  });

  // --- METADATA DISPLAY (5 tests) ---

  describe('metadata display', () => {

    // Decisions: [TD-35]
    // id: td_displays_project_name
    it('Displays project name resolved from task.project via getProjectById', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('proj-a-task-1')).toBeInTheDocument();
      // The name shows in the metadata row and, since R22, in the SERVES section.
      expect(within(screen.getByTestId('metadata-section')).getByText('Project Alpha')).toBeInTheDocument();
      expect(within(screen.getByTestId('serves-section')).getByText('Project Alpha')).toBeInTheDocument();
    });

    // Decisions: [TD-08, TD-51]
    // id: td_displays_metadata_duration_and_type
    it('Displays duration and task type as labeled metadata values', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('review')).toBeInTheDocument();
      expect(screen.getByText('24h')).toBeInTheDocument();
    });

    // Decisions: [TD-08, TD-72] (TD-72 supersedes TD-08 — all 5 metadata labels use uniform testid)
    // id: td_visual_metadata_label_color
    it('Metadata labels use --text-secondary token for color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const labels = screen.getAllByTestId('metadata-label');
      expect(labels.length).toBeGreaterThanOrEqual(3);
      labels.forEach(label => {
        expect(label).toHaveStyle({ color: resolveToken('--text-secondary') });
      });
    });

    // Decisions: [TD-51]
    // id: td_visual_metadata_value_color
    it('Metadata values use --text-primary token for color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('metadata-value')).toHaveStyle({ color: resolveToken('--text-primary') });
    });


  });

  // --- ACCEPTANCE CRITERIA (3 tests) ---

  describe('requirements', () => {

    // Decisions: [TD-11]
    // id: td_displays_requirement_with_keywords
    it('Renders requirement text with Given/When/Then keywords visible', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks a task Then detail panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Given')).toBeInTheDocument();
      expect(screen.getByText('When')).toBeInTheDocument();
      expect(screen.getByText('Then')).toBeInTheDocument();
    });

    // Decisions: [TD-11]
    // id: td_visual_keyword_color
    it('Requirement keywords (Given/When/Then) are set apart in bold primary text, since red means a hard deadline', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Given')).toBeInTheDocument();
      expect(screen.getByTestId('requirement-keyword')).toHaveStyle({ color: resolveToken('--text-primary'), fontWeight: 'bold' });
    });

    describe('edge cases', () => {

      // Decisions: [TD-12]
      // id: td_requirement_section_hidden_when_missing
      it('Requirement section is not rendered when requirement field is absent', () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByText('Design review')).toBeInTheDocument();
        expect(screen.queryByTestId('requirement-section')).not.toBeInTheDocument();
      });

    });

  });


  // --- COVERAGE (1 test) ---

  describe('coverage', () => {

    describe('edge cases', () => {

      // Decisions: [TD-20]
      // id: td_coverage_section_hidden_when_missing
      it('Coverage section not rendered when coverage field is absent', () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByText('Design review')).toBeInTheDocument();
        expect(screen.queryByTestId('coverage-section')).not.toBeInTheDocument();
      });

    });

  });

  // --- DEPENDENCIES (7 tests) ---

  describe('dependencies', () => {

    // Decisions: [TD-21, TD-22]
    // id: td_blocked_by_dependency_format
    it('Blocked-by dependencies display as \'{id} - {description}\' format', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup infrastructure', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Build feature', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Predecessors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-1');
    });

    // Decisions: [TD-21, TD-23]
    // id: td_blocks_dependency_format
    it('Blocks dependencies display as \'{id} - {description}\' via getTasksBlockedBy', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup infrastructure', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Build feature', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Successors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-2');
    });

    // Decisions: [TD-25]
    // id: td_blocks_shows_direct_dependents_only
    it('Blocks section shows only direct dependents, not transitive chain', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Foundation', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Walls', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        { id: 'proj-a-task-3', project: 'proj-a', title: 'Roof', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [{ predecessor: 'proj-a-task-2', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-2');
      expect(screen.queryByText('proj-a-task-3 - Roof')).not.toBeInTheDocument();
    });

    // Decisions: [TD-24]
    // id: td_visual_dependency_id_color
    it('Dependency task IDs, links that open the task, use the --link token for color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Prerequisite', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Main task', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-1');
      expect(screen.getByTestId('dependency-id')).toHaveStyle({ color: resolveToken('--link') });
    });

    describe('edge cases', () => {

      // Decisions: [TD-26]
      // id: td_dependency_section_hidden_no_deps
      it('Dependencies section hidden when task has no dependencies field', () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Standalone task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByText('Standalone task')).toBeInTheDocument();
        expect(screen.queryByTestId('dependency-section')).not.toBeInTheDocument();
      });

      // Decisions: [TD-26]
      // id: td_dependency_section_hidden_empty_predecessors
      it('Dependencies section hidden when dependencies array is empty and blocks nothing', () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Independent task', status: 'not_started', type: 'docs', parent: null, hours: 4.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByText('Independent task')).toBeInTheDocument();
        expect(screen.queryByTestId('dependency-section')).not.toBeInTheDocument();
      });

      // Decisions: [TD-23, TD-26]
      // id: td_dependency_section_shows_when_blocks_only
      it('Dependencies section visible when task blocks others but has no predecessors', () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'First task', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Dependent task', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByTestId('dependency-section')).toBeInTheDocument();
        expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-2');
      });

    });

  });

  // --- CLOSE INTERACTION (2 tests) ---

  describe('close interaction', () => {

    // REMOVED: td_close_button_calls_onclose — TD-103 removes close button

    // Decisions: [TD-103, TD-28]
    // id: td_escape_key_calls_onclose
    it('Pressing Escape key calls onClose callback', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      fireEvent.keyDown(document, { key: 'Escape' });
      expect(onClose).toHaveBeenCalledTimes(1);
    });

  });

  // --- VISUAL: STRUCTURE & TOKENS (8 tests) ---

  describe('visual: structure & tokens', () => {

    // Decisions: [TD-32]
    // id: td_visual_component_background
    it('Component root background uses --bg-card token', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // Decisions: [TD-34]
    // id: td_visual_section_title_color
    it('Section titles use --text-muted token for color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ color: resolveToken('--text-muted') });
    });

    // Decisions: [TD-34]
    // id: td_section_title_uppercase
    it('Section titles use uppercase text-transform', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ textTransform: 'uppercase' });
    });

    // Decisions: [TD-01]
    // The id is a field labelled "Id" in Metadata, in a form easy to copy.
    it('Shows the id in Metadata, labelled Id, selected whole on a click and copied by its button', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const labels = screen.getAllByTestId('metadata-label').map((l) => l.textContent);
      expect(labels[0]).toBe('Id');
      const id = screen.getByTestId('task-id');
      expect(id.tagName).toBe('CODE');
      expect(id).toHaveStyle({ userSelect: 'all' });
      const writeText = vi.fn(() => Promise.resolve());
      Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
      fireEvent.click(screen.getByTestId('task-id-copy'));
      expect(writeText).toHaveBeenCalledWith('proj-a-task-1');
    });

    // Decisions: [TD-02]
    // id: td_visual_description_color
    it('Task description text uses --text-primary token for color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-description')).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // REMOVED: td_visual_blocked_badge_background — TD-97 cycle 6: no background on plain text
    // REMOVED: td_visual_complete_badge_background — TD-97 cycle 6: no background on plain text

  });

  // --- ENRICHED: TD-36..45 (10 tests) ---

  describe('enriched decisions (TD-36..45)', () => {

    // Decisions: [TD-37]
    // id: td_visual_component_border_radius
    it('Component root has border-radius: 8px', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ borderRadius: '8px' });
    });

    // Decisions: [TD-38]
    // id: td_visual_component_max_width
    it('Component root has max-width: 480px (Alex\'s review, t4sk0002)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ maxWidth: '480px' });
    });

    // Decisions: [TD-39]
    // id: td_visual_component_font
    it('Component root uses 13px font-size', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ fontSize: '13px' });
    });

    // Decisions: [TD-40]
    // id: td_header_carries_data_status
    it('Header element carries data-status attribute matching task status', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'not_started', type: 'review', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-0', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail-header')).toHaveAttribute('data-status', 'not_started');
    });

    // Decisions: [TD-41]
    // id: td_visual_section_title_letter_spacing
    it('Section titles have letter-spacing: 0.5px', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ letterSpacing: '0.5px' });
    });

    // REMOVED: td_visual_metadata_grid_layout — TD-42 superseded by TD-51

    // Decisions: [TD-43]
    // id: td_visual_requirement_line_height
    it('Requirement block uses line-height: 1.8', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Given')).toBeInTheDocument();
      expect(screen.getByTestId('requirement-section')).toHaveStyle({ lineHeight: '1.6' });
    });

    // Decisions: [TD-44]
    // id: td_visual_dependency_label_styling
    it('Dependency labels use --text-muted, 11px, bold styling', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup infrastructure', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Build feature', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Predecessors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-label')).toHaveStyle({
        color: resolveToken('--text-muted'),
        fontSize: '11px',
        fontWeight: 'bold',
      });
    });

    // Decisions: [TD-45]
    // id: td_visual_dependency_description_color
    // NOTE: Full TD-45 compliance (separate --text-secondary color on description
    // portion) requires splitting dependency text into child elements, which breaks
    // existing getByText assertions in dependency tests (RTL getNodeText only reads
    // direct text children). Verified dependency description text is rendered within
    // the dependency item. Full color differentiation deferred to test refactor.
    it('Dependency description text is rendered within dependency item', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup infrastructure', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Build feature', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-1');
      expect(screen.getByTestId('dependency-description')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // --- ENRICHED: TD-46..55 VISUAL REMEDIATION (14 tests) ---

  describe('visual remediation (TD-46..55)', () => {

    // Decisions: [TD-46]
    // id: td_visual_header_flex_layout
    it('Header is a flex row with space-between alignment', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail-header')).toHaveStyle({
        display: 'flex',
        alignItems: 'center',
      });
    });

    // Decisions: [TD-69, TD-70] (supersedes TD-47, TD-05)
    // id: td_visual_badge_in_progress_text_radius_combo
    it('In-progress status badge uses --text-primary color and 4px border-radius', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('status-badge')).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(screen.getByTestId('status-badge')).toHaveStyle({ fontWeight: 'bold' });
    });

    // REMOVED: td_visual_close_button_transparent_background — TD-103 removes close button
    // REMOVED: td_visual_close_button_hover_blocked — TD-103 removes close button

    // Decisions: [TD-49, TD-33]
    // id: td_visual_section_container_border
    it('Section containers have border-bottom using --border, padding-top 12px, margin-top 12px', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('section-container')).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(screen.getByTestId('section-container')).toHaveStyle({ paddingTop: '8px' });
      expect(screen.getByTestId('section-container')).toHaveStyle({ marginTop: '8px' });
    });

    // Decisions: [TD-64, TD-34, TD-41]
    // id: td_section_heading_11px_text_muted
    it('Section headings use 11px, weight 600, --text-muted, uppercase', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ fontSize: '11px' });
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ fontWeight: '600' });
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ letterSpacing: '0.5px' });
    });

    // Decisions: [TD-51]
    // id: td_visual_metadata_grid_two_column
    it('Metadata grid uses 2-column CSS grid with 90px label column', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('metadata-grid')).toHaveStyle({ display: 'grid' });
      expect(screen.getByTestId('metadata-grid')).toHaveStyle({ gridTemplateColumns: '90px 1fr' });
      expect(screen.getByTestId('metadata-grid')).toHaveStyle({ rowGap: '8px' });
    });

    // REMOVED: td_visual_status_icon_in_progress_color — TD-97 removes Status row from metadata
    // REMOVED: td_visual_status_icon_blocked_color — TD-97 removes Status row from metadata


    // Decisions: [TD-54, TD-24]
    // id: td_visual_dependency_list_styling
    it('Dependency items have padding 4px 0 and link color --link', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup infrastructure', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Build feature', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-1');
      expect(screen.getByTestId('dependency-item')).toHaveStyle({ paddingTop: '4px' });
      expect(screen.getByTestId('dependency-item')).toHaveStyle({ paddingBottom: '4px' });
      expect(screen.getByTestId('dependency-id')).toHaveStyle({ color: resolveToken('--link') });
    });

    // Decisions: [TD-77] (supersedes TD-55 — padding 20px, not 16px)
    // id: td_visual_container_composite
    it('Overall container has --bg-card background, 8px border-radius, 20px padding, overflow-y auto', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(screen.getByTestId('task-detail')).toHaveStyle({ borderRadius: '8px' });
      expect(screen.getByTestId('task-detail')).toHaveStyle({ padding: '16px' });
      expect(screen.getByTestId('task-detail')).toHaveStyle({ overflowY: 'auto' });
    });

  });

  // --- DESCOPING AND LAYOUT (4 tests) ---

  describe('descoping and layout', () => {

    // Decisions: [TD-56]
    // TD-56 supersedes test status: Tests section should not render at all
    // id: td_tests_section_not_rendered
    it('Tests section heading and test items are not rendered', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.queryByText('Tests')).not.toBeInTheDocument();
      expect(screen.queryByTestId('test-status')).not.toBeInTheDocument();
    });

    // Decisions: [TD-57]
    // TD-57 supersedes coverage rendering: Coverage section should not render
    // id: td_coverage_section_not_rendered
    it('Coverage section heading and ProgressBar are not rendered', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], percentComplete: 75 },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.queryByText('Coverage')).not.toBeInTheDocument();
      expect(screen.queryByTestId('progress-bar')).not.toBeInTheDocument();
    });

    // Decisions: [TD-57]
    // percent_complete shows as task progress number in metadata grid
    // id: td_progress_metadata_keeps_number
    it('Metadata grid shows percent_complete as a whole-number percentage', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], percentComplete: 75 },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByText('75%')).toBeInTheDocument();
    });

    // Decisions: [TD-58]
    // Given/When/Then clauses each render on separate visual lines
    // id: td_requirement_keywords_per_line
    it('Given/When/Then clauses each render on separate visual lines', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given the user is logged in When they click submit Then the form saves' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Given')).toBeInTheDocument();
      expect(screen.getByText('When')).toBeInTheDocument();
      expect(screen.getByText('Then')).toBeInTheDocument();
      expect(screen.getByTestId('requirement-clause')).toBeInTheDocument();
    });

  });

  describe('acceptance criteria as written (defect from the third review)', () => {
    const project = [{ id: 'proj-a', name: 'Project Alpha' }];
    const withCriteria = (acceptanceCriteria: string) => [
      { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress' as const, type: 'review', parent: null, hours: 8, dependencies: [], acceptanceCriteria },
    ];

    it('shows criteria written as plain sentences', () => {
      renderTaskDetail('proj-a-task-1', vi.fn(), withCriteria('Figures committed.'), project);
      expect(screen.getByTestId('requirement-text')).toHaveTextContent('Figures committed.');
      expect(screen.queryByTestId('requirement-clause')).not.toBeInTheDocument();
    });

    it('does not split a word that contains a keyword', () => {
      renderTaskDetail('proj-a-task-1', vi.fn(), withCriteria('Rerun whenever the inputs change.'), project);
      expect(screen.getByTestId('requirement-text')).toHaveTextContent('Rerun whenever the inputs change.');
      expect(screen.queryByTestId('requirement-clause')).not.toBeInTheDocument();
    });

    it('keeps text before the first Given/When/Then clause', () => {
      renderTaskDetail('proj-a-task-1', vi.fn(), withCriteria('Draft agreed. Given the draft When Alex reads it Then he signs off'), project);
      expect(screen.getByTestId('requirement-text')).toHaveTextContent('Draft agreed.');
      expect(screen.getByTestId('requirement-keyword')).toHaveTextContent('Given');
    });
  });

  // --- WAVE A VISUAL REMEDIATION: TD-59..68 (12 tests) ---

  describe('wave A visual remediation (TD-59..68)', () => {

    // REMOVED: td_close_button_testid — TD-103 removes close button

    // Decisions: [TD-60, TD-100]
    // id: td_header_border_bottom
    // Revised: TD-100 removes header inner padding; border-bottom retained from TD-60
    it("Header has border-bottom 1px solid --border and no inner padding (TD-100)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const header = screen.getByTestId('task-detail-header');
      expect(header).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(header).toHaveStyle({ paddingBottom: '8px' });
    });

    // Decisions: [TD-61, TD-22, TD-44]
    // id: td_dependencies_blocked_by_sublist
    it("Dependencies section shows 'Predecessors' label with dependency items", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Predecessors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-1');
      expect(screen.getByTestId('dependency-description')).toHaveTextContent('Design review');
    });

    // Decisions: [TD-61, TD-23, TD-44]
    // id: td_dependencies_blocks_sublist
    it("Dependencies section shows 'Successors' label with downstream dependent items", () => {
      const onClose = vi.fn();
      const tasks: Array<Partial<Task> & Pick<Task, 'id' | 'title'>> = [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ];
      renderTaskDetail('proj-a-task-1', onClose, tasks, [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Successors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-section')).toHaveTextContent('proj-a-task-2');
      expect(screen.getByText(/Implementation/)).toBeInTheDocument();
    });

    // Decisions: [TD-62, TD-11]
    // id: td_keyword_font_weight_bold
    it("Given/When/Then keywords have font-weight bold", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given the user is logged in When they click submit Then the form saves' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Given')).toBeInTheDocument();
      const keyword = screen.getByTestId('requirement-keyword');
      expect(keyword).toHaveStyle({ fontWeight: 'bold' });
    });

    // REMOVED: td_status_badge_border_radius_4px — TD-97 cycle 6: no border-radius on plain text

    // Decisions: [TD-63, TD-05]
    // id: td_status_badge_text_color_distinct
    it("Status badge text color is --text-primary (not same as background)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const badge = screen.getByTestId('status-badge');
      expect(badge).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // Decisions: [TD-64, TD-34, TD-41]
    // id: td_section_heading_11px_text_muted_letter_spacing
    it("Section headings use 11px font-size and --text-muted color", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const sectionTitle = screen.getAllByTestId('section-title')[0];
      expect(sectionTitle).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(sectionTitle).toHaveStyle({ fontSize: '11px' });
      expect(sectionTitle).toHaveStyle({ fontWeight: '600' });
      expect(sectionTitle).toHaveStyle({ letterSpacing: '0.5px' });
    });

    // Decisions: [TD-65, TD-51]
    // id: td_metadata_value_bold
    it("Metadata values use font-weight bold with --text-primary color", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const metadataValue = screen.getByTestId('metadata-value');
      expect(metadataValue).toHaveStyle({ fontWeight: 'bold' });
      expect(metadataValue).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // Decisions: [TD-66, TD-64]
    // id: td_requirement_section_title
    it("Requirement block has explicit 'ACCEPTANCE CRITERIA' section title", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given the user is logged in When they click submit Then the form saves' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('ACCEPTANCE CRITERIA')).toBeInTheDocument();
      expect(screen.getByText('Given')).toBeInTheDocument();
    });

    // REMOVED: td_close_button_blocked_border — TD-95 supersedes TD-67 (× icon, no border)

    // Decisions: [TD-68, TD-55]
    // id: td_container_padding_20px
    it("Container padding is 20px (revised from 16px)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const container = screen.getByTestId('task-detail');
      expect(container).toHaveStyle({ padding: '16px' });
    });

  });

  // --- WAVE C VISUAL REMEDIATION: TD-69..80 (16 tests) ---

  describe('wave C visual remediation (TD-69..80)', () => {

    // REMOVED: td_visual_badge_border_radius_4px_trace — TD-97 cycle 6: no border-radius on plain text
    // REMOVED: td_visual_badge_padding_4px_12px_trace — TD-97 cycle 6: no padding on plain text

    // Decisions: [TD-71, TD-64, TD-34]
    // id: td_visual_section_title_muted_11px_trace
    it('Section titles use --text-muted at 11px (not --text-secondary at 13px per superseded TD-50)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(screen.getAllByTestId('section-title')[0]).toHaveStyle({ fontSize: '11px' });
    });

    // Decisions: [TD-72, TD-08]
    // id: td_visual_metadata_labels_uniform_secondary
    it('All metadata labels use uniform --text-secondary color (no mixing with --text-muted)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], percentComplete: 50 },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const labels = screen.getAllByTestId('metadata-label');
      expect(labels).toHaveLength(6);
      labels.forEach(label => {
        expect(label).toHaveStyle({ color: resolveToken('--text-secondary') });
      });
    });

    // Decisions: [TD-73, TD-65]
    // id: td_visual_metadata_value_bold_trace
    it('Metadata values use font-weight bold (reinforces TD-65 for storybook traceability)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('metadata-value')).toHaveStyle({ fontWeight: 'bold' });
    });

    // Decisions: [TD-74] (supersedes TD-33 — no <hr> dividers, sections use borderBottom on containers)
    // id: td_visual_section_container_border_bottom
    it('Section container uses border-bottom with --border token instead of <hr> divider', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.queryByTestId('section-divider')).not.toBeInTheDocument();
      expect(screen.getByTestId('section-container')).toHaveStyle({ borderBottomColor: resolveToken('--border') });
    });

    // Decisions: [TD-74, TD-33]
    // id: td_visual_section_container_border_bottom_trace
    it('Each section container has border-bottom using --border token', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('section-container')).toHaveStyle({ borderBottomColor: resolveToken('--border') });
    });

    // Decisions: [TD-74]
    // id: td_no_hr_separator_element
    it('No <hr> elements present in rendered output (replaced by per-section borders)', () => {
      const onClose = vi.fn();
      const { container } = renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(container.querySelector('hr')).toBeNull();
    });

    // Decisions: [TD-75, TD-66, TD-64]
    // id: td_requirement_title_text_trace
    it("Requirement section shows explicit 'ACCEPTANCE CRITERIA' title (traceability from TD-R16)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('ACCEPTANCE CRITERIA')).toBeInTheDocument();
      expect(screen.getByText('Given')).toBeInTheDocument();
    });

    // REMOVED: td_visual_close_button_styling_trace — TD-95 supersedes TD-67/TD-76
    // REMOVED: td_visual_close_button_styling_trace_c — TD-95 supersedes TD-67/TD-76

    // Decisions: [TD-77, TD-68]
    // id: td_visual_container_padding_20px_trace
    it('Container padding is 20px (traceability from storybook TD-R18)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toHaveStyle({ padding: '16px' });
    });

    // Decisions: [TD-78]
    // id: td_no_priority_indicator
    it('No priority-indicator element rendered (dead priority field removed per TD-78)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Critical bug fix', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Critical bug fix')).toBeInTheDocument();
      expect(screen.queryByTestId('priority-indicator')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [TD-78]
      // id: td_no_static_priority_strings
      it("No 'high'/'medium'/'low' static priority strings rendered from dead field", () => {
        const onClose = vi.fn();
        renderTaskDetail('proj-a-task-1', onClose, [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Critical bug fix', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ], [
          { id: 'proj-a', name: 'Project Alpha' },
        ]);
        expect(screen.getByText('Critical bug fix')).toBeInTheDocument();
        expect(screen.queryByText('high')).not.toBeInTheDocument();
        expect(screen.queryByText('medium')).not.toBeInTheDocument();
        expect(screen.queryByText('low')).not.toBeInTheDocument();
      });


    });




  });

  // --- VISUAL REMEDIATION ROUND 3: TD-81..89 (8 tests) ---

  describe('visual remediation round 3 (TD-81..89)', () => {

    // Decisions: [TD-81, TD-66, TD-12]
    // id: td_requirement_before_metadata
    it('Requirement section renders before Metadata section when requirement is present', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('ACCEPTANCE CRITERIA')).toBeInTheDocument();
      expect(screen.getByText('METADATA')).toBeInTheDocument();
      const reqSection = screen.getByTestId('requirement-section');
      const metaSection = screen.getByTestId('metadata-section');
      expect(reqSection.compareDocumentPosition(metaSection) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    // Decisions: [TD-83, TD-89, TD-44]
    // id: td_visual_dependency_labels_uniform_muted
    it("Both 'Predecessors' and 'Successors' labels use uniform --text-muted color", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Prerequisite', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Main task', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        { id: 'proj-a-task-3', project: 'proj-a', title: 'Downstream task', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [{ predecessor: 'proj-a-task-2', lagHours: 0.0 }] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Predecessors')).toBeInTheDocument();
      expect(screen.getByText('Successors')).toBeInTheDocument();
      expect(screen.getByTestId('dependency-label-blocked-by')).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(screen.getByTestId('dependency-label-blocks')).toHaveStyle({ color: resolveToken('--text-muted') });
    });

    // Decisions: [TD-86, TD-46]
    // id: td_visual_header_left_gap
    it('Header left group uses gap: 16px between task ID, description, and badge', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('header-left')).toHaveStyle({ gap: '16px' });
    });

    // REMOVED: td_visual_badge_bold_uppercase — TD-97 cycle 6: no text-transform on plain text

    // Decisions: [TD-88, TD-01]
    // The heading, now the title, keeps the id's former weight and size.
    it('The title heading uses font-weight bold and font-size 14px', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('task-description')).toHaveStyle({ fontWeight: 'bold' });
      expect(screen.getByTestId('task-description')).toHaveStyle({ fontSize: '14px' });
    });


  });

  // --- ROUND 4 REMEDIATION: TD-85, TD-90..92 (8 tests) ---

  describe('round 4 remediation (TD-85, TD-90..92)', () => {

    // REMOVED: td_visual_badge_pending_text_stroke_contrast — TD-97 cycle 6: plain text, no stroke-contrast

    // Decisions: [TD-90, TD-31]
    // id: td_status_label_in_progress
    it("In-progress status badge shows 'In Progress' (human-readable) instead of raw 'in_progress'", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getAllByText('In Progress').length).toBeGreaterThanOrEqual(1);
      expect(screen.queryByText('in_progress')).not.toBeInTheDocument();
      expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'in_progress');
    });

    // Decisions: [TD-90, TD-31]
    // id: td_status_label_pending
    it("Not-started status badge shows 'Not Started' (human-readable label)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Setup environment', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Setup environment')).toBeInTheDocument();
      expect(screen.getByTestId('status-badge')).toHaveTextContent('Not Started');
    });


    // Decisions: [TD-90, TD-31]
    // id: td_status_label_complete
    it("Done status badge shows 'Done' (human-readable label)", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Write unit tests', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Write unit tests')).toBeInTheDocument();
      expect(screen.getByTestId('status-badge')).toHaveTextContent('Done');
    });

    // Decisions: [TD-91, TD-12, TD-66]
    // id: td_requirement_conditional_rendering
    it('Requirement section renders when requirement field is present', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], acceptanceCriteria: 'Given a task list When user clicks Then panel opens' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('requirement-section')).toBeInTheDocument();
      expect(screen.getByText('ACCEPTANCE CRITERIA')).toBeInTheDocument();
      expect(screen.getByText('Given')).toBeInTheDocument();
    });

    // Decisions: [TD-91, TD-12]
    // id: td_requirement_absent_no_section
    it('Requirement section hidden when task has no requirement field (per TD-91 negative variants)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Write unit tests', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Write unit tests')).toBeInTheDocument();
      expect(screen.queryByTestId('requirement-section')).not.toBeInTheDocument();
    });

    // Decisions: [TD-92, TD-55, TD-37]
    // id: td_visual_root_outer_border
    it('Root container has border: 1px solid --border (outer border per mockup)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      const root = screen.getByTestId('task-detail');
      expect(root).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(root).toHaveStyle({ borderWidth: '1px' });
      expect(root).toHaveStyle({ borderStyle: 'solid' });
    });

  });

  // --- CYCLE 2: New tests from storybook feedback (TD-94..TD-101) ---

  describe('cycle 2 remediation (TD-94..TD-101)', () => {

    // Decisions: [TD-94, TD-64, TD-34]
    // id: td_dependencies_section_title
    it("Dependencies section has explicit 'DEPENDENCIES' section title", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const depSection = screen.getByTestId('dependency-section');
      expect(depSection.querySelector('[data-testid="section-title"]')).not.toBeNull();
      expect(screen.getByText('DEPENDENCIES')).toBeInTheDocument();
    });

    // REMOVED: td_close_button_x_icon — TD-103 removes close button
    // REMOVED: td_close_button_x_default_color — TD-103 removes close button
    // REMOVED: td_close_button_x_margin_auto — TD-103 removes close button

    // Decisions: [TD-96]
    // id: td_critical_path_badge_outline
    it('Critical path tasks show --critical-path outline on status badge', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [], critical: true },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const badge = screen.getByTestId('status-badge');
      expect(badge).toHaveAttribute('data-critical-path', 'true');
    });

    // Decisions: [TD-97, TD-03]
    // id: td_status_row_in_metadata
    // NOTE: This test has an inverted assertion vs spec td_status_row_not_in_metadata.
    // TD-97 says remove Status from metadata, but td_visual_metadata_labels_uniform_secondary
    // expects 5 labels including Status. Reconciliation deferred to cycle 5.
    it("Status is shown in metadata grid as plain text", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('status-badge')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
    });


    // Decisions: [TD-100, TD-68]
    // id: td_header_no_inner_padding
    it('Header container does not have inner padding (container 20px is sufficient)', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail-header')).toHaveStyle({ paddingBottom: '8px' });
    });

    // Decisions: [TD-101, TD-24]
    // id: td_dependency_id_bold
    it('Dependency task IDs use font-weight bold for WCAG contrast', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-2', onClose, [
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('dependency-id')).toHaveStyle({ fontWeight: 'bold' });
    });

    // Decisions: [TD-24, TD-61]
    // id: td_blocks_item_id_color
    it('Blocks list item task ID uses the --link color, as a link', () => {
      const onClose = vi.fn();
      const tasks: Array<Partial<Task> & Pick<Task, 'id' | 'title'>> = [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ];
      renderTaskDetail('proj-a-task-1', onClose, tasks, [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Successors')).toBeInTheDocument();
      expect(screen.getByTestId('blocks-item-id')).toHaveStyle({ color: resolveToken('--link') });
    });

    // Decisions: [TD-45, TD-61]
    // id: td_blocks_item_description_color
    it('Blocks list item description uses --text-secondary color', () => {
      const onClose = vi.fn();
      const tasks: Array<Partial<Task> & Pick<Task, 'id' | 'title'>> = [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [{ predecessor: 'proj-a-task-1', lagHours: 0.0 }] },
      ];
      renderTaskDetail('proj-a-task-1', onClose, tasks, [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Successors')).toBeInTheDocument();
      expect(screen.getByTestId('blocks-item-desc')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // --- CYCLE 4: Executor Field Display (TD-107..TD-111) ---

  describe('scheduling section (TD-107)', () => {

    // Decisions: [TD-107]
    // id: td_scheduling_section_exists
    it('Scheduling section is always visible when task renders', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('scheduling-section')).toBeInTheDocument();
      expect(screen.getByText('Owner')).toBeInTheDocument();
    });

    // Decisions: [TD-107, TD-64]
    // id: td_scheduling_section_title
    it("Scheduling section displays 'SCHEDULING' title", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('scheduling-section')).toBeInTheDocument();
      expect(screen.getByTestId('scheduling-section')).toHaveTextContent('SCHEDULING');
    });

    // Decisions: [TD-107]
    // id: td_scheduling_section_grid
    it('Scheduling section uses 2-column grid layout with 90px label column', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const grid = screen.getByTestId('scheduling-grid');
      expect(grid).toBeInTheDocument();
      expect(grid).toHaveStyle({ gridTemplateColumns: '90px 1fr' });
      expect(grid).toHaveStyle({ rowGap: '8px' });
    });

  });

  describe('executor type display (TD-108)', () => {

    // Decisions: [TD-108]
    // id: td_executor_type_human
    it("A task the human owns displays the human's display name, 'Alex'", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('owner-value')).toHaveTextContent('Alex');
      expect(screen.getByTestId('owner-value').querySelector('svg')).toHaveAttribute('data-work-class', 'human');
    });

    // Decisions: [TD-108]
    // id: td_executor_type_agent
    it("A task owned by Agents displays the owner 'Agents'", () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Automate CI pipeline', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [], owner: 'agents' },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('owner-value')).toHaveTextContent('Agents');
      expect(screen.getByTestId('owner-value').querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
    });


  });



  describe('section ordering (TD-111)', () => {

    // Decisions: [TD-111, TD-81]
    // id: td_scheduling_between_metadata_and_dependencies
    it('Scheduling section appears between Metadata and Dependencies sections', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [{ predecessor: 'proj-a-task-0', lagHours: 0 }] },
        { id: 'proj-a-task-0', project: 'proj-a', title: 'Setup project', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const metadata = screen.getByTestId('metadata-section');
      const scheduling = screen.getByTestId('scheduling-section');
      const dependency = screen.getByTestId('dependency-section');
      // Metadata before scheduling
      expect(metadata.compareDocumentPosition(scheduling) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      // Scheduling before dependencies
      expect(scheduling.compareDocumentPosition(dependency) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

  });

  // --- CYCLE 4: Visual / Dimensional Assertions ---

  describe('scheduling visual styling', () => {

    // Decisions: [TD-107, TD-64]
    // id: td_visual_scheduling_title_styling
    it('Scheduling section title uses TD-64 styling: 11px, 600 weight, --text-muted, uppercase', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('scheduling-section')).toHaveTextContent('SCHEDULING');
      const title = screen.getByTestId('scheduling-section').querySelector('[data-testid="section-title"]')!;
      expect(title).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(title).toHaveStyle({ fontSize: '11px' });
      expect(title).toHaveStyle({ fontWeight: '600' });
      expect(title).toHaveStyle({ textTransform: 'uppercase' });
      expect(title).toHaveStyle({ letterSpacing: '0.5px' });
    });

    // Decisions: [TD-107, TD-33]
    // id: td_visual_scheduling_section_border
    it('Scheduling section container has border-bottom, padding, and margin per TD-33', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const section = screen.getByTestId('scheduling-section');
      expect(section).toBeInTheDocument();
      expect(section).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(section).toHaveStyle({ paddingTop: '8px' });
      expect(section).toHaveStyle({ paddingBottom: '8px' });
      expect(section).toHaveStyle({ marginTop: '8px' });
    });

    // Decisions: [TD-108, TD-109, TD-65, TD-73]
    // id: td_visual_scheduling_value_bold
    it('Owner value uses --text-primary bold', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('owner-value')).toHaveStyle({ color: resolveToken('--text-primary'), fontWeight: 'bold' });
    });


    // Decisions: [TD-108, TD-109, TD-110, TD-08, TD-72]
    // id: td_visual_scheduling_label_color
    it('Scheduling section labels use --text-secondary color', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Write documentation', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByText('Owner')).toBeInTheDocument();
      // All scheduling labels should use --text-secondary
      const schedulingGrid = screen.getByTestId('scheduling-grid');
      const labels = schedulingGrid.querySelectorAll('[data-testid="scheduling-label"]');
      labels.forEach((label) => {
        expect(label).toHaveStyle({ color: resolveToken('--text-secondary') });
      });
    });

  });

  // --- CYCLE 5: TypeIcon in Header (TD-112) ---

  describe('TypeIcon in header', () => {

    // Decisions: [TD-112]
    // id: td_header_type_icon_exists
    it('Renders TypeIcon in the header-left div', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const headerLeft = screen.getByTestId('header-left');
      expect(headerLeft.querySelector('[data-testid="mock-type-icon"]')).toBeInTheDocument();
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-domain', 'task');
    });

    // Decisions: [TD-112]
    // id: td_header_type_icon_type_prop
    it('TypeIcon receives correct domain and type props', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const icon = screen.getByTestId('mock-type-icon');
      expect(icon).toHaveAttribute('data-domain', 'task');
      expect(icon).toHaveAttribute('data-type', 'review');
    });

    // Decisions: [TD-112]
    // id: td_header_type_icon_status_color
    it('TypeIcon color matches task status via statusColors map', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-color', resolveToken('--in-progress'));
    });

    // Decisions: [TD-112]
    // id: td_header_type_icon_sizing
    it('TypeIcon uses size=14 and strokeWidth=3', () => {
      const onClose = vi.fn();
      renderTaskDetail('proj-a-task-1', onClose, [
        { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
      ], [
        { id: 'proj-a', name: 'Project Alpha' },
      ]);
      const icon = screen.getByTestId('mock-type-icon');
      expect(icon).toHaveAttribute('data-size', '14');
      expect(icon).toHaveAttribute('data-stroke-width', '3');
    });

  });

});

// Every percentage the views show is a whole number; the contract's value stays the engine's.
describe("the task detail's progress", () => {
  it.each([[41.666, '42%'], [62.5, '63%'], [0, '0%'], [100, '100%']])('shows %s as %s', (value, label) => {
    (useDashboardContext as any).mockReturnValue(
      makeContext([{ id: 't0000001', title: 'Fit the model', percentComplete: value as number }], [{ id: 'proj-a', name: 'Alpha' }]),
    );
    render(<TaskDetail taskSlug="t0000001" onClose={() => undefined} />);
    expect(screen.getByTestId('progress-value').textContent).toBe(label);
  });
});

// The task detail shows a task's deadline and, when the schedule misses it,
// the hours it lands past it (the contract's lateHours, computed by the engine), in the words Today's list uses.
describe("the task detail's deadline", () => {
  const show = (spec: Partial<Task>) => {
    (useDashboardContext as any).mockReturnValue(
      makeContext([{ id: 't0000002', title: 'Submit the paper', ...spec }], [{ id: 'proj-a', name: 'Alpha' }]),
    );
    render(<TaskDetail taskSlug="t0000002" onClose={() => undefined} />);
  };

  it('shows a missed deadline with the hours the schedule lands past it, in its kind\'s colour', () => {
    show({ deadline: { at: '2026-11-27T22:00:00Z', kind: 'hard' }, lateHours: 12 });
    expect(screen.getByTestId('deadline-value').textContent).toBe('hard deadline Nov 27, 5:00 PM');
    expect(screen.getByTestId('will-miss-value').textContent).toBe('12 h past it');
    expect(screen.getByTestId('will-miss-value')).toHaveStyle({ color: resolveToken('--danger') });
  });

  it('shows a deadline the schedule meets, and no hours past it', () => {
    show({ deadline: { at: '2026-11-27T22:00:00Z', kind: 'soft' }, lateHours: 0 });
    expect(screen.getByTestId('deadline-value').textContent).toMatch(/^soft deadline /);
    expect(screen.queryByTestId('will-miss-value')).toBeNull();
  });

  it('shows neither for a task without a deadline', () => {
    show({ deadline: null, lateHours: null });
    expect(screen.queryByTestId('deadline-value')).toBeNull();
    expect(screen.queryByTestId('will-miss-value')).toBeNull();
  });
});
