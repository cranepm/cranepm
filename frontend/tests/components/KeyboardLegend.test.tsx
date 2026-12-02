import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import KeyboardLegend from '../../src/components/KeyboardLegend';
import { resolveToken } from '../test-utils/tokens';

describe('KeyboardLegend', () => {
  // --- VISIBILITY (2 tests) ---

  describe('visibility', () => {
    // id: kl_not_rendered_when_closed, Decisions: [KL-01]
    it('returns null when open is false', () => {
      const { container } = render(<KeyboardLegend open={false} onClose={vi.fn()} />);
      expect(screen.queryByTestId('keyboard-legend')).not.toBeInTheDocument();
      expect(screen.queryByText('Keyboard Shortcuts')).not.toBeInTheDocument();
      expect(container.childElementCount).toBe(0);
    });

    // id: kl_rendered_when_open, Decisions: [KL-01, KL-05, KL-15]
    it('renders overlay when open is true', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      expect(screen.getByTestId('keyboard-legend')).toBeInTheDocument();
      expect(screen.getByText('Keyboard Shortcuts')).toBeVisible();
    });
  });

  // --- OVERLAY STRUCTURE (4 tests) ---

  describe('overlay structure', () => {
    // id: kl_popover_styles, Decisions: [KL-03] — updated for popover (U-16)
    it('popover has fixed positioning and z-index 200', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const popover = screen.getByTestId('keyboard-legend');
      expect(popover).toHaveStyle({ position: 'fixed' });
      expect(popover).toHaveStyle({ zIndex: '200' });
    });

    // id: kl_card_background, Decisions: [KL-04] — popover IS the card (U-16)
    it('popover uses bgCard background, 8px radius, and correct padding', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const popover = screen.getByTestId('keyboard-legend');
      expect(popover).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(popover).toHaveStyle({ borderRadius: '8px' });
      expect(popover).toHaveStyle({ padding: '16px 20px' });
    });

    // id: kl_title_text_and_close_button, Decisions: [KL-05, KL-06, KL-15]
    it('header displays title with close button', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      expect(screen.getByText('Keyboard Shortcuts')).toBeVisible();
      expect(screen.getByTestId('keyboard-legend-close')).toBeInTheDocument();
    });

    // id: kl_close_button_bc04_tokens, Decisions: [KL-06]
    it('close button follows full BC-04/BC-01 token contract', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const closeBtn = screen.getByTestId('keyboard-legend-close');
      expect(closeBtn).toHaveStyle({ backgroundColor: 'transparent' });
      expect(closeBtn).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(closeBtn).toHaveStyle({ border: 'none' });
      expect(closeBtn).toHaveStyle({ cursor: 'pointer' });
      expect(closeBtn).toHaveStyle({ borderRadius: '4px' });
      expect(closeBtn).toHaveStyle({ width: '22px' });
      expect(closeBtn).toHaveStyle({ height: '22px' });
      expect(closeBtn).toHaveStyle({ fontSize: '14px' });
    });
  });

  // --- DISMISS BEHAVIOR (3 tests) ---

  describe('dismiss behavior', () => {
    // id: kl_close_button_calls_onclose, Decisions: [KL-06, KL-15]
    it('clicking close button calls onClose', () => {
      const onClose = vi.fn();
      render(<KeyboardLegend open={true} onClose={onClose} />);
      expect(screen.getByTestId('keyboard-legend-close')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('keyboard-legend-close'));
      expect(onClose).toHaveBeenCalledOnce();
    });

    // id: kl_escape_calls_onclose, Decisions: [KL-07]
    it('pressing Escape key calls onClose', () => {
      const onClose = vi.fn();
      render(<KeyboardLegend open={true} onClose={onClose} />);
      expect(screen.getByTestId('keyboard-legend')).toBeInTheDocument();
      fireEvent.keyDown(document, { key: 'Escape' });
      expect(onClose).toHaveBeenCalledOnce();
    });

    // id: kl_click_outside_calls_onclose, Decisions: [KL-08] — updated for popover (U-16)
    it('clicking outside the popover calls onClose', () => {
      const onClose = vi.fn();
      render(<KeyboardLegend open={true} onClose={onClose} />);
      expect(screen.getByTestId('keyboard-legend')).toBeInTheDocument();
      // Simulate mousedown outside the popover (on document body)
      fireEvent.mouseDown(document.body);
      expect(onClose).toHaveBeenCalledOnce();
    });
  });

  // --- SHORTCUT CONTENT (4 tests) ---

  describe('shortcut content', () => {
    // R5: the legend lists exactly the keys the active tab handles (keyboardShortcuts.ts).
    it('lists the Gantt keys on the Gantt tab', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} tab="gantt" />);
      expect(screen.getByText('Navigation')).toBeVisible();
      expect(screen.getByText('Previous / next task')).toBeVisible();
      expect(screen.getByText('First / last task')).toBeVisible();
      expect(screen.getByText('Toggle selection')).toBeVisible();
      expect(screen.getByText('Zoom in / out')).toBeVisible();
      expect(screen.getByText('Collapse / expand the selected summary task')).toBeVisible();
      expect(screen.queryByText('Select the focused task')).toBeNull();
    });

    it('lists the Tasks keys on the Tasks tab: no zoom, no Space', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} tab="tasks" />);
      expect(screen.getByText('Select the focused task')).toBeVisible();
      expect(screen.getByText('Collapse / expand a summary task')).toBeVisible();
      expect(screen.queryByText('Zoom')).toBeNull();
      expect(screen.queryByText('Toggle selection')).toBeNull();
    });

    it('lists only Esc on the Projects tab', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} tab="projects" />);
      expect(screen.getByText('Close this panel')).toBeVisible();
      expect(screen.queryByText('Navigation')).toBeNull();
    });
  });

  // --- STYLING (5 tests) ---

  describe('styling', () => {
    // id: kl_grid_layout, Decisions: [KL-09]
    it('shortcut grid uses fixed key column and fluid description column', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const grid = screen.getByTestId('keyboard-legend-grid');
      expect(grid).toHaveStyle({ display: 'grid' });
      expect(grid).toHaveStyle({ gridTemplateColumns: '140px 1fr' });
      expect(grid).toHaveStyle({ gap: '4px 12px' });
    });

    // id: kl_category_heading_styles, Decisions: [KL-11]
    it('category headings use textMuted, uppercase, 11px', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      // Query by text and check the element's styles
      const heading = screen.getByText('Navigation');
      expect(heading).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(heading).toHaveStyle({ textTransform: 'uppercase' });
      expect(heading).toHaveStyle({ fontSize: '11px' });
      expect(heading).toHaveStyle({ letterSpacing: '0.5px' });
    });

    // id: kl_keycap_styles, Decisions: [KL-12]
    it('key cap elements use bgHover background, textPrimary color, 4px radius', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      // Get the first <kbd> element
      const kbd = document.querySelector('kbd')!;
      expect(kbd).toHaveStyle({ backgroundColor: resolveToken('--bg-hover') });
      expect(kbd).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(kbd).toHaveStyle({ borderRadius: '4px' });
      expect(kbd).toHaveStyle({ height: '22px' });
      expect(kbd).toHaveStyle({ fontSize: '11px' });
    });

    // id: kl_description_text_styles, Decisions: [KL-13]
    it('description text uses textSecondary color, 13px font size', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const desc = screen.getByText('Previous / next task');
      expect(desc).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(desc).toHaveStyle({ fontSize: '13px' });
    });

    // id: kl_header_title_styles, Decisions: [KL-05]
    it('title text uses textPrimary color, 14px, font-weight 600', () => {
      render(<KeyboardLegend open={true} onClose={vi.fn()} />);
      const title = screen.getByTestId('keyboard-legend-title');
      expect(title).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(title).toHaveStyle({ fontSize: '14px' });
      expect(title).toHaveStyle({ fontWeight: '600' });
      const header = screen.getByTestId('keyboard-legend-header');
      expect(header).toHaveStyle({ marginBottom: '12px' });
      expect(header).toHaveStyle({ paddingBottom: '8px' });
    });
  });

  // --- EDGE CASES (3 tests) ---

  describe('edge cases', () => {
    // id: kl_non_escape_key_does_not_close, Decisions: [KL-07]
    it('non-Escape keys do not trigger onClose', () => {
      const onClose = vi.fn();
      render(<KeyboardLegend open={true} onClose={onClose} />);
      fireEvent.keyDown(document, { key: 'Enter' });
      expect(onClose).not.toHaveBeenCalled();
      expect(screen.getByText('Keyboard Shortcuts')).toBeVisible();
    });

    // id: kl_escape_no_call_when_closed, Decisions: [KL-01, KL-07]
    it('Escape key does not call onClose when overlay is closed', () => {
      const onClose = vi.fn();
      const { container } = render(<KeyboardLegend open={false} onClose={onClose} />);
      fireEvent.keyDown(document, { key: 'Escape' });
      expect(onClose).not.toHaveBeenCalled();
      expect(screen.queryByTestId('keyboard-legend')).not.toBeInTheDocument();
      expect(container.childElementCount).toBe(0);
    });

    // id: kl_card_click_does_not_close, Decisions: [KL-08] — updated for popover (U-16)
    it('clicking inside the popover does not dismiss it', () => {
      const onClose = vi.fn();
      render(<KeyboardLegend open={true} onClose={onClose} />);
      const popover = screen.getByTestId('keyboard-legend');
      fireEvent.mouseDown(popover);
      expect(onClose).not.toHaveBeenCalled();
      expect(screen.getByText('Keyboard Shortcuts')).toBeVisible();
    });
  });
});
