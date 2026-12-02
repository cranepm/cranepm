import { Fragment, useState } from 'react';
import { bgRowAlt, border, deadlineKindColors, textMuted, textPrimary, textSecondary } from '../tokens';
import { useDashboardContext, type Task } from '../context/DashboardContext';
import { useTodayTasks } from '../hooks/useTodayTasks';
import { useWidth } from '../hooks/useWidth';
import { dateInNY, formatDateTimeNY, formatLongDateNY } from '../utils/dateUtils';
import { deadlineLabel, hoursPast } from '../utils/deadline';
import { formatHour, hourSpan, hoursWithinDay } from '../utils/dayLayout';
import { WORK_CLASSES, WORK_CLASS_BORDER, workClassLabel, workClassOf, type WorkClass } from '../utils/workClass';
import DayTimeline, { lanesOf } from './DayTimeline';
import FoldPanel from './FoldPanel';
import MathText from './MathText';
import TaskIcons from './TaskIcons';
import { taskBorderColor, taskFill } from '../utils/taskEncoding';

/** The column widths, in pixels, at which an agenda shows more of each task. */
export const AGENDA_DETAIL_WIDTHS = { time: 280, project: 400, purpose: 540 } as const;

/** Today's hours a task works, from its first segment that day to its last. */
function hoursToday(task: Task, date: string): string {
  const spans = task.segments
    .map((s) => hoursWithinDay({ start: Date.parse(s.start), end: Date.parse(s.end) }, date))
    .filter((s): s is { from: number; to: number } => s !== null);
  if (spans.length === 0) return '';
  return `${formatHour(spans[0]!.from)} to ${formatHour(spans[spans.length - 1]!.to)}`;
}

interface AgendaProps {
  workClass: WorkClass;
  tasks: Task[];
  date: string;
  onSelect: (id: string) => void;
}

/** One class's tasks for the day, each showing more as the column widens. */
function Agenda({ workClass, tasks, date, onSelect }: AgendaProps) {
  const { humanName, getProjectById, selectedTaskSlug } = useDashboardContext();
  const [ref, width] = useWidth<HTMLDivElement>();
  return (
    <FoldPanel id={`agenda-${workClass}`} title={workClassLabel(workClass, humanName)} aside={tasks.length}>
      <div ref={ref} data-testid={`agenda-${workClass}`} data-width={Math.round(width)}>
        {tasks.length === 0 ? (
          <div style={{ color: textMuted, fontSize: '13px', padding: '8px 0' }}>Nothing today</div>
        ) : (
          <ol style={{ margin: 0, padding: 0, listStyle: 'none' }}>
            {tasks.map((task) => (
              <li
                key={task.id}
                data-testid="agenda-item"
                data-task-id={task.id}
                onClick={() => onSelect(task.id)}
                style={{
                  padding: '6px 8px',
                  marginTop: '6px',
                  borderRadius: '4px',
                  backgroundColor: bgRowAlt,
                  borderLeftWidth: '3px',
                  borderLeftStyle: WORK_CLASS_BORDER[workClass],
                  borderLeftColor: taskBorderColor(task, task.id === selectedTaskSlug, textSecondary),
                  cursor: 'pointer',
                  fontSize: '13px',
                }}
              >
                <div style={{ display: 'flex', gap: '8px', alignItems: 'baseline' }}>
                  <TaskIcons task={task} size={13} typeColor={taskFill(task)} ownerColor={textSecondary} />
                  <span style={{ flex: 1, color: textPrimary, minWidth: 0 }}><MathText>{task.title}</MathText></span>
                  {task.late && (
                    <span
                      data-testid="agenda-item-late"
                      data-deadline-kind={task.deadline?.kind}
                      style={{ color: task.deadline ? deadlineKindColors[task.deadline.kind] : textPrimary, fontSize: '12px' }}
                    >
                      late
                    </span>
                  )}
                  {width >= AGENDA_DETAIL_WIDTHS.time && (
                    <span data-testid="agenda-item-hours" style={{ color: textSecondary, whiteSpace: 'nowrap' }}>
                      {hoursToday(task, date)}
                    </span>
                  )}
                </div>
                {width >= AGENDA_DETAIL_WIDTHS.project && (
                  <div data-testid="agenda-item-project" style={{ color: textSecondary, fontSize: '12px' }}>
                    <MathText>{getProjectById(task.project)?.name ?? ''}</MathText>
                  </div>
                )}
                {width >= AGENDA_DETAIL_WIDTHS.purpose && (
                  <div data-testid="agenda-item-purpose" style={{ color: textMuted, fontSize: '12px' }}>
                    <MathText>{task.purpose}</MathText>
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}
      </div>
    </FoldPanel>
  );
}

/** The lists a count opens, in the order the counts read. */
type CountKind = 'late' | 'will-miss' | 'slipped';

const COUNT_LABELS: Record<CountKind, { count: string; title: string }> = {
  late: { count: 'late', title: 'Late tasks' },
  'will-miss': { count: 'will miss', title: 'Tasks that will miss their deadline' },
  slipped: { count: 'slipped', title: 'Slipped tasks' },
};

/**
 * What a list says of each task: a late task its deadline; a task that will miss its deadline the hours
 * its scheduled finish lands past it (the contract's lateHours, computed by the engine) and the deadline;
 * a slipped task its finish in the baseline and now.
 */
function countDetail(kind: CountKind, task: Task): string {
  if (kind === 'slipped') {
    return task.baselineFinish && task.finish ? `${formatDateTimeNY(task.baselineFinish)} → ${formatDateTimeNY(task.finish)}` : '';
  }
  if (!task.deadline) return '';
  const deadline = deadlineLabel(task.deadline);
  return kind === 'will-miss' ? `${hoursPast(task)} its ${deadline}` : deadline;
}

/** The deadline kinds a count splits into, in the order it names them. */
const DEADLINE_KINDS = ['hard', 'soft'] as const;

/** How many of a count's tasks have a hard deadline and how many a soft one, as ` · 1 hard 1 soft`. */
function KindSplit({ tasks }: { tasks: Task[] }) {
  const kinds = DEADLINE_KINDS.map((kind) => ({ kind, n: tasks.filter((t) => t.deadline?.kind === kind).length }))
    .filter(({ n }) => n > 0);
  if (kinds.length === 0) return null;
  return (
    <>
      {' '}
      <span data-testid="count-kind-separator" style={{ color: textMuted }}>·</span>
      {kinds.map(({ kind, n }) => (
        <Fragment key={kind}>
          {' '}
          <span data-testid={`count-kind-${kind}`} data-deadline-kind={kind} style={{ color: deadlineKindColors[kind] }}>
            {n} {kind}
          </span>
        </Fragment>
      ))}
    </>
  );
}

interface CountListProps {
  kind: CountKind;
  tasks: Task[];
  onSelect: (id: string) => void;
}

function CountList({ kind, tasks, onSelect }: CountListProps) {
  const { getProjectById } = useDashboardContext();
  return (
    <ul data-testid={`${kind}-list`} style={{ margin: '8px 0 0', padding: 0, listStyle: 'none', fontSize: '13px' }}>
      {tasks.length === 0 && <li style={{ color: textMuted }}>None</li>}
      {tasks.map((task) => (
        <li
          key={task.id}
          data-testid={`${kind}-item`}
          onClick={() => onSelect(task.id)}
          style={{ display: 'flex', gap: '12px', padding: '4px 0', cursor: 'pointer', borderBottom: `1px solid ${border}` }}
        >
          <TaskIcons task={task} size={13} typeColor={taskFill(task)} ownerColor={textSecondary} />
          <span style={{ flex: 1, color: textPrimary }}><MathText>{task.title}</MathText></span>
          <span style={{ color: textSecondary }}><MathText>{getProjectById(task.project)?.name ?? ''}</MathText></span>
          <span data-testid={`${kind}-item-detail`} className="tabular-figures" style={{ color: textSecondary, whiteSpace: 'nowrap' }}>
            {countDetail(kind, task)}
          </span>
        </li>
      ))}
    </ul>
  );
}

/**
 * Today: the human's day, in New York time. A timeline, one lane each for the human, attended agents
 * and unattended agents by hour, above three agendas; counts of late, will-miss and slipped tasks
 * open their lists, late and will-miss split by their deadlines' kinds. Which tasks work today, and in
 * what order, comes from the file's `today`; late and slipped from each task's flags, and will miss
 * from each task's lateHours above 0, the hours its scheduled finish lands past its deadline.
 */
export default function TodayView() {
  const { dataDate, humanName, tasks, fixedBlocks, baseline, selectTask, setActiveTab, selectedTaskSlug } = useDashboardContext();
  const todayTasks = useTodayTasks();
  const [openList, setOpenList] = useState<CountKind | null>(null);
  const date = dateInNY(dataDate);
  const lanes = lanesOf(todayTasks, fixedBlocks);
  const hours = hourSpan(
    WORK_CLASSES.flatMap((c) => lanes[c])
      .map((item) => hoursWithinDay(item, date))
      .filter((s): s is { from: number; to: number } => s !== null),
  );
  const late = tasks.filter((t) => t.kind === 'task' && t.late);
  const willMiss = tasks.filter((t) => t.kind === 'task' && (t.lateHours ?? 0) > 0);
  const slipped = tasks.filter((t) => t.kind === 'task' && t.slipped);
  const listed: Record<CountKind, Task[]> = { late, 'will-miss': willMiss, slipped };
  const select = (id: string) => {
    selectTask(id);
    setActiveTab('tasks');
  };
  // A count's number and word are neutral, since a count can mix hard and soft deadlines; after a muted
  // centred dot, late and will-miss split by deadline kind, each kind in its own colour. Slipped names no deadline.
  const countButton = (kind: CountKind, count: number) => (
    <button
      type="button"
      data-testid={`${kind}-count`}
      className="tabular-figures"
      aria-expanded={openList === kind}
      onClick={() => setOpenList((open) => (open === kind ? null : kind))}
      style={{
        background: 'transparent',
        borderWidth: '1px',
        borderStyle: 'solid',
        borderColor: openList === kind ? textPrimary : border,
        borderRadius: '4px',
        color: count > 0 ? textPrimary : textSecondary,
        padding: '4px 12px',
        fontSize: '13px',
        fontFamily: 'inherit',
        cursor: 'pointer',
      }}
    >
      {count} {COUNT_LABELS[kind].count}
      {kind !== 'slipped' && <KindSplit tasks={listed[kind]} />}
    </button>
  );

  return (
    <div data-testid="today-view" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        <div className="tabular-figures" style={{ fontSize: '16px', fontWeight: 600, color: textPrimary, marginRight: 'auto' }}>
          {formatLongDateNY(dataDate)}
          <span style={{ color: textSecondary, fontWeight: 400, fontSize: '13px', marginLeft: '8px' }}>
            as of {formatDateTimeNY(dataDate)}
          </span>
        </div>
        {countButton('late', late.length)}
        {countButton('will-miss', willMiss.length)}
        {countButton('slipped', slipped.length)}
        <span data-testid="baseline-name" style={{ color: textMuted, fontSize: '12px' }}>
          {baseline ? `against baseline “${baseline.name}”` : 'no baseline saved'}
        </span>
      </div>
      {openList !== null && (
        <FoldPanel id={`${openList}-list`} title={COUNT_LABELS[openList].title}>
          <CountList kind={openList} tasks={listed[openList]} onSelect={select} />
        </FoldPanel>
      )}
      <FoldPanel id="timeline" title="Timeline">
        <DayTimeline date={date} hours={hours} lanes={lanes} humanName={humanName} onSelectTask={select} selectedId={selectedTaskSlug} />
      </FoldPanel>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px' }}>
        {WORK_CLASSES.map((workClass) => (
          <Agenda
            key={workClass}
            workClass={workClass}
            tasks={todayTasks.filter((t) => workClassOf(t) === workClass)}
            date={date}
            onSelect={select}
          />
        ))}
      </div>
    </div>
  );
}
