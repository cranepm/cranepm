// ButtonContract.test.tsx
// Generated from button-contract-test-specs.yaml
// Decision document: decisions-button-contract.md
// Cross-cutting button token contract compliance tests

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import SharedFilterToolbar from '../../src/components/SharedFilterToolbar';

const defaultProps = {
  projects: [{ id: 'proj-a', name: 'Project Alpha' }],
  selectedProjectIds: [] as string[],
  onProjectChange: vi.fn(),
  zoomLevel: 'Month',
  onZoomChange: vi.fn(),
  currentDate: '2026-01-15',
  onDateChange: vi.fn(),
  filterState: {
    status: { in_progress: true, not_started: true, done: false, cancelled: false },
    show: { criticalPath: true, today: true, slack: false },
    taskTypes: { code: true, papers: true, analysis: true, documentation: true, conference: true, meeting: true, committee: true, review: true, paperwork: true, training: true },
    categories: { software: true, infrastructure: true, research: true, proposal: true, service: true, travel: true, admin: true },
  },
  onFilterChange: vi.fn(),
  filterBadgeCount: 0,
  searchQuery: '',
  onSearchChange: vi.fn(),
  searchOptions: { caseSensitive: false },
  onSearchOptionsChange: vi.fn(),
  onShowShortcuts: vi.fn(),
  taskTypes: ['code'],
  projectCategories: ['research'],
  today: '2026-01-15',
};

describe('ButtonContract: SharedFilterToolbar', () => {

  describe('edge cases', () => {

    // id: bc_all_sft_buttons_have_background_color
    // Decisions: [BC-01, BC-08] - Every SFT button has backgroundColor
    it('Every button in SharedFilterToolbar has explicit backgroundColor', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('shared-filter-toolbar')).toBeInTheDocument();
      const toolbar = screen.getByTestId('shared-filter-toolbar');
      const buttons = Array.from(toolbar.querySelectorAll('button'));
      expect(buttons.length).toBeGreaterThan(0);
      buttons.forEach((button) => {
        const style = window.getComputedStyle(button);
        expect(style.backgroundColor).not.toBe('');
        // Unstyled browser default (transparent) should not be present
        expect(style.backgroundColor).not.toBe('rgba(0, 0, 0, 0)');
      });
    });

    // id: bc_all_sft_buttons_have_explicit_color
    // Decisions: [BC-01, BC-08] - Every SFT button has explicit color
    it('Every button in SharedFilterToolbar has explicit color token', () => {
      render(<SharedFilterToolbar {...defaultProps} />);
      expect(screen.getByTestId('shared-filter-toolbar')).toBeInTheDocument();
      const toolbar = screen.getByTestId('shared-filter-toolbar');
      const buttons = Array.from(toolbar.querySelectorAll('button'));
      expect(buttons.length).toBeGreaterThan(0);
      buttons.forEach((button) => {
        const style = window.getComputedStyle(button);
        // Browser default black text on dark bg is the broken pattern
        expect(style.color).not.toBe('rgb(0, 0, 0)');
      });
    });

  });

});
