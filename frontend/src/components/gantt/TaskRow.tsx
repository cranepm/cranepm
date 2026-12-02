import React, { useState } from 'react';
import { useGanttContext } from './GanttProvider';
import OwnerIcon from '../OwnerIcon';
import MathText from '../MathText';
import {
  statusColors,
  inProgressDark,
  doneDark,
  notStartedDark,
  cancelledDark,
  inProgressLight,
  doneLight,
  notStartedLight,
  cancelledLight,
  criticalPath,
  deadlineKindColors,
  selection as selectionColor,
  textSecondary,
} from '../../tokens';
import { ZOOM_MIN_BAR_WIDTH, bindingDeadlineTask, truncateTitle } from '../../utils/gantt-utils';
import { textOn } from '../../utils/taskEncoding';
import type { Task, TaskStatus } from '../../context/DashboardContext';
import { type GanttRow, type ProjectGanttRow, isProjectRow } from './gantt-types';

export interface TaskRowProps {
  task: GanttRow;
  rowIndex: number;
  isSummary?: boolean;
  /** When true, the bar draws no label: the label column shows it. */
  suppressBarLabel?: boolean;
}

const darkTokenMap: Record<TaskStatus, string> = {
  in_progress: inProgressDark,
  not_started: notStartedDark,
  done: doneDark,
  cancelled: cancelledDark,
};

const lightTokenMap: Record<TaskStatus, string> = {
  in_progress: inProgressLight,
  not_started: notStartedLight,
  done: doneLight,
  cancelled: cancelledLight,
};

const CHAR_PX = 6.5;      // approx px per char at 12px sans-serif
const LABEL_PADDING = 8;  // 4px horizontal padding each side
const MIN_LABEL_CHARS = 4; // fewer characters than this and the label is hidden
const GLYPH_MIN_WIDTH = 16; // the 12px owner icon and 4px of padding: the narrowest bar that shows it
const FLOAT_MIN_WIDTH = 4; // a slack bar or overrun band shorter than a day still shows

/** A project row's colour comes from its rollups: done when complete, in progress once work is done. */
function projectRowStatus(row: ProjectGanttRow): TaskStatus {
  if (row.complete) return 'done';
  return row.percentComplete > 0 ? 'in_progress' : 'not_started';
}

/** The title, cut to fit the bar, or null when too few characters fit. */
function barLabel(title: string, barWidth: number): string | null {
  const maxChars = Math.floor((barWidth - LABEL_PADDING) / CHAR_PX);
  if (maxChars < Math.min(MIN_LABEL_CHARS, title.length)) return null;
  return truncateTitle(title, maxChars);
}

const NO_TASK = (): Task | null => null;

/**
 * The overrun band's colour: the kind of the deadline that binds the task's late finish,
 * its own or a later task's; neutral only when no deadline in the file binds it (its binding
 * task's project is archived).
 */
export function overrunColor(binding: Task | null): string {
  return binding?.deadline ? deadlineKindColors[binding.deadline.kind]! : textSecondary;
}

// px, the same at every zoom level
const BAR_HEIGHT = 24;

// px, the same at every zoom level
const ROW_HEIGHT = 48;

function TaskRow({ task, rowIndex: _rowIndex, isSummary, suppressBarLabel }: TaskRowProps) {
  const {
    selectedTaskSlug,
    expandedTaskSlugs,
    showSlack,
    showCriticalPath,
    chain,
    selectTask,
    showTooltip,
    hideTooltip,
    getBarLeft,
    getBarWidth,
    getInstantX,
    effectiveZoom,
    findTask,
  } = useGanttContext();

  const barHeight = BAR_HEIGHT;
  const rowHeight = ROW_HEIGHT;
  const barTop = (rowHeight - barHeight) / 2;

  const [barHovered, setBarHovered] = useState(false);
  const [slackHovered, setSlackHovered] = useState(false);

  const projectRow = isProjectRow(task);
  const taskData: Task | null = projectRow ? null : task;
  const status: TaskStatus = projectRow ? projectRowStatus(task) : task.status;

  const isMilestone = taskData !== null && taskData.milestone;
  const isSelected = selectedTaskSlug === task.id;
  const isInChain = chain.has(task.id);
  const isExpanded = expandedTaskSlugs.has(task.id);
  const isCritical = showCriticalPath && task.critical;
  const statusColor = statusColors[status] ?? statusColors.not_started!;
  const darkColor = darkTokenMap[status];

  // Rows outside the selected chain dim to 0.6, an expanded summary to 0.35; the two never stack.
  let opacity = 1;
  if (selectedTaskSlug !== null && !isInChain) {
    opacity = 0.6;
  } else if (isSummary && isExpanded && !isSelected) {
    opacity = 0.35;
  }

  const barLeft = getBarLeft(task);
  const barWidth = getBarWidth(task);
  const barRight = barLeft + barWidth;

  // Float, drawn from the contract's instants: positive float is the
  // slack bar from finish to lateFinish; negative float is the overrun band from lateFinish
  // to finish, always shown. No number is drawn.
  const finish = taskData?.finish ?? null;
  const lateFinish = taskData?.lateFinish ?? null;
  const floatSign = finish !== null && lateFinish !== null
    ? Math.sign(Date.parse(lateFinish) - Date.parse(finish))
    : 0;
  // The span from finish to lateFinish on the chart's own scale (instants at day and
  // week zoom, New York dates otherwise).
  const floatSpan = finish !== null && lateFinish !== null
    ? Math.abs(getInstantX(lateFinish) - getInstantX(finish))
    : 0;
  const floatWidth = Math.max(floatSpan, FLOAT_MIN_WIDTH);
  const hasSlack = showSlack && floatSign > 0;
  const hasOverrun = floatSign < 0;

  // A hovered bar takes its status's light token, about 15% lighter.
  const barFillColor = barHovered ? lightTokenMap[status] : statusColor;
  // The label and the owner icon take the text colour that reads on the fill under them (textOn): the
  // progress fill, which starts at the bar's left edge, once it covers half the bar, the bar's fill before.
  const labelColor = textOn(task.percentComplete >= 50 ? darkColor : barFillColor);

  const handleBarHover = (e: React.MouseEvent) => {
    const entering = e.type === 'mouseenter';
    setBarHovered(entering);
    if (entering) {
      if (taskData === null) {
        showTooltip({
          type: 'project',
          project: { id: task.id, name: task.title },
          statusBreakdown: {},
          showCriticalPath: false,
          position: { x: e.clientX, y: e.clientY },
        });
      } else {
        showTooltip({
          type: 'task',
          task: taskData,
          position: { x: e.clientX, y: e.clientY },
        });
      }
    } else {
      hideTooltip();
    }
  };

  const handleBarClick = () => {
    if (isSelected) {
      selectTask(null);
    } else {
      selectTask(task.id);
    }
  };

  const handleSlackClick = () => {
    selectTask(task.id);
  };

  const handleFloatHover = (kind: 'slack' | 'overrun') => (e: React.MouseEvent) => {
    const entering = e.type === 'mouseenter';
    if (kind === 'slack') setSlackHovered(entering);
    if (entering && taskData !== null) {
      showTooltip({ type: kind, task: taskData, position: { x: e.clientX, y: e.clientY } });
    } else {
      hideTooltip();
    }
  };

  const handleMilestoneHover = (e: React.MouseEvent) => {
    if (e.type === 'mouseenter' && taskData !== null) {
      showTooltip({ type: 'milestone', task: taskData, position: { x: e.clientX, y: e.clientY } });
    } else {
      hideTooltip();
    }
  };

  // A row without dates (a project with no scheduled task) has no bar.
  if (task.start === null) {
    return (
      <div
        data-testid={`gantt-row-${task.id}`}
        style={{ position: 'relative', height: `${rowHeight}px` }}
      />
    );
  }

  if (isMilestone) {
    return (
      <div
        data-testid={`gantt-row-${task.id}`}
        style={{ position: 'relative', height: `${rowHeight}px` }}
      >
        <svg
          style={{ position: 'absolute', left: barLeft - 8, top: barTop, overflow: 'visible' }}
          width="24"
          height="24"
        >
          <rect
            data-testid={`gantt-milestone-${task.id}`}
            data-shape="diamond"
            onMouseEnter={handleMilestoneHover}
            onMouseLeave={handleMilestoneHover}
            {...(isCritical ? { 'data-critical': 'true' } : {})}
            x="0"
            y="0"
            width="16"
            height="16"
            rx="2"
            style={{
              fill: statusColor,
              transform: 'rotate(45deg)',
              transformOrigin: '8px 8px',
              ...(isCritical
                ? { borderColor: criticalPath, stroke: criticalPath, strokeWidth: 2 }
                : {}),
            }}
          />
        </svg>
      </div>
    );
  }

  let borderStyle: React.CSSProperties = {};
  const needsDualOutline = isSelected && isCritical;

  if (needsDualOutline) {
    // Dual outline: the taskbar itself gets critical border, separate elements for outlines
    borderStyle = {
      borderColor: criticalPath,
      borderWidth: '2px',
      borderStyle: 'solid',
    };
  } else if (isSelected) {
    borderStyle = {
      borderColor: selectionColor,
      borderWidth: '2px',
      borderStyle: 'solid',
    };
  } else if (isCritical) {
    borderStyle = {
      borderColor: criticalPath,
      borderWidth: '2px',
      borderStyle: 'solid',
    };
  }

  const labelText = suppressBarLabel ? null : barLabel(task.title, barWidth);
  const showLabel = labelText !== null;

  const showGlyph = taskData !== null && barWidth >= GLYPH_MIN_WIDTH;

  const zoomMinBarWidth = ZOOM_MIN_BAR_WIDTH[effectiveZoom] || 20;
  const isAtZoomMin = barWidth <= zoomMinBarWidth;

  const progressWidth = task.percentComplete === 0 ? '3px' : `${task.percentComplete}%`;

  const progressInset = isCritical;

  const binding = taskData !== null ? bindingDeadlineTask(taskData, findTask ?? NO_TASK) : null;
  const overrunStroke = overrunColor(binding);
  const overrunKind = binding?.deadline?.kind ?? 'none';

  return (
    <div
      data-testid={`gantt-row-${task.id}`}
      style={{ position: 'relative', height: `${rowHeight}px` }}
    >
      {needsDualOutline && (
        <>
          <div
            data-testid={`gantt-outline-selection-${task.id}`}
            {...({ rx: '4' } as React.HTMLAttributes<HTMLDivElement>)}
            style={{
              position: 'absolute',
              left: barLeft - 3,
              top: barTop - 3,
              width: barWidth + 6,
              height: `${barHeight + 6}px`,
              borderColor: selectionColor,
              borderWidth: '2px',
              borderStyle: 'solid',
              borderRadius: '5px',
              pointerEvents: 'none',
            }}
          />
          <div
            data-testid={`gantt-outline-critical-${task.id}`}
            {...({ rx: '3' } as React.HTMLAttributes<HTMLDivElement>)}
            style={{
              position: 'absolute',
              left: barLeft - 1,
              top: barTop - 1,
              width: barWidth + 2,
              height: `${barHeight + 2}px`,
              borderColor: criticalPath,
              borderWidth: '2px',
              borderStyle: 'solid',
              borderRadius: '4px',
              pointerEvents: 'none',
            }}
          />
        </>
      )}

      <div
        data-testid={`gantt-taskbar-${task.id}`}
        data-row-kind={projectRow ? 'project' : 'task'}
        {...({ rx: '3' } as React.HTMLAttributes<HTMLDivElement>)}
        {...(isCritical ? { 'data-critical': 'true' } : {})}
        {...(isSelected ? { 'data-selected': 'true' } : {})}
        {...(isSummary && isExpanded ? { 'data-expanded': 'true' } : {})}
        {...(isSummary ? { 'data-span': 'es-ef' } : {})}
        {...(isAtZoomMin ? { 'data-zoom-min': 'true' } : {})}
        {...(!showLabel ? { 'data-label-hidden': 'true' } : {})}
        onClick={handleBarClick}
        onMouseEnter={handleBarHover}
        onMouseLeave={handleBarHover}
        style={{
          position: 'absolute',
          left: barLeft,
          top: barTop,
          width: barWidth,
          height: `${barHeight}px`,
          backgroundColor: barFillColor,
          borderRadius: '3px',
          opacity,
          overflow: 'hidden',
          cursor: 'pointer',
          ...borderStyle,
        }}
      >
        {/* The fill layer carries the opacity of summary and selection dimming */}
        <div
          data-testid={`gantt-bar-fill-${task.id}`}
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            width: '100%',
            height: '100%',
            backgroundColor: barFillColor,
            borderRadius: '3px',
            opacity,
          }}
        />
        <div
          data-testid={`gantt-progress-${task.id}`}
          {...(progressInset ? { 'data-inset': 'true' } : {})}
          style={{
            position: 'absolute',
            left: progressInset ? 1 : 0,
            top: progressInset ? 1 : 0,
            width: progressWidth,
            height: progressInset ? `${barHeight - 2}px` : '100%',
            backgroundColor: darkColor,
            borderRadius: progressInset ? '2px' : undefined,
          }}
        />

        {showLabel && (
          <span
            data-testid={`gantt-taskbar-label-${task.id}`}
            style={{
              position: 'relative',
              zIndex: 1,
              padding: '0 4px',
              color: labelColor,
              fontSize: '12px',
              lineHeight: `${barHeight}px`,
              whiteSpace: 'nowrap',
              overflow: 'visible',
              textOverflow: 'clip',
            }}
          >
            <MathText>{labelText}</MathText>
          </span>
        )}

        {/* Who does the work, by its icon */}
        {taskData !== null && showGlyph && (
          <span
            data-testid={`gantt-executor-${task.id}`}
            style={{
              position: 'relative',
              zIndex: 1,
              display: 'inline-flex',
              verticalAlign: 'middle',
              padding: '0 2px',
              ...(showLabel ? { marginLeft: '2px' } : {}),
            }}
          >
            <OwnerIcon task={taskData} size={12} color={labelColor} />
          </span>
        )}
      </div>

      {/* Slack bar: positive float, from finish to lateFinish */}
      {hasSlack && (
        <svg
          style={{
            position: 'absolute',
            left: barRight,
            top: barTop,
            overflow: 'visible',
            cursor: 'pointer',
          }}
          width={floatWidth}
          height={barHeight}
        >
          <defs>
            <pattern
              id={`slack-pattern-${status}`}
              data-testid={`slack-pattern-${status}`}
              width="6"
              height="6"
              patternUnits="userSpaceOnUse"
            >
              <rect width="6" height="6" fill={statusColor} opacity={0.15} />
              <path d="M0,6 L6,0" stroke={statusColor} strokeOpacity={0.3} strokeWidth={1} />
            </pattern>
          </defs>
          <rect
            data-testid={`gantt-slack-${task.id}`}
            x="0"
            y="0"
            width={floatWidth}
            height={barHeight}
            fill={`url(#slack-pattern-${status})`}
            stroke={statusColor}
            strokeDasharray="4 2"
            rx="3"
            onClick={handleSlackClick}
            onMouseEnter={handleFloatHover('slack')}
            onMouseLeave={handleFloatHover('slack')}
            style={{
              cursor: 'pointer',
              borderColor: slackHovered ? selectionColor : undefined,
              borderWidth: slackHovered ? '2px' : undefined,
              borderStyle: slackHovered ? 'solid' : undefined,
            }}
          />
        </svg>
      )}

      {/* Overrun band: negative float, from lateFinish to finish over the end of the bar,
          hatched in overrunColor. */}
      {hasOverrun && (
        <svg
          style={{
            position: 'absolute',
            left: barRight - floatWidth,
            top: barTop,
            overflow: 'visible',
            cursor: 'pointer',
          }}
          width={floatWidth}
          height={barHeight}
        >
          <defs>
            <pattern
              id={`overrun-pattern-${task.id}`}
              data-deadline-kind={overrunKind}
              width="6"
              height="6"
              patternUnits="userSpaceOnUse"
            >
              <path d="M0,6 L6,0" stroke={overrunStroke} strokeWidth={2} />
            </pattern>
          </defs>
          <rect
            data-testid={`gantt-overrun-${task.id}`}
            data-deadline-kind={overrunKind}
            x="0"
            y="0"
            width={floatWidth}
            height={barHeight}
            fill={`url(#overrun-pattern-${task.id})`}
            stroke={overrunStroke}
            rx="3"
            onClick={handleSlackClick}
            onMouseEnter={handleFloatHover('overrun')}
            onMouseLeave={handleFloatHover('overrun')}
            style={{ cursor: 'pointer', stroke: overrunStroke }}
          />
        </svg>
      )}
    </div>
  );
}

export default TaskRow;
