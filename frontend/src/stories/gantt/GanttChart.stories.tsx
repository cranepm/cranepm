import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, userEvent, within } from 'storybook/test';
import { arrowNonCritical, criticalPath, selection } from '../../tokens';
import { expectColour } from '../play-helpers';
import GanttChart from '../../components/GanttChart';
import { GanttDecorator, SAMPLE_TASKS, SAMPLE_PROJECTS } from './GanttDecorator';
import type { DashboardData, Task, Project } from '../../context/DashboardContext';
import { makeTask, makeProject } from '../../../tests/fixtures/factories';
import minimal from '../../../../contract/fixtures/minimal.json';

const meta = {
  title: 'Gantt/GanttChart',
  component: GanttChart,
  parameters: { layout: 'padded' },
  // A story tagged `confirmed` runs in the test suite, and its play function asserts its state.
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof GanttChart>;

export default meta;
type Story = StoryObj<typeof meta>;

// The contract fixture: two projects, fourteen tasks, a dependency across them (s45tvwmk → vzqq7f7r).
const FIXTURE = minimal as DashboardData;

// --- Lag tasks: a finish-to-start dependency with 16 h of lag ---
// The predecessor is in progress, not done: done tasks are hidden by default, and an
// arrow from a hidden task attaches to its project row with no lag box, which would hide
// the state these stories show.

const LAG_PROJECTS: Project[] = [
  makeProject({ id: 'lag', name: 'Lag demo', start: '2026-11-12T14:00:00Z', finish: '2026-11-27T22:00:00Z' }),
];

const LAG_TASKS: Task[] = [
  makeTask({
    id: 'lag-1', project: 'lag', title: 'Backend API implementation',
    status: 'in_progress', hours: 40, remainingHours: 8, percentComplete: 80,
    start: '2026-11-12T14:00:00Z', finish: '2026-11-16T22:00:00Z', lateFinish: '2026-11-20T22:00:00Z',
  }),
  makeTask({
    id: 'lag-2', project: 'lag', title: 'Frontend integration (waits for API)',
    hours: 32, dependencies: [{ predecessor: 'lag-1', lagHours: 16 }],
    start: '2026-11-19T14:00:00Z', finish: '2026-11-24T22:00:00Z', lateFinish: '2026-11-27T22:00:00Z',
  }),
];

const CRITICAL_LAG_TASKS: Task[] = [
  makeTask({
    id: 'lag-1', project: 'lag', title: 'Backend API implementation',
    status: 'in_progress', hours: 40, remainingHours: 16, critical: true, percentComplete: 60,
    start: '2026-11-12T14:00:00Z', finish: '2026-11-17T22:00:00Z', lateFinish: '2026-11-17T22:00:00Z',
  }),
  makeTask({
    id: 'lag-2', project: 'lag', title: 'Frontend integration (waits for API)',
    hours: 32, critical: true, dependencies: [{ predecessor: 'lag-1', lagHours: 16 }],
    start: '2026-11-20T14:00:00Z', finish: '2026-11-25T22:00:00Z', lateFinish: '2026-11-25T22:00:00Z',
  }),
];

// --- Cancelled tasks: present in the data, absent from the Gantt ---

const CANCELLED_TASKS: Task[] = [
  makeTask({
    id: 'beta-3', project: 'beta', title: 'Write the old deployment runbook',
    status: 'cancelled', type: 'documentation', hours: 8,
    start: null, finish: null, lateFinish: null,
  }),
  makeTask({
    id: 'beta-4', project: 'beta', title: 'Migrate the legacy jobs',
    status: 'cancelled', hours: 40, dependencies: [{ predecessor: 'beta-3', lagHours: 0 }],
    start: null, finish: null, lateFinish: null,
  }),
];

/** Full chart: project rows with their tasks, header, legend, today marker at the data date, grid. */
export const WithTaskRows: Story = {
  decorators: [
    GanttDecorator({ zoomLevel: 'week', showCriticalPath: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('task-row-alpha')).toBeInTheDocument();
    await expect(canvas.getByTestId('task-row-beta')).toBeInTheDocument();
    await expect(canvas.getByTestId('gantt-taskbar-alpha-2')).toBeInTheDocument();
    await expect(canvas.getByTestId('today-marker')).toBeInTheDocument();
    await expect(canvas.getByTestId('gantt-header-primary')).toBeInTheDocument();
  },
};

/** Empty state: no tasks, no projects. Header, legend toggle and grid still render. */
export const EmptyState: Story = {
  decorators: [
    GanttDecorator({ tasks: [], projects: [], zoomLevel: 'month' }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.queryAllByTestId(/^task-row-/)).toHaveLength(0);
    await expect(canvas.getByTestId('gantt-header-primary')).toBeInTheDocument();
    await expect(canvas.getByTestId('legend-toggle')).toBeInTheDocument();
  },
};

/** The legend opened by its toggle. */
export const LegendToggle: Story = {
  decorators: [
    GanttDecorator({ zoomLevel: 'week', showCriticalPath: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await userEvent.click(canvas.getByTestId('legend-toggle'));
    await expect(canvas.getByTestId('legend-row-1')).toBeInTheDocument();
    await expect(canvas.getByTestId('legend-swatch-critical')).toBeInTheDocument();
  },
};

/** A summary task selected: its dependency chain highlighted, unconnected tasks dimmed. */
export const SummaryCollapse: Story = {
  decorators: [
    GanttDecorator({ zoomLevel: 'week', showCriticalPath: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const summary = canvas.getByTestId('gantt-taskbar-alpha-5');
    await userEvent.click(summary);
    await expect(summary).toHaveAttribute('data-selected', 'true');
    // Tasks outside the selected chain are dimmed.
    const dimmed = canvas.getAllByTestId(/^gantt-taskbar-[a-z]+-\d+$/).filter(b => (b as HTMLElement).style.opacity !== '' && Number((b as HTMLElement).style.opacity) < 1);
    await expect(dimmed.length).toBeGreaterThan(0);
    await expect((summary as HTMLElement).style.opacity).toBe('1');
  },
};

/** The today marker at the file's data date (Monday 16 November 2026). */
export const GridWithTodayMarker: Story = {
  decorators: [
    GanttDecorator({ zoomLevel: 'week', showCriticalPath: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    // The marker sits at the data date, Monday 16 November 09:00 New York, where alpha-2 starts.
    const marker = canvas.getByTestId('today-marker').getBoundingClientRect();
    const bar = canvas.getByTestId('gantt-taskbar-alpha-2').getBoundingClientRect();
    await expect(Math.abs(marker.left - bar.left)).toBeLessThan(2);
    await expect(canvas.getAllByTestId('gantt-grid-line').length).toBeGreaterThan(0);
  },
};

/** A finish-to-start lag drawn as a hatched gap after the predecessor, labelled in hours. */
export const LagGap: Story = {
  decorators: [
    GanttDecorator({ tasks: LAG_TASKS, projects: LAG_PROJECTS, zoomLevel: 'week' }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    // The lag box sits between the predecessor's finish and the successor's start, labelled in hours.
    const gap = canvas.getByTestId('lag-gap-lag-1->lag-2').getBoundingClientRect();
    const pred = canvas.getByTestId('gantt-taskbar-lag-1').getBoundingClientRect();
    const succ = canvas.getByTestId('gantt-taskbar-lag-2').getBoundingClientRect();
    await expect(Math.abs(gap.left - pred.right)).toBeLessThan(2);
    await expect(gap.right).toBeLessThanOrEqual(succ.left + 2);
    await expect(canvas.getByTestId('lag-label-lag-1->lag-2')).toHaveTextContent('+16h');
    await expect(arrow(canvasElement, 'lag-1->lag-2')).toBeTruthy();
  },
};

/** The lag gap and the slack bar together; they render independently. */
export const LagAndSlackCoexist: Story = {
  decorators: [
    GanttDecorator({ tasks: LAG_TASKS, projects: LAG_PROJECTS, zoomLevel: 'week', showSlack: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('lag-label-lag-1->lag-2')).toHaveTextContent('+16h');
    await expect(canvas.getByTestId('lag-gap-lag-1->lag-2')).toBeInTheDocument();
    // lag-2 finishes before its late finish, so its slack bar shows beside the lag box.
    await expect(canvas.getByTestId('gantt-slack-lag-2')).toBeInTheDocument();
  },
};

/** A critical chain with lag: the lag gap keeps the non-critical colour. */
export const CriticalPathWithLag: Story = {
  decorators: [
    GanttDecorator({ tasks: CRITICAL_LAG_TASKS, projects: LAG_PROJECTS, zoomLevel: 'week', showCriticalPath: true }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(arrow(canvasElement, 'lag-1->lag-2'), 'stroke', criticalPath);
    await expect(canvas.getByTestId('lag-label-lag-1->lag-2')).toHaveTextContent('+16h');
    await expectColour(canvas.getByTestId('lag-gap-lag-1->lag-2'), 'border-top-color', arrowNonCritical);
  },
};

/** Slack toggle off: no slack bars; lag gaps stay visible. */
export const SlackToggleOff: Story = {
  decorators: [
    GanttDecorator({ tasks: LAG_TASKS, projects: LAG_PROJECTS, zoomLevel: 'week', showSlack: false }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.queryByTestId('gantt-slack-lag-2')).toBeNull();
    await expect(canvas.queryByTestId('gantt-slack-lag-1')).toBeNull();
    await expect(canvas.getByTestId('lag-label-lag-1->lag-2')).toHaveTextContent('+16h');
  },
};

/** Cancelled tasks are in the data but not in the Gantt: no row, bar or arrow. */
export const WithCancelledTasks: Story = {
  decorators: [
    GanttDecorator({
      tasks: [...SAMPLE_TASKS, ...CANCELLED_TASKS],
      projects: SAMPLE_PROJECTS,
      zoomLevel: 'week',
    }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('task-row-alpha-2')).toBeInTheDocument();
    await expect(canvas.queryByTestId('task-row-beta-3')).toBeNull();
    await expect(canvas.queryByTestId('task-row-beta-4')).toBeNull();
    await expect(canvas.queryByTestId('arrow-beta-3->beta-4')).toBeNull();
  },
};

/**
 * The contract fixture: s45tvwmk (Write draft) feeds vzqq7f7r (Make slides) in the other project,
 * drawn dashed as a cross-project arrow. s45tvwmk is critical only through vzqq7f7r; qm4gpp99 shows a slack bar; f84kdjss shows the soft-deadline overrun band.
 */
export const CrossProjectFloat: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  decorators: [
    GanttDecorator({
      tasks: FIXTURE.tasks,
      projects: FIXTURE.projects,
      dataDate: FIXTURE.dataDate,
      expanded: ['xbsm4k8p', '0ga8bnxh', 'ta3jcmwy', 'hnc9x8q1'],
      zoomLevel: 'week',
      showCriticalPath: true,
      showSlack: true,
    }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const cross = arrow(canvasElement, 's45tvwmk->vzqq7f7r');
    await expect(cross).toHaveAttribute('stroke-dasharray', '6,4');
    await expectColour(cross, 'stroke', criticalPath);
    await expect(canvas.getByTestId('gantt-slack-qm4gpp99')).toBeInTheDocument();
    await expect(canvas.getByTestId('gantt-overrun-f84kdjss')).toHaveAttribute('data-deadline-kind', 'soft');
    // kvksfbxw starts two hours after j8x8j1cf finishes on the same day, so it sits to the right.
    const fx3 = canvas.getByTestId('gantt-taskbar-j8x8j1cf').getBoundingClientRect();
    const fx4 = canvas.getByTestId('gantt-taskbar-kvksfbxw').getBoundingClientRect();
    await expect(fx4.left).toBeGreaterThan(fx3.right);
  },
};

/**
 * Arrows into a collapsed row attach to its nearest visible ancestor. The fixture with
 * "Fixture paper" collapsed: s45tvwmk → vzqq7f7r starts at the fx project row, still dashed as
 * cross-project, and arrows inside fx are hidden with it.
 */
export const CollapsedProjectArrows: Story = {
  tags: ['!confirmed', 'unconfirmed'],
  decorators: [
    GanttDecorator({
      tasks: FIXTURE.tasks,
      projects: FIXTURE.projects,
      dataDate: FIXTURE.dataDate,
      expanded: ['ta3jcmwy'],
      zoomLevel: 'week',
      showCriticalPath: true,
      showSlack: true,
    }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.queryByTestId('task-row-s45tvwmk')).toBeNull();
    const promoted = arrow(canvasElement, '0ga8bnxh->vzqq7f7r');
    await expect(promoted).toHaveAttribute('data-promoted', 'true');
    await expect(promoted).toHaveAttribute('stroke-dasharray', '6,4');
  },
};

// --- Arrows in context: the arrow states in a full chart, bars and arrows ---

// --- Play helpers ---

/** The arrow group drawn from one visible row to another, by its id `<source>-><target>`. */
function arrow(canvasElement: HTMLElement, id: string): Element {
  return within(canvasElement).getByTestId(`arrow-${id}`);
}

/** The last segment into the target is horizontal and at least the head (8 px) plus the gap (3 px). */
async function expectTailClearsHead(el: Element): Promise<void> {
  const d = el.querySelector('path')?.getAttribute('d') ?? '';
  const points = [...d.matchAll(/[ML]([\d.-]+),([\d.-]+)/g)].map(m => ({ x: Number(m[1]), y: Number(m[2]) }));
  const last = points[points.length - 1]!;
  const before = points[points.length - 2]!;
  await expect(last.y).toBe(before.y);
  await expect(last.x - before.x).toBeGreaterThanOrEqual(11);
}

// A task over whole November 2026 days (09:00 to 17:00 New York), for arrow layouts.
function dayTask(
  id: string,
  project: string,
  title: string,
  firstDay: number,
  lastDay: number,
  overrides: Partial<Task> = {},
): Task {
  const day = (d: number) => String(d).padStart(2, '0');
  return makeTask({
    id,
    project,
    title,
    start: `2026-11-${day(firstDay)}T14:00:00Z`,
    finish: `2026-11-${day(lastDay)}T22:00:00Z`,
    lateFinish: `2026-11-${day(lastDay)}T22:00:00Z`,
    percentComplete: 50,
    ...overrides,
  });
}

const dep = (predecessor: string) => [{ predecessor, lagHours: 0 }];

const ARROW_PROJECTS: Project[] = [
  makeProject({ id: 'a', name: 'Group A' }),
  makeProject({ id: 'b', name: 'Group B' }),
  makeProject({ id: 'c', name: 'Group C' }),
];

const PLAIN_TASKS: Task[] = [
  dayTask('a-1', 'a', 'Draft the outline', 2, 4),
  dayTask('a-2', 'a', 'Write the section', 5, 11, { dependencies: dep('a-1') }),
  dayTask('a-3', 'a', 'Revise the section', 12, 13, { dependencies: dep('a-2') }),
];

/** Plain finish-to-start arrows inside one project: from each bar's right edge to the next bar's left edge. */
export const ArrowsPlain: Story = {
  decorators: [GanttDecorator({ tasks: PLAIN_TASKS, projects: [ARROW_PROJECTS[0]!], zoomLevel: 'week' })],
  play: async ({ canvasElement }) => {
    for (const id of ['a-1->a-2', 'a-2->a-3']) {
      const el = arrow(canvasElement, id);
      await expectColour(el, 'stroke', arrowNonCritical);
      await expect(el.hasAttribute('stroke-dasharray')).toBe(false);
      await expectTailClearsHead(el);
    }
  },
};

/** Arrows between two critical tasks take the critical colour; the others stay grey. */
export const ArrowsCritical: Story = {
  decorators: [
    GanttDecorator({
      tasks: PLAIN_TASKS.map(t => (t.id === 'a-3' ? t : { ...t, critical: true })),
      projects: [ARROW_PROJECTS[0]!],
      zoomLevel: 'week',
      showCriticalPath: true,
    }),
  ],
  play: async ({ canvasElement }) => {
    const critical = arrow(canvasElement, 'a-1->a-2');
    await expectColour(critical, 'stroke', criticalPath);
    await expectTailClearsHead(critical);
    const plain = arrow(canvasElement, 'a-2->a-3');
    await expectColour(plain, 'stroke', arrowNonCritical);
    await expectTailClearsHead(plain);
  },
};

/**
 * Selection with two disconnected groups. Group A (a-2 selected): a-1 → a-2 critical and
 * selected, a-2 → a-3 and a-2 → a-4 selected, a-2 → c-1 cross-project selected (dashed).
 * Group B unselected: b-1 → b-2 critical, b-1 → b-3 and b-2 → b-4 grey, b-2 → c-2
 * cross-project grey dashed.
 */
const SELECTED_TASKS: Task[] = [
  dayTask('a-1', 'a', 'Group A: start', 2, 6, { critical: true }),
  dayTask('a-2', 'a', 'Group A: hub', 9, 13, { critical: true, dependencies: dep('a-1') }),
  dayTask('a-3', 'a', 'Group A: task 1', 16, 17, { dependencies: dep('a-2') }),
  dayTask('a-4', 'a', 'Group A: task 2', 16, 20, { dependencies: dep('a-2') }),
  dayTask('b-1', 'b', 'Group B: start', 2, 6, { critical: true }),
  dayTask('b-2', 'b', 'Group B: critical', 9, 13, { critical: true, dependencies: dep('b-1') }),
  dayTask('b-3', 'b', 'Group B: non-crit 1', 9, 10, { dependencies: dep('b-1') }),
  dayTask('b-4', 'b', 'Group B: non-crit 2', 16, 18, { dependencies: dep('b-2') }),
  dayTask('c-1', 'c', 'Group C: external 1', 16, 19, { dependencies: dep('a-2') }),
  dayTask('c-2', 'c', 'Group C: external 2', 16, 20, { dependencies: dep('b-2') }),
];

export const ArrowsSelected: Story = {
  decorators: [
    GanttDecorator({
      showCriticalPath: true,
      selectedTaskSlug: 'a-2',
      tasks: SELECTED_TASKS,
      projects: ARROW_PROJECTS,
      zoomLevel: 'week',
    }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    // Selected and critical: the dual-colour dash (base critical, overlay selection).
    await expect(canvas.getByTestId('arrow-base-a-1->a-2')).toBeInTheDocument();
    await expect(canvas.getByTestId('arrow-overlay-a-1->a-2')).toBeInTheDocument();
    await expectColour(arrow(canvasElement, 'a-2->a-3'), 'stroke', selection);
    const crossSelected = arrow(canvasElement, 'a-2->c-1');
    await expectColour(crossSelected, 'stroke', selection);
    await expect(crossSelected).toHaveAttribute('stroke-dasharray', '6,4');
    await expectColour(arrow(canvasElement, 'b-1->b-2'), 'stroke', criticalPath);
    await expectColour(arrow(canvasElement, 'b-1->b-3'), 'stroke', arrowNonCritical);
    const crossPlain = arrow(canvasElement, 'b-2->c-2');
    await expectColour(crossPlain, 'stroke', arrowNonCritical);
    await expect(crossPlain).toHaveAttribute('stroke-dasharray', '6,4');
  },
};

/** A dependency between projects is drawn dashed: c-1 depends on a-2 in another project. */
export const ArrowsCrossProject: Story = {
  decorators: [
    GanttDecorator({
      tasks: [
        dayTask('a-2', 'a', 'Group A: hub', 9, 13),
        dayTask('c-1', 'c', 'Group C: external', 16, 19, { dependencies: dep('a-2') }),
      ],
      projects: [ARROW_PROJECTS[0]!, ARROW_PROJECTS[2]!],
      zoomLevel: 'week',
    }),
  ],
  play: async ({ canvasElement }) => {
    const el = arrow(canvasElement, 'a-2->c-1');
    await expect(el).toHaveAttribute('stroke-dasharray', '6,4');
    await expectColour(el, 'stroke', arrowNonCritical);
  },
};

/** Arrows into and out of a milestone (the `milestone` flag) meet the diamond's vertices. */
const MILESTONE_TASKS: Task[] = [
  dayTask('m-1', 'a', 'Source task 1', 2, 6, { critical: true }),
  dayTask('m-2', 'a', 'Source task 2', 2, 5),
  makeTask({
    id: 'm-3', project: 'a', title: 'Release milestone', hours: 0, milestone: true, critical: true,
    dependencies: [{ predecessor: 'm-1', lagHours: 0 }, { predecessor: 'm-2', lagHours: 0 }],
    start: '2026-11-06T22:00:00Z', finish: '2026-11-06T22:00:00Z', lateFinish: '2026-11-06T22:00:00Z',
  }),
  dayTask('m-4', 'a', 'Post-milestone task', 9, 11, { dependencies: dep('m-3') }),
];

export const ArrowsMilestoneTarget: Story = {
  decorators: [GanttDecorator({ tasks: MILESTONE_TASKS, projects: [ARROW_PROJECTS[0]!], zoomLevel: 'week', showCriticalPath: true })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('gantt-milestone-m-3')).toBeInTheDocument();
    await expect(arrow(canvasElement, 'm-1->m-3')).toHaveAttribute('data-target-type', 'milestone');
    await expect(arrow(canvasElement, 'm-2->m-3')).toHaveAttribute('data-target-type', 'milestone');
    await expect(arrow(canvasElement, 'm-3->m-4')).not.toHaveAttribute('data-target-type');
  },
};

/**
 * Done tasks are hidden by default, and an arrow from a hidden done task attaches to its
 * nearest visible ancestor: here b-1 (done) feeds a-2, so the arrow starts at Group B's project row,
 * dashed as cross-project.
 */
export const ArrowsHiddenDonePredecessor: Story = {
  decorators: [
    GanttDecorator({
      tasks: [
        dayTask('b-1', 'b', 'Group B: done groundwork', 2, 6, { status: 'done', percentComplete: 100, lateFinish: null }),
        dayTask('b-2', 'b', 'Group B: follow-up', 9, 11, { dependencies: dep('b-1') }),
        dayTask('a-2', 'a', 'Group A: builds on the groundwork', 9, 13, { dependencies: dep('b-1') }),
      ],
      projects: [ARROW_PROJECTS[0]!, ARROW_PROJECTS[1]!],
      zoomLevel: 'week',
    }),
  ],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.queryByTestId('task-row-b-1')).toBeNull();
    const fromRow = arrow(canvasElement, 'b->a-2');
    await expect(fromRow).toHaveAttribute('data-promoted', 'true');
    await expect(fromRow).toHaveAttribute('stroke-dasharray', '6,4');
  },
};

/** At year zoom the chart draws no arrows (the bars are too short for them to read). */
export const ArrowsHiddenAtYearZoom: Story = {
  decorators: [GanttDecorator({ tasks: SELECTED_TASKS, projects: ARROW_PROJECTS, zoomLevel: 'year' })],
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('task-row-a-2')).toBeInTheDocument();
    await expect(canvas.queryAllByTestId(/^arrow-[abc]-\d/)).toHaveLength(0);
  },
};
