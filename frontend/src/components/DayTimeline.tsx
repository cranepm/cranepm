import {
  bgDeep,
  border,
  gridMinor,
  textMuted,
  textSecondary,
} from '../tokens';
import type { FixedBlock, Task } from '../context/DashboardContext';
import { WORK_CLASSES, WORK_CLASS_BORDER, workClassLabel, workClassOf, type WorkClass } from '../utils/workClass';
import { formatHour, hoursWithinDay, packRows, type Interval } from '../utils/dayLayout';
import MathText from './MathText';
import TaskIcons from './TaskIcons';
import { taskBorderColor, taskFill, textOn } from '../utils/taskEncoding';

/** One thing drawn on a lane: a task's working interval or a fixed block. */
export interface LaneItem extends Interval {
  key: string;
  title: string;
  /** The task it belongs to; absent for a fixed block. */
  task?: Task;
}

export type Lanes = Record<WorkClass, LaneItem[]>;

/**
 * The items of the three lanes: each task's segments on its class's lane, and each fixed block on
 * the lanes of the role whose availability it removes, the agents' blocks on both agent lanes.
 */
export function lanesOf(tasks: readonly Task[], blocks: readonly FixedBlock[]): Lanes {
  const lanes: Lanes = { human: [], attended: [], unattended: [] };
  for (const task of tasks) {
    const workClass = workClassOf(task);
    if (workClass === null) continue;
    task.segments.forEach((segment, i) => {
      lanes[workClass].push({
        key: `${task.id}-${i}`,
        title: task.title,
        start: Date.parse(segment.start),
        end: Date.parse(segment.end),
        task,
      });
    });
  }
  blocks.forEach((block, i) => {
    const item = { key: `block-${i}`, title: block.title, start: Date.parse(block.start), end: Date.parse(block.end) };
    if (block.resource === 'human') {
      lanes.human.push(item);
    } else {
      lanes.attended.push(item);
      lanes.unattended.push(item);
    }
  });
  return lanes;
}

const LABEL_WIDTH = 150;
const ROW_HEIGHT = 22;

export interface DayTimelineProps {
  /** The day drawn, yyyy-MM-dd in the display zone. */
  date: string;
  /** The hours of the day the track spans, from its midnight. */
  hours: [number, number];
  lanes: Lanes;
  humanName: string;
  /** A heading over the lane labels, such as the day's name in the calendar view. */
  dayLabel?: string;
  showHourAxis?: boolean;
  onSelectTask?: (id: string) => void;
  /** The selected task, whose border shows the selection's colour. */
  selectedId?: string | null;
}

/** One day as three lanes by hour: the human's, attended agents' and unattended agents' work. */
export default function DayTimeline({
  date,
  hours,
  lanes,
  humanName,
  dayLabel,
  showHourAxis = true,
  onSelectTask,
  selectedId = null,
}: DayTimelineProps) {
  const [from, to] = hours;
  const span = to - from;
  const ticks = Array.from({ length: span + 1 }, (_, i) => from + i);
  const left = (hour: number) => `${((hour - from) / span) * 100}%`;

  return (
    <div data-testid="day-timeline" data-date={date} style={{ fontSize: '12px' }}>
      {showHourAxis && (
        <div style={{ display: 'flex', height: '18px' }}>
          <div style={{ width: LABEL_WIDTH, flexShrink: 0, color: textSecondary, fontWeight: 600 }}>{dayLabel}</div>
          <div style={{ position: 'relative', flex: 1 }}>
            {ticks.map((h) => (
              <span
                key={h}
                className="tabular-figures"
                style={{
                  position: 'absolute',
                  left: left(h),
                  transform: 'translateX(-50%)',
                  color: textMuted,
                  fontSize: '11px',
                }}
              >
                {formatHour(h).slice(0, 2)}
              </span>
            ))}
          </div>
        </div>
      )}
      {WORK_CLASSES.map((workClass) => {
        const shown = lanes[workClass]
          .map((item) => ({ item, within: hoursWithinDay(item, date) }))
          .filter((x): x is { item: LaneItem; within: { from: number; to: number } } => x.within !== null);
        const { rows, count } = packRows(shown.map((x) => ({ start: x.item.start, end: x.item.end })));
        return (
          <div
            key={workClass}
            data-testid={`lane-${workClass}`}
            style={{ display: 'flex', borderTopColor: gridMinor, borderTopWidth: '1px', borderTopStyle: 'solid' }}
          >
            <div
              style={{
                width: LABEL_WIDTH,
                flexShrink: 0,
                color: textSecondary,
                padding: '3px 8px 3px 0',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {!showHourAxis && dayLabel ? `${dayLabel} · ` : ''}
              {workClassLabel(workClass, humanName)}
            </div>
            <div style={{ position: 'relative', flex: 1, height: count * ROW_HEIGHT + 4, backgroundColor: bgDeep }}>
              {ticks.map((h) => (
                <div
                  key={h}
                  aria-hidden
                  style={{ position: 'absolute', left: left(h), top: 0, bottom: 0, width: '1px', backgroundColor: gridMinor }}
                />
              ))}
              {shown.map(({ item, within }, i) => {
                const task = item.task;
                const isBlock = task === undefined;
                const startHour = Math.max(within.from, from);
                const endHour = Math.min(within.to, to);
                if (endHour <= startHour) return null;
                return (
                  <div
                    key={item.key}
                    data-testid={isBlock ? 'timeline-block' : 'timeline-segment'}
                    data-task-id={task?.id}
                    data-work-class={isBlock ? 'block' : workClass}
                    title={`${item.title}, ${formatHour(within.from)} to ${formatHour(within.to)}`}
                    onClick={task && onSelectTask ? () => onSelectTask(task.id) : undefined}
                    style={{
                      position: 'absolute',
                      left: left(startHour),
                      width: `calc(${((endHour - startHour) / span) * 100}% - 2px)`,
                      top: 2 + (rows[i] ?? 0) * ROW_HEIGHT,
                      height: ROW_HEIGHT - 4,
                      boxSizing: 'border-box',
                      padding: '0 4px',
                      overflow: 'hidden',
                      whiteSpace: 'nowrap',
                      textOverflow: 'ellipsis',
                      lineHeight: `${ROW_HEIGHT - 8}px`,
                      borderRadius: '3px',
                      color: isBlock ? textSecondary : textOn(taskFill(task)),
                      backgroundColor: isBlock ? border : taskFill(task),
                      borderWidth: '2px',
                      borderStyle: isBlock ? 'solid' : WORK_CLASS_BORDER[workClass],
                      borderColor: isBlock ? border : taskBorderColor(task, task.id === selectedId),
                      cursor: task && onSelectTask ? 'pointer' : 'default',
                      fontStyle: isBlock ? 'italic' : 'normal',
                    }}
                  >
                    {task && <TaskIcons task={task} size={11} typeColor={textOn(taskFill(task))} ownerColor={textOn(taskFill(task))} />}
                    <MathText>{item.title}</MathText>
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}
