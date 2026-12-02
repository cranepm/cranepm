import React from 'react';
import { useGanttContext } from './GanttProvider';
import { useDashboardContext, type Task } from '../../context/DashboardContext';
import OwnerIcon from '../OwnerIcon';
import TypeIcon from '../TypeIcon';
import MathText from '../MathText';
import type {
  TooltipData,
  TaskTooltipData,
  MilestoneTooltipData,
  SummaryTooltipData,
  SlackTooltipData,
  OverrunTooltipData,
  LagTooltipData,
  ArrowTooltipData,
  TodayTooltipData,
  ProjectTooltipData,
} from './gantt-types';
import {
  bgDeep,
  border,
  textPrimary,
  textSecondary,
  textMuted,
  criticalPath,
  selection,
  done,
  inProgress,
  notStarted,
  cancelled,
  statusColors,
  deadlineKindColors,
  milestoneGlyph,
} from '../../tokens';
import { formatShortDateNY, formatDateTimeNY } from '../../utils/dateUtils';
import { bindingDeadlineTask } from '../../utils/gantt-utils';
import { percentLabel } from '../../utils/percent';

const NO_TASK = (): Task | null => null;

function formatHours(hours: number): string {
  return `${hours} h`;
}

/** Positive, zero or negative total float, read from the contract's instants. */
function floatSign(task: Task): number {
  if (!task.finish || !task.lateFinish) return 0;
  return Math.sign(Date.parse(task.lateFinish) - Date.parse(task.finish));
}

interface TooltipTitleProps {
  text: string;
  color?: string;
}

function TooltipTitle({ text, color = textPrimary }: TooltipTitleProps) {
  return (
    <div data-testid="tooltip-title" style={{ color }}>
      <MathText>{text}</MathText>
    </div>
  );
}

function getStatusIconStyle(status: string, isCritical: boolean): React.CSSProperties {
  const base: React.CSSProperties = {
    width: '10px',
    height: '10px',
    display: 'inline-block',
    flexShrink: 0,
  };

  const ringShadow = isCritical ? `0 0 0 2px ${criticalPath}` : undefined;

  switch (status) {
    case 'in_progress':
      return { ...base, background: inProgress, borderRadius: '50%', boxShadow: ringShadow };
    case 'done':
      return { ...base, background: done, borderRadius: '50%', boxShadow: ringShadow };
    case 'not_started':
      return {
        ...base,
        background: 'transparent',
        borderRadius: '50%',
        boxShadow: isCritical
          ? `inset 0 0 0 2px ${notStarted}, 0 0 0 2px ${criticalPath}`
          : `inset 0 0 0 2px ${notStarted}`,
      };
    case 'cancelled':
      return {
        ...base,
        background: 'transparent',
        borderRadius: '50%',
        opacity: 0.5,
        boxShadow: isCritical
          ? `inset 0 0 0 2px ${cancelled}, 0 0 0 2px ${criticalPath}`
          : `inset 0 0 0 2px ${cancelled}`,
      };
    default:
      return { ...base, background: textSecondary, borderRadius: '50%', boxShadow: ringShadow };
  }
}

function ProjectName({ name }: { name?: string }) {
  if (!name) return null;
  return (
    <div data-testid="tooltip-project-name" style={{ fontSize: '11px', color: textMuted, marginTop: '-2px', marginBottom: '2px' }}>
      <MathText>{name}</MathText>
    </div>
  );
}

function Purpose({ task }: { task: Task }) {
  if (!task.purpose) return null;
  return (
    <div data-testid="tooltip-purpose" style={{ fontSize: '11px', color: textSecondary, marginBottom: '4px' }}>
      <MathText>{task.purpose}</MathText>
    </div>
  );
}

function OwnerRow({ task }: { task: Task }) {
  if (task.owner === null) return null;  // a group occupies no role
  return (
    <div data-testid="tooltip-owner" style={{ display: 'flex', marginTop: '2px' }}>
      <OwnerIcon task={task} size={12} color={textMuted} />
    </div>
  );
}

/**
 * The float line: the late finish, and for negative float the deadline that binds it,
 * the task's own or a later task's, named with its date and kind.
 */
function FloatLine({ task }: { task: Task }) {
  const { findTask } = useGanttContext();
  if (!task.lateFinish) return null;
  const sign = floatSign(task);
  const binding = bindingDeadlineTask(task, findTask ?? NO_TASK);
  const kindText = binding?.deadline
    ? <>Late for <MathText>{binding.title}</MathText>{` (${binding.id}): ${formatDateTimeNY(binding.deadline.at)}, ${binding.deadline.kind}`}</>
    : 'Late for a deadline not shown';
  return (
    <div data-testid="tooltip-float" style={{ fontSize: '11px', color: textMuted, marginTop: '2px' }}>
      <span data-testid="tooltip-late-finish">Late finish {formatDateTimeNY(task.lateFinish)}</span>
      {sign < 0 && (
        <div
          data-testid="tooltip-overrun"
          style={{ color: binding?.deadline ? deadlineKindColors[binding.deadline.kind] : textSecondary }}
        >
          {kindText}
        </div>
      )}
    </div>
  );
}

function DateRange({ task }: { task: Task }) {
  if (!task.start || !task.finish) return null;
  return (
    <div data-testid="tooltip-date-range" className="tabular-figures" style={{ fontSize: '11px', color: textMuted, marginTop: '2px' }}>
      {task.milestone
        ? formatShortDateNY(task.finish)
        : `${formatShortDateNY(task.start)} – ${formatShortDateNY(task.finish)}`}
    </div>
  );
}

function TaskTooltipContent({ data, projectName }: { data: TaskTooltipData; projectName?: string }) {
  const task = data.task;
  const showProgress = task.status === 'in_progress';

  return (
    <>
      <div data-testid="tooltip-title" style={{ color: textPrimary }}>
        <span style={{ display: 'inline-flex', verticalAlign: 'middle', marginRight: '4px' }}>
          <TypeIcon domain="task" type={task.type} size={14} color={textSecondary} />
        </span>
        <MathText>{task.title}</MathText>
      </div>
      <ProjectName name={projectName} />
      <Purpose task={task} />
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: textSecondary }}>
        <span
          data-testid="tooltip-status-icon"
          data-status={task.status}
          {...(task.critical ? { 'data-critical-path': 'true' } : {})}
          style={getStatusIconStyle(task.status, task.critical)}
        />
        <span data-testid="tooltip-hours" className="tabular-figures">{formatHours(task.hours)}</span>
        {showProgress && (
          <>
            <span style={{ color: textMuted }}>·</span>
            <span data-testid="tooltip-progress">{percentLabel(task.percentComplete)}</span>
          </>
        )}
      </div>
      <DateRange task={task} />
      <FloatLine task={task} />
      <OwnerRow task={task} />
    </>
  );
}

function MilestoneTooltipContent({ data, projectName }: { data: MilestoneTooltipData; projectName?: string }) {
  const task = data.task;

  return (
    <>
      <div data-testid="tooltip-title" style={{ color: textPrimary }}>
        <span style={{ display: 'inline-flex', verticalAlign: 'middle', marginRight: '4px' }}>
          <TypeIcon domain="task" type={task.type} size={14} color={textSecondary} />
        </span>
        <span data-mark="milestone">{milestoneGlyph}</span>{' '}<MathText>{task.title}</MathText>
      </div>
      <ProjectName name={projectName} />
      <Purpose task={task} />
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: textSecondary }}>
        <span
          data-testid="tooltip-status-icon"
          data-status={task.status}
          {...(task.critical ? { 'data-critical-path': 'true' } : {})}
          style={getStatusIconStyle(task.status, task.critical)}
        />
      </div>
      <DateRange task={task} />
      <FloatLine task={task} />
      <OwnerRow task={task} />
    </>
  );
}

const STATUS_COUNT_ORDER: Array<{ key: string; label: string }> = [
  { key: 'in_progress', label: 'in progress' },
  { key: 'not_started', label: 'not started' },
  { key: 'done', label: 'done' },
  { key: 'cancelled', label: 'cancelled' },
];

function getIndicatorStyle(status: string): React.CSSProperties {
  const base: React.CSSProperties = { width: '6px', height: '6px', display: 'inline-block', flexShrink: 0 };
  switch (status) {
    case 'not_started':
      return { ...base, background: notStarted, borderRadius: '50%', opacity: 0.5 };
    case 'done':
      return { ...base, background: done, borderRadius: '50%' };
    case 'cancelled':
      return { ...base, background: cancelled, borderRadius: '50%', opacity: 0.5 };
    case 'in_progress':
      return { ...base, background: inProgress, borderRadius: '50%' };
    default:
      return { ...base, background: textSecondary, borderRadius: '50%' };
  }
}

/** "1 task", "2 tasks". */
function taskCountLabel(n: number): string {
  return `${n} ${n === 1 ? 'task' : 'tasks'}`;
}

// A summary's children are counted from the data file (every child, done and cancelled
// ones included), not from the rows the Gantt shows, so the count does not change with
// the status filter.
function SummaryTooltipContent({ data, dataTasks, projectName }: { data: SummaryTooltipData; dataTasks: Task[]; projectName?: string }) {
  const task = data.task;
  const children = dataTasks.filter(t => t.parent === task.id);

  const counts: Record<string, number> = {};
  for (const child of children) {
    counts[child.status] = (counts[child.status] ?? 0) + 1;
  }

  return (
    <>
      <div data-testid="tooltip-title" style={{ color: textPrimary }}>
        <span style={{ display: 'inline-flex', verticalAlign: 'middle', marginRight: '4px' }}>
          <TypeIcon domain="task" type={task.type} size={14} color={textSecondary} />
        </span>
        <MathText>{task.title}</MathText>
      </div>
      <ProjectName name={projectName} />
      {children.length > 0 && (
        <>
          <div data-testid="tooltip-task-count" style={{ fontSize: '11px', color: textSecondary, marginBottom: '4px' }}>
            {taskCountLabel(children.length)}
          </div>
          <div data-testid="tooltip-status-counts" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2px 12px', fontSize: '11px', color: textSecondary }}>
            {STATUS_COUNT_ORDER.filter(s => (counts[s.key] ?? 0) > 0).map(s => (
              <span key={s.key} data-testid={`status-count-${s.key}`} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={getIndicatorStyle(s.key)} />
                <span>{counts[s.key]} {s.label}</span>
              </span>
            ))}
          </div>
        </>
      )}
      <DateRange task={task} />
      <FloatLine task={task} />
    </>
  );
}

function SlackTooltipContent({ data }: { data: SlackTooltipData }) {
  return (
    <>
      <TooltipTitle text={data.task.title} />
      <FloatLine task={data.task} />
    </>
  );
}

function OverrunTooltipContent({ data }: { data: OverrunTooltipData }) {
  return (
    <>
      <TooltipTitle text={data.task.title} />
      <FloatLine task={data.task} />
    </>
  );
}

function LagTooltipContent({ data }: { data: LagTooltipData }) {
  return (
    <>
      <div>Lag: {data.lagHours} h</div>
      {data.afterTask && <div>{data.afterTask}</div>}
      {data.beforeTask && <div>{data.beforeTask}</div>}
    </>
  );
}

function ArrowTooltipContent({ data }: { data: ArrowTooltipData }) {
  const lagDisplay = data.lagHours === 0 ? '(no lag)' : `+${data.lagHours} h`;

  return (
    <>
      {data.fromTask && <div>{data.fromTask}</div>}
      {data.toTask && <div>{data.toTask}</div>}
      <div>{lagDisplay}</div>
    </>
  );
}

function TodayTooltipContent({ data }: { data: TodayTooltipData }) {
  return (
    <>
      <TooltipTitle text="Today" color={selection} />
      <div>{data.dayOfWeek}</div>
      <div>{data.date}</div>
    </>
  );
}

function ProjectTooltipContent({ data }: { data: ProjectTooltipData }) {
  const project = data.project;
  const breakdown = data.statusBreakdown;

  return (
    <>
      <TooltipTitle text={project.name} />
      {data.dateRange && <div>{data.dateRange}</div>}
      {data.taskCount != null && <div>{taskCountLabel(data.taskCount)}</div>}
      {breakdown.done != null && (
        <div data-testid="status-line-done" style={{ color: statusColors.done }}>
          {breakdown.done} done
        </div>
      )}
      {breakdown.in_progress != null && (
        <div data-testid="status-line-in-progress" style={{ color: statusColors.in_progress }}>
          {breakdown.in_progress} in progress
        </div>
      )}
      {breakdown.not_started != null && (
        <div data-testid="status-line-not-started" style={{ color: statusColors.not_started }}>
          {breakdown.not_started} not started
        </div>
      )}
      {data.showCriticalPath && data.criticalPathPercent != null && (
        <div>{percentLabel(data.criticalPathPercent)} on critical path</div>
      )}
    </>
  );
}

function renderContent(data: TooltipData, dataTasks: Task[], projectMap: Map<string, string>): React.JSX.Element | null {
  const projectName = (data.type === 'task' || data.type === 'milestone' || data.type === 'summary')
    ? projectMap.get(data.task.project)
    : undefined;
  switch (data.type) {
    case 'task':
      return <TaskTooltipContent data={data} projectName={projectName} />;
    case 'milestone':
      return <MilestoneTooltipContent data={data} projectName={projectName} />;
    case 'summary':
      return <SummaryTooltipContent data={data} dataTasks={dataTasks} projectName={projectName} />;
    case 'slack':
      return <SlackTooltipContent data={data} />;
    case 'overrun':
      return <OverrunTooltipContent data={data} />;
    case 'lag':
      return <LagTooltipContent data={data} />;
    case 'arrow':
      return <ArrowTooltipContent data={data} />;
    case 'today':
      return <TodayTooltipContent data={data} />;
    case 'project':
      return <ProjectTooltipContent data={data} />;
    default:
      return null;
  }
}

const TOP_THRESHOLD = 80;

function getPlacement(data: TooltipData): 'above' | 'below' {
  // eslint-disable-next-line @typescript-eslint/no-unnecessary-condition -- runtime safety: data always exists but guard against edge cases
  const position = data?.position;
  if (position && position.y < TOP_THRESHOLD) {
    return 'below';
  }
  return 'above';
}

export default function GanttTooltip(): React.JSX.Element | null {
  const { tooltipVisible, tooltipData } = useGanttContext();
  const { projects, tasks: dataTasks } = useDashboardContext();
  const projectMap = React.useMemo(
    () => new Map(projects.map(p => [p.id, p.name])),
    [projects],
  );

  if (!tooltipVisible || !tooltipData) {
    return null;
  }

  const data = tooltipData;

  const placement = getPlacement(data);
  const pos = data.position;
  const OFFSET = 12;

  return (
    <div
      data-testid="gantt-tooltip"
      data-placement={placement}
      className="tooltip-fade-in"
      style={{
        position: 'fixed',
        left: pos ? `${pos.x + OFFSET}px` : undefined,
        top: pos
          ? placement === 'above'
            ? `${pos.y - OFFSET}px`
            : `${pos.y + OFFSET}px`
          : undefined,
        transform: placement === 'above' ? 'translateY(-100%)' : undefined,
        zIndex: 300,
        pointerEvents: 'none',
        backgroundColor: bgDeep,
        borderColor: border,
        borderWidth: '1px',
        borderStyle: 'solid',
        borderRadius: '6px',
        padding: '8px 12px',
        maxWidth: '280px',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)',
      }}
    >
      {renderContent(data, dataTasks, projectMap)}
      <div data-testid="tooltip-pointer" />
    </div>
  );
}
