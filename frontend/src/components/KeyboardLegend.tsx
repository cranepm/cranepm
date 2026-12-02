import { useEffect, useRef, useState } from 'react';
import {
  bgCard,
  bgHover,
  border,
  textMuted,
  textPrimary,
  textSecondary,
} from '../tokens';
import { SHORTCUTS_BY_TAB } from './keyboardShortcuts';
import type { TabId } from '../context/DashboardContext';

export interface KeyboardLegendProps {
  open: boolean;
  onClose: () => void;
  /** The active tab: the legend lists exactly the keys that tab handles. Defaults to the Gantt. */
  tab?: TabId;
}



export default function KeyboardLegend({ open, onClose, tab = 'gantt' }: KeyboardLegendProps) {
  const SHORTCUTS = SHORTCUTS_BY_TAB[tab];
  const [closeHovered, setCloseHovered] = useState(false);
  const popoverRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        onClose();
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      data-testid="keyboard-legend"
      ref={popoverRef}
      style={{
        position: 'fixed',
        right: '24px',
        top: '60px',
        width: '320px',
        maxHeight: '400px',
        overflowY: 'auto',
        zIndex: 200,
        backgroundColor: bgCard,
        border: `1px solid ${border}`,
        borderRadius: '8px',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.4)',
        padding: '16px 20px',
      }}
    >
        <div
          data-testid="keyboard-legend-header"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            marginBottom: '12px',
            paddingBottom: '8px',
            borderBottom: `1px solid ${border}`,
          }}
        >
          <span
            data-testid="keyboard-legend-title"
            style={{
              fontSize: '14px',
              fontWeight: 600,
              color: textPrimary,
            }}
          >
            Keyboard Shortcuts
          </span>
          <button
            data-testid="keyboard-legend-close"
            onClick={onClose}
            onMouseEnter={() => setCloseHovered(true)}
            onMouseLeave={() => setCloseHovered(false)}
            style={{
              backgroundColor: closeHovered ? bgHover : 'transparent',
              color: closeHovered ? textPrimary : textSecondary,
              border: 'none',
              cursor: 'pointer',
              borderRadius: '4px',
              width: '22px',
              height: '22px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '14px',
              fontFamily: 'inherit',
              lineHeight: '1',
              padding: 0,
            }}
          >
            ✕
          </button>
        </div>

        <div
          data-testid="keyboard-legend-grid"
          style={{
            display: 'grid',
            gridTemplateColumns: '140px 1fr',
            gap: '4px 12px',
            alignItems: 'center',
          }}
        >
          {SHORTCUTS.map((group) => [
            <div
              key={`heading-${group.category}`}
              className="kl-category-heading"
              style={{
                gridColumn: '1 / -1',
                fontSize: '11px',
                fontWeight: 600,
                color: textMuted,
                textTransform: 'uppercase' as const,
                letterSpacing: '0.5px',
                paddingTop: group === SHORTCUTS[0] ? '0' : '8px',
                paddingBottom: '2px',
              }}
            >
              {group.category}
            </div>,
            ...group.items.map((item) => [
              <div
                key={`keys-${item.description}`}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '3px',
                  justifyContent: 'flex-end',
                }}
              >
                {item.keys.map((key, i) => {
                  const isSep = item.sep?.[i] ?? false;
                  if (isSep) {
                    return (
                      <span key={`sep-${i}`} style={{ color: textMuted, fontSize: '11px' }}>
                        {key}
                      </span>
                    );
                  }
                  return (
                    <kbd
                      key={`kbd-${i}`}
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        minWidth: '24px',
                        height: '22px',
                        padding: '0 6px',
                        backgroundColor: bgHover,
                        border: `1px solid ${border}`,
                        borderBottomWidth: '2px',
                        color: textPrimary,
                        borderRadius: '4px',
                        fontSize: '11px',
                        fontFamily: "'SF Mono', 'Fira Code', 'Cascadia Code', monospace",
                        whiteSpace: 'nowrap' as const,
                      }}
                    >
                      {key}
                    </kbd>
                  );
                })}
              </div>,
              <span
                key={`desc-${item.description}`}
                className="kl-desc"
                style={{
                  color: textSecondary,
                  fontSize: '13px',
                }}
              >
                {item.description}
              </span>,
            ]),
          ])}
        </div>
    </div>
  );
}
