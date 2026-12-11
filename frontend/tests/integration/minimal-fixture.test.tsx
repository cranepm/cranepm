// F4: the real views render contract/fixtures/minimal.json as the file gives it.
// The fixture is imported from contract/, its one home. Each fact is checked by an
// assertion function that runs on the fixture, and on a copy with that fact changed,
// where it must fail (the planted error that shows the check can catch it).
//
// Covered elsewhere on the same fixture and the same views (tests/assembly/gantt-chart.test.tsx,
// "Contract fixture in the Gantt"): milestones e3vnz0s7 and yqkddq13 drawn as diamonds; f84kdjss's overrun
// band for its soft deadline; kvksfbxw's bar placed from 16 November; jn5w539n (cancelled) absent from the
// Gantt with no arrow through it.

import { useEffect } from 'react';
import { render, screen, fireEvent, cleanup, within } from '@testing-library/react';
import {
  DashboardProvider,
  DEFAULT_FILTER_STATE,
  useDashboardContext,
  type DashboardData,
} from '../../src/context/DashboardContext';
import DashboardShell from '../../src/components/DashboardShell';
import minimal from '../../../contract/fixtures/minimal.json';
import { zoomPxPerDay } from '../../src/utils/gantt-utils';

const FIXTURE = minimal as DashboardData;

// contract/fixtures/README.md: the critical tasks.
const CRITICAL = ['hnc9x8q1', 'j8x8j1cf', 'kvksfbxw', 's45tvwmk', 'f84kdjss', '24z3375t', 'vzqq7f7r', 'z4h6m1d6', 'yqkddq13'];

/** Shows slack and done tasks, and expands the root, both projects under it and the summary hnc9x8q1. */
function Configure() {
  const { setFilterState, setExpandedTaskSlugs } = useDashboardContext();
  useEffect(() => {
    setFilterState({
      ...DEFAULT_FILTER_STATE,
      show: { ...DEFAULT_FILTER_STATE.show, slack: true, criticalPath: true },
      status: { ...DEFAULT_FILTER_STATE.status, done: true },
    });
    setExpandedTaskSlugs(new Set(['xbsm4k8p', '0ga8bnxh', 'ta3jcmwy', 'hnc9x8q1']));
  }, [setFilterState, setExpandedTaskSlugs]);
  return null;
}

function renderShell(data: DashboardData) {
  render(
    <DashboardProvider data={data} initialZoomLevel="week">
      <Configure />
      <DashboardShell />
    </DashboardProvider>,
  );
}

function openTab(tabId: string) {
  const tab = document.querySelector(`[data-tab="${tabId}"]`);
  if (!tab) throw new Error(`no tab ${tabId}`);
  fireEvent.click(tab);
}

function variant(change: (d: DashboardData) => void): DashboardData {
  const copy = structuredClone(FIXTURE);
  change(copy);
  return copy;
}

function task(d: DashboardData, slug: string) {
  const t = d.tasks.find((x) => x.id === slug);
  if (!t) throw new Error(`no task ${slug}`);
  return t;
}

// --- Assertions, each run on the fixture and on its plant ---

function assertCriticalSet() {
  openTab('gantt');
  for (const t of FIXTURE.tasks) {
    if (t.milestone || t.status === 'cancelled' || t.status === 'done') continue;
    const bar = screen.getByTestId(`gantt-taskbar-${t.id}`);
    if (CRITICAL.includes(t.id)) expect(bar).toHaveAttribute('data-critical', 'true');
    else expect(bar).not.toHaveAttribute('data-critical');
  }
}

function assertSlackFx9() {
  openTab('gantt');
  // Week zoom places instants in New York time (R17): qm4gpp99 finishes 16 November
  // 10:00, late finish 19 November 11:00, so 3 days and 1 hour.
  expect(Number(screen.getByTestId('gantt-slack-qm4gpp99').getAttribute('width'))).toBeCloseTo(zoomPxPerDay('week', 0, '2026-11-16') * (3 + 1 / 24), 6);
}

function assertCrossProjectArrow() {
  openTab('gantt');
  expect(screen.getByTestId('arrow-s45tvwmk->vzqq7f7r')).toHaveAttribute('stroke-dasharray', '6,4');
}

// Today's agendas read the file's `today` in its order, each class's tasks in its own agenda
// (contract/fixtures/README.md, Segments and today).
function assertTodayListsToday() {
  openTab('today');
  const agenda = (workClass: string) =>
    within(screen.getByTestId(`agenda-${workClass}`)).queryAllByTestId('agenda-item').map((el) => el.textContent);
  expect([agenda('human'), agenda('unattended')]).toEqual([
    [expect.stringContaining('Draft talk outline'), expect.stringContaining('Review analysis')],
    [expect.stringContaining('Run analysis'), expect.stringContaining('Order poster tube'),
      expect.stringContaining('Collect conference dates')],
  ]);
}

function assertCardDatesFx4() {
  openTab('tasks');
  expect(screen.getByTestId('task-card-date-range-kvksfbxw')).toHaveTextContent('Nov 16 – Nov 17');
}

// Purpose on the task card and in the Gantt tooltip; goal on the project card.
function assertPurposeOnTaskCards() {
  openTab('tasks');
  for (const slug of ['kvksfbxw', 'wv0fmx0q']) {
    expect(screen.getByTestId(`task-card-purpose-${slug}`)).toHaveTextContent(task(FIXTURE, slug).purpose!);
  }
}

// The tooltip opens after its 300 ms hover delay (useGanttTooltip.ts).
async function assertPurposeInTaskTooltip() {
  openTab('gantt');
  fireEvent.mouseEnter(screen.getByTestId('gantt-taskbar-kvksfbxw'));
  expect(await screen.findByTestId('tooltip-purpose')).toHaveTextContent(task(FIXTURE, 'kvksfbxw').purpose!);
}

async function assertPurposeInMilestoneTooltip() {
  openTab('gantt');
  fireEvent.mouseEnter(screen.getByTestId('gantt-milestone-e3vnz0s7'));
  expect(await screen.findByTestId('tooltip-purpose')).toHaveTextContent(task(FIXTURE, 'e3vnz0s7').purpose!);
}

function assertGoalOnProjectCards() {
  openTab('projects');
  for (const p of FIXTURE.projects) {
    expect(within(screen.getByTestId(`project-card-${p.id}`)).getByTestId('project-goal')).toHaveTextContent(p.goal!);
  }
}

const CASES: Array<{
  name: string;
  check: () => void | Promise<void>;
  plantName: string;
  plant: DashboardData;
}> = [
  {
    name: 'critical styling on exactly the critical tasks',
    check: assertCriticalSet,
    plantName: 's45tvwmk critical false',
    plant: variant((d) => { task(d, 's45tvwmk').critical = false; }),
  },
  {
    name: 'qm4gpp99\'s slack bar spans 16 November 10:00 to 19 November 11:00',
    check: assertSlackFx9,
    plantName: 'qm4gpp99 lateFinish moved a day earlier',
    plant: variant((d) => { task(d, 'qm4gpp99').lateFinish = '2026-11-18T22:00:00Z'; }),
  },
  {
    name: 'the cross-project arrow s45tvwmk → vzqq7f7r is drawn dashed',
    check: assertCrossProjectArrow,
    plantName: 'vzqq7f7r\'s dependency on s45tvwmk removed',
    plant: variant((d) => {
      const t = task(d, 'vzqq7f7r');
      t.dependencies = t.dependencies.filter((dep) => dep.predecessor !== 's45tvwmk');
    }),
  },
  {
    name: 'Today\'s agendas list the file\'s today in its order',
    check: assertTodayListsToday,
    plantName: 'today holding qm4gpp99 alone',
    plant: variant((d) => { d.today = ['qm4gpp99']; }),
  },
  {
    name: 'kvksfbxw\'s task card shows 16 to 17 November (New York)',
    check: assertCardDatesFx4,
    plantName: 'kvksfbxw finish moved to 18 November',
    plant: variant((d) => { task(d, 'kvksfbxw').finish = '2026-11-18T20:00:00Z'; }),
  },
  {
    name: 'task purpose on the task cards',
    check: assertPurposeOnTaskCards,
    plantName: 'kvksfbxw purpose changed',
    plant: variant((d) => { task(d, 'kvksfbxw').purpose = 'Another purpose.'; }),
  },
  {
    name: 'task purpose in the Gantt task tooltip',
    check: assertPurposeInTaskTooltip,
    plantName: 'kvksfbxw purpose changed',
    plant: variant((d) => { task(d, 'kvksfbxw').purpose = 'Another purpose.'; }),
  },
  {
    name: 'task purpose in the Gantt milestone tooltip',
    check: assertPurposeInMilestoneTooltip,
    plantName: 'e3vnz0s7 purpose changed',
    plant: variant((d) => { task(d, 'e3vnz0s7').purpose = 'Another purpose.'; }),
  },
  {
    name: 'project goal on the project cards',
    check: assertGoalOnProjectCards,
    plantName: 'fx goal changed',
    plant: variant((d) => {
      const p = d.projects.find((x) => x.id === '0ga8bnxh');
      if (!p) throw new Error('no project fx');
      p.goal = 'Another goal.';
    }),
  },
];

describe('F4: the views render contract/fixtures/minimal.json', () => {
  for (const c of CASES) {
    it(c.name, async () => {
      renderShell(FIXTURE);
      await c.check();
    });

    it(`fails on the plant: ${c.plantName}`, async () => {
      renderShell(c.plant);
      await expect(Promise.resolve().then(() => c.check())).rejects.toThrow();
      cleanup();
    });
  }
});
