import { useDashboardContext, type Task } from '../context/DashboardContext';
import { link as linkColor, textPrimary } from '../tokens';
import { resourceLabel } from '../utils/ownerDisplay';
import MathText from './MathText';

export interface HeldUpByProps {
  /** The hold, as the contract carries it (computed by the engine). */
  heldUpBy: NonNullable<Task['heldUpBy']>;
  /** The test id of the link that opens the holding task. */
  linkTestId: string;
  /** The test id of the holding task's title. */
  titleTestId?: string;
}

/**
 * What held a task up, in one form for both kinds: the kind, its key in parentheses, then the title
 * of the holding task, and the link is always the part in parentheses.
 * "Dependency (<id>) <title>" for a dependency, the id opening that task; "Resource (<resource>)
 * <title>" for a resource, the resource's name opening the task that was using it, the title that
 * task's. The task card and the task detail both show it.
 */
export default function HeldUpBy({ heldUpBy, linkTestId, titleTestId }: HeldUpByProps) {
  const { getTaskById, selectTask, humanName } = useDashboardContext();
  const holder = getTaskById(heldUpBy.task);
  const isDependency = heldUpBy.kind === 'dependency';
  const open = (e: React.SyntheticEvent) => {
    e.stopPropagation();
    selectTask(heldUpBy.task);
  };
  const link = (content: React.ReactNode) => (
    <span
      data-testid={linkTestId}
      role="link"
      tabIndex={0}
      onClick={open}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          open(e);
        }
      }}
      style={{ color: linkColor, fontWeight: 'bold', cursor: 'pointer', textDecoration: 'underline' }}
    >
      {content}
    </span>
  );
  const title = holder && (
    <span data-testid={titleTestId} style={{ color: textPrimary }}>
      <MathText>{holder.title}</MathText>
    </span>
  );
  // The holding task's title is shown when it is in the file; the key in parentheses always is.
  const key = isDependency ? heldUpBy.task : resourceLabel(heldUpBy.resource ?? '', humanName);
  return (
    <span data-kind={heldUpBy.kind}>
      {isDependency ? 'Dependency' : 'Resource'} ({link(key)})
      {title && (
        <>
          {' '}
          {title}
        </>
      )}
    </span>
  );
}
