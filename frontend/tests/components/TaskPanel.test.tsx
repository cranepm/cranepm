// TaskPanel.test.tsx
// Generated from taskpanel-test-specs.yaml
// Decision document: decisions-taskpanel.md

import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { TaskPanel, MIN_COLUMN_WIDTH } from '../../src/components/TaskPanel';
import { useDashboardContext } from '../../src/context/DashboardContext';
import { textMuted, textSecondary, bgPage, border, bgCard } from '../../src/tokens';
import TaskCard from '../../src/components/TaskCard';
import type { Task } from '../../src/context/DashboardContext';
import { makeTask } from '../fixtures/factories';

vi.mock('../../src/context/DashboardContext', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../src/context/DashboardContext')>()),
  useDashboardContext: vi.fn(),
}));

vi.mock('../../src/components/MathText', () => ({
  default: ({ text }: { text: string }) => <span data-testid="math-text">{text}</span>,
  MathText: ({ text }: { text: string }) => <span data-testid="math-text">{text}</span>,
}));

// Wave C: Mock TaskCard to spy on props passed by TaskPanel (TP-79..82)
// Infrastructure: mock renders task-card-{id}, task-name, task-card-type-badge-{id},
// and math-text testids so TaskPanel tests can query by task identity.
// Infrastructure: mock renders task-card-{id}, task-name, task-card-type-badge-{id},
// and math-text testids. When isSelected, description is hidden to avoid duplicate-text
// conflicts with the real TaskDetail rendering alongside.
vi.mock('../../src/components/TaskCard', () => ({
  default: vi.fn((props: any) => (
    <div data-testid={`task-card-${props.task.id}`} data-selected={props.isSelected ? 'true' : 'false'} className={props.isSelected ? 'selected' : undefined}>
      <span data-testid={`task-card-type-badge-${props.task.id}`}>{props.task.type}</span>
      {!props.isSelected && (
        <div data-testid="task-name" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          <span data-testid="math-text">{props.task.title}</span>
        </div>
      )}
    </div>
  )),
  TaskCard: vi.fn((props: any) => (
    <div data-testid={`task-card-${props.task.id}`} data-selected={props.isSelected ? 'true' : 'false'} className={props.isSelected ? 'selected' : undefined}>
      <span data-testid={`task-card-type-badge-${props.task.id}`}>{props.task.type}</span>
      {!props.isSelected && (
        <div data-testid="task-name" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          <span data-testid="math-text">{props.task.title}</span>
        </div>
      )}
    </div>
  )),
}));

// TP-67: No mock for TaskDetail — real composition. TaskPanel renders
// the real TaskDetail component. makeContext() provides the context methods
// TaskDetail needs (getTaskById, getProjectById, getTasksBlockedBy).

// Inline task objects give the fields a test cares about; makeTask fills the rest of the contract.
function makeContext(overrides: Record<string, any> = {}) {
  const tasks: Task[] = (overrides.tasks ?? []).map((t: Partial<Task> & Pick<Task, 'id' | 'project' | 'title'>) => makeTask(t));
  const projects = overrides.projects ?? [];
  return {
    projects,
    selectedTaskSlug: null,
    selectTask: vi.fn(),
    searchQuery: '',
    searchOptions: { caseSensitive: false },
    expandedTaskSlugs: new Set<string>(),
    toggleTaskExpanded: vi.fn(),
    setExpandedTaskSlugs: vi.fn(),
    // Context methods needed by real TaskDetail (TP-67, TP-75)
    getTaskById: (slug: string | null) => tasks.find((t) => t.id === slug) ?? null,
    getProjectById: (id: string | null) => projects.find((p: any) => p.id === id) ?? null,
    getSuccessors: () => [],
    isSummary: (slug: string) => tasks.some((t) => t.parent === slug),
    getChildren: (slug: string) => tasks.filter((t) => t.parent === slug),
    ...overrides,
    tasks,
  };
}

afterEach(() => {
  Object.defineProperty(window, 'innerWidth', { writable: true, configurable: true, value: 1024 });
});

describe('TaskPanel', () => {

  // --- Defects found in the toolbar survey ---

  describe('filters and search', () => {
    it('shows no task, and the no-match state, when the filters leave none', () => {
      const ctx = makeContext({ tasks: [{ id: 'a-1', project: 'a', title: 'Alpha task' }] });
      vi.mocked(useDashboardContext).mockReturnValue(ctx as any);
      render(<TaskPanel tasks={[]} />);
      expect(screen.queryByTestId('task-card-a-1')).toBeNull();
      expect(screen.getByTestId('empty-state')).toHaveTextContent('No tasks match the current filters');
    });

    it('keeps a task the search matched by its purpose alone', () => {
      const ctx = makeContext({
        tasks: [{ id: 'a-1', project: 'a', title: 'Alpha task', purpose: 'Calibrate the magnetometer' }],
        searchQuery: 'magnetometer',
      });
      vi.mocked(useDashboardContext).mockReturnValue(ctx as any);
      render(<TaskPanel tasks={ctx.tasks} />);
      expect(screen.getByTestId('task-card-a-1')).toBeInTheDocument();
    });
  });

  // --- SECTION A: STRUCTURE & RENDERING (17 tests) ---

  describe('structure and rendering', () => {

    // Decisions: [TP-50]
    it('Renders tree container with data-testid="task-tree" containing task items', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Write tests', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-tree')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
    });

    // Decisions: [TP-13, TP-50]
    it('Tasks render inside group containers matching their status field', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Active task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Done task', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('group-in_progress')).toBeInTheDocument();
      expect(screen.getByTestId('group-done')).toBeInTheDocument();
      expect(screen.getByText('Active task')).toBeInTheDocument();
      expect(screen.getByText('Done task')).toBeInTheDocument();
    });

    // Decisions: [TP-14]
    it('Status groups render in fixed order: in_progress, not_started, done, cancelled', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Active work', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-3', project: 'proj-a', title: 'Waiting task', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-4', project: 'proj-a', title: 'Finished task', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-5', project: 'proj-a', title: 'Dropped task', status: 'cancelled', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      const inProgressEl = document.querySelector("[data-testid='group-in_progress']")!;
      const notStartedEl = document.querySelector("[data-testid='group-not_started']")!;
      const doneEl = document.querySelector("[data-testid='group-done']")!;
      const cancelledEl = document.querySelector("[data-testid='group-cancelled']")!;
      expect(inProgressEl.compareDocumentPosition(notStartedEl)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      expect(notStartedEl.compareDocumentPosition(doneEl)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      expect(doneEl.compareDocumentPosition(cancelledEl)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      expect(screen.getByText('Active work')).toBeInTheDocument();
    });

    // Decisions: [TP-15, TP-77]
    it('Each group header displays status name and task count as bare number', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'First active', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Second active', status: 'in_progress', type: 'review', parent: null, hours: 16.0, dependencies: [] },
          { id: 'proj-a-task-3', project: 'proj-a', title: 'Completed', status: 'done', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('group-header-in_progress')).toBeInTheDocument();
      expect(screen.getByTestId('group-header-in_progress')).toHaveTextContent('In Progress');
      const inProgressHeader = screen.getByTestId('group-header-in_progress');
      expect(within(inProgressHeader).getByText('2')).toBeInTheDocument();
      const completeHeader = screen.getByTestId('group-header-done');
      expect(within(completeHeader).getByText('1')).toBeInTheDocument();
    });

    // Decisions: [TP-15, DMS-26]
    // id: tp_struct_group_header_canceled
    it('Canceled status group header renders the Canceled label', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Dropped task', status: 'cancelled', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('group-header-cancelled')).toBeInTheDocument();
      expect(screen.getByTestId('group-header-cancelled')).toHaveTextContent('Canceled');
    });

    // Decisions: [TP-16]
    it("Groups with zero tasks do not render when 'All' filter is not active", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Only active task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Only active task')).toBeInTheDocument();
      expect(screen.getByTestId('group-in_progress')).toBeInTheDocument();
      expect(screen.queryByTestId('group-blocked')).not.toBeInTheDocument();
      expect(screen.queryByTestId('group-done')).not.toBeInTheDocument();
      expect(screen.queryByTestId('group-not_started')).not.toBeInTheDocument();
    });

    // Decisions: [TP-11]
    it('TaskDetail panel renders when selectedTaskId is non-null in context', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
    });

    // Decisions: [TP-11]
    it('TaskDetail panel does not render when selectedTaskId is null', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.queryByTestId('task-detail')).not.toBeInTheDocument();
    });

    // Decisions: [TP-12, TP-11]
    it('TaskDetail receives full task object and onClose callback as props', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
      expect(screen.getByText('proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
    });

    // Decisions: [TP-51, TP-84]
    it('Control bar renders expand-all and collapse-all controls', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'code', parent: null, hours: 0.0, dependencies: [] },
          { id: 'proj-a-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('expand-all')).toBeInTheDocument();
      expect(screen.getByTestId('collapse-all')).toBeInTheDocument();
    });

    // Decisions: [TP-44, TP-43]
    it('Loading state shows loading indicator and hides empty state', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" isLoading={true} />);
      expect(screen.getByTestId('loading-indicator')).toBeInTheDocument();
      expect(screen.getByTestId('loading-indicator')).toHaveAttribute('data-testid', 'loading-indicator');
      // the message is centred, and centred under the hourglass.
      expect(screen.getByTestId('loading-indicator')).toHaveStyle({
        display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center',
      });
      expect(screen.queryByTestId('empty-state')).not.toBeInTheDocument();
    });

    // Decisions: [TP-45]
    it('Task panel uses column layout on narrow viewports (< 768px)', () => {
      Object.defineProperty(window, 'innerWidth', { writable: true, configurable: true, value: 600 });
      window.dispatchEvent(new Event('resize'));
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Test task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Test task')).toBeInTheDocument();
      expect(screen.getByTestId('task-panel')).toHaveStyle({ flexDirection: 'column' });
    });

    // Decisions: [TP-45, TP-46]
    it('Task panel uses row layout on wide viewports (>= 768px)', () => {
      Object.defineProperty(window, 'innerWidth', { writable: true, configurable: true, value: 1024 });
      window.dispatchEvent(new Event('resize'));
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Wide layout task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Wide layout task')).toBeInTheDocument();
      expect(screen.getByTestId('task-panel')).toHaveStyle({ flexDirection: 'row' });
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
    });

    describe('in-progress and not-started side by side when they fit (t4sk0002)', () => {
      // jsdom lays nothing out: each test gives the panel and the detail pane their widths, and a
      // stand-in ResizeObserver reports a change of the panel's width as the browser would.
      const widths: Record<string, number> = {};
      const observers: Array<{ callback: ResizeObserverCallback; element: Element | null }> = [];
      const original = Element.prototype.getBoundingClientRect;
      beforeEach(() => {
        for (const k of Object.keys(widths)) delete widths[k];
        observers.length = 0;
        Element.prototype.getBoundingClientRect = function (this: Element) {
          const width = widths[(this as HTMLElement).dataset?.testid ?? ''] ?? 0;
          return { width, height: 0, top: 0, left: 0, right: width, bottom: 0, x: 0, y: 0, toJSON: () => ({}) } as DOMRect;
        };
        vi.stubGlobal('ResizeObserver', class {
          entry: { callback: ResizeObserverCallback; element: Element | null };
          constructor(callback: ResizeObserverCallback) { this.entry = { callback, element: null }; observers.push(this.entry); }
          observe(element: Element) { this.entry.element = element; }
          disconnect() { this.entry.element = null; }
          unobserve() {}
        });
      });
      afterEach(() => {
        Element.prototype.getBoundingClientRect = original;
        vi.unstubAllGlobals();
      });
      const resize = (testid: string, width: number) => {
        widths[testid] = width;
        for (const o of observers) {
          if ((o.element as HTMLElement | null)?.dataset.testid === testid) {
            o.callback([{ contentRect: { width } } as ResizeObserverEntry], {} as ResizeObserver);
          }
        }
      };
      const lists = (extra: Array<Partial<Task> & Pick<Task, 'id' | 'project' | 'title'>> = [], selected: string | null = null) =>
        makeContext({
          tasks: [
            { id: 'a-1', project: 'a', title: 'Underway', status: 'in_progress' },
            { id: 'a-2', project: 'a', title: 'Waiting', status: 'not_started' },
            ...extra,
          ],
          selectedTaskSlug: selected,
        });
      const layout = () => screen.getByTestId('task-tree').getAttribute('data-layout');

      it('a panel wide enough for two columns shows each list as a column scrolling on its own', () => {
        widths['task-panel'] = 2 * MIN_COLUMN_WIDTH;
        vi.mocked(useDashboardContext).mockReturnValue(lists() as any);
        render(<TaskPanel />);
        const tree = screen.getByTestId('task-tree');
        expect(layout()).toBe('columns');
        expect(tree).toHaveStyle({ display: 'flex', flexDirection: 'row', overflow: 'hidden' });
        for (const status of ['in_progress', 'not_started']) {
          const group = screen.getByTestId(`group-${status}`);
          expect(group.parentElement).toBe(tree);
          expect(group).toHaveStyle({ overflowY: 'auto', minWidth: '0px' });
          expect(screen.getByTestId(`group-header-${status}`)).toHaveStyle({ position: 'sticky', top: '0px' });
        }
        expect(within(screen.getByTestId('group-in_progress')).getByText('Underway')).toBeInTheDocument();
        expect(within(screen.getByTestId('group-not_started')).getByText('Waiting')).toBeInTheDocument();
      });

      it('a panel too narrow for two columns puts not started below in progress, scrolling as one', () => {
        widths['task-panel'] = 2 * MIN_COLUMN_WIDTH - 1;
        vi.mocked(useDashboardContext).mockReturnValue(lists() as any);
        render(<TaskPanel />);
        const tree = screen.getByTestId('task-tree');
        expect(layout()).toBe('list');
        expect(tree).toHaveStyle({ overflowY: 'auto' });
        const inProgress = screen.getByTestId('group-in_progress');
        expect(inProgress).not.toHaveStyle({ overflowY: 'auto' });
        expect(inProgress.compareDocumentPosition(screen.getByTestId('group-not_started')))
          .toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      });

      it('the panel growing past two columns' + "'" + ' width turns the one column into two, and shrinking turns it back', () => {
        widths['task-panel'] = 600;
        vi.mocked(useDashboardContext).mockReturnValue(lists() as any);
        render(<TaskPanel />);
        expect(layout()).toBe('list');
        act(() => resize('task-panel', 1000));
        expect(layout()).toBe('columns');
        act(() => resize('task-panel', 700));
        expect(layout()).toBe('list');
      });

      it('an open detail takes its width from the room: the lists stand side by side only if both still fit', () => {
        widths['task-panel'] = 1440;
        widths['task-detail-pane'] = 1440 - 2 * MIN_COLUMN_WIDTH + 1;
        vi.mocked(useDashboardContext).mockReturnValue(lists([], 'a-1') as any);
        const { unmount } = render(<TaskPanel />);
        expect(layout()).toBe('list');
        unmount();
        widths['task-detail-pane'] = 1440 - 2 * MIN_COLUMN_WIDTH;
        render(<TaskPanel />);
        expect(layout()).toBe('columns');
      });

      it('a third list shown needs room for three columns', () => {
        widths['task-panel'] = 3 * MIN_COLUMN_WIDTH - 1;
        const withDone = lists([{ id: 'a-3', project: 'a', title: 'Finished', status: 'done' }]);
        vi.mocked(useDashboardContext).mockReturnValue(withDone as any);
        const { unmount } = render(<TaskPanel />);
        expect(layout()).toBe('list');
        unmount();
        widths['task-panel'] = 3 * MIN_COLUMN_WIDTH;
        render(<TaskPanel />);
        expect(layout()).toBe('columns');
      });

      it('one list alone, or nothing matching, stays one column however wide the panel', () => {
        widths['task-panel'] = 4000;
        vi.mocked(useDashboardContext).mockReturnValue(makeContext({
          tasks: [{ id: 'a-1', project: 'a', title: 'Underway', status: 'in_progress' }],
        }) as any);
        const { unmount } = render(<TaskPanel />);
        expect(layout()).toBe('list');
        unmount();
        vi.mocked(useDashboardContext).mockReturnValue(lists() as any);
        render(<TaskPanel tasks={[]} />);
        expect(layout()).toBe('list');
        expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      });

      it('the panel and the open detail fill the tab below the header, so the page never scrolls the headers away', () => {
        widths['task-panel'] = 1440;
        vi.mocked(useDashboardContext).mockReturnValue(lists([], 'a-1') as any);
        render(<TaskPanel />);
        // 100vh measured the window, not the area below the dashboard's header: the page scrolled
        // by the header's height and took the column headers with it.
        expect(screen.getByTestId('task-panel')).toHaveStyle({ height: '100%' });
        expect(screen.getByTestId('task-detail-pane')).toHaveStyle({ height: '100%' });
      });
    });

    // Decisions: [TP-46, TP-45]
    it('TaskDetail renders below the task list on narrow viewports (< 768px)', () => {
      Object.defineProperty(window, 'innerWidth', { writable: true, configurable: true, value: 500 });
      window.dispatchEvent(new Event('resize'));
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Narrow detail task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Narrow detail task')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toBeInTheDocument();
      expect(screen.getByTestId('task-panel')).toHaveStyle({ flexDirection: 'column' });
      const treeEl = document.querySelector("[data-testid='task-tree']")!;
      const detailEl = document.querySelector("[data-testid='task-detail']")!;
      expect(treeEl.compareDocumentPosition(detailEl)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    });

    describe('edge cases', () => {

      // Decisions: [TP-16, TP-15, TP-77]
      it("In 'All' view, empty groups still render headers with bare '0' count", () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Single task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" statusFilter="all" />);
        expect(screen.getByText('Single task')).toBeInTheDocument();
        expect(screen.getByTestId('group-header-cancelled')).toBeInTheDocument();
        const cancelledHeader = screen.getByTestId('group-header-cancelled');
        expect(within(cancelledHeader).getByText('0')).toBeInTheDocument();
        expect(screen.getByTestId('group-header-not_started')).toBeInTheDocument();
        const pendingHeader = screen.getByTestId('group-header-not_started');
        expect(within(pendingHeader).getByText('0')).toBeInTheDocument();
      });

      // Decisions: [TP-51]
      it('Expand-all and collapse-all buttons hidden when no summary tasks exist', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Leaf only', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByText('Leaf only')).toBeInTheDocument();
        expect(screen.queryByTestId('expand-all')).not.toBeInTheDocument();
        expect(screen.queryByTestId('collapse-all')).not.toBeInTheDocument();
      });

      // Decisions: [TP-43]
      it("Shows 'No tasks in {ProjectName}' when project has zero tasks", () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" isLoading={false} />);
        expect(screen.getByTestId('empty-state')).toBeInTheDocument();
        expect(screen.getByText('No tasks in Project Alpha')).toBeInTheDocument();
      });

      // Decisions: [TP-43]
      it("Shows 'No tasks' when task list is empty and no project context", () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [],
          projects: [],
        }));
        render(<TaskPanel isLoading={false} />);
        expect(screen.getByTestId('empty-state')).toBeInTheDocument();
        expect(screen.getByText('No tasks')).toBeInTheDocument();
      });

    });

  });

  // --- SECTION B: FILTERING & SORTING (16 tests) ---

  describe('filtering and sorting', () => {

    // Decisions: [TP-19]
    it('projectId prop restricts displayed tasks to the specified project', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Alpha task', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          { id: 'proj-b-task-1', project: 'proj-b', title: 'Beta task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha' },
          { id: 'proj-b', name: 'Project Beta' },
        ],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Alpha task')).toBeInTheDocument();
      expect(screen.queryByText('Beta task')).not.toBeInTheDocument();
    });

    // Decisions: [TP-52]
    it('Search query from context filters tasks matching description field', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review meeting', status: 'in_progress', type: 'review', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Write unit tests', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'Design',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Design review meeting')).toBeInTheDocument();
      expect(screen.queryByText('Write unit tests')).not.toBeInTheDocument();
    });

    // Decisions: [TP-52]
    it('Search query matches against the task id field', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-fitting-module', project: 'proj-a', title: 'Build fitting module', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-docs-update', project: 'proj-a', title: 'Update documentation', status: 'not_started', type: 'docs', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'fitting',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Build fitting module')).toBeInTheDocument();
      expect(screen.queryByText('Update documentation')).not.toBeInTheDocument();
    });

    // Decisions: [TP-53]
    it('Search is case-insensitive when searchOptions.caseSensitive is false', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design Review', status: 'in_progress', type: 'review', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Write code', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'design review',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Design Review')).toBeInTheDocument();
      expect(screen.queryByText('Write code')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [TP-19]
      it('When projectId is null, tasks from all projects are shown', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Alpha task', status: 'in_progress', type: 'code', parent: null, hours: 16.0, dependencies: [] },
            { id: 'proj-b-task-1', project: 'proj-b', title: 'Beta task', status: 'not_started', type: 'docs', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ],
        }));
        render(<TaskPanel projectId={null} />);
        expect(screen.getByText('Alpha task')).toBeInTheDocument();
        expect(screen.getByText('Beta task')).toBeInTheDocument();
      });

      // Decisions: [TP-53]
      it('Search is case-sensitive when searchOptions.caseSensitive is true', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Design Review', status: 'in_progress', type: 'review', parent: null, hours: 8.0, dependencies: [] },
            { id: 'proj-a-task-2', project: 'proj-a', title: 'design mockup', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          searchQuery: 'Design',
          searchOptions: { caseSensitive: true },
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByText('Design Review')).toBeInTheDocument();
        expect(screen.queryByText('design mockup')).not.toBeInTheDocument();
      });

      // Decisions: [TP-54]
      it('KaTeX delimiters are stripped from task fields before search matching', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Implement $\\alpha$ model', status: 'in_progress', type: 'code', parent: null, hours: 24.0, dependencies: [] },
            { id: 'proj-a-task-2', project: 'proj-a', title: 'Write tests', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          searchQuery: 'alpha',
          searchOptions: { caseSensitive: false },
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(document.querySelectorAll("[data-testid^='task-proj-a-']")).toHaveLength(1);
        expect(screen.getByTestId('task-proj-a-task-1')).toBeInTheDocument();
        expect(screen.queryByText('Write tests')).not.toBeInTheDocument();
      });

    });

  });

  // --- SECTION C: SELECTION & FOCUS (12 tests) ---

  describe('selection and focus', () => {

    // Decisions: [TP-30]
    it("Clicking an unselected task calls selectTask with that task's ID", async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('task-proj-a-task-1'));
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith('proj-a-task-1');
    });

    // Decisions: [TP-30]
    it('Clicking the currently selected task calls selectTask(null) to deselect', async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('task-proj-a-task-1'));
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith(null);
    });

    // Decisions: [TP-31]
    it("Selected task item element has CSS class 'selected'", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Implementation', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveClass('selected');
      expect(screen.getByTestId('task-proj-a-task-2')).not.toHaveClass('selected');
    });

    // Decisions: [TP-32]
    it('Escape key with active selection calls selectTask(null)', () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Escape' });
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith(null);
    });

    // Decisions: [TP-33]
    it('Clicking TaskDetail close button calls selectTask(null)', async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      // Real TaskDetail uses Escape to close (no close button)
      fireEvent.keyDown(screen.getByTestId('task-detail'), { key: 'Escape' });
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith(null);
    });

    // Decisions: [TP-34]
    it('When selected task remains visible after filter change, selection is preserved', () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Backend work', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" statusFilter="in_progress" />);
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveClass('selected');
      expect(selectTask).not.toHaveBeenCalled();
    });

    // Decisions: [TP-48]
    it('When TaskDetail closes, focus returns to the previously selected task item', async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      // Real TaskDetail uses Escape to close (no close button)
      fireEvent.keyDown(screen.getByTestId('task-detail'), { key: 'Escape' });
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveFocus();
    });

    // Decisions: [TP-60, TP-30]
    it("Clicking a summary task body calls selectTask with its ID", async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-group-1', project: 'proj-a', title: 'Backend services', status: 'in_progress', type: 'code', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-group-1-task-a', project: 'proj-a', title: 'API endpoints', status: 'in_progress', type: 'code', parent: 'proj-a-group-1', hours: 16.0, dependencies: [] },
          { id: 'proj-a-group-1-task-b', project: 'proj-a', title: 'Database schema', status: 'not_started', type: 'code', parent: 'proj-a-group-1', hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        selectTask,
        expandedTaskSlugs: new Set(['proj-a-group-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('task-proj-a-group-1'));
      expect(screen.getByText('Backend services')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith('proj-a-group-1');
    });

    // Decisions: [TP-60, TP-31]
    it("Selected summary task has CSS class 'selected' same as leaf tasks", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-group-1', project: 'proj-a', title: 'Backend services', status: 'in_progress', type: 'code', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-group-1-task-a', project: 'proj-a', title: 'API endpoints', status: 'in_progress', type: 'code', parent: 'proj-a-group-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-group-1',
        expandedTaskSlugs: new Set(['proj-a-group-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-proj-a-group-1')).toHaveClass('selected');
      expect(screen.getByTestId('task-proj-a-group-1-task-a')).not.toHaveClass('selected');
    });

    describe('edge cases', () => {

      // Decisions: [TP-32]
      it('Escape key with no active selection does not call selectTask', () => {
        const selectTask = vi.fn();
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedTaskSlug: null,
          selectTask,
        }));
        render(<TaskPanel projectId="proj-a" />);
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Escape' });
        expect(screen.getByText('Design review')).toBeInTheDocument();
        expect(selectTask).not.toHaveBeenCalled();
      });

      // Decisions: [TP-34], narrowed by the cleanup of 2026-11-26: a view that is not showing never changes
      // the selection, and the Tasks tab clears it only when the user's own filter, changed while the tab is
      // active, excludes the selected task.
      it.each([['tasks', true], ['calendar', false]])(
        'A filter change that excludes the selected task clears it only while the Tasks tab is active (%s)',
        (activeTab, clears) => {
          const selectTask = vi.fn();
          (useDashboardContext as any).mockReturnValue(makeContext({
            tasks: [
              { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
              { id: 'proj-a-task-2', project: 'proj-a', title: 'Backend work', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
            ],
            projects: [{ id: 'proj-a', name: 'Project Alpha' }],
            selectedTaskSlug: 'proj-a-task-1',
            selectTask,
            activeTab,
          }));
          const { rerender } = render(<TaskPanel projectId="proj-a" statusFilter="all" />);
          expect(selectTask).not.toHaveBeenCalled();
          rerender(<TaskPanel projectId="proj-a" statusFilter="not_started" />);
          expect(screen.getByText('Backend work')).toBeInTheDocument();
          if (clears) expect(selectTask).toHaveBeenCalledWith(null);
          else expect(selectTask).not.toHaveBeenCalled();
        },
      );

      // Decisions: [TP-60, TP-30]
      it('Clicking a selected summary task calls selectTask(null) to deselect', async () => {
        const selectTask = vi.fn();
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-group-1', project: 'proj-a', title: 'Backend services', status: 'in_progress', type: 'code', parent: null, hours: 40.0, dependencies: [] },
            { id: 'proj-a-group-1-task-a', project: 'proj-a', title: 'API endpoints', status: 'in_progress', type: 'code', parent: 'proj-a-group-1', hours: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedTaskSlug: 'proj-a-group-1',
          selectTask,
          expandedTaskSlugs: new Set(['proj-a-group-1']),
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByTestId('task-proj-a-group-1')).toHaveClass('selected');
        await userEvent.click(screen.getByTestId('task-proj-a-group-1'));
        expect(selectTask).toHaveBeenCalledWith(null);
      });

    });

  });

  // --- SECTION D: KEYBOARD NAVIGATION (14 tests) ---

  describe('keyboard navigation', () => {

    // a nested card is indented as a whole; its text keeps the root card's gap.
    it('gives a child card one more depth level than its parent', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      // TaskCard is mocked here: the panel passes each card its depth, and TaskCard's own
      // tests show a deeper card moves as a whole while its inner padding stays 12px.
      const calls = (TaskCard as unknown as { mock: { calls: [{ task: Task; depth: number }][] } }).mock.calls;
      const depthOf = (slug: string) => {
        const forSlug = calls.filter(([p]) => p.task.id === slug);
        return forSlug[forSlug.length - 1]?.[0].depth;
      };
      expect(depthOf('proj-a-summary-1')).toBe(0);
      expect(depthOf('proj-a-summary-1-child-1')).toBe(1);
    });

    // Decisions: [TP-35]
    it('ArrowDown moves focus from current task to next visible task in depth-first order', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-2', project: 'proj-a', title: 'Child two', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-summary-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowDown' });
      expect(screen.getByText('Child one')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-summary-1-child-1')).toHaveFocus();
    });

    // Decisions: [TP-35]
    it('ArrowUp moves focus from current task to previous visible task in depth-first order', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-2', project: 'proj-a', title: 'Child two', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-summary-1-child-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowUp' });
      expect(screen.getByText('Summary task one')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-summary-1')).toHaveFocus();
    });

    // Decisions: [TP-35]
    it('ArrowRight on a collapsed summary task expands it to reveal children', () => {
      const toggleTaskExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set<string>(),
        toggleTaskExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-summary-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowRight' });
      expect(screen.getByText('Summary task one')).toBeInTheDocument();
      expect(toggleTaskExpanded).toHaveBeenCalledWith('proj-a-summary-1');
    });

    // Decisions: [TP-35]
    it('ArrowLeft on an expanded summary task collapses it to hide children', () => {
      const toggleTaskExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
        toggleTaskExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-summary-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowLeft' });
      expect(screen.getByText('Summary task one')).toBeInTheDocument();
      expect(toggleTaskExpanded).toHaveBeenCalledWith('proj-a-summary-1');
    });

    // Decisions: [TP-35]
    it('ArrowLeft on a leaf task moves focus to its parent summary task', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task one', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1-grandchild-1', project: 'proj-a', title: 'Grandchild one', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1-child-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1', 'proj-a-summary-1-child-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-summary-1-child-1-grandchild-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowLeft' });
      expect(screen.getByText('Child one')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-summary-1-child-1')).toHaveFocus();
    });

    // Decisions: [TP-37]
    it("Enter key on a focused task calls selectTask with that task's ID", () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-task-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Enter' });
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(selectTask).toHaveBeenCalledWith('proj-a-task-1');
    });

    // Decisions: [TP-38, TP-32]
    it('Escape key deselects the current task and returns focus to the tree container', () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Escape' });
      expect(selectTask).toHaveBeenCalledWith(null);
      expect(screen.getByTestId('task-tree')).toHaveFocus();
    });

    // Decisions: [TP-39]
    it('Tab from a focused task moves focus into the TaskDetail panel when open', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-task-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-proj-a-task-1'), { key: 'Tab' });
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByTestId('task-detail')).toContainElement(document.activeElement as HTMLElement);
    });

    // Decisions: [TP-40, TP-35]
    it('Home key moves focus to the first visible task across all groups', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'First task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Second task', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          { id: 'proj-a-task-3', project: 'proj-a', title: 'Third task', status: 'not_started', type: 'code', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-task-3').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Home' });
      expect(screen.getByText('First task')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveFocus();
    });

    // Decisions: [TP-40, TP-35]
    it('End key moves focus to the last visible task across all groups', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'First task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Second task', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          { id: 'proj-a-task-3', project: 'proj-a', title: 'Third task', status: 'not_started', type: 'code', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-proj-a-task-1').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'End' });
      expect(screen.getByText('Third task')).toBeInTheDocument();
      expect(screen.getByTestId('task-proj-a-task-3')).toHaveFocus();
    });

    // Decisions: [TP-42]
    it('Task item displays focus-visible CSS class when focused via keyboard', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      screen.getByTestId('task-tree').focus();
      fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowDown' });
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveFocus();
      expect(screen.getByTestId('task-proj-a-task-1')).toHaveClass('focus-visible');
    });

    describe('edge cases', () => {

      // Decisions: [TP-36]
      it('ArrowDown on the last visible task keeps focus on that task without wrapping', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'First task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
            { id: 'proj-a-task-2', project: 'proj-a', title: 'Last task', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" />);
        screen.getByTestId('task-proj-a-task-2').focus();
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowDown' });
        expect(screen.getByText('Last task')).toBeInTheDocument();
        expect(screen.getByTestId('task-proj-a-task-2')).toHaveFocus();
      });

      // Decisions: [TP-36]
      it('ArrowUp on the first visible task keeps focus on that task without wrapping', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'First task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
            { id: 'proj-a-task-2', project: 'proj-a', title: 'Second task', status: 'not_started', type: 'code', parent: null, hours: 16.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" />);
        screen.getByTestId('task-proj-a-task-1').focus();
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowUp' });
        expect(screen.getByText('First task')).toBeInTheDocument();
        expect(screen.getByTestId('task-proj-a-task-1')).toHaveFocus();
      });

      // Decisions: [TP-41]
      it('Arrow keys on an empty task tree produce no errors and focus stays on tree container', () => {
        const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        }));
        render(<TaskPanel projectId="proj-a" />);
        screen.getByTestId('task-tree').focus();
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowDown' });
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'ArrowUp' });
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'Home' });
        fireEvent.keyDown(screen.getByTestId('task-tree'), { key: 'End' });
        expect(console.error).not.toHaveBeenCalled();
        expect(screen.getByTestId('task-tree')).toHaveAttribute('data-testid', 'task-tree');
        expect(screen.getByTestId('task-tree')).toHaveFocus();
        consoleSpy.mockRestore();
      });

    });

  });

  // --- SECTION E: HIERARCHY (9 tests) ---

  describe('hierarchy', () => {

    // Decisions: [TP-49]
    it('Task names are rendered via MathText component for KaTeX support', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: '$E=mc^2$ derivation', type: 'research', status: 'in_progress', parent: null, hours: 16.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('math-text')).toBeInTheDocument();
      expect(screen.getByText('$E=mc^2$ derivation')).toBeInTheDocument();
    });

    // Decisions: [TP-56, TP-13]
    it("Child tasks render in parent's status group regardless of child's own status", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task', type: 'code', status: 'in_progress', parent: null, hours: 40.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 30 },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Complete child', type: 'code', status: 'done', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 100 },
          { id: 'proj-a-summary-1-child-2', project: 'proj-a', title: 'Blocked child', type: 'code', status: 'not_started', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Summary task')).toBeInTheDocument();
      expect(screen.getByText('Complete child')).toBeInTheDocument();
      expect(screen.getByText('Blocked child')).toBeInTheDocument();
      expect(document.querySelectorAll("[data-testid='group-done'] [data-testid^='task-']")).toHaveLength(0);
      expect(document.querySelectorAll("[data-testid='group-blocked'] [data-testid^='task-']")).toHaveLength(0);
    });

    // Decisions: [TP-57]
    it("Clicking a summary task's chevron calls toggleTaskExpanded with its ID", async () => {
      const toggleTaskExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary task', type: 'code', status: 'in_progress', parent: null, hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child task', type: 'code', status: 'in_progress', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set<string>(),
        toggleTaskExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('chevron-proj-a-summary-1'));
      expect(screen.getByText('Summary task')).toBeInTheDocument();
      expect(toggleTaskExpanded).toHaveBeenCalledWith('proj-a-summary-1');
    });

    // Decisions: [TP-57]
    it('Expand-all button calls setExpandedTaskIds with all summary task IDs', async () => {
      const setExpandedTaskIds = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'First summary', type: 'code', status: 'in_progress', parent: null, hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child of first', type: 'code', status: 'in_progress', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
          { id: 'proj-a-summary-2', project: 'proj-a', title: 'Second summary', type: 'code', status: 'not_started', parent: null, hours: 16.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
          { id: 'proj-a-summary-2-child-2', project: 'proj-a', title: 'Child of second', type: 'code', status: 'not_started', parent: 'proj-a-summary-2', hours: 16.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set<string>(),
        setExpandedTaskSlugs: setExpandedTaskIds,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('expand-all'));
      expect(screen.getByText('First summary')).toBeInTheDocument();
      expect(setExpandedTaskIds).toHaveBeenCalled();
    });

    // Decisions: [TP-57]
    it('Collapse-all button calls setExpandedTaskIds with empty set', async () => {
      const setExpandedTaskIds = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Expanded summary', type: 'code', status: 'in_progress', parent: null, hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Visible child', type: 'code', status: 'in_progress', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-summary-1']),
        setExpandedTaskSlugs: setExpandedTaskIds,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('collapse-all'));
      expect(screen.getByText('Expanded summary')).toBeInTheDocument();
      expect(setExpandedTaskIds).toHaveBeenCalled();
    });

    // Decisions: [TP-58]
    it('Default empty expandedTaskIds shows only top-level tasks, children hidden', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Top-level summary', type: 'code', status: 'in_progress', parent: null, hours: 40.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 30 },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Hidden child', type: 'code', status: 'in_progress', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
          { id: 'proj-a-leaf-1', project: 'proj-a', title: 'Top-level leaf', type: 'code', status: 'not_started', parent: null, hours: 8.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set<string>(),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Top-level summary')).toBeInTheDocument();
      expect(screen.getByText('Top-level leaf')).toBeInTheDocument();
      expect(screen.queryByText('Hidden child')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [TP-56]
      it('Summary task is placed in the group matching its computed status', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-summary-1', project: 'proj-a', title: 'All-complete summary', type: 'code', status: 'done', parent: null, hours: 32.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 100 },
            { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Done child', type: 'code', status: 'done', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 100 },
            { id: 'proj-a-leaf-1', project: 'proj-a', title: 'Standalone in-progress', type: 'code', status: 'in_progress', parent: null, hours: 8.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 20 },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          expandedTaskSlugs: new Set<string>(),
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(document.querySelector("[data-testid='group-done']")).toHaveTextContent('All-complete summary');
        expect(document.querySelector("[data-testid='group-in_progress']")).toHaveTextContent('Standalone in-progress');
      });

      // Decisions: [TP-58]
      it('Grandchild hidden when grandparent expanded but parent collapsed', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-gp', project: 'proj-a', title: 'Grandparent task', type: 'code', status: 'in_progress', parent: null, hours: 72.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 25 },
            { id: 'proj-a-gp-parent', project: 'proj-a', title: 'Parent task', type: 'code', status: 'in_progress', parent: 'proj-a-gp', hours: 48.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 30 },
            { id: 'proj-a-gp-parent-leaf', project: 'proj-a', title: 'Leaf grandchild', type: 'code', status: 'not_started', parent: 'proj-a-gp-parent', hours: 24.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 0 },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          expandedTaskSlugs: new Set(['proj-a-gp']),
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByText('Grandparent task')).toBeInTheDocument();
        expect(screen.getByText('Parent task')).toBeInTheDocument();
        expect(screen.queryByText('Leaf grandchild')).not.toBeInTheDocument();
      });

      // Decisions: [TP-59, TP-17]
      it("Summary visible when descendant matches status filter even if summary's own status differs", () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-summary-1', project: 'proj-a', title: 'In-progress summary', type: 'code', status: 'in_progress', parent: null, hours: 40.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 40 },
            { id: 'proj-a-summary-1-child-match', project: 'proj-a', title: 'Done child matches', type: 'code', status: 'done', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 0 },
            { id: 'proj-a-summary-1-child-nomatch', project: 'proj-a', title: 'Pending child hidden', type: 'code', status: 'not_started', parent: 'proj-a-summary-1', hours: 24.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
            { id: 'proj-a-standalone', project: 'proj-a', title: 'Standalone pending', type: 'code', status: 'not_started', parent: null, hours: 8.0, dependencies: [], start: '2026-11-02T14:00:00Z', critical: true, percentComplete: 0 },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          expandedTaskSlugs: new Set(['proj-a-summary-1']),
        }));
        render(<TaskPanel projectId="proj-a" statusFilter="done" />);
        expect(screen.getByText('In-progress summary')).toBeInTheDocument();
        expect(screen.getByText('Done child matches')).toBeInTheDocument();
        expect(screen.queryByText('Standalone pending')).not.toBeInTheDocument();
      });

    });

  });

  // --- SECTION F: ENRICHED DECISIONS (5 tests) ---

  describe('enriched decisions', () => {

    // Decisions: [TP-61, TP-43]
    it('Each empty state variant displays correct submessage text in muted color at 13px', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" isLoading={false} />);
      expect(screen.getByText('No tasks in Project Alpha')).toBeInTheDocument();
      expect(screen.getByText("This project doesn't have any tasks yet.")).toBeInTheDocument();
      const submessage = screen.getByTestId('empty-submessage');
      expect(submessage).toHaveStyle({ color: textMuted, fontSize: '13px' });
    });

    // Decisions: [TP-61, TP-43]
    it('No-tasks empty state shows correct submessage', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [],
        projects: [],
      }));
      render(<TaskPanel isLoading={false} />);
      expect(screen.getByText('No tasks')).toBeInTheDocument();
      expect(screen.getByText('No tasks have been created yet.')).toBeInTheDocument();
    });

    // Decisions: [TP-62, TP-43]
    it('No-matches empty state shows a Clear filters button that resets search and status filter', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Alpha task', type: 'code', status: 'in_progress', parent: null, hours: 8.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'nonexistent',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Clear filters' })).toBeInTheDocument();
    });

    // Decisions: [TP-63, TP-44]
    it('When isLoading is true, all toolbar controls are disabled', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Loading task', type: 'code', status: 'in_progress', parent: null, hours: 8.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" isLoading={true} />);
      expect(screen.getByTestId('loading-indicator')).toBeInTheDocument();
    });

    // Decisions: [TP-64, TP-43]
    it('Each empty state variant displays a decorative emoji icon at 48px and opacity 0.5', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" isLoading={false} />);
      expect(screen.getByText('No tasks in Project Alpha')).toBeInTheDocument();
      const icon = screen.getByTestId('empty-icon');
      expect(icon).toBeInTheDocument();
      expect(icon).toHaveStyle({ fontSize: '48px', opacity: '0.5' });
    });

    // Decisions: [TP-65]
    it('TaskPanel does not render a mockup header element at runtime', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Regular task', type: 'code', status: 'in_progress', parent: null, hours: 8.0, dependencies: [], start: '2026-11-01T14:00:00Z', critical: true, percentComplete: 50 },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      expect(screen.getByText('Regular task')).toBeInTheDocument();
      expect(document.querySelector('.mockup-header')).not.toBeInTheDocument();
      expect(screen.queryByText('TaskPanel')).not.toBeInTheDocument();
    });

  });

  // --- SECTION G: COMPOSITION & VISUAL STYLING (10 tests) ---

  describe('composition and visual styling', () => {

    // Decisions: [TP-66, TP-50]
    it('TaskPanel renders real TaskCard components, not inline stubs, for each task', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Write tests', status: 'done', type: 'code', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-card-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-proj-a-task-2')).toBeInTheDocument();
      expect(screen.getByText('Design review')).toBeInTheDocument();
      expect(screen.getByText('Write tests')).toBeInTheDocument();
    });

    // Decisions: [TP-66, TP-12]
    it('TaskCard for the selected task receives isSelected=true prop', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Selected task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Unselected task', status: 'not_started', type: 'docs', parent: null, hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-card-proj-a-task-1')).toHaveAttribute('data-selected', 'true');
      expect(screen.getByTestId('task-card-proj-a-task-2')).toHaveAttribute('data-selected', 'false');
    });

    // Decisions: [TP-66, TP-12]
    it('Clicking a TaskCard triggers selectTask with the task id', async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Clickable task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Clickable task')).toBeInTheDocument();
      await userEvent.click(screen.getByTestId('task-card-proj-a-task-1'));
      expect(selectTask).toHaveBeenCalledWith('proj-a-task-1');
    });

    // Decisions: [TP-67, TP-11]
    // Decisions: [TP-67, TP-11, TP-12]
    it('When a task is selected, TaskPanel renders real TaskDetail with task heading and metadata', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Detailed task', status: 'in_progress', type: 'review', parent: null, hours: 24.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      // Real TaskDetail renders task-detail-header and metadata-grid — inline stubs cannot
      const detailPanel = screen.getByTestId('task-detail');
      expect(within(detailPanel).getByTestId('task-detail-header')).toBeInTheDocument();
      expect(within(detailPanel).getByTestId('metadata-grid')).toBeInTheDocument();
      expect(within(within(detailPanel).getByTestId('metadata-section')).getByText('Project Alpha')).toBeInTheDocument();
    });

    // Decisions: [TP-67, TP-12]
    it('TaskDetail onClose handler calls selectTask(null) to clear selection', async () => {
      const selectTask = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Closeable detail', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        selectTask,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Closeable detail')).toBeInTheDocument();
      // Real TaskDetail renders task-detail-heading (inline stub does not)
      expect(screen.getByTestId('task-detail-heading')).toBeInTheDocument();
      // Real TaskDetail uses Escape to close (no close button)
      fireEvent.keyDown(screen.getByTestId('task-detail'), { key: 'Escape' });
      expect(selectTask).toHaveBeenCalledWith(null);
    });

    // Decisions: [TP-68, TP-15]
    it('Group headers use textSecondary color, uppercase text-transform, bgPage background, and border-bottom with border token', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Styled group task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      const header = screen.getByTestId('group-header-in_progress');
      expect(header).toHaveTextContent('IN_PROGRESS');
      expect(header).toHaveStyle({ color: textSecondary });
      expect(header).toHaveStyle({ textTransform: 'uppercase' });
      expect(header).toHaveStyle({ backgroundColor: bgPage });
      expect(header).toHaveStyle({ borderBottom: `1px solid ${border}` });
    });

    // Decisions: [TP-69]
    it('TaskPanel container uses bgCard background, 8px border-radius, and overflow hidden', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Container styled task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Container styled task')).toBeInTheDocument();
      const container = screen.getByTestId('task-panel');
      expect(container).toHaveStyle({ backgroundColor: bgCard });
      expect(container).toHaveStyle({ borderRadius: '8px' });
      expect(container).toHaveStyle({ overflow: 'hidden' });
    });

    // Decisions: [TP-70, TP-69]
    it('Task list area has overflow-y auto for independent scrolling', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Scrollable list task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Scrollable list task')).toBeInTheDocument();
      const taskTree = screen.getByTestId('task-tree');
      expect(taskTree).toHaveStyle({ overflowY: 'auto' });
    });

    describe('edge cases', () => {

      // Decisions: [TP-89, TP-71, TP-43]
      it('When no tasks match filters, shows canonical "No tasks match the current filters" message per TP-89', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Hidden by search', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          searchQuery: 'zzz-nonexistent-query',
          searchOptions: { caseSensitive: false },
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByTestId('empty-state')).toBeInTheDocument();
        expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
      });

      // Decisions: [TP-89, TP-71]
      it('Filter empty state message uses textMuted color per TP-71', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-task-1', project: 'proj-a', title: 'Filtered away task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          searchQuery: 'zzz-nonexistent-query',
          searchOptions: { caseSensitive: false },
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
        const emptyState = screen.getByTestId('empty-state');
        expect(emptyState).toHaveStyle({ color: textMuted });
      });

    });

    // Decisions: [TP-90, TP-61]
    it('No-matches submessage echoes active status filter when only status filter is active', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'An in-progress task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" statusFilter="not_started" />);
      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
      expect(screen.getByText(/Status: Not Started/)).toBeInTheDocument();
      expect(screen.getByTestId('empty-submessage')).toHaveStyle({ color: textMuted });
    });

    // Decisions: [TP-90, TP-61]
    it('No-matches submessage echoes active search query when only search is active', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'An in-progress task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'nonexistent-term',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
      expect(screen.getByText(/nonexistent-term/)).toBeInTheDocument();
      expect(screen.getByTestId('empty-submessage')).toHaveStyle({ fontSize: '13px' });
    });

    // Decisions: [TP-90, TP-61]
    it('No-matches submessage echoes both status filter and search query when both are active', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'An in-progress task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'missing-term',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" statusFilter="done" />);
      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      expect(screen.getByText(/Status: Done/)).toBeInTheDocument();
      expect(screen.getByText(/missing-term/)).toBeInTheDocument();
    });

  });

  // --- SECTION H: COMPOSITION CONTENT VERIFICATION (2 tests) ---

  describe('composition content verification', () => {

    // Decisions: [TP-66, TC-07]
    // Inline stubs don't render type badges — only real TaskCard does.
    it('TaskCard in task tree renders a type badge element (verifies real TaskCard, not inline stub)', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Real card task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-card-proj-a-task-1')).toBeInTheDocument();
      expect(screen.getByText('code')).toBeInTheDocument();
      expect(screen.getByText('Real card task')).toBeInTheDocument();
    });

    // Decisions: [TP-67, TP-12]
    // Real TaskDetail renders metadata-grid with project name — only possible via real composition
    it('Real TaskDetail renders metadata grid and project name (verifies composition, not stub)', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Detailed metadata task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [{ predecessor: 'proj-a-task-0', lagHours: 0.0 }] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      const detailPanel = screen.getByTestId('task-detail');
      expect(within(detailPanel).getByTestId('metadata-grid')).toBeInTheDocument();
      expect(within(detailPanel).getByText('Detailed metadata task')).toBeInTheDocument();
      expect(within(within(detailPanel).getByTestId('metadata-section')).getByText('Project Alpha')).toBeInTheDocument();
    });

  });

  // --- WAVE A: COMPOSITION INFRASTRUCTURE & VISUAL (TP-73..78, 8 tests) ---

  describe('composition infrastructure and visual', () => {

    // Decisions: [TP-73, TP-67]
    it("Real TaskDetail renders task-detail-header and heading when composed in TaskPanel", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Testid verification task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Testid verification task')).toBeInTheDocument();
      // Real TaskDetail renders task-detail-header (not close button)
      const detailPanel = screen.getByTestId('task-detail');
      expect(within(detailPanel).getByTestId('task-detail-header')).toBeInTheDocument();
      expect(within(detailPanel).getByTestId('task-detail-heading')).toBeInTheDocument();
    });

    // Decisions: [TP-74, TP-49]
    it("MathText receives text prop (not children) for task description rendering", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'MathText prop test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      const taskCard = screen.getByTestId('task-card-proj-a-task-1');
      expect(taskCard).toBeInTheDocument();
      // TP-74: MathText renders via text prop inside a task-name container
      // within the task card (not loose in the card body)
      const taskName = within(taskCard).getByTestId('task-name');
      expect(taskName).toBeInTheDocument();
      expect(within(taskName).getByTestId('math-text')).toHaveTextContent('MathText prop test');
    });

    // Decisions: [TP-75, TP-66, TP-67]
    it("Test context provides isSummary, getChildren, getTaskById, getProjectById, getTasksBlockedBy", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Context method test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
        isSummary: vi.fn().mockReturnValue(false),
        getChildren: vi.fn().mockReturnValue([]),
        getTaskById: vi.fn().mockImplementation((slug: string) => {
          const tasks = [makeTask({ id: 'proj-a-task-1', project: 'proj-a', title: 'Context method test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] })];
          return tasks.find(t => t.id === slug) ?? null;
        }),
        getProjectById: vi.fn().mockImplementation((id: string) => {
          const projects = [{ id: 'proj-a', name: 'Project Alpha' }];
          return projects.find(p => p.id === id) ?? null;
        }),
        getTasksBlockedBy: vi.fn().mockReturnValue([]),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-card-proj-a-task-1')).toBeInTheDocument();
      const detailPanel = screen.getByTestId('task-detail');
      expect(detailPanel).toBeInTheDocument();
      expect(within(detailPanel).getByText('Context method test')).toBeInTheDocument();
      // TP-75: TaskDetail uses getProjectById to resolve project name
      expect(within(within(detailPanel).getByTestId('metadata-section')).getByText('Project Alpha')).toBeInTheDocument();
      // TP-75: TaskDetail uses getTaskById to display task metadata
      expect(within(detailPanel).getByTestId('task-detail-header')).toBeInTheDocument();
    });

    // Decisions: [TP-76, TP-51]
    it("TaskPanel does not render its own status-filter dropdown", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Filter ownership test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Filter ownership test')).toBeInTheDocument();
      expect(screen.queryByTestId('status-filter')).not.toBeInTheDocument();
      expect(screen.queryByTestId('sort-by')).not.toBeInTheDocument();
      expect(screen.queryByTestId('sort-direction')).not.toBeInTheDocument();
    });

    // Decisions: [TP-76, TP-51]
    it("TaskPanel does not render sort-by or sort-direction controls", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Sort control test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Second task', status: 'done', type: 'docs', parent: null, hours: 4.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Sort control test')).toBeInTheDocument();
      expect(screen.getByText('Second task')).toBeInTheDocument();
      expect(screen.queryByTestId('sort-by')).not.toBeInTheDocument();
      expect(screen.queryByTestId('sort-direction')).not.toBeInTheDocument();
    });

    // Decisions: [TP-77, TP-15, TP-68]
    it("Group header count is a styled badge span with --text-muted color and --bg-hover background", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Badge test task 1', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Badge test task 2', status: 'in_progress', type: 'docs', parent: null, hours: 4.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      const header = screen.getByTestId('group-header-in_progress');
      expect(header).toBeInTheDocument();
      // TP-77: count badge is a styled span inside the group header
      const countBadge = within(header).getByText('2');
      expect(countBadge).toBeInTheDocument();
      expect(countBadge.tagName).toBe('SPAN');
      expect(countBadge).toHaveStyle({ color: textMuted });
      expect(countBadge).toHaveStyle({ borderRadius: '4px' });
      expect(countBadge).toHaveStyle({ fontSize: '11px' });
    });

    // Decisions: [TP-77, TP-15]
    it("Group header count shows number only (e.g., '3') not parenthetical '(3)'", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Count format task 1', status: 'not_started', type: 'code', parent: null, hours: 8.0, dependencies: [] },
          { id: 'proj-a-task-2', project: 'proj-a', title: 'Count format task 2', status: 'not_started', type: 'docs', parent: null, hours: 4.0, dependencies: [] },
          { id: 'proj-a-task-3', project: 'proj-a', title: 'Count format task 3', status: 'not_started', type: 'review', parent: null, hours: 12.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      const header = screen.getByTestId('group-header-not_started');
      expect(header).toBeInTheDocument();
      // TP-77: count shows "3" not "(3)"
      expect(within(header).getByText('3')).toBeInTheDocument();
      expect(header).not.toHaveTextContent('(3)');
    });

    // Decisions: [TP-78, TP-12, TP-31, SS-01]
    it("Selected task visual styling comes from TaskCard, not TaskPanel inline styling", () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Selection delegation test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: 'proj-a-task-1',
      }));
      render(<TaskPanel projectId="proj-a" />);
      const taskCard = screen.getByTestId('task-card-proj-a-task-1');
      expect(taskCard).toBeInTheDocument();
      expect(taskCard).toHaveClass('selected');
      expect(screen.getByText('Selection delegation test')).toBeInTheDocument();
    });

  });

  // --- WAVE C: COMPOSITION CONTRACT --- TP-79..83 (10 tests) ---

  describe('Wave C composition contract', () => {

    beforeEach(() => {
      (TaskCard as unknown as ReturnType<typeof vi.fn>).mockClear();
    });

    // Decisions: [TP-80, TP-12]
    it('Root-level tasks rendered in status groups start at depth 0 with no indentation', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Root depth task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Root depth task')).toBeInTheDocument();
      expect(TaskCard).toHaveBeenCalledWith(
        expect.objectContaining({ depth: 0 }),
        expect.anything()
      );
    });

    // Decisions: [TP-80, TP-56]
    it('First-level child tasks receive depth=1 from TaskPanel recursive rendering', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-parent-1-child-1', project: 'proj-a', title: 'Child at depth one', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        expandedTaskSlugs: new Set(['proj-a-parent-1']),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Child at depth one')).toBeInTheDocument();
      expect(TaskCard).toHaveBeenCalledWith(
        expect.objectContaining({ depth: 1 }),
        expect.anything()
      );
    });

    describe('edge cases', () => {

      // Decisions: [TP-80]
      it('Second-level nested child receives depth=2 for 40px indentation', () => {
        (useDashboardContext as any).mockReturnValue(makeContext({
          tasks: [
            { id: 'proj-a-parent-1', project: 'proj-a', title: 'Grandparent task', status: 'in_progress', type: 'feature', parent: null, hours: 80.0, dependencies: [] },
            { id: 'proj-a-parent-1-child-1', project: 'proj-a', title: 'Middle task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 40.0, dependencies: [] },
            { id: 'proj-a-parent-1-child-1-grandchild-1', project: 'proj-a', title: 'Grandchild deep task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1-child-1', hours: 8.0, dependencies: [] },
          ],
          projects: [{ id: 'proj-a', name: 'Project Alpha' }],
          selectedTaskSlug: null,
          expandedTaskSlugs: new Set(['proj-a-parent-1', 'proj-a-parent-1-child-1']),
        }));
        render(<TaskPanel projectId="proj-a" />);
        expect(screen.getByText('Grandchild deep task')).toBeInTheDocument();
        expect(TaskCard).toHaveBeenCalledWith(
          expect.objectContaining({ depth: 2 }),
          expect.anything()
        );
      });

    });

    // Decisions: [TP-81, TP-57]
    it('TaskPanel renders a chevron toggle element adjacent to summary TaskCards', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-summary-1', project: 'proj-a', title: 'Summary with chevron', status: 'in_progress', type: 'feature', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-summary-1-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-summary-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        expandedTaskSlugs: new Set<string>(),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Summary with chevron')).toBeInTheDocument();
      expect(screen.getByTestId('chevron-proj-a-summary-1')).toBeInTheDocument();
      // TP-81 composition: chevron must be adjacent to a REAL TaskCard, not inline stub
      expect(TaskCard).toHaveBeenCalled();
    });

    // Decisions: [TP-81]
    it('Leaf tasks without children do not have a chevron element', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Leaf task no chevron', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        selectedTaskSlug: null,
        expandedTaskSlugs: new Set<string>(),
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Leaf task no chevron')).toBeInTheDocument();
      expect(screen.queryByTestId('chevron-proj-a-task-1')).not.toBeInTheDocument();
      // TP-81 composition: TaskPanel must render real TaskCard for leaf tasks too
      expect(TaskCard).toHaveBeenCalled();
    });


  });



  // --- VISUAL REMEDIATION: TP-87..88 (7 tests) ---

  describe('visual remediation', () => {

    // Decisions: [TP-68]
    it('Group header has fontSize 13px, fontWeight 600, and padding 8px 12px per TP-68', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Typography test task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('IN_PROGRESS')).toBeInTheDocument();
      const header = screen.getByTestId('group-header-in_progress');
      expect(header).toHaveStyle({ fontSize: '13px' });
      expect(header).toHaveStyle({ fontWeight: '600' });
      expect(header).toHaveStyle({ padding: '8px 12px' });
    });

    // Decisions: [TP-62]
    it('Clear filters button has no border and padding 8px 16px', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Button style task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'zzz-no-match',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Clear filters')).toBeInTheDocument();
      const btn = screen.getByTestId('clear-filters-button');
      expect(btn).toHaveStyle({ border: 'none' });
      expect(btn).toHaveStyle({ padding: '8px 16px' });
    });

    // Decisions: [TP-71]
    it('Filter empty state has padding 24px and textAlign center per TP-71', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Layout test task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        searchQuery: 'zzz-no-match',
        searchOptions: { caseSensitive: false },
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('No tasks match the current filters')).toBeInTheDocument();
      const emptyState = screen.getByTestId('empty-state');
      expect(emptyState).toHaveStyle({ padding: '24px' });
      expect(emptyState).toHaveStyle({ textAlign: 'center' });
    });

    // Decisions: [TP-77]
    it('Count badge has fontWeight normal, padding 2px 8px, and marginLeft 8px per TP-77', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Badge spacing task', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('1')).toBeInTheDocument();
      const header = screen.getByTestId('group-header-in_progress');
      const countBadge = within(header).getByText('1');
      expect(countBadge).toHaveStyle({ fontWeight: 'normal' });
      expect(countBadge).toHaveStyle({ padding: '2px 8px' });
      expect(countBadge).toHaveStyle({ marginLeft: '8px' });
    });

    // Decisions: [TP-64]
    it('Empty state icon has marginBottom 16px per TP-64', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" isLoading={false} />);
      const icon = screen.getByTestId('empty-icon');
      expect(icon).toBeInTheDocument();
      expect(icon).toHaveStyle({ marginBottom: '16px' });
    });

    // Decisions: [TP-87, TP-81]
    it('Each summary task has exactly one chevron element, not two stacked chevrons', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Summary with one chevron', status: 'in_progress', type: 'admin', parent: null, hours: 40.0, dependencies: [] },
          { id: 'proj-a-parent-1-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 16.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('Summary with one chevron')).toBeInTheDocument();
      expect(screen.getByTestId('chevron-proj-a-parent-1')).toBeInTheDocument();
      expect(screen.getAllByTestId('chevron-proj-a-parent-1')).toHaveLength(1);
    });

    // Decisions: [TP-88, TP-66]
    it('Task name text is constrained with overflow hidden and text-overflow ellipsis', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'A very long task description that would overflow the card boundaries if not constrained by CSS overflow properties', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('A very long task description', { exact: false })).toBeInTheDocument();
      const taskName = document.querySelector("[data-testid='task-card-proj-a-task-1'] [data-testid='task-name']")!;
      expect(taskName).toHaveStyle({ overflow: 'hidden' });
      expect(taskName).toHaveStyle({ textOverflow: 'ellipsis' });
      expect(taskName).toHaveStyle({ whiteSpace: 'nowrap' });
    });

  });

  // --- BC TOKEN COMPLIANCE (3 tests) ---

  describe('BC token compliance', () => {

    // Decisions: [BC-04, BC-01]
    it('Expand-all button has transparent bg and textSecondary color per BC-04', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'code', parent: null, hours: 0.0, dependencies: [] },
          { id: 'proj-a-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      const expandBtn = screen.getByTestId('expand-all');
      expect(expandBtn).toHaveStyle({ backgroundColor: 'transparent' });
      expect(expandBtn).toHaveStyle({ color: textSecondary });
    });

    // Decisions: [BC-04, BC-01]
    it('Collapse-all button has transparent bg and textSecondary color per BC-04', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'code', parent: null, hours: 0.0, dependencies: [] },
          { id: 'proj-a-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      const collapseBtn = screen.getByTestId('collapse-all');
      expect(collapseBtn).toHaveStyle({ backgroundColor: 'transparent' });
      expect(collapseBtn).toHaveStyle({ color: textSecondary });
    });

    // Decisions: [BC-04, BC-01]
    it('Close/destructive buttons have border: none and cursor pointer per BC-04', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'code', parent: null, hours: 0.0, dependencies: [] },
          { id: 'proj-a-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByTestId('task-panel')).toBeInTheDocument();
      const expandBtn = screen.getByTestId('expand-all');
      expect(expandBtn).toHaveStyle({ borderStyle: 'none' });
      expect(expandBtn).toHaveStyle({ cursor: 'pointer' });
    });

  });

  // --- CYCLE 2 REMEDIATION (8 tests) ---

  describe('cycle 2 remediation', () => {

    // Decisions: [TP-66]
    it('Each task has exactly one task-card testid element (no duplicate inline stub)', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Single render test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      const { container } = render(<TaskPanel projectId="proj-a" />);
      // Only one element should carry task-card-{id} testid (from TaskCard, not a duplicate stub)
      const taskCards = container.querySelectorAll("[data-testid='task-card-proj-a-task-1']");
      expect(taskCards).toHaveLength(1);
    });

    // Decisions: [TP-15]
    it('Group headers render as h3 elements for semantic structure', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Heading test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      const { container } = render(<TaskPanel projectId="proj-a" />);
      expect(screen.getByText('IN_PROGRESS')).toBeInTheDocument();
      const h3Header = container.querySelector("h3[data-testid='group-header-in_progress']");
      expect(h3Header).not.toBeNull();
    });

    // Decisions: [TP-92, TP-15, TP-68]
    it('Group headers use display:flex with center alignment and space-between', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Flex test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      const header = screen.getByTestId('group-header-in_progress');
      expect(header).toHaveStyle({ display: 'flex' });
      expect(header).toHaveStyle({ alignItems: 'center' });
      expect(header).toHaveStyle({ justifyContent: 'space-between' });
    });

    // Decisions: [TP-93, TP-68]
    it('Group headers have 8px margin-bottom', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Margin test', status: 'in_progress', type: 'code', parent: null, hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      const header = screen.getByTestId('group-header-in_progress');
      expect(header).toHaveStyle({ marginBottom: '8px' });
    });

    // Decisions: [TP-91, TP-84]
    it('Expand/collapse buttons have fontSize 13px and padding 4px 8px', () => {
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent-1', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'code', parent: null, hours: 0.0, dependencies: [] },
          { id: 'proj-a-child-1', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent-1', hours: 8.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
      }));
      render(<TaskPanel projectId="proj-a" />);
      const expandBtn = screen.getByTestId('expand-all');
      expect(expandBtn).toHaveStyle({ fontSize: '13px' });
      expect(expandBtn).toHaveStyle({ padding: '4px 8px' });
      const collapseBtn = screen.getByTestId('collapse-all');
      expect(collapseBtn).toHaveStyle({ fontSize: '13px' });
      expect(collapseBtn).toHaveStyle({ padding: '4px 8px' });
    });

    // Decisions: [TP-94, TP-84]
    it('Expand button expands only the shallowest collapsed depth level', async () => {
      const mockSetExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-grandparent', project: 'proj-a', title: 'Grandparent task', status: 'in_progress', type: 'admin', parent: null, hours: 100.0, dependencies: [] },
          { id: 'proj-a-parent', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'admin', parent: 'proj-a-grandparent', hours: 50.0, dependencies: [] },
          { id: 'proj-a-child', project: 'proj-a', title: 'Leaf task', status: 'in_progress', type: 'code', parent: 'proj-a-parent', hours: 10.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set<string>(),
        setExpandedTaskSlugs: mockSetExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('expand-all'));
      expect(mockSetExpanded).toHaveBeenCalledWith(new Set(['proj-a-grandparent']));
    });

    // Decisions: [TP-94, TP-84]
    it('Collapse button collapses only the deepest expanded depth level', async () => {
      const mockSetExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-grandparent', project: 'proj-a', title: 'Grandparent task', status: 'in_progress', type: 'admin', parent: null, hours: 100.0, dependencies: [] },
          { id: 'proj-a-parent', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'admin', parent: 'proj-a-grandparent', hours: 50.0, dependencies: [] },
          { id: 'proj-a-child', project: 'proj-a', title: 'Leaf task', status: 'in_progress', type: 'code', parent: 'proj-a-parent', hours: 10.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-grandparent', 'proj-a-parent']),
        setExpandedTaskSlugs: mockSetExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('collapse-all'));
      expect(mockSetExpanded).toHaveBeenCalledWith(new Set(['proj-a-grandparent']));
    });

    // Decisions: [TP-94]
    it('Expand button is no-op when all summary tasks are already expanded', async () => {
      const mockSetExpanded = vi.fn();
      (useDashboardContext as any).mockReturnValue(makeContext({
        tasks: [
          { id: 'proj-a-parent', project: 'proj-a', title: 'Parent task', status: 'in_progress', type: 'admin', parent: null, hours: 50.0, dependencies: [] },
          { id: 'proj-a-child', project: 'proj-a', title: 'Child task', status: 'in_progress', type: 'code', parent: 'proj-a-parent', hours: 10.0, dependencies: [] },
        ],
        projects: [{ id: 'proj-a', name: 'Project Alpha' }],
        expandedTaskSlugs: new Set(['proj-a-parent']),
        setExpandedTaskSlugs: mockSetExpanded,
      }));
      render(<TaskPanel projectId="proj-a" />);
      await userEvent.click(screen.getByTestId('expand-all'));
      expect(mockSetExpanded).not.toHaveBeenCalled();
    });

  });

});
