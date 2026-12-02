// ProgressBar.test.tsx
// One neutral fill for percent complete (contract `percentComplete`, 0 to 100).
// Threshold colouring, the target marker and the no-data state are gone: health
// judgements are CLI output in V1, and percentComplete is never null.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import ProgressBar from '../../src/components/ProgressBar';
import { resolveToken } from '../test-utils/tokens';

describe('ProgressBar', () => {
  describe('core visual structure', () => {
    it('renders the bar and the percentage label', () => {
      render(<ProgressBar current={75} size="medium" />);
      expect(screen.getByTestId('progressbar')).toBeInTheDocument();
      expect(screen.getByTestId('coverage-fill')).toBeInTheDocument();
      expect(screen.getByText('75%')).toBeInTheDocument();
    });

    it('fill width matches the current percentage', () => {
      render(<ProgressBar current={65} size="medium" />);
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ width: '65%' });
    });

    it('percentage text is visible by default and when showLabel is true', () => {
      const { unmount } = render(<ProgressBar current={87} size="medium" />);
      expect(screen.getByText('87%')).toBeInTheDocument();
      unmount();
      render(<ProgressBar current={87} size="medium" showLabel={true} />);
      expect(screen.getByText('87%')).toBeInTheDocument();
    });

    it('percentage text is hidden when showLabel is false', () => {
      render(<ProgressBar current={87} size="medium" showLabel={false} />);
      expect(screen.queryByText('87%')).not.toBeInTheDocument();
    });

    it('renders no target marker and no status attribute', () => {
      render(<ProgressBar current={40} size="medium" />);
      expect(screen.queryByTestId('target-marker')).not.toBeInTheDocument();
      expect(screen.getByTestId('progressbar')).not.toHaveAttribute('data-status');
    });
  });

  describe('boundary values', () => {
    it("shows '0%' and an empty bar at 0", () => {
      render(<ProgressBar current={0} size="medium" />);
      expect(screen.getByText('0%')).toBeInTheDocument();
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ width: '0%' });
    });

    it("shows '100%' and a full bar at 100", () => {
      render(<ProgressBar current={100} size="medium" />);
      expect(screen.getByText('100%')).toBeInTheDocument();
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ width: '100%' });
    });
  });

  describe('the label', () => {
    it('shows the percentage rounded to a whole number, the fill as the file gives it', () => {
      render(<ProgressBar current={33.33333333333333} size="small" />);
      expect(screen.getByTestId('percentage-text').textContent).toBe('33%');
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ width: '33.33333333333333%' });
    });

    it('rounds half up, and keeps the in-progress colour below 100 though the label rounds to it', () => {
      const { unmount } = render(<ProgressBar current={62.5} size="small" />);
      expect(screen.getByTestId('percentage-text').textContent).toBe('63%');
      unmount();
      render(<ProgressBar current={99.6} size="small" />);
      expect(screen.getByTestId('percentage-text').textContent).toBe('100%');
      expect(screen.getByTestId('percentage-text')).toHaveStyle({ color: resolveToken('--in-progress') });
    });
  });

  describe('size variants', () => {
    it('tiny, small and medium set the bar height', () => {
      const heights = { tiny: '4px', small: '12px', medium: '20px' } as const;
      for (const [size, height] of Object.entries(heights) as [keyof typeof heights, string][]) {
        const { unmount } = render(<ProgressBar current={50} size={size} />);
        expect(screen.getByTestId('bar-container')).toHaveStyle({ height });
        expect(screen.getByTestId('progressbar')).toHaveAttribute('data-size', size);
        unmount();
      }
    });
  });

  describe('fill colour', () => {
    it('below 100 % the fill uses the in-progress colour, with no thresholds', () => {
      for (const current of [5, 50, 95, 99]) {
        const { unmount } = render(<ProgressBar current={current} size="medium" />);
        expect(screen.getByTestId('coverage-fill')).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
        expect(screen.getByTestId('percentage-text')).toHaveStyle({ color: resolveToken('--in-progress') });
        unmount();
      }
    });

    // T4: a complete bar is green, like the completed type icons.
    it('at 100 % the fill and its label use the done colour', () => {
      render(<ProgressBar current={100} size="medium" />);
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ backgroundColor: resolveToken('--done') });
      expect(screen.getByTestId('percentage-text')).toHaveStyle({ color: resolveToken('--done') });
    });
  });

  describe('style and layout', () => {
    it('fill animates its width', () => {
      render(<ProgressBar current={75} size="medium" />);
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ transition: 'width 0.3s ease' });
    });

    it('track uses --bg-row-alt with 4px corners; the fill rounds its left corners', () => {
      render(<ProgressBar current={75} size="medium" />);
      expect(screen.getByTestId('bar-container')).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt'), borderRadius: '4px' });
      expect(screen.getByTestId('coverage-fill')).toHaveStyle({ borderRadius: '4px 0 0 4px' });
    });

    it('label row is a flex row, 13px, --text-secondary, 4px below the bar; percentage is semibold', () => {
      render(<ProgressBar current={75} size="medium" />);
      const labelRow = screen.getByTestId('label-row');
      expect(labelRow).toHaveStyle({ display: 'flex', justifyContent: 'space-between', marginTop: '4px', fontSize: '13px', color: resolveToken('--text-secondary') });
      expect(screen.getByTestId('percentage-text')).toHaveStyle({ fontWeight: '600' });
    });

    it('label row is a sibling of the bar container, not inside it', () => {
      render(<ProgressBar current={75} size="medium" />);
      const wrapper = screen.getByTestId('progressbar');
      expect(screen.getByTestId('label-row').parentElement).toBe(wrapper);
      expect(screen.getByTestId('coverage-fill').parentElement).toBe(screen.getByTestId('bar-container'));
    });
  });
});
