import { useState, type ReactNode } from 'react';
import { bgCard, border, textPrimary, textSecondary } from '../tokens';

export interface FoldPanelProps {
  /** Names the panel in tests and in the folded header. */
  id: string;
  title: ReactNode;
  /** A short note beside the title, such as a count. */
  aside?: ReactNode;
  defaultOpen?: boolean;
  children: ReactNode;
}

/** A panel that folds to its header. */
export default function FoldPanel({ id, title, aside, defaultOpen = true, children }: FoldPanelProps) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section
      data-testid={`panel-${id}`}
      data-open={open}
      style={{
        backgroundColor: bgCard,
        borderColor: border,
        borderWidth: '1px',
        borderStyle: 'solid',
        borderRadius: '6px',
        minWidth: 0,
      }}
    >
      <button
        type="button"
        data-testid={`panel-${id}-toggle`}
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          width: '100%',
          padding: '8px 12px',
          background: 'transparent',
          border: 'none',
          color: textPrimary,
          fontSize: '14px',
          fontWeight: 600,
          fontFamily: 'inherit',
          cursor: 'pointer',
          textAlign: 'left',
        }}
      >
        <span aria-hidden style={{ color: textSecondary, width: '10px' }}>{open ? '▾' : '▸'}</span>
        <span style={{ flex: 1 }}>{title}</span>
        {aside !== undefined && <span style={{ color: textSecondary, fontWeight: 400, fontSize: '13px' }}>{aside}</span>}
      </button>
      {open && <div style={{ padding: '0 12px 12px' }}>{children}</div>}
    </section>
  );
}
