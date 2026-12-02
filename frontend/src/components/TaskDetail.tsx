import { useEffect } from 'react';
import { Copy } from 'lucide-react';
import { useDashboardContext, type Task } from '../context/DashboardContext';
import { ownerLabel } from '../utils/ownerDisplay';
import MathText from './MathText';
import OwnerIcon from './OwnerIcon';
import HeldUpBy from './HeldUpBy';
import TypeIcon from './TypeIcon';
import {
  bgCard,
  link,
  textPrimary,
  textSecondary,
  textMuted,
  border,
  statusColors,
  deadlineKindColors,
} from '../tokens';
import { STATUS_LABELS } from '../utils/statusLabels';
import { percentLabel } from '../utils/percent';
import { deadlineLabel, hoursPast } from '../utils/deadline';

export interface TaskDetailProps {
  taskSlug: string;
  onClose: () => void;
}

const sectionStyle = { borderBottom: `1px solid ${border}`, paddingTop: '8px', paddingBottom: '8px', marginTop: '8px' } as const;

const sectionTitleStyle = { color: textMuted, fontSize: '11px', fontWeight: 600, textTransform: 'uppercase' as const, letterSpacing: '0.5px', marginBottom: '8px' };

export default function TaskDetail({ taskSlug, onClose }: TaskDetailProps) {
  const { getTaskById, getProjectById, getSuccessors, selectTask, humanName } = useDashboardContext();

  const task = getTaskById(taskSlug);
  if (!task) return null;

  const project = getProjectById(task.project);
  const blockedByTasks = task.dependencies
    .map((dep) => getTaskById(dep.predecessor))
    .filter((t): t is Task => t !== null);
  const blocksTasks = getSuccessors(taskSlug);
  const hasDependencies = blockedByTasks.length > 0 || blocksTasks.length > 0;

  const acceptanceCriteria = task.acceptanceCriteria;
  const percentComplete = task.percentComplete;

  const statusLabel = STATUS_LABELS[task.status];

  // Acceptance criteria are shown as written. Given/When/Then clauses,
  // when present, get their keyword set apart; text without them, or before the first one,
  // is shown as plain text. Keywords are whole words, so "whenever" is not split.
  const renderRequirement = (text: string) => {
    const parts = text.split(/\b(Given|When|Then)\b/i);
    const preamble = (parts[0] ?? '').trim();
    const clauses: { keyword: string; rest: string }[] = [];
    for (let i = 0; i < parts.length; i++) {
      const part = parts[i]!;
      if (/^(given|when|then)$/i.test(part)) {
        const displayKeyword = part.charAt(0).toUpperCase() + part.slice(1).toLowerCase();
        const rest = i + 1 < parts.length ? parts[i + 1]! : '';
        clauses.push({ keyword: displayKeyword, rest });
        i++;
      }
    }
    if (clauses.length === 0) {
      return (
        <div data-testid="requirement-text">
          <MathText text={text} />
        </div>
      );
    }
    return (
      <>
        {preamble !== '' && (
          <div data-testid="requirement-text">
            <MathText text={preamble} />
          </div>
        )}
        {clauses.map((clause, i) => (
          <div
            key={i}
            {...(i === 0 ? { 'data-testid': 'requirement-clause' } : {})}
            style={{ display: 'block' }}
          >
            <span
              style={{ color: textPrimary, fontWeight: 'bold', display: 'inline-block', minWidth: '90px' }}
              {...(i === 0 ? { 'data-testid': 'requirement-keyword' } : {})}
            >
              {clause.keyword}
            </span>
            <span>{clause.rest}</span>
          </div>
        ))}
      </>
    );
  };

  const isCritical = task.critical;
  const heldUpBy = task.heldUpBy;

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  return (
    <div
      data-testid="task-detail"
      style={{
        backgroundColor: bgCard,
        borderRadius: '8px',
        maxWidth: '480px', // beside the open detail, two card-wide lists still fit
        fontSize: '13px',
        padding: '16px',
        overflowY: 'auto',
        border: `1px solid ${border}`,
      }}
    >
      <div
        data-testid="task-detail-header"
        data-status={task.status}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '16px',
          borderBottom: `1px solid ${border}`,
          paddingBottom: '8px',
        }}
      >
        <div data-testid="task-detail-heading" role="heading" aria-level={2}>
        <div data-testid="header-left" style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' as const }}>
          <TypeIcon domain="task" type={task.type} size={14} color={statusColors[task.status]} strokeWidth={3} />
          <span data-testid="task-description" style={{ color: textPrimary, fontWeight: 'bold', fontSize: '14px' }}><MathText text={task.title} /></span>
        </div>
        </div>
      </div>

      {task.purpose && (
        <div data-testid="purpose-section" style={{ ...sectionStyle, lineHeight: '1.6' }}>
          <div style={{ ...sectionTitleStyle, marginBottom: '4px' }}>PURPOSE</div>
          <MathText text={task.purpose} />
        </div>
      )}

      {project && (
        <div data-testid="serves-section" style={{ ...sectionStyle, lineHeight: '1.6' }}>
          <div style={{ ...sectionTitleStyle, marginBottom: '4px' }}>SERVES</div>
          <div data-testid="serves-project" style={{ color: textPrimary, fontWeight: 600 }}>
            <MathText text={project.name} />
          </div>
          {project.goal && (
            <div data-testid="serves-goal">
              <MathText text={project.goal} />
            </div>
          )}
        </div>
      )}

      {acceptanceCriteria && (
        <div data-testid="requirement-section" style={{ ...sectionStyle, lineHeight: '1.6' }}>
          <div style={{ ...sectionTitleStyle, marginBottom: '4px' }}>ACCEPTANCE CRITERIA</div>
          {renderRequirement(acceptanceCriteria)}
        </div>
      )}

      <div data-testid="metadata-section">
      <div data-testid="section-container" style={sectionStyle}>
        <div data-testid="section-title" style={sectionTitleStyle}>METADATA</div>
        <div
          data-testid="metadata-grid"
          style={{
            display: 'grid',
            gridTemplateColumns: '90px 1fr',
            gap: '12px',
            rowGap: '8px',
          }}
        >
          {/* userSelect 'all' selects the whole id on a click. */}
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Id</span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <code data-testid="task-id" style={{ color: textPrimary, fontFamily: 'ui-monospace, Menlo, monospace', userSelect: 'all' }}>
              {task.id}
            </code>
            <button
              type="button"
              data-testid="task-id-copy"
              aria-label={`Copy the id ${task.id}`}
              title="Copy the id"
              onClick={() => void navigator.clipboard?.writeText(task.id)}
              style={{ display: 'inline-flex', background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: textSecondary }}
            >
              <Copy size={13} />
            </button>
          </span>
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Status</span>
          <span
            data-testid="status-badge"
            data-status={task.status}
            {...(isCritical ? { 'data-critical-path': 'true' } : {})}
            style={{ color: textPrimary, fontWeight: 'bold' }}
          >{statusLabel}</span>
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Project</span>
          <span style={{ color: textPrimary }}><MathText text={project?.name} /></span>
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Type</span>
          <span data-testid="metadata-value" style={{ color: textPrimary, fontWeight: 'bold' }}>{task.type}</span>
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Effort</span>
          <span data-testid="effort-value" className="tabular-figures" style={{ color: textPrimary, fontWeight: 'bold' }}>{`${task.hours}h`}</span>
          <span data-testid="metadata-label" style={{ color: textSecondary }}>Progress</span>
          <span data-testid="progress-value" style={{ color: textPrimary }}>
            {percentLabel(percentComplete)}
          </span>
        </div>
      </div>
      </div>

      <div data-testid="scheduling-section" style={sectionStyle}>
        <div data-testid="section-title" style={sectionTitleStyle}>SCHEDULING</div>
        <div
          data-testid="scheduling-grid"
          style={{
            display: 'grid',
            gridTemplateColumns: '90px 1fr',
            rowGap: '8px',
          }}
        >
          <span data-testid="scheduling-label" style={{ color: textSecondary }}>Owner</span>
          <span data-testid="owner-value" style={{ color: textPrimary, fontWeight: 'bold', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <OwnerIcon task={task} size={14} color={textPrimary} />
            {ownerLabel(task.owner, humanName)}
          </span>
          {/* The deadline and, when the schedule misses it, the hours the finish lands past it. */}
          {task.deadline && (
            <>
              <span data-testid="scheduling-label" style={{ color: textSecondary }}>Deadline</span>
              <span data-testid="deadline-value" data-deadline-kind={task.deadline.kind} style={{ color: textPrimary }}>
                {deadlineLabel(task.deadline)}
              </span>
            </>
          )}
          {task.deadline && hoursPast(task) && (
            <>
              <span data-testid="scheduling-label" style={{ color: textSecondary }}>Will miss</span>
              <span data-testid="will-miss-value" data-deadline-kind={task.deadline.kind} style={{ color: deadlineKindColors[task.deadline.kind], fontWeight: 'bold' }}>
                {`${hoursPast(task)} it`}
              </span>
            </>
          )}
          {heldUpBy && (
            <>
              <span data-testid="scheduling-label" style={{ color: textSecondary }}>Held up by</span>
              <span data-testid="held-up-value" data-kind={heldUpBy.kind} style={{ color: textPrimary }}>
                <HeldUpBy heldUpBy={heldUpBy} linkTestId="held-up-id" titleTestId="held-up-title" />
              </span>
            </>
          )}
        </div>
      </div>

      {hasDependencies && (
        <div data-testid="dependency-section" style={sectionStyle}>
          <div data-testid="section-title" style={{ ...sectionTitleStyle, marginBottom: '4px' }}>DEPENDENCIES</div>
          {blockedByTasks.length > 0 && (
            <div>
              <span
                data-testid="dependency-label"
                style={{ color: textMuted, fontSize: '11px', fontWeight: 'bold' }}
              >
                <span data-testid="dependency-label-blocked-by" style={{ color: textMuted }}>
                  Predecessors
                </span>
              </span>
              {blockedByTasks.map((dep: Task) => (
                <div
                  key={dep.id}
                  data-testid="dependency-item"
                  style={{ display: 'grid', gridTemplateColumns: '90px 1fr', gap: '8px', padding: '4px 0' }}
                >
                  <span
                    data-testid="dependency-id"
                    role="link"
                    style={{ color: link, fontWeight: 'bold', cursor: 'pointer', textDecoration: 'underline' }}
                    onClick={() => selectTask(dep.id)}
                  >
                    {dep.id}
                  </span>
                  <span
                    data-testid="dependency-description"
                    style={{ color: textSecondary }}
                  >
                    <MathText text={dep.title} />
                  </span>
                </div>
              ))}
            </div>
          )}
          {blocksTasks.length > 0 && (
            <div style={{ marginTop: '8px' }}>
              <span
                data-testid="dependency-label-blocks"
                style={{ color: textMuted, fontSize: '11px', fontWeight: 'bold' }}
              >
                Successors
              </span>
              {blocksTasks.map((dep: Task) => (
                <div key={dep.id} style={{ display: 'grid', gridTemplateColumns: '90px 1fr', gap: '8px', padding: '4px 0' }}>
                  <span
                    data-testid="blocks-item-id"
                    role="link"
                    style={{ color: link, fontWeight: 'bold', cursor: 'pointer', textDecoration: 'underline' }}
                    onClick={() => selectTask(dep.id)}
                  >
                    {dep.id}
                  </span>
                  <span
                    data-testid="blocks-item-desc"
                    style={{ color: textSecondary }}
                  >
                    <MathText text={dep.title} />
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
