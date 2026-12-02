import React, { useState, useCallback, useRef } from 'react';
import MathText from './MathText';
import TypeIcon from './TypeIcon';
import ProgressBar from './ProgressBar';
import { useDashboardContext, type Task } from '../context/DashboardContext';
import OwnerIcon from './OwnerIcon';
import HeldUpBy from './HeldUpBy';
import { dateInNY, formatShortDateNY } from '../utils/dateUtils';
import {
  statusColors,
  selection,
  textPrimary,
  textSecondary,
  bgSelected,
  bgHover,
  bgRowAlt,
  bgCard,
  border as borderToken,
  criticalPath,
  milestoneGlyph,
} from '../tokens';

export interface TaskCardProps {
  task: Task;
  isSelected: boolean;
  onClick?: (slug: string) => void;
  depth: number;
}


function formatDuration(hours: number): string {
  return `${hours}h`;
}

export default function TaskCard({
  task,
  isSelected,
  onClick,
  depth,
}: TaskCardProps) {
  const { isSummary, getChildren, getProjectById } = useDashboardContext();
  const [isHovered, setIsHovered] = useState(false);
  const cardRef = useRef<HTMLDivElement>(null);

  const summary = isSummary(task.id);
  const children = summary ? getChildren(task.id) : [];

  const project = getProjectById(task.project);
  const projectDisplayName = project ? project.name : null;

  // A cancelled task is not scheduled and has no dates.
  const dateRangeText =
    task.start !== null && task.finish !== null
      ? (() => {
          const start = formatShortDateNY(task.start);
          const end = formatShortDateNY(task.finish);
          return dateInNY(task.start) === dateInNY(task.finish) ? start : `${start} \u2013 ${end}`;
        })()
      : null;

  const heldUpBy = task.heldUpBy;

  const isCritical = task.critical;

  const borderColor = isSelected ? selection : borderToken;
  const borderLeftColor = isCritical ? criticalPath : borderColor;
  const borderLeftWidth = isCritical ? '3px' : '2px';

  const backgroundColor = isSelected ? bgSelected : isHovered ? bgHover : bgCard;

  const handleBodyClick = useCallback(() => {
    onClick?.(task.id);
  }, [onClick, task.id]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        onClick?.(task.id);
      }
    },
    [onClick, task.id],
  );

  const percentComplete = task.percentComplete;
  const completeCount = summary ? children.filter((c: Task) => c.status === 'done').length : 0;

  const handleFocus = useCallback(() => {
    cardRef.current?.classList.add('focus-visible');
  }, []);

  return (
    <div
      ref={cardRef}
      data-testid={`task-card-${task.id}`}
      data-selected={isSelected ? 'true' : 'false'}
      className="task-card"
      style={{
        paddingTop: '12px',
        paddingRight: '12px',
        paddingBottom: '12px',
        paddingLeft: '12px',
        // A nested card is indented as a whole; its content keeps the same gap from its border.
        marginLeft: `${depth * 20}px`,
        border: '2px solid',
        borderColor,
        borderLeftColor,
        borderLeftWidth,
        backgroundColor,
        maxWidth: '400px',
        transition: 'background-color 0.15s, border-color 0.15s',
        borderRadius: '6px',
        marginBottom: '8px',
        cursor: 'pointer',
      }}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      onFocus={handleFocus}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div
        data-testid={`task-card-body-${task.id}`}
        onClick={handleBodyClick}
      >
        <div
          data-testid={`task-card-header-${task.id}`}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            marginBottom: '8px',
          }}
        >
          {task.milestone ? (
            <span
              data-testid={`task-card-status-icon-${task.id}`}
              data-mark="milestone"
              style={{ fontSize: '14px', color: statusColors[task.status] }}
            >
              {milestoneGlyph}
            </span>
          ) : (
            <TypeIcon domain="task" type={task.type} size={14} color={statusColors[task.status]} strokeWidth={3} />
          )}
          <span
            data-testid={`task-card-description-${task.id}`}
            style={{ fontSize: '14px', color: textPrimary }}
          >
            <MathText>{task.title}</MathText>
          </span>
        </div>
        {task.purpose && (
          <div
            data-testid={`task-card-purpose-${task.id}`}
            style={{ marginLeft: '20px', fontSize: '12px', color: textSecondary, marginBottom: '8px' }}
          >
            <MathText>{task.purpose}</MathText>
          </div>
        )}
        {heldUpBy && (
          <div
            data-testid={`task-card-held-up-${task.id}`}
            data-kind={heldUpBy.kind}
            style={{
              marginLeft: '20px',
              fontSize: '12px',
              color: textSecondary,
              marginBottom: '8px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              flexWrap: 'wrap' as const,
            }}
          >
            <span>Held up by</span>
            <HeldUpBy
              heldUpBy={heldUpBy}
              linkTestId={`task-card-held-up-id-${task.id}`}
              titleTestId={`task-card-held-up-title-${task.id}`}
            />
          </div>
        )}
        <div
          data-testid={`task-card-meta-row-${task.id}`}
          style={{
            marginLeft: '20px',
            fontSize: '12px',
            display: 'flex',
            alignItems: 'center',
            gap: '16px',
            flexWrap: 'wrap' as const,
            rowGap: '4px',
          }}
        >
          {/* A group carries no type. */}
          {task.type !== null && (
            <span
              data-testid={`task-card-type-badge-${task.id}`}
              style={{
                color: textSecondary,
                padding: '2px 8px',
                borderRadius: '4px',
                fontSize: '11px',
                backgroundColor: bgRowAlt,
              }}
            >
              {task.type}
            </span>
          )}
          <span
            data-testid={`task-card-duration-${task.id}`}
            className="tabular-figures" style={{ color: textSecondary }}
          >
            {formatDuration(task.hours)}
          </span>
          {dateRangeText && (
            <span
              data-testid={`task-card-date-range-${task.id}`}
              className="tabular-figures" style={{ color: textSecondary, whiteSpace: 'nowrap' }}
            >
              {dateRangeText}
            </span>
          )}
          {/* A group occupies no role. */}
          {task.owner !== null && (
            <span
              data-testid={`task-card-owner-badge-${task.id}`}
              style={{
                color: textSecondary,
                padding: '2px 8px',
                borderRadius: '4px',
                fontSize: '11px',
                backgroundColor: bgRowAlt,
                display: 'inline-flex',
                alignItems: 'center',
              }}
            >
              <OwnerIcon task={task} size={12} color={textSecondary} />
            </span>
          )}
          {projectDisplayName && (
            <span
              data-testid={`task-card-project-badge-${task.id}`}
              style={{
                color: textSecondary,
                padding: '2px 8px',
                borderRadius: '4px',
                fontSize: '11px',
                backgroundColor: bgRowAlt,
                maxWidth: '150px',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}
            >
              <MathText>{projectDisplayName}</MathText>
            </span>
          )}
          {summary && (
            <span className="tabular-figures">{completeCount}/{children.length} tasks</span>
          )}
        </div>
        <div
          data-testid={`task-card-progress-section-${task.id}`}
          style={{ marginLeft: '20px', marginTop: '4px' }}
        >
          <ProgressBar
            current={percentComplete}
            size="tiny"
            showLabel={false}
          />
        </div>
      </div>
    </div>
  );
}
