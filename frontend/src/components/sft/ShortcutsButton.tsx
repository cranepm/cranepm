import { useState } from 'react';
import { border, bgPage, bgHover, textPrimary, textSecondary } from '../../tokens';

export interface ShortcutsButtonProps {
  onShowShortcuts: () => void;
}

export default function ShortcutsButton({ onShowShortcuts }: ShortcutsButtonProps) {
  const [hovered, setHovered] = useState(false);

  return (
    <button
      data-testid="sft-shortcuts-button"
      onClick={onShowShortcuts}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        width: '28px',
        height: '28px',
        borderColor: border,
        borderWidth: '1px',
        borderStyle: 'solid',
        backgroundColor: hovered ? bgHover : bgPage,
        color: hovered ? textPrimary : textSecondary,
        borderRadius: '4px',
        padding: 0,
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: '14px',
        fontWeight: 600,
      }}
    >
      ?
    </button>
  );
}
