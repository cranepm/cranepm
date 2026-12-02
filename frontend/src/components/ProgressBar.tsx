import React from 'react';
import { bgRowAlt, done, inProgress, textSecondary } from '../tokens';
import { percentLabel } from '../utils/percent';

// One fill for percent complete (contract `percentComplete`, 0 to 100): the in-progress
// colour below 100 %, and at 100 % the done colour the completed type icons use.
// The label shows the percentage rounded to a whole number; the fill's width and its colour
// read the value as the file gives it.

type Size = 'tiny' | 'small' | 'medium';

export interface ProgressBarProps {
  current: number;
  size: Size;
  showLabel?: boolean;
}

const sizeHeightMap: Record<Size, string> = {
  tiny: '4px',
  small: '12px',
  medium: '20px',
};

function ProgressBar({ current, size, showLabel = true }: ProgressBarProps): React.JSX.Element {
  const fillColor = current >= 100 ? done : inProgress;
  return (
    <div data-testid="progressbar" data-size={size}>
      <div
        data-testid="bar-container"
        style={{
          position: 'relative',
          overflow: 'hidden',
          height: sizeHeightMap[size],
          backgroundColor: bgRowAlt,
          borderRadius: '4px',
        }}
      >
        <div
          data-testid="coverage-fill"
          style={{
            width: `${current}%`,
            backgroundColor: fillColor,
            height: '100%',
            transition: 'width 0.3s ease',
            borderRadius: '4px 0 0 4px',
          }}
        />
      </div>
      {showLabel && (
        <div
          data-testid="label-row"
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            marginTop: '4px',
            fontSize: '13px',
            color: textSecondary,
          }}
        >
          <span data-testid="percentage-text" style={{ fontWeight: 600, color: fillColor }}>
            {percentLabel(current)}
          </span>
        </div>
      )}
    </div>
  );
}

export default ProgressBar;
