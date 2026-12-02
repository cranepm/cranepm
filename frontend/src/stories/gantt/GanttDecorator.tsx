import { useEffect } from 'react';
import type { Decorator } from '@storybook/react-vite';
import { DashboardProvider, useDashboardContext, DEFAULT_FILTER_STATE } from '../../context/DashboardContext';
import type { Task, Project } from '../../context/DashboardContext';
import { GanttProvider, useGanttContext } from '../../components/gantt/GanttProvider';
import type { TooltipData } from '../../components/gantt/gantt-types';
import { bgPage } from '../../tokens';
import { makeTask, makeProject, makeDashboardData, DEFAULT_DATA_DATE } from '../../../tests/fixtures/factories';

// Story data is built from contract objects through the shared test factories.
// The data only sets up a visual state; a story is unconfirmed (tag 'unconfirmed')
// until it is reviewed.

function AutoSelect({ slug }: { slug: string }) {
  const { selectTask } = useDashboardContext();
  useEffect(() => { selectTask(slug); }, [slug, selectTask]);
  return null;
}

function AutoExpand({ slugs }: { slugs: string[] }) {
  const { setExpandedTaskSlugs } = useDashboardContext();
  const key = slugs.join(',');
  useEffect(() => { setExpandedTaskSlugs(new Set(key ? key.split(',') : [])); }, [key, setExpandedTaskSlugs]);
  return null;
}

/** Shows a tooltip on mount, so tooltip stories render the real GanttTooltip. */
export function ShowTooltip({ data }: { data: TooltipData }) {
  const { showTooltip } = useGanttContext();
  useEffect(() => { showTooltip(data); }, [data, showTooltip]);
  return null;
}

/** Syncs show toggles into DashboardContext for GanttChart stories that read from context. */
function ShowConfigurator({ showSlack, showCriticalPath }: { showSlack?: boolean; showCriticalPath?: boolean }) {
  const { setFilterState } = useDashboardContext();
  useEffect(() => {
    if (showSlack === undefined && showCriticalPath === undefined) return;
    const show = { ...DEFAULT_FILTER_STATE.show };
    if (showSlack !== undefined) show.slack = showSlack;
    if (showCriticalPath !== undefined) show.criticalPath = showCriticalPath;
    setFilterState({ ...DEFAULT_FILTER_STATE, show });
  }, [showSlack, showCriticalPath, setFilterState]);
  return null;
}

// --- Sample data: two projects around the data date, Monday 16 November 2026 ---
// Instants are UTC; 14:00Z to 22:00Z is 09:00 to 17:00 in New York.

const SAMPLE_PROJECTS: Project[] = [
  makeProject({
    id: 'alpha',
    name: 'Project Alpha',
    goal: 'Ship the analysis pipeline the paper depends on.',
    category: 'research',
    start: '2026-11-09T14:00:00Z',
    finish: '2026-12-04T22:00:00Z',
    percentComplete: 38,
  }),
  makeProject({
    id: 'beta',
    name: 'Project Beta',
    goal: 'Keep the build and test service ready for the release.',
    category: 'software',
    start: '2026-11-16T14:00:00Z',
    finish: '2026-11-24T22:00:00Z',
    percentComplete: 0,
  }),
];

const SAMPLE_TASKS: Task[] = [
  makeTask({
    id: 'alpha-1', project: 'alpha', title: 'Design system architecture',
    purpose: 'Fix the structure the pipeline is built on.',
    status: 'done', type: 'analysis', hours: 40,
    start: '2026-11-09T14:00:00Z', finish: '2026-11-13T22:00:00Z', lateFinish: null,
    percentComplete: 100,
  }),
  makeTask({
    id: 'alpha-2', project: 'alpha', title: 'Implement data pipeline',
    purpose: 'Produce the data the figures need.',
    status: 'in_progress', type: 'code', owner: 'agents', hours: 72, remainingHours: 40,
    dependencies: [{ predecessor: 'alpha-1', lagHours: 0 }],
    start: '2026-11-16T14:00:00Z', finish: '2026-11-27T22:00:00Z', lateFinish: '2026-11-27T22:00:00Z',
    critical: true, percentComplete: 45,
  }),
  makeTask({
    id: 'alpha-3', project: 'alpha', title: 'Write API documentation',
    purpose: 'Let the co-authors run the pipeline.',
    type: 'documentation', owner: 'agents', hours: 16,
    dependencies: [{ predecessor: 'alpha-2', lagHours: 2 }],
    start: '2026-11-30T16:00:00Z', finish: '2026-12-01T22:00:00Z', lateFinish: '2026-12-04T22:00:00Z',
  }),
  makeTask({
    id: 'alpha-4', project: 'alpha', title: 'Alpha release',
    purpose: 'Mark the pipeline ready for the paper.',
    type: 'code', hours: 0, milestone: true,
    deadline: { at: '2026-12-04T22:00:00Z', kind: 'hard' },
    dependencies: [{ predecessor: 'alpha-2', lagHours: 0 }, { predecessor: 'alpha-3', lagHours: 0 }],
    start: '2026-12-04T22:00:00Z', finish: '2026-12-04T22:00:00Z', lateFinish: '2026-12-04T22:00:00Z',
    critical: true,
  }),
  makeTask({
    id: 'alpha-5', project: 'alpha', title: 'User management',
    purpose: 'Give collaborators their own access.',
    status: 'in_progress', type: 'code', hours: 88,
    start: '2026-11-09T14:00:00Z', finish: '2026-11-24T22:00:00Z', lateFinish: '2026-11-27T22:00:00Z',
    percentComplete: 55,
  }),
  makeTask({
    id: 'alpha-6', project: 'alpha', parent: 'alpha-5', title: 'Auth flow implementation',
    purpose: 'Sign collaborators in.',
    status: 'done', type: 'code', hours: 40,
    start: '2026-11-09T14:00:00Z', finish: '2026-11-13T22:00:00Z', lateFinish: null,
    percentComplete: 100,
  }),
  makeTask({
    id: 'alpha-7', project: 'alpha', parent: 'alpha-5', title: 'Role-based access control',
    purpose: 'Limit what each collaborator can change.',
    status: 'in_progress', type: 'code', hours: 48, remainingHours: 40,
    dependencies: [{ predecessor: 'alpha-6', lagHours: 0 }],
    start: '2026-11-16T14:00:00Z', finish: '2026-11-24T22:00:00Z', lateFinish: '2026-11-27T22:00:00Z',
    percentComplete: 17,
  }),
  makeTask({
    id: 'beta-1', project: 'beta', title: 'Set up CI/CD pipeline',
    purpose: 'Run the tests on every commit.',
    type: 'code', hours: 32,
    dependencies: [{ predecessor: 'alpha-1', lagHours: 0 }],
    start: '2026-11-16T14:00:00Z', finish: '2026-11-19T22:00:00Z', lateFinish: '2026-11-24T22:00:00Z',
  }),
  makeTask({
    id: 'beta-2', project: 'beta', title: 'Load test the service',
    purpose: 'Show the service holds the release traffic.',
    type: 'analysis', owner: 'agents', hours: 24,
    deadline: { at: '2026-11-23T22:00:00Z', kind: 'soft' },
    dependencies: [{ predecessor: 'beta-1', lagHours: 0 }],
    start: '2026-11-20T14:00:00Z', finish: '2026-11-24T22:00:00Z', lateFinish: '2026-11-23T22:00:00Z',
    bindingDeadline: 'beta-2',
    critical: true,
  }),
];

export interface GanttDecoratorOptions {
  selectedTaskSlug?: string;
  tasks?: Task[];
  projects?: Project[];
  dataDate?: string;
  /** Row slugs expanded on load; defaults to every project, so tasks show under their project rows. */
  expanded?: string[];
  zoomLevel?: string;
  showCriticalPath?: boolean;
  showSlack?: boolean;
  /** A tooltip to show on load (renders the real GanttTooltip). */
  tooltip?: TooltipData;
  /** A fixed frame height in px, so the chart scrolls inside it; by default the frame grows with the chart. */
  height?: number;
}

/**
 * Storybook decorator: DashboardProvider + GanttProvider around the story.
 * GanttChart stories create their own GanttProvider; sub-component stories
 * (TaskRow, GanttHeader, ArrowLayer, GanttTooltip) use this one.
 */
export function GanttDecorator(options: GanttDecoratorOptions = {}): Decorator {
  const {
    selectedTaskSlug,
    tasks = SAMPLE_TASKS,
    projects = SAMPLE_PROJECTS,
    dataDate = DEFAULT_DATA_DATE,
    expanded = projects.map(p => p.id),
    zoomLevel,
    showCriticalPath,
    showSlack,
    tooltip,
    height,
  } = options;

  return (Story) => {
    const dashboardData = makeDashboardData({ dataDate, tasks, projects });

    return (
      <DashboardProvider data={dashboardData} initialZoomLevel={zoomLevel}>
        <ShowConfigurator showSlack={showSlack} showCriticalPath={showCriticalPath} />
        <AutoExpand slugs={expanded} />
        <GanttProvider
          zoomLevel={zoomLevel}
          showCriticalPath={showCriticalPath}
          showSlack={showSlack}
        >
          {selectedTaskSlug && <AutoSelect slug={selectedTaskSlug} />}
          {tooltip && <ShowTooltip data={tooltip} />}
          <div style={{ backgroundColor: bgPage, padding: '16px', minHeight: '120px', minWidth: '600px', overflow: 'auto', position: 'relative', height }}>
            <Story />
          </div>
        </GanttProvider>
      </DashboardProvider>
    );
  };
}

/** A sample task by slug (throws when absent, so a story cannot silently lose its state). */
export function sampleTask(slug: string): Task {
  const task = SAMPLE_TASKS.find(t => t.id === slug);
  if (!task) throw new Error(`no sample task ${slug}`);
  return task;
}

export { SAMPLE_TASKS, SAMPLE_PROJECTS };
