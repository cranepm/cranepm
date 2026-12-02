// FilterButton.test.tsx
// Generated from sft-filterbutton-test-specs.yaml
// BC tests from button-contract-test-specs.yaml
// Decision documents: decisions-sharedfiltertoolbar.md, decisions-button-contract.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FilterButton from '../../../src/components/sft/FilterButton';
import { resolveToken } from '../../test-utils/tokens';

describe('FilterButton', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: STRUCTURE (3 tests) ---

  describe('rendering: structure', () => {
    // id: fb_renders_label
    // Decisions: [SFT-16, SFT-120]
    it('Renders \'Filters\' label text with data-testid=\'sft-filters-button\'', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByTestId('sft-filters-button')).toBeInTheDocument();
      expect(screen.getByText('Filters')).toBeInTheDocument();
    });

    // id: fb_renders_chevron
    // Decisions: [SFT-91, SFT-120]
    it('Renders a chevron indicator with data-testid=\'filter-chevron\'', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByTestId('filter-chevron')).toBeInTheDocument();
      expect(screen.getByText('Filters')).toBeInTheDocument();
    });

    // id: fb_single_button_element
    // Decisions: [SFT-120, SFT-128]
    it('FilterButton root is a <button> element, not a wrapper div', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      const el = screen.getByTestId('sft-filters-button');
      expect(el.tagName).toBe('BUTTON');
    });
  });

  // --- BADGE VISIBILITY (2 tests, revised SFT-25 diff-from-defaults) ---

  describe('badge visibility', () => {
    // id: fb_badge_visible_when_customized
    // Decisions: [SFT-25, SFT-26, SFT-87, SFT-120]
    it('Badge renders when filterBadgeCount > 0 (filters differ from defaults)', () => {
      render(
        <FilterButton
          filterBadgeCount={3}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByTestId('filter-badge')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // id: fb_badge_hidden_at_defaults
      // Decisions: [SFT-25, SFT-26, SFT-120]
      it('Badge is absent when filterBadgeCount === 0 (all toggles at defaults)', () => {
        render(
          <FilterButton
            filterBadgeCount={0}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        expect(screen.queryByTestId('filter-badge')).not.toBeInTheDocument();
      });
    });
  });

  // --- CHEVRON ROTATION (2 tests) ---

  describe('chevron rotation', () => {
    // id: fb_chevron_rotated_when_open
    // Decisions: [SFT-91, SFT-120]
    it('Chevron rotates 180deg when filterPanelOpen is true', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={true}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      expect(screen.getByTestId('filter-chevron')).toHaveStyle({ transform: 'rotate(180deg)' });
    });

    // id: fb_chevron_not_rotated_when_closed
    // Decisions: [SFT-91, SFT-120]
    it('Chevron has no rotation when filterPanelOpen is false', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      expect(screen.getByTestId('filter-chevron')).toHaveStyle({ transform: 'none' });
    });
  });

  // --- INTERACTION (1 test) ---

  describe('interaction', () => {
    // id: fb_click_calls_ontoggle
    // Decisions: [SFT-120]
    it('Clicking FilterButton calls onToggle callback', () => {
      const onToggle = vi.fn();
      render(
        <FilterButton
          filterBadgeCount={3}
          filterPanelOpen={false}
          onToggle={onToggle}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('sft-filters-button'));
      expect(onToggle).toHaveBeenCalled();
    });
  });

  // --- VISUAL: TOKEN VERIFICATION (4 tests) ---

  describe('visual: token verification', () => {
    // id: fb_visual_badge_background_token
    // Decisions: [SFT-105, SFT-27]
    it('Badge uses --in-progress background token', () => {
      render(
        <FilterButton
          filterBadgeCount={3}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.getByTestId('filter-badge')).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
    });

    // id: fb_visual_badge_pill_shape
    // Decisions: [SFT-105, SFT-117]
    it('Badge has 9px border-radius (half of 18px height per SFT-117)', () => {
      render(
        <FilterButton
          filterBadgeCount={3}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.getByTestId('filter-badge')).toHaveStyle({ borderRadius: '9px' });
      expect(screen.getByTestId('filter-badge')).toHaveStyle({ height: '18px' });
    });

    // id: fb_visual_button_styling
    // Decisions: [SFT-128, SFT-120]
    it('Button has --bg-row-alt bg, --border border, 28px height, --text-primary color per SFT-128', () => {
      render(
        <FilterButton
          filterBadgeCount={0}
          filterPanelOpen={false}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      const btn = screen.getByTestId('sft-filters-button');
      expect(btn).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
      expect(btn).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(btn).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(btn).toHaveStyle({ height: '28px' });
      expect(btn).toHaveStyle({ borderRadius: '4px' });
    });

    // id: fb_visual_expanded_state
    // Decisions: [SFT-128]
    it('Expanded filter button uses --bg-card background and --in-progress border', () => {
      render(
        <FilterButton
          filterBadgeCount={3}
          filterPanelOpen={true}
          onToggle={vi.fn()}
        />
      );
      expect(screen.getByText('Filters')).toBeInTheDocument();
      expect(screen.getByTestId('sft-filters-button')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(screen.getByTestId('sft-filters-button')).toHaveStyle({ borderColor: resolveToken('--in-progress') });
    });
  });

  // --- BC: BUTTON CONTRACT COMPLIANCE (6 tests) ---
  // From button-contract-test-specs.yaml
  // These tests verify FilterButton complies with the cross-cutting
  // button token contract defined in decisions-button-contract.md

  describe('BC: button contract compliance', () => {

    // --- SECONDARY/TOOLBAR BUTTON TOKENS (2 tests) ---

    describe('secondary button tokens', () => {
      // Decisions: [BC-03, BC-01] - Secondary button bg and color tokens
      it('FilterButton has transparent bg and textSecondary color per BC-03', () => {
        render(
          <FilterButton
            filterBadgeCount={10}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        expect(button).toHaveStyle({ backgroundColor: 'transparent' });
        expect(button).toHaveStyle({ color: resolveToken('--text-secondary') });
      });

      // Decisions: [BC-03, BC-01] - Secondary button border and cursor
      it('FilterButton has border token and cursor pointer per BC-01', () => {
        render(
          <FilterButton
            filterBadgeCount={10}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        expect(button).toHaveStyle({ borderColor: resolveToken('--border') });
        expect(button).toHaveStyle({ cursor: 'pointer' });
      });
    });

    // --- ACTIVE STATE TOKENS (1 test) ---

    describe('active state tokens', () => {
      // Decisions: [BC-05, BC-01] - Active/expanded button uses bgSelected
      it('Expanded FilterButton uses bgSelected backgroundColor per BC-05', () => {
        render(
          <FilterButton
            filterBadgeCount={7}
            filterPanelOpen={true}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        expect(button).toHaveStyle({ backgroundColor: resolveToken('--bg-selected') });
        expect(button).toHaveStyle({ color: resolveToken('--text-primary') });
      });
    });

    // --- HOVER BEHAVIOR (2 tests) ---

    describe('hover behavior', () => {
      // Decisions: [BC-07, BC-03] - Secondary button hover elevates bg
      it('Secondary button hover elevates bg to bgHover per BC-07', async () => {
        const user = userEvent.setup();
        render(
          <FilterButton
            filterBadgeCount={10}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        await user.hover(button);
        expect(button).toHaveStyle({ backgroundColor: resolveToken('--bg-hover') });
      });

      // Decisions: [BC-07, BC-03] - Secondary button hover elevates color
      it('Secondary button hover elevates color to textPrimary per BC-07', async () => {
        const user = userEvent.setup();
        render(
          <FilterButton
            filterBadgeCount={10}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        await user.hover(button);
        expect(button).toHaveStyle({ color: resolveToken('--text-primary') });
      });
    });

    // --- BROKEN BUTTON COVERAGE (1 test) ---

    describe('edge cases', () => {
      // Decisions: [BC-08, BC-01] - FilterButton color must not use 'inherit'
      it('FilterButton color is explicit token, never \'inherit\'', () => {
        render(
          <FilterButton
            filterBadgeCount={10}
            filterPanelOpen={false}
            onToggle={vi.fn()}
          />
        );
        expect(screen.getByText('Filters')).toBeInTheDocument();
        const button = screen.getByTestId('filter-button');
        expect(button).toHaveStyle({ color: resolveToken('--text-secondary') });
      });
    });
  });
});
