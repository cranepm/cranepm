import React, { useCallback, useMemo, useRef } from 'react';
import MathText from './MathText';
import ProgressBar from './ProgressBar';
import TypeIcon from './TypeIcon';
import {
  bgCard,
  bgSelected,
  border,
  textPrimary,
  textSecondary,
  textMuted,
  inProgress,
  deadlineKindColors,
  notStarted as notStartedToken,
  slack,
  selection,
  criticalPath as criticalPathToken,
  cancelled as cancelledToken,
} from '../tokens';
import { useDashboardContext } from '../context/DashboardContext';
import type { Task, Project } from '../context/DashboardContext';
import { dateInNY, dayDiffNY } from '../utils/dateUtils';

function hexToRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

export interface ProjectCardProps {
  project: Project;
  isSelected: boolean;
  onSelect?: (projectId: string) => void;
}


function ProjectCard({ project, isSelected, onSelect }: ProjectCardProps) {
  const cardRef = useRef<HTMLDivElement>(null);
  const { tasks: contextTasks, dataDate, isSummary } = useDashboardContext();

  // Every value here is derived for display from contract fields; the days to each deadline
  // count from the file's data date.
  const { tasks, allCancelled, deadlineInfo, criticalCount, nextCriticalTask } = useMemo(() => {
    const projectTasks = contextTasks.filter(
      (t: Task) => t.project === project.id
    );
    // Groups are summaries; counts are over tasks.
    const counted = projectTasks.filter((t: Task) => !isSummary(t.id));
    const countOf = (status: Task['status']) => counted.filter((t: Task) => t.status === status).length;
    const tasks = {
      total: counted.length,
      done: countOf('done'),
      in_progress: countOf('in_progress'),
      not_started: countOf('not_started'),
    };
    const allCancelled = counted.length > 0 && countOf('cancelled') === counted.length;

    const deadlineInfo = computeDeadline(projectTasks, dataDate);

    const criticalCount = counted.filter((t: Task) => t.critical).length;

    const nextCriticalTask = counted
      .filter((t: Task) => t.critical && t.status !== 'done' && t.start !== null)
      .reduce<Task | null>((best, curr) =>
        best === null || (curr.start ?? '') < (best.start ?? '')
          ? curr : best,
        null
      );

    return { tasks, allCancelled, deadlineInfo, criticalCount, nextCriticalTask };
  }, [contextTasks, project.id, dataDate, isSummary]);

  const deadlineLevel = deadlineInfo?.level;

  const isMobileCard = typeof window !== 'undefined'
    && typeof window.matchMedia === 'function'
    && window.matchMedia('(max-width: 768px)').matches;

  const cardStyle: React.CSSProperties = {
    position: 'relative',
    backgroundColor: isSelected ? bgSelected : bgCard,
    border: `2px solid ${border}`,
    borderRadius: '12px',
    padding: isMobileCard ? '12px' : '16px',
    minHeight: '180px',
    cursor: onSelect ? 'pointer' : 'default',
    transition: 'all 0.15s ease',
    opacity: allCancelled ? 0.5 : 1,
    outlineColor: isSelected ? selection : slack,
    outlineWidth: isSelected ? '2px' : undefined,
    outlineStyle: isSelected ? 'solid' : undefined,
    outlineOffset: '2px',
  };

  const handleMouseEnter = useCallback(() => {
    if (cardRef.current) {
      cardRef.current.style.backgroundColor = bgSelected;
    }
  }, []);

  const handleMouseLeave = useCallback(() => {
    if (cardRef.current) {
      cardRef.current.style.backgroundColor = isSelected ? bgSelected : bgCard;
    }
  }, [isSelected]);

  const handleClick = useCallback(() => {
    if (onSelect) {
      onSelect(project.id);
    } else {
      console.warn('ProjectCard clicked but no onSelect handler provided');
    }
  }, [onSelect, project.id]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (onSelect) {
        onSelect(project.id);
      }
    }
  }, [onSelect, project.id]);

  return (
    <div
      ref={cardRef}
      data-testid={`project-card-${project.id}`}
      data-selected={isSelected ? 'true' : undefined}
      className={isSelected ? 'selected' : undefined}
      style={cardStyle}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      tabIndex={onSelect ? 0 : undefined}
    >
      {/* Visually hidden selected indicator */}
      {isSelected && (
        <span
          data-testid="selected-indicator"
          style={{
            position: 'absolute',
            width: '1px',
            height: '1px',
            overflow: 'hidden',
            clip: 'rect(0,0,0,0)',
          }}
        >
          Selected
        </span>
      )}

      <div
        data-testid="project-name"
        style={{
          color: textPrimary,
          fontSize: isMobileCard ? '18px' : '20px',
          fontWeight: 600,
          marginBottom: nextCriticalTask || project.goal ? '4px' : '16px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
        }}
      >
        {/* Category icon: categories are open strings, so an unknown one gets the neutral icon */}
        <span
          data-testid="type-icon"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            opacity: 0.6,
          }}
        >
          <TypeIcon domain="project" type={project.category} size={20} strokeWidth={2} color="currentColor" />
        </span>
        <MathText>{project.name}</MathText>
        {allCancelled && (
          <span
            data-testid="status-badge-canceled"
            style={{ color: cancelledToken }}
          >
            canceled
          </span>
        )}
      </div>

      {project.goal && (
        <div
          data-testid="project-goal"
          style={{
            color: textSecondary,
            fontSize: '13px',
            marginBottom: nextCriticalTask ? '8px' : '16px',
            overflowWrap: 'anywhere',
          }}
        >
          <MathText>{project.goal}</MathText>
        </div>
      )}

      {!allCancelled && nextCriticalTask && (
        <div
          data-testid="critical-subtitle"
          style={{
            color: textSecondary,
            fontSize: '13px',
            marginBottom: '12px',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
        >
          {'\u2192'} <MathText>{nextCriticalTask.title}</MathText>
        </div>
      )}

      {!allCancelled && (
      <div data-testid="metrics-section" style={{ display: 'flex', flexDirection: 'column' as const, gap: '12px' }}>
        <div data-testid="metric-tasks" style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'baseline',
            }}
          >
            <span
              data-testid="metric-label"
              style={{ color: textSecondary, fontSize: '13px' }}
            >
              Tasks
            </span>
            <span
              data-testid="metric-value"
              className="tabular-figures" style={{
                color: textSecondary,
                fontSize: '13px',
                fontWeight: 600,
              }}
            >
              {tasks.done}/{tasks.total}
            </span>
          </div>

          {tasks.total === 0 ? (
            <span
              data-testid="empty-message-tasks"
              style={{
                fontStyle: 'italic',
                color: textMuted,
                fontSize: '13px',
              }}
            >
              No tasks yet
            </span>
          ) : (
            <>
              <div
                data-testid="task-progress-bar"
                style={{
                  height: '8px',
                }}
              >
                <div
                  data-testid="task-progress-track"
                  style={{
                    backgroundColor: border,
                    height: '8px',
                    borderRadius: '4px',
                    position: 'relative',
                    overflow: 'hidden',
                  }}
                >
                  <div
                    data-testid="task-progress-fill"
                    style={{
                      backgroundColor: inProgress,
                      width: `${project.percentComplete}%`,
                      height: '100%',
                      borderRadius: '4px',
                    }}
                  />
                </div>
              </div>
              {project.complete && (
                <div data-testid="task-progress-label" style={{ fontSize: '13px', color: textSecondary }}>
                  <span>{'\u2713'} </span>Complete
                </div>
              )}
            </>
          )}
        </div>

        {tasks.total > 0 && (
          <div
            data-testid="inline-status-container"
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: '8px',
              fontSize: '12px',
            }}
          >
            {tasks.in_progress > 0 && (
              <div
                data-testid="inline-status-item-in_progress"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  color: textSecondary,
                }}
              >
                <span
                  data-testid="inline-status-dot-in_progress"
                  style={{
                    width: '8px',
                    height: '8px',
                    borderRadius: '50%',
                    backgroundColor: inProgress,
                    display: 'inline-block',
                  }}
                />
                {tasks.in_progress} in progress
              </div>
            )}
            {tasks.not_started > 0 && (
              <div
                data-testid="inline-status-item-not_started"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  color: textSecondary,
                }}
              >
                <span
                  data-testid="inline-status-dot-not_started"
                  style={{
                    width: '8px',
                    height: '8px',
                    borderRadius: '50%',
                    backgroundColor: notStartedToken,
                    display: 'inline-block',
                  }}
                />
                {tasks.not_started} not started
              </div>
            )}
            {criticalCount > 0 && (
              // Critical is the pink border every view draws for it (the Gantt's bars, the Today and
              // Calendar blocks), here the 3px left edge a critical Tasks card draws, beside the count.
              <div
                data-testid="inline-status-item-critical"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  color: textSecondary,
                  borderLeft: `3px solid ${criticalPathToken}`,
                  paddingLeft: '5px',
                  lineHeight: '14px',
                }}
              >
                {criticalCount} critical
              </div>
            )}
          </div>
        )}

        {tasks.total > 0 && (
          <ProgressBar
            current={project.percentComplete}
            size="small"
          />
        )}
      </div>
      )}

      {deadlineInfo && deadlineLevel && deadlineLevel !== 'safe' && (
        <DeadlineAlert deadline={deadlineInfo} />
      )}
    </div>
  );
}

interface DeadlineInfo {
  label: string;
  days: number;
  date: string;
  level: 'critical' | 'warning' | 'safe';
  isRelease: boolean;
  kind: 'hard' | 'soft';
}

// The nearest deadline among the project's tasks. Days count New York calendar days
// from the file's data date, never the clock. A named deadline is a
// milestone whose title names it, so the label is the task's title.
function computeDeadline(
  tasks: Task[],
  dataDate: string,
): DeadlineInfo | null {
  let nearest: DeadlineInfo | null = null;

  for (const task of tasks) {
    if (task.deadline === null) continue;
    const days = dayDiffNY(dataDate, task.deadline.at);
    const label = task.title;

    let level: 'critical' | 'warning' | 'safe';
    if (days < 7) {
      level = 'critical';
    } else if (days < 14) {
      level = 'warning';
    } else {
      level = 'safe';
    }

    const isRelease = /release/i.test(label);

    if (nearest === null || days < nearest.days) {
      nearest = { label, days, date: dateInNY(task.deadline.at), level, isRelease, kind: task.deadline.kind };
    }
  }

  return nearest;
}

// The callout's colour is its deadline's kind, as on every view; its icon, case and day count carry
// how near the deadline is.
function DeadlineAlert({ deadline }: { deadline: DeadlineInfo }) {
  const isCritical = deadline.level === 'critical';
  const tokenColor = deadlineKindColors[deadline.kind]!;
  // A siren when critical, a target for a release, an alarm clock for any other warning.
  const icon = isCritical
    ? '\uD83D\uDEA8'
    : deadline.isRelease
      ? '\uD83C\uDFAF'
      : '\u23F0';
  // A critical label is upper case, its maths left as written so it still renders.
  const labelText = isCritical
    ? deadline.label.split(/(\$[^$]*\$)/).map((part, i) => (i % 2 === 1 ? part : part.toUpperCase())).join('')
    : deadline.label;
  const isMobile = typeof window !== 'undefined'
    && typeof window.matchMedia === 'function'
    && window.matchMedia('(max-width: 768px)').matches;

  return (
    <div
      data-testid="deadline-alert"
      data-deadline-kind={deadline.kind}
      style={{
        color: tokenColor,
        backgroundColor: hexToRgba(tokenColor, 0.15),
        border: `1px solid ${hexToRgba(tokenColor, 0.3)}`,
        padding: '8px 12px',
        borderRadius: '6px',
        fontSize: '13px',
        fontWeight: 500,
        marginTop: '12px',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
      }}
    >
      <span>{icon}</span>
      <span>
        <MathText>{labelText}</MathText>: {deadline.days} days{!isMobile && ` (${deadline.date})`}
      </span>
    </div>
  );
}

interface GridProps {
  projects: Project[];
}

function ProjectCardGrid({ projects }: GridProps) {
  return (
    <div
      data-testid="project-card-grid"
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
        gap: '20px',
      }}
    >
      {projects.map((project) => (
        <ProjectCard
          key={project.id}
          project={project}
          isSelected={false}
          onSelect={(_id: string) => {}}
        />
      ))}
    </div>
  );
}

ProjectCard.Grid = ProjectCardGrid;

export default ProjectCard;
