// SearchBar.test.tsx
// Generated from sft-searchbar-test-specs.yaml
// Decision document: decisions-sharedfiltertoolbar.md

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import SearchBar from '../../../src/components/sft/SearchBar';
import { resolveToken } from '../../test-utils/tokens';

describe('SearchBar', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: INPUT AND UI ELEMENTS (5 tests) ---

  describe('rendering: input and UI elements', () => {
    // sb_input_renders_with_search_term | Decisions: [SFT-39, SFT-44] - Search input renders with controlled value
    it('Renders search input displaying the searchQuery prop value', () => {
      render(
        <SearchBar
          searchQuery="design review"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      expect(screen.getByTestId('search-input')).toHaveValue('design review');
    });

    // sb_clear_button_visible_when_non_empty | Decisions: [SFT-48, SFT-44] - Clear button visible when non-empty
    it('Clear button renders when searchQuery is non-empty', () => {
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-clear-btn')).toBeInTheDocument();
      expect(screen.getByTestId('search-input')).toHaveValue('design');
    });

    // sb_case_toggle_renders_with_label | Decisions: [SFT-50, SFT-44, SFT-99] - Case toggle with Aa label
    it('Case sensitivity toggle renders with Aa label text', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('match-case-toggle')).toHaveTextContent('Aa');
    });

    // sb_case_toggle_data_active_reflects_prop | Decisions: [SFT-50] - Case toggle data-active reflects prop
    it('Case toggle shows data-active=true when caseSensitive prop is true', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={true}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('match-case-toggle')).toHaveAttribute('data-active', 'true');
    });

    describe('edge cases', () => {
      // sb_clear_button_hidden_when_empty | Decisions: [SFT-48, SFT-49] - Clear button hidden when empty
      it('Clear button is absent when searchQuery is empty', () => {
        render(
          <SearchBar
            searchQuery=""
            onSearchChange={vi.fn()}
            caseSensitive={false}
            onCaseSensitiveChange={vi.fn()}
          />
        );
        expect(screen.getByTestId('search-input')).toBeInTheDocument();
        expect(screen.getByTestId('search-input')).toHaveValue('');
        expect(screen.queryByTestId('search-clear-btn')).not.toBeInTheDocument();
      });
    });
  });

  // --- ERROR: DEFENSIVE RENDERING (1 test) ---

  describe('error: defensive rendering', () => {
    describe('edge cases', () => {
      // sb_renders_with_undefined_search_term | Decisions: [SFT-39, SFT-49] - Undefined searchQuery treated as empty
      it('Renders input with empty value when searchQuery is undefined', () => {
        render(
          <SearchBar
            onSearchChange={vi.fn()}
            caseSensitive={false}
            onCaseSensitiveChange={vi.fn()}
          />
        );
        expect(screen.getByTestId('search-input')).toBeInTheDocument();
        expect(screen.getByTestId('search-input')).toHaveValue('');
        expect(screen.queryByTestId('search-clear-btn')).not.toBeInTheDocument();
      });
    });
  });

  // --- DEBOUNCE BEHAVIOR (4 tests) ---

  describe('debounce behavior', () => {
    beforeEach(() => {
      vi.useFakeTimers();
    });

    afterEach(() => {
      vi.useRealTimers();
    });

    // sb_debounce_fires_after_300ms | Decisions: [SFT-47, SFT-39] - Debounce fires after 300ms
    it('onSearchChange fires with typed value after 300ms debounce', () => {
      const onSearchChange = vi.fn();
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={onSearchChange}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const input = screen.getByTestId('search-input');
      fireEvent.change(input, { target: { value: 'design' } });
      act(() => { vi.advanceTimersByTime(300); });
      expect(input).toHaveValue('design');
      expect(onSearchChange).toHaveBeenCalledWith('design');
    });

    // sb_debounce_not_before_300ms | Decisions: [SFT-47] - Debounce does not fire before 300ms
    it('onSearchChange does not fire before 300ms debounce elapses', () => {
      const onSearchChange = vi.fn();
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={onSearchChange}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const input = screen.getByTestId('search-input');
      fireEvent.change(input, { target: { value: 'review' } });
      act(() => { vi.advanceTimersByTime(299); });
      expect(input).toHaveValue('review');
      expect(onSearchChange).not.toHaveBeenCalled();
    });

    describe('edge cases', () => {
      // sb_debounce_resets_on_new_input | Decisions: [SFT-47] - Debounce resets on new input
      it('Debounce timer resets when user types additional characters', () => {
        const onSearchChange = vi.fn();
        render(
          <SearchBar
            searchQuery=""
            onSearchChange={onSearchChange}
            caseSensitive={false}
            onCaseSensitiveChange={vi.fn()}
          />
        );
        const input = screen.getByTestId('search-input');
        fireEvent.change(input, { target: { value: 'des' } });
        act(() => { vi.advanceTimersByTime(200); });
        fireEvent.change(input, { target: { value: 'design' } });
        act(() => { vi.advanceTimersByTime(200); });
        expect(input).toHaveValue('design');
        expect(onSearchChange).not.toHaveBeenCalled();
      });

      // sb_debounce_fires_after_reset_completes | Decisions: [SFT-47] - Debounce fires after reset completes
      it('onSearchChange fires with full input after reset debounce completes', () => {
        const onSearchChange = vi.fn();
        render(
          <SearchBar
            searchQuery=""
            onSearchChange={onSearchChange}
            caseSensitive={false}
            onCaseSensitiveChange={vi.fn()}
          />
        );
        const input = screen.getByTestId('search-input');
        fireEvent.change(input, { target: { value: 'des' } });
        act(() => { vi.advanceTimersByTime(200); });
        fireEvent.change(input, { target: { value: 'design' } });
        act(() => { vi.advanceTimersByTime(300); });
        expect(input).toHaveValue('design');
        expect(onSearchChange).toHaveBeenCalledWith('design');
      });
    });
  });

  // --- CLEAR BUTTON INTERACTION (2 tests) ---

  describe('clear button interaction', () => {
    // sb_clear_fires_empty_string | Decisions: [SFT-48, SFT-49] - Clear fires empty string immediately
    it('Clicking clear button fires onSearchChange with empty string immediately', () => {
      const onSearchChange = vi.fn();
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={onSearchChange}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('search-clear-btn'));
      expect(onSearchChange).toHaveBeenCalledWith('');
    });

    // sb_clear_hides_button_after_clear | Decisions: [SFT-48] - Clear button disappears after clearing
    it('Clear button disappears after clicking it empties the local value', () => {
      const onSearchChange = vi.fn();
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={onSearchChange}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('search-clear-btn'));
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      expect(screen.getByTestId('search-input')).toHaveValue('');
      expect(screen.queryByTestId('search-clear-btn')).not.toBeInTheDocument();
    });
  });

  // --- CASE TOGGLE INTERACTION (2 tests) ---

  describe('case toggle interaction', () => {
    // sb_case_toggle_fires_true_when_inactive | Decisions: [SFT-50] - Clicking inactive toggle fires true
    it('Clicking inactive case toggle fires onCaseSensitiveChange with true', () => {
      const onCaseSensitiveChange = vi.fn();
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={onCaseSensitiveChange}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('match-case-toggle'));
      expect(onCaseSensitiveChange).toHaveBeenCalledWith(true);
    });

    // sb_case_toggle_fires_false_when_active | Decisions: [SFT-50] - Clicking active toggle fires false
    it('Clicking active case toggle fires onCaseSensitiveChange with false', () => {
      const onCaseSensitiveChange = vi.fn();
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={true}
          onCaseSensitiveChange={onCaseSensitiveChange}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('match-case-toggle'));
      expect(onCaseSensitiveChange).toHaveBeenCalledWith(false);
    });
  });

  // --- KEYBOARD NAVIGATION (3 tests) ---

  describe('keyboard navigation', () => {
    // sb_space_activates_case_toggle | Decisions: [SFT-33, SFT-50] - Space activates case toggle
    it('Space key activates the case sensitivity toggle', () => {
      const onCaseSensitiveChange = vi.fn();
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={onCaseSensitiveChange}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      fireEvent.keyDown(screen.getByTestId('match-case-toggle'), { key: ' ' });
      expect(onCaseSensitiveChange).toHaveBeenCalledWith(true);
    });

    // sb_enter_activates_clear_button | Decisions: [SFT-33, SFT-48] - Enter activates clear button
    it('Enter key activates the clear button', () => {
      const onSearchChange = vi.fn();
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={onSearchChange}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-clear-btn')).toBeInTheDocument();
      fireEvent.keyDown(screen.getByTestId('search-clear-btn'), { key: 'Enter' });
      expect(onSearchChange).toHaveBeenCalledWith('');
    });

    // sb_enter_activates_case_toggle | Decisions: [SFT-33, SFT-50] - Enter activates case toggle
    it('Enter key activates the case sensitivity toggle', () => {
      const onCaseSensitiveChange = vi.fn();
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={onCaseSensitiveChange}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      fireEvent.keyDown(screen.getByTestId('match-case-toggle'), { key: 'Enter' });
      expect(onCaseSensitiveChange).toHaveBeenCalledWith(true);
    });
  });

  // --- EMPTY QUERY BEHAVIOR (2 tests) ---

  describe('empty query behavior', () => {
    describe('edge cases', () => {
      // sb_empty_query_on_clear_input | Decisions: [SFT-49, SFT-47] - Clearing input fires empty after debounce
      it('Clearing search input fires onSearchChange with empty string after debounce', () => {
        vi.useFakeTimers();
        const onSearchChange = vi.fn();
        render(
          <SearchBar
            searchQuery="design"
            onSearchChange={onSearchChange}
            caseSensitive={false}
            onCaseSensitiveChange={vi.fn()}
          />
        );
        const input = screen.getByTestId('search-input');
        fireEvent.change(input, { target: { value: '' } });
        act(() => { vi.advanceTimersByTime(300); });
        expect(input).toBeInTheDocument();
        expect(onSearchChange).toHaveBeenCalledWith('');
        vi.useRealTimers();
      });
    });

    // sb_case_toggle_inactive_by_default | Decisions: [SFT-50, SFT-44] - Case toggle inactive by default
    it('Case toggle renders in inactive state when caseSensitive is false', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('match-case-toggle')).toBeInTheDocument();
      expect(screen.getByTestId('match-case-toggle')).toHaveAttribute('data-active', 'false');
    });
  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (9 tests) ---

  describe('visual: design token verification', () => {
    // sb_visual_input_bg_border_color | Decisions: [SFT-71] - Input bg, border, and text color tokens
    it('Search input uses --bg-page background, --border border, and --text-primary text', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const input = screen.getByTestId('search-input');
      expect(input).toHaveStyle({ backgroundColor: resolveToken('--bg-page') });
      expect(input).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(input).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // sb_visual_input_border_radius | Decisions: [SFT-71] - Input border radius
    it('Search input has 4px border radius matching non-pill controls', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      expect(screen.getByTestId('search-input')).toHaveStyle({ borderRadius: '4px' });
    });

    // sb_visual_focus_border_color | Decisions: [SFT-97, SFT-71] - Focus border color
    it('Focused search input uses --in-progress for border-color', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const input = screen.getByTestId('search-input');
      expect(input).toBeInTheDocument();
      fireEvent.focus(input);
      expect(input).toHaveStyle({ borderColor: resolveToken('--in-progress') });
      expect(input).toHaveStyle({ outline: 'none' });
    });

    // sb_visual_clear_btn_shape_and_color | Decisions: [SFT-98, SFT-48] - Clear button shape and color
    it('Clear button is 16px circle with --text-secondary default color', () => {
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const btn = screen.getByTestId('search-clear-btn');
      expect(btn).toHaveStyle({ width: '16px' });
      expect(btn).toHaveStyle({ height: '16px' });
      expect(btn).toHaveStyle({ borderRadius: '50%' });
      expect(btn).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // sb_visual_focus_border_color (exit) | Decisions: [SFT-97, SFT-71] - Blur restores border to --border
    it('Blurred search input returns border-color to --border', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const input = screen.getByTestId('search-input');
      fireEvent.focus(input);
      fireEvent.blur(input);
      expect(input).toHaveStyle({ borderColor: resolveToken('--border') });
    });

    // sb_visual_clear_btn_hover | Decisions: [SFT-98] - Clear button hover styling
    it('Hovered clear button uses --text-primary color and --bg-hover background', () => {
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const btn = screen.getByTestId('search-clear-btn');
      fireEvent.mouseEnter(btn);
      expect(btn).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(btn).toHaveStyle({ backgroundColor: resolveToken('--bg-hover') });
    });

    // sb_visual_clear_btn_hover (exit) | Decisions: [SFT-98] - MouseLeave restores default color and transparent bg
    it('Clear button returns to --text-secondary color and transparent bg after mouse leave', () => {
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const btn = screen.getByTestId('search-clear-btn');
      fireEvent.mouseEnter(btn);
      fireEvent.mouseLeave(btn);
      expect(btn).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(btn.style.backgroundColor).toBe('rgba(0, 0, 0, 0)');
    });

    // sb_visual_case_toggle_inactive | Decisions: [SFT-99, SFT-50] - Inactive case toggle styling
    it('Inactive case toggle uses --text-muted color, --border border, transparent bg', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const toggle = screen.getByTestId('match-case-toggle');
      expect(toggle).toHaveTextContent('Aa');
      expect(toggle).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(toggle).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(toggle).toHaveStyle({ borderRadius: '4px' });
    });

    // sb_visual_case_toggle_active | Decisions: [SFT-99, SFT-50] - Active case toggle styling
    it('Active case toggle uses --in-progress border and --text-primary text', () => {
      render(
        <SearchBar
          searchQuery="design"
          onSearchChange={vi.fn()}
          caseSensitive={true}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const toggle = screen.getByTestId('match-case-toggle');
      expect(toggle).toHaveAttribute('data-active', 'true');
      expect(toggle).toHaveStyle({ borderColor: resolveToken('--in-progress') });
      expect(toggle).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // sb_visual_case_toggle_font_weight | Decisions: [SFT-99] - Case toggle font weight and size
    it('Case toggle uses 600 font weight and 12px font size', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      const toggle = screen.getByTestId('match-case-toggle');
      expect(toggle).toHaveTextContent('Aa');
      expect(toggle).toHaveStyle({ fontWeight: '600' });
      expect(toggle).toHaveStyle({ fontSize: '12px' });
    });

    // sb_visual_input_min_width | Decisions: [SFT-71] - Input min-width
    it('Search input has min-width of 200px to remain usable in flex layouts', () => {
      render(
        <SearchBar
          searchQuery=""
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      expect(screen.getByTestId('search-input')).toHaveStyle({ minWidth: '200px' });
    });
  });

  // --- BC TOKEN COMPLIANCE (1 test) ---

  describe('BC token compliance', () => {
    // bc_close_searchbar_clear_tokens | Decisions: [BC-04, BC-01] - Clear button transparent bg and textSecondary color
    it('SearchBar clear button has transparent bg and explicit color per BC-04', () => {
      render(
        <SearchBar
          searchQuery="search text"
          onSearchChange={vi.fn()}
          caseSensitive={false}
          onCaseSensitiveChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('search-bar')).toBeInTheDocument();
      const clearBtn = screen.getByTestId('search-clear-btn');
      // Direct inline style check: toHaveStyle cannot distinguish explicit 'transparent'
      // from JSDOM's default rgba(0,0,0,0) for unstyled elements. element.style checks
      // only the declared inline style, returning '' when not set. BC-04 requires
      // explicit declaration, not reliance on browser default.
      // JSDOM normalizes 'transparent' → 'rgba(0, 0, 0, 0)' in element.style.
      expect(clearBtn.style.backgroundColor).toBe('rgba(0, 0, 0, 0)');
      expect(clearBtn).toHaveStyle({ color: resolveToken('--text-secondary') });
    });
  });

  // R13: Clear Filters clears the query from outside; the box shows the cleared query.
  it('shows the query its parent sets, such as a cleared one', () => {
    const { rerender } = render(<SearchBar searchQuery="draft" onSearchChange={vi.fn()} caseSensitive={false} onCaseSensitiveChange={vi.fn()} />);
    expect(screen.getByTestId('search-input')).toHaveValue('draft');
    rerender(<SearchBar searchQuery="" onSearchChange={vi.fn()} caseSensitive={false} onCaseSensitiveChange={vi.fn()} />);
    expect(screen.getByTestId('search-input')).toHaveValue('');
  });
});
