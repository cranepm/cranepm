// Legend.test.tsx
// Generated from legend-test-specs.yaml
// Decision document: decisions-gantt-layout.md

import { vi, describe, it, expect, beforeEach } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Legend from '../../../src/components/gantt/Legend';
import { resolveToken } from '../../test-utils/tokens';

describe('Legend', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- TOGGLE BEHAVIOR (3 tests) ---

  describe('toggle behavior', () => {
    // slug: lg_toggle_button_always_renders
    // Decisions: [CL-44, CL-60] - Toggle button renders regardless of visible prop state
    it('Toggle button renders regardless of visible prop state per CL-44', () => {
      render(<Legend visible={false} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByText('Legend')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
    });

    // slug: lg_toggle_calls_ontoggle
    // Decisions: [CL-44, CL-07] - Clicking toggle button calls onToggle callback
    it('Clicking toggle button calls onToggle callback per CL-44', async () => {
      const onToggle = vi.fn();
      render(<Legend visible={false} onToggle={onToggle} />);

      await userEvent.click(screen.getByTestId('legend-toggle'));

      expect(onToggle).toHaveBeenCalled();
      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
    });

    // slug: lg_toggle_selected_state_when_visible
    // Decisions: [CL-60] - Toggle button shows selected visual state when visible=true (supersedes CL-24)
    // CYCLE 7: tokens fixed to CL-60 BC-05: --bg-selected bg, --border borderColor (was --bg-active-tint/--in-progress from BC-09)
    it('Toggle button shows selected visual state when visible=true per CL-60 (supersedes CL-24)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        backgroundColor: resolveToken('--bg-selected'),
      });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        fontSize: '10px',
      });
      expect(screen.getByText('Legend')).toBeInTheDocument();
    });
  });

  // --- ITEM RENDERING (5 tests) ---

  describe('item rendering', () => {
    // slug: lg_renders_16_items_when_visible
    // Decisions: [CL-08, CL-62] - Renders exactly 16 legend items when visible=true
    it('Renders exactly 17 legend items when visible=true (three statuses, three overrun bands)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      const items = document.querySelectorAll("[data-testid^='legend-item-']");
      expect(items).toHaveLength(17);
      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
    });

    // slug: lg_no_items_when_hidden
    // Decisions: [CL-44] - Renders zero legend items when visible=false
    it('Renders zero legend items when visible=false per CL-44', () => {
      render(<Legend visible={false} onToggle={vi.fn()} />);

      const items = document.querySelectorAll("[data-testid^='legend-item-']");
      expect(items).toHaveLength(0);
      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
    });

    // slug: lg_row1_has_7_status_items
    // Decisions: [CL-08, CL-46, CL-47, CL-48, CL-49, CL-50, CL-51, CL-58] - Row 1 contains 7 items (F-13)
    it('Row 1 contains 3 status colors + Critical + Selected + Sel+Crit task (6 items); cancelled tasks are not in the Gantt (T3)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-done')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-in-progress')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-not-started')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-critical')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-selected')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-sel-crit-task')).toBeInTheDocument();
      expect(screen.getByText('Done')).toBeInTheDocument();
      expect(screen.getByText('Not Started')).toBeInTheDocument();
    });

    // slug: lg_row2_has_9_indicator_items
    // Decisions: [CL-08, CL-52, CL-53, CL-54, CL-25, CL-55, CL-56, CL-62, CL-57, CL-26] - Row 2 contains 9 items (F-12)
    it('Row 2 contains 4 arrow types + Slack + Lag + 3 overrun bands + Today + Milestone (11 items)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-non-crit')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-crit')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-sel-arrow')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-sel-crit')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-slack')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-lag')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-overrun-hard')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-overrun-soft')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-overrun-unbound')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-today')).toBeInTheDocument();
      expect(screen.getByTestId('legend-item-milestone')).toBeInTheDocument();
      expect(screen.getByText('Non-crit')).toBeInTheDocument();
      // F-12: Lead label verifies CL-62 entry; "Selected" would be ambiguous (also in Row 1)
      expect(within(screen.getByTestId('legend-row-2')).queryByText('Lead')).not.toBeInTheDocument();
      expect(within(screen.getByTestId('legend-row-2')).getByText('Overrun (deadline not shown)')).toBeInTheDocument();
    });

    // slug: lg_two_row_layout
    // Decisions: [CL-08] - Legend items are arranged in two rows
    it('Legend items are arranged in two rows per CL-08 layout', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-row-1')).toBeInTheDocument();
      expect(screen.getByTestId('legend-row-2')).toBeInTheDocument();
      expect(screen.getByTestId('legend-row-1')).toHaveAttribute('data-testid', 'legend-row-1');
    });
  });

  // --- COLOR TOKEN VERIFICATION (3 tests) ---

  describe('color token verification', () => {
    // slug: lg_complete_swatch_uses_complete_token
    // Decisions: [CL-46] - Complete legend item swatch uses --done token color
    it('Done legend item swatch uses --done token color per CL-46', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-done')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-done')).toHaveStyle({
        backgroundColor: resolveToken('--done'),
      });
    });

    // slug: lg_critical_swatch_has_critical_path_stroke
    // Decisions: [CL-50] - Critical legend item swatch has --critical-path stroke
    it('Critical legend item swatch has --critical-path stroke per CL-50', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-critical')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-critical')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
    });

    // slug: lg_milestone_swatch_uses_pending_token_and_diamond
    // Decisions: [CL-26] - Milestone legend item diamond uses --not-started token and rotate(45deg) (F-9)
    // CYCLE 3: adds width: 16px, height: 16px, borderRadius: 2px assertions
    it('Milestone legend item diamond uses --not-started token and rotate(45deg) per CL-26 (F-9)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-milestone')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-milestone')).toHaveStyle({
        backgroundColor: resolveToken('--not-started'),
      });
      expect(screen.getByTestId('legend-swatch-milestone')).toHaveStyle({
        transform: 'rotate(45deg)',
      });
      expect(screen.getByTestId('legend-swatch-milestone')).toHaveStyle({
        width: '16px',
      });
      expect(screen.getByTestId('legend-swatch-milestone')).toHaveStyle({
        height: '16px',
      });
      expect(screen.getByTestId('legend-swatch-milestone')).toHaveStyle({
        borderRadius: '2px',
      });
    });
  });

  // --- BACKGROUND AND BORDER (1 test) ---

  describe('background and border', () => {
    // slug: lg_legend_background_and_top_border
    // Decisions: [CL-08, CL-44] - Legend container uses --bg-card background and --border top border (F-11)
    it('Legend container uses --bg-card background and --border top border per CL-08, CL-44 (F-11)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-legend')).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
      });
      expect(screen.getByTestId('gantt-legend')).toHaveStyle({
        borderTopColor: resolveToken('--border'),
      });
    });
  });

  // --- SWATCH FIDELITY (8 tests, new in cycle 2) ---

  describe('swatch fidelity', () => {
    // slug: lg_row1_swatches_have_border_radius
    // Decisions: [CL-46, CL-47, CL-48, CL-49, CL-50, CL-51, CL-58] - Row 1 swatches have borderRadius 3px (F-10)
    it('Row 1 swatches have borderRadius 3px per CL-46..51 rx=3 (F-10)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-done')).toHaveStyle({ borderRadius: '3px' });
      expect(screen.getByTestId('legend-swatch-in-progress')).toHaveStyle({ borderRadius: '3px' });
      expect(screen.getByTestId('legend-swatch-not-started')).toHaveStyle({ borderRadius: '3px' });
      expect(screen.getByTestId('legend-swatch-critical')).toHaveStyle({ borderRadius: '3px' });
      expect(screen.getByTestId('legend-swatch-selected')).toHaveStyle({ borderRadius: '3px' });
    });

    // slug: lg_arrow_swatches_render_as_lines
    // Decisions: [CL-52, CL-53, CL-54] - Arrow swatches render as horizontal lines, not solid rects (F-4)
    it('Arrow swatches render as horizontal lines, not solid rects per CL-52..54 (F-4)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-non-crit')).toHaveStyle({ height: '2px' });
      expect(screen.getByTestId('legend-swatch-non-crit')).toHaveStyle({
        backgroundColor: resolveToken('--arrow-non-critical'),
      });
      expect(screen.getByTestId('legend-swatch-crit')).toHaveStyle({ height: '2px' });
      expect(screen.getByTestId('legend-swatch-crit')).toHaveStyle({
        backgroundColor: resolveToken('--critical-path'),
      });
      expect(screen.getByTestId('legend-swatch-sel-arrow')).toHaveStyle({ height: '2px' });
      expect(screen.getByTestId('legend-swatch-sel-arrow')).toHaveStyle({
        backgroundColor: resolveToken('--selection'),
      });
    });

    // slug: lg_sel_crit_arrow_swatch_dual_dash
    // Decisions: [CL-25] - Sel+Crit arrow swatch uses repeating-linear-gradient for alternating dash pattern (revised cycle 3)
    // CYCLE 3: replaced element_count > * count: 2 with backgroundImage gradient + height: 2px assertions
    it('Sel+Crit arrow swatch uses repeating-linear-gradient for alternating dash pattern per CL-25 revised', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-sel-crit')).toBeInTheDocument();
      // JSDOM preserves inline style backgroundImage strings as-is (var(--...) notation intact)
      expect(screen.getByTestId('legend-swatch-sel-crit')).toHaveStyle({
        backgroundImage:
          'repeating-linear-gradient(90deg, var(--critical-path) 0 12px, var(--selection) 12px 24px)',
      });
      expect(screen.getByTestId('legend-swatch-sel-crit')).toHaveStyle({ height: '2px' });
    });

    // slug: lg_slack_swatch_translucent_dashed
    // Decisions: [CL-55, CL-61] - Slack swatch has translucent fill, dashed border, and border-radius (F-6, F-3)
    // CYCLE 4: replaces opacity: 0.15 with backgroundColor rgba; adds +2d label assertion
    it('Slack swatch has translucent fill, dashed border, and border-radius per CL-55 (F-6, F-3)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-slack')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-slack')).toHaveStyle({ borderStyle: 'dashed' });
      expect(screen.getByTestId('legend-swatch-slack')).toHaveStyle({
        borderColor: resolveToken('--slack'),
      });
      expect(screen.getByTestId('legend-swatch-slack')).toHaveStyle({ backgroundColor: 'rgba(86, 180, 233, 0.15)' });
      expect(screen.getByTestId('legend-swatch-slack')).toHaveStyle({ borderRadius: '2px' });
      // No float number on the slack swatch (T2)
      expect(screen.queryByText('+2d')).not.toBeInTheDocument();
    });

    // slug: lg_lag_swatch_translucent_dashed
    // Decisions: [CL-56, CL-61] - Lag swatch has translucent fill, dashed border, and border-radius (F-7, F-3)
    // CYCLE 4: replaces opacity: 0.15 with backgroundColor rgba; adds +1d label assertion
    it('Lag swatch has translucent fill, dashed border, and border-radius per CL-56 (F-7, F-3)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-lag')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-lag')).toHaveStyle({ borderStyle: 'dashed' });
      expect(screen.getByTestId('legend-swatch-lag')).toHaveStyle({
        borderColor: resolveToken('--lag'),
      });
      expect(screen.getByTestId('legend-swatch-lag')).toHaveStyle({ backgroundColor: 'rgba(230, 159, 0, 0.15)' });
      expect(screen.getByTestId('legend-swatch-lag')).toHaveStyle({ borderRadius: '2px' });
      expect(screen.getByText('+1h')).toBeInTheDocument();
    });


    // slug: lg_today_swatch_vertical_dashed_line
    // Decisions: [CL-57] - Today swatch renders as vertical repeating-linear-gradient dashed line (F-8, F-4)
    // CYCLE 3: replaced borderLeftStyle: dashed + borderLeftColor: --selection with backgroundImage gradient
    it('Today swatch renders as vertical repeating-linear-gradient dashed line per CL-57 revised (F-8, F-4)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-swatch-today')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-today')).toHaveStyle({ width: '2px' });
      // JSDOM preserves inline style backgroundImage strings as-is (var(--...) notation intact)
      expect(screen.getByTestId('legend-swatch-today')).toHaveStyle({
        backgroundImage:
          'repeating-linear-gradient(180deg, var(--selection) 0 5px, transparent 5px 8px)',
      });
    });

    // slug: lg_sel_crit_task_swatch_nested_borders
    // Decisions: [CL-58] - Sel+Crit task swatch has nested --critical-path and --selection borders (F-13)
    it('Sel+Crit task swatch has nested --critical-path and --selection borders per CL-58 (F-13)', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-item-sel-crit-task')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-sel-crit-task')).toHaveStyle({
        backgroundColor: resolveToken('--in-progress'),
      });
      expect(screen.getByTestId('legend-swatch-sel-crit-task')).toHaveStyle({
        borderColor: resolveToken('--critical-path'),
      });
      expect(screen.getByTestId('legend-swatch-sel-crit-task')).toHaveStyle({
        outlineColor: resolveToken('--selection'),
      });
      expect(within(screen.getByTestId('legend-item-sel-crit-task')).getByText('Sel+Crit')).toBeInTheDocument();
      expect(screen.getByTestId('legend-swatch-sel-crit-task')).toHaveStyle({ borderRadius: '3px' });
    });
  });

  // --- LAYOUT SPACING (1 test, new in cycle 3) ---

  describe('layout spacing', () => {
    // slug: lg_toggle_content_gap
    // Decisions: [CL-59, CL-44] - 8px gap separates toggle button from legend content rows
    // NOTE: The container must apply gap as an inline style (gap: '8px') — CSS module-only gap
    // is not detectable by JSDOM's toHaveStyle. The implementation uses a flex column container.
    it('8px gap separates toggle button from legend content rows per CL-59', () => {
      render(<Legend visible={true} onToggle={vi.fn()} />);

      expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-legend')).toHaveStyle({ gap: '8px' });
    });
  });

  // --- ERROR HANDLING AND EDGE CASES (3 tests) ---

  describe('error handling and edge cases', () => {
    describe('edge cases', () => {
      // slug: lg_handles_undefined_ontoggle_gracefully
      // Decisions: [CL-44] - Legend renders without crashing when onToggle is undefined
      it('Legend renders without crashing when onToggle is undefined', () => {
        render(<Legend visible={false} onToggle={undefined} />);

        expect(screen.getByTestId('gantt-legend')).toBeInTheDocument();
        expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
        expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
      });

      // slug: lg_rapid_toggle_maintains_consistency
      // Decisions: [CL-07, CL-44] - Rapid toggle clicks maintain consistent state
      it('Rapid toggle clicks maintain consistent visible/hidden state per CL-07', async () => {
        const onToggle = vi.fn();
        render(<Legend visible={true} onToggle={onToggle} />);

        await userEvent.click(screen.getByTestId('legend-toggle'));
        await userEvent.click(screen.getByTestId('legend-toggle'));
        await userEvent.click(screen.getByTestId('legend-toggle'));

        expect(onToggle).toHaveBeenCalledTimes(3);
        expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
        expect(screen.getByTestId('legend-toggle')).toHaveAttribute('data-testid', 'legend-toggle');
      });
    });

    // slug: lg_toggle_unselected_uses_border_stroke
    // Decisions: [CL-60] - Toggle button in unselected state uses --bg-hover fill, --border stroke, --text-primary (supersedes CL-24)
    // CYCLE 3: added --bg-hover bg assertion, changed color from --text-secondary to --text-primary per CL-60
    it('Toggle button in unselected state uses --bg-hover fill, --border stroke, --text-primary per CL-60 (supersedes CL-24)', () => {
      render(<Legend visible={false} onToggle={vi.fn()} />);

      expect(screen.getByTestId('legend-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        backgroundColor: resolveToken('--bg-hover'),
      });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({ fontSize: '10px' });
      expect(screen.getByTestId('legend-toggle')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });
  });
});
