import { useState } from 'react';
import {
  inProgress,
  bgRowAlt,
  bgCard,
  bgHover,
  bgSelected,
  border,
  textPrimary,
  textSecondary,
} from '../../tokens';

export interface FilterButtonProps {
  filterBadgeCount: number;
  filterPanelOpen: boolean;
  onToggle: () => void;
}

export default function FilterButton({
  filterBadgeCount,
  filterPanelOpen,
  onToggle,
}: FilterButtonProps) {
  const [hovered, setHovered] = useState(false);
  // The count is of the filter chips that differ from their defaults.
  const showBadge = filterBadgeCount > 0;

  const buttonBg = filterPanelOpen ? bgCard : bgRowAlt;
  const buttonBorderColor = filterPanelOpen ? inProgress : border;
  const outerRadius = filterPanelOpen ? '4px 4px 0 0' : '4px';

  let innerBg: string = 'transparent';
  let innerColor: string = textSecondary;

  if (filterPanelOpen) {
    innerBg = bgSelected;
    innerColor = textPrimary;
  } else if (hovered) {
    innerBg = bgHover;
    innerColor = textPrimary;
  }

  return (
    <button
      data-testid="sft-filters-button"
      onClick={onToggle}
      style={{
        backgroundColor: buttonBg,
        borderColor: buttonBorderColor,
        borderWidth: '1px',
        borderStyle: 'solid',
        height: '28px',
        borderRadius: outerRadius,
        cursor: 'pointer',
        display: 'inline-flex',
        alignItems: 'center',
        gap: '8px',
        color: textPrimary,
        fontSize: '13px',
        padding: '0',
      }}
    >
      <span
        data-testid="filter-button"
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        style={{
          backgroundColor: innerBg,
          color: innerColor,
          borderColor: border,
          borderWidth: '1px',
          borderStyle: 'solid',
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '6px 12px',
          borderRadius: 'inherit',
          height: '100%',
        }}
      >
        Filters
        {showBadge && (
          <span
            data-testid="filter-badge"
            style={{
              backgroundColor: inProgress,
              color: textPrimary,
              borderRadius: '9px',
              height: '18px',
              minWidth: '18px',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '11px',
              fontWeight: 600,
              padding: '0 6px',
            }}
          >
            {filterBadgeCount}
          </span>
        )}
        <span
          data-testid="filter-chevron"
          style={{
            fontSize: '10px',
            transform: filterPanelOpen ? 'rotate(180deg)' : 'none',
            display: 'inline-block',
          }}
        >
          &#9660;
        </span>
      </span>
    </button>
  );
}
