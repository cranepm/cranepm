import { useState } from 'react';
import {
  textPrimary,
  inProgress,
  bgRowAlt,
  border,
} from '../../tokens';

const ZOOM_LEVELS = ['Year', 'Quarter', 'Month', 'Week', 'Day'];

export interface SFTZoomControlsProps {
  zoomLevel: string;
  onZoomChange: (level: string) => void;
}

export default function SFTZoomControls({
  zoomLevel,
  onZoomChange,
}: SFTZoomControlsProps) {
  const [dropdownHovered, setDropdownHovered] = useState(false);

  return (
    <div data-testid="sft-zoom-controls">
      <span data-testid="sft-zoom-dropdown">
      <select
        data-testid="zoom-dropdown"
        value={zoomLevel}
        onChange={(e) => onZoomChange(e.target.value)}
        onMouseEnter={() => setDropdownHovered(true)}
        onMouseLeave={() => setDropdownHovered(false)}
        style={{
          backgroundColor: bgRowAlt,
          borderColor: dropdownHovered ? inProgress : border,
          borderStyle: 'solid',
          borderWidth: '1px',
          borderRadius: '4px',
          padding: '6px 28px 6px 10px',
          color: textPrimary,
          fontSize: '13px',
          cursor: 'pointer',
          appearance: 'none',
          backgroundImage: "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23999' d='M3 4.5L6 8l3-3.5H3z'/%3E%3C/svg%3E\")",
          backgroundRepeat: 'no-repeat',
          backgroundPosition: 'right 8px center',
        }}
      >
        {ZOOM_LEVELS.map((level) => (
          <option key={level} data-testid={`zoom-option-${level}`} value={level}>
            {level}
          </option>
        ))}
      </select>
      </span>
    </div>
  );
}
