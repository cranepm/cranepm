// DatePicker.test.tsx
// Generated from sft-datepicker-test-specs.yaml
// Decision document: decisions-sharedfiltertoolbar.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import DatePicker from '../../../src/components/sft/DatePicker';
import { resolveToken } from '../../test-utils/tokens';

describe('DatePicker', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: STRUCTURE AND CONTENT (7 tests) ---

  describe('rendering: structure and content', () => {
    // Decisions: [SFT-69, SFT-118] - Time nav button group renders prev, display, next in order
    it('Renders prev, display, and next elements in correct DOM order', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-next')).toBeInTheDocument();

      const prev = screen.getByTestId('time-nav-prev');
      const display = screen.getByTestId('time-display');
      const next = screen.getByTestId('time-nav-next');
      expect(prev.compareDocumentPosition(display) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(display.compareDocumentPosition(next) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
    });

    // Decisions: [SFT-137, SFT-118] - Date display shows ISO date string
    it('Date display shows the ISO date string from currentDate prop', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toBeInTheDocument();
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
    });

    // Decisions: [SFT-15, SFT-118] - Calendar hidden by default
    it('Calendar popover is not visible on initial render', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.queryByTestId('calendar-popover')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-15, SFT-118] - Clicking display opens calendar
    it('Clicking the date display opens the calendar popover', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByText(/March/)).toBeInTheDocument();
    });

    // Decisions: [SFT-95, SFT-103] - Calendar shows day-of-week headers
    it('Calendar popover shows Su Mo Tu We Th Fr Sa day-of-week header row', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByText('Su')).toBeInTheDocument();
      expect(screen.getByText('Mo')).toBeInTheDocument();
      expect(screen.getByText('Fr')).toBeInTheDocument();
      expect(screen.getByText('Sa')).toBeInTheDocument();
    });

    // Decisions: [SFT-13] - Calendar has month nav buttons
    it('Calendar popover has prev-month and next-month navigation buttons', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-prev-month')).toBeInTheDocument();
      expect(screen.getByTestId('cal-next-month')).toBeInTheDocument();
      expect(screen.getByText(/March/)).toBeInTheDocument();
    });

    // Decisions: [SFT-103, SFT-118] - Calendar renders day cells
    it('Calendar popover renders numbered day cells for the current month', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-day-1')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-15')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-31')).toBeInTheDocument();
      expect(screen.getByText('15')).toBeInTheDocument();
    });
  });

  // --- INTERACTIONS: CALENDAR AND NAVIGATION (7 tests) ---

  describe('interactions: calendar and navigation', () => {
    // Decisions: [SFT-13, SFT-118] - Prev button navigates month back
    it('Clicking prev button calls onDateChange with previous month date', () => {
      const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('time-nav-prev'));
      expect(onDateChange).toHaveBeenCalledWith('2026-02-15');
    });

    // Decisions: [SFT-13, SFT-118] - Next button navigates month forward
    it('Clicking next button calls onDateChange with next month date', () => {
      const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      expect(screen.getByTestId('time-nav-next')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('time-nav-next'));
      expect(onDateChange).toHaveBeenCalledWith('2026-04-15');
    });

    // R8: the arrows step by the zoom's unit.
    it.each([
      ['Day', '2026-03-14', '2026-03-16'],
      ['Week', '2026-03-08', '2026-03-22'],
      ['Month', '2026-02-15', '2026-04-15'],
      ['Quarter', '2025-12-15', '2026-06-15'],
      ['Year', '2025-03-15', '2027-03-15'],
    ])('at %s zoom, prev and next step one zoom unit', (zoomLevel, prevDate, nextDate) => {
      const onDateChange = vi.fn();
      render(
        <DatePicker today="2026-03-15" currentDate="2026-03-15" onDateChange={onDateChange} zoomLevel={zoomLevel} />
      );
      fireEvent.click(screen.getByTestId('time-nav-prev'));
      expect(onDateChange).toHaveBeenLastCalledWith(prevDate);
      fireEvent.click(screen.getByTestId('time-nav-next'));
      expect(onDateChange).toHaveBeenLastCalledWith(nextDate);
    });

    it('a quarter step from the 31st clamps to the end of a shorter month', () => {
      const onDateChange = vi.fn();
      render(<DatePicker today="2026-03-31" currentDate="2026-03-31" onDateChange={onDateChange} zoomLevel="Quarter" />);
      fireEvent.click(screen.getByTestId('time-nav-next'));
      expect(onDateChange).toHaveBeenLastCalledWith('2026-06-30');
    });

    // Decisions: [SFT-15, SFT-118] - Day selection calls onDateChange
    it('Clicking a calendar day cell calls onDateChange with that date', () => {
      const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByText('20')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('cal-day-20'));
      expect(onDateChange).toHaveBeenCalledWith('2026-03-20');
    });

    // Decisions: [SFT-15] - Calendar closes on day selection
    it('Calendar popover closes after selecting a day', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      fireEvent.click(screen.getByTestId('cal-day-20'));
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.queryByTestId('calendar-popover')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-13] - Cal prev-month navigates calendar view without calling onDateChange
    it('Calendar prev-month button changes displayed month without calling onDateChange', () => {
      const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      fireEvent.click(screen.getByTestId('cal-prev-month'));
      expect(screen.getByText(/February/)).toBeInTheDocument();
      expect(onDateChange).not.toHaveBeenCalled();
    });

    // Decisions: [SFT-13] - Cal next-month advances calendar view
    it('Calendar next-month button advances displayed month', () => {
      const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      fireEvent.click(screen.getByTestId('cal-next-month'));
      expect(screen.getByText(/April/)).toBeInTheDocument();
      expect(onDateChange).not.toHaveBeenCalled();
    });

    // Decisions: [SFT-15] - Calendar closes on outside click
    it('Calendar popover closes when clicking outside it', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      fireEvent.click(screen.getByTestId('time-nav-prev'));
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026');
      expect(screen.queryByTestId('calendar-popover')).not.toBeInTheDocument();
    });
  });

  // --- TODAY BUTTON (2 tests) ---

  describe('today button', () => {
    afterEach(() => {
      vi.useRealTimers();
    });

    // Decisions: [U-35] - Today button calls onDateChange with today's date
    it('Today button calls onDateChange with today\'s date and closes calendar', () => {
            const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-20"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('datepicker-today-button')).toBeInTheDocument();
      fireEvent.click(screen.getByTestId('datepicker-today-button'));
      expect(onDateChange).toHaveBeenCalledWith('2026-03-20');
      expect(screen.queryByTestId('calendar-popover')).not.toBeInTheDocument();
    });

    // Today button always fires onDateChange (even when today is selected)
    // so the Gantt scrolls back to today via scrollTrigger
    it('Today button fires onDateChange even when today is already selected', () => {
            const onDateChange = vi.fn();
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={onDateChange}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      const todayBtn = screen.getByTestId('datepicker-today-button');
      expect(todayBtn).not.toBeDisabled();
      fireEvent.click(todayBtn);
      expect(onDateChange).toHaveBeenCalledWith('2026-03-15');
    });
  });

  // --- ERROR: INVALID INPUT (1 test) ---

  describe('error: invalid input', () => {
    describe('edge cases', () => {
      // Decisions: [SFT-118] - Graceful handling of invalid date string
      it('Renders gracefully when currentDate is an invalid ISO string', () => {
        render(
          <DatePicker
          today="2026-03-15"
            currentDate="not-a-date"
            onDateChange={vi.fn()}
          />
        );
        expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
        expect(screen.getByTestId('time-nav-next')).toBeInTheDocument();
        expect(screen.getByTestId('time-display')).toBeInTheDocument();
        expect(screen.getByTestId('time-display')).toHaveTextContent('Invalid');
      });
    });
  });

  // --- BOUNDARY: EDGE VALUES (4 tests) ---

  describe('boundary: edge values', () => {
    describe('edge cases', () => {
      // Decisions: [SFT-13, SFT-118] - Prev month crosses year boundary
      it('Navigating prev from January goes to December of previous year', () => {
        const onDateChange = vi.fn();
        render(
          <DatePicker
          today="2026-03-15"
            currentDate="2026-01-15"
            onDateChange={onDateChange}
          />
        );
        fireEvent.click(screen.getByTestId('time-nav-prev'));
        expect(onDateChange).toHaveBeenCalledWith('2025-12-15');
      });

      // Decisions: [SFT-13, SFT-118] - Next month crosses year boundary
      it('Navigating next from December goes to January of next year', () => {
        const onDateChange = vi.fn();
        render(
          <DatePicker
          today="2026-03-15"
            currentDate="2026-12-15"
            onDateChange={onDateChange}
          />
        );
        fireEvent.click(screen.getByTestId('time-nav-next'));
        expect(onDateChange).toHaveBeenCalledWith('2027-01-15');
      });

      // Decisions: [SFT-13, SFT-118] - Day clamping on short month
      it('Navigating prev from March 31 clamps to February 28', () => {
        const onDateChange = vi.fn();
        render(
          <DatePicker
          today="2026-03-15"
            currentDate="2026-03-31"
            onDateChange={onDateChange}
          />
        );
        fireEvent.click(screen.getByTestId('time-nav-prev'));
        expect(onDateChange).toHaveBeenCalledWith('2026-02-28');
      });

      // Decisions: [SFT-103, SFT-118] - February renders 28 days in non-leap year
      it('Calendar renders 28 day cells for February in a non-leap year', () => {
        render(
          <DatePicker
          today="2026-03-15"
            currentDate="2026-02-15"
            onDateChange={vi.fn()}
          />
        );
        fireEvent.click(screen.getByTestId('time-display'));
        expect(screen.getByTestId('cal-day-1')).toBeInTheDocument();
        expect(screen.getByTestId('cal-day-28')).toBeInTheDocument();
        expect(screen.queryByTestId('cal-day-29')).not.toBeInTheDocument();
        expect(screen.getByText(/February/)).toBeInTheDocument();
      });
    });
  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (11 tests) ---

  describe('visual: design token verification', () => {
    // Decisions: [SFT-69] - Prev button left-rounded border-radius
    it('Prev button uses left-rounded border-radius per joined-border pattern', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ borderRadius: '4px 0 0 4px' });
    });

    // Decisions: [SFT-69] - Next button right-rounded border-radius
    it('Next button uses right-rounded border-radius per joined-border pattern', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-next')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-next')).toHaveStyle({ borderRadius: '0 4px 4px 0' });
    });

    // Decisions: [SFT-69, SFT-90] - Display zero border-radius
    it('Time display has zero border-radius for joined-border middle element', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.getByTestId('time-display')).toHaveStyle({ borderRadius: '0' });
    });

    // Decisions: [SFT-90] - Display min-width
    it('Time display has min-width 90px to prevent layout shift', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.getByTestId('time-display')).toHaveStyle({ minWidth: '90px' });
    });

    // Decisions: [SFT-90] - Display text color token
    it('Time display text uses --text-primary token', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.getByTestId('time-display')).toHaveStyle({ color: resolveToken('--text-primary') });
    });

    // Decisions: [SFT-73] - Calendar container background token
    it('Calendar popover container uses --bg-card background token', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByTestId('calendar-popover')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // Decisions: [SFT-68] - Calendar fixed width
    it('Calendar popover has fixed width of 280px', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByTestId('calendar-popover')).toHaveStyle({ width: '280px' });
    });

    // Decisions: [SFT-63] - Calendar elevation shadow
    it('Calendar popover renders with elevation box-shadow', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByTestId('calendar-popover')).toHaveStyle({ boxShadow: '0 8px 24px rgba(0, 0, 0, 0.4)' });
    });

    // Decisions: [SFT-64] - Overflow days muted and non-interactive
    it('Overflow days from adjacent months use --text-muted color and are non-interactive', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-04-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-overflow-day')).toBeInTheDocument();
      expect(screen.getByTestId('cal-overflow-day')).toHaveStyle({ color: resolveToken('--text-muted') });
      expect(screen.getByTestId('cal-overflow-day')).toHaveStyle({ pointerEvents: 'none' });
    });

    // Decisions: [SFT-96, SFT-125, SFT-14] - Selected date fill with rounded-square shape
    it('Selected date cell uses --in-progress background token with rounded-square shape', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-day-15')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-15')).toHaveStyle({ backgroundColor: resolveToken('--in-progress') });
      expect(screen.getByTestId('cal-day-15')).toHaveStyle({ borderRadius: '4px' });
    });

    // Decisions: [SFT-14, SFT-125] - Today's date outline ring
    it('Today\'s date cell shows outline ring using --slack token', () => {
            render(
        <DatePicker
          today="2026-03-09"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-day-9')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-9')).toHaveStyle({ outlineColor: resolveToken('--slack') });
      expect(screen.getByTestId('cal-day-9')).toHaveStyle({ outlineWidth: '2px' });
      expect(screen.getByTestId('cal-day-9')).toHaveStyle({ outlineStyle: 'solid' });
      expect(screen.getByTestId('cal-day-9')).toHaveStyle({ outlineOffset: '-2px' });
      vi.useRealTimers();
    });

    // Decisions: [SFT-124 amended] - Calendar prev/next month button styling
    // Implementation uses bgCard instead of transparent (approved in storybook review)
    it('Calendar prev/next month buttons use --bg-card bg, --border, 28px square', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-prev-month')).toBeInTheDocument();
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ background: resolveToken('--bg-card') });
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ borderRadius: '4px' });
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ width: '28px' });
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ height: '28px' });
      expect(screen.getByTestId('cal-prev-month')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // Decisions: [SFT-95] - Day-of-week header styling
    it('Day-of-week headers use 10px uppercase font-weight 600 in --text-muted', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByText('Su')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-header')).toHaveStyle({ fontSize: '10px' });
      expect(screen.getByTestId('cal-day-header')).toHaveStyle({ textTransform: 'uppercase' });
      expect(screen.getByTestId('cal-day-header')).toHaveStyle({ fontWeight: '600' });
      expect(screen.getByTestId('cal-day-header')).toHaveStyle({ color: resolveToken('--text-muted') });
    });

    // Decisions: [SFT-73] - Calendar popover border-radius
    it('Calendar popover container has 8px border-radius', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('calendar-popover')).toBeInTheDocument();
      expect(screen.getByTestId('calendar-popover')).toHaveStyle({ borderRadius: '8px' });
    });

    // Decisions: [BC-06 amended] - Time nav prev/next buttons background
    // Implementation uses bgCard for valid dates (approved in storybook review).
    // BC-06 specified transparent but implementation uses bgCard for visual weight.
    it('Time nav prev/next buttons use --bg-card background', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(screen.getByTestId('time-nav-next')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // Decisions: [SFT-129, SFT-90] - Time display background revised
    it('Time display element uses --bg-row-alt background (revised from --bg-card)', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-03-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-display')).toHaveTextContent('2026-03-15');
      expect(screen.getByTestId('time-display')).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
    });
  });

  // --- BUTTON CONTRACT: BC TOKEN COMPLIANCE (4 tests) ---
  describe('button contract: BC token compliance', () => {
    // Decisions: [BC-06 amended] - DatePicker prev navigation button uses bgCard and textSecondary
    it('DatePicker prev navigation button has --bg-card bg and textSecondary color', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-02-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // Decisions: [BC-06 amended] - DatePicker next navigation button uses bgCard and textSecondary
    it('DatePicker next navigation button has --bg-card bg and textSecondary color', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-02-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-next')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-next')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(screen.getByTestId('time-nav-next')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // Decisions: [BC-06, BC-01] - Navigation buttons have border token and cursor pointer
    it('Navigation buttons have border token and cursor pointer per BC-06', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-02-15"
          onDateChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('time-nav-prev')).toBeInTheDocument();
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(screen.getByTestId('time-nav-prev')).toHaveStyle({ cursor: 'pointer' });
    });

    // Decisions: [BC-08, BC-03] - DatePicker date cells have explicit color token, not browser default
    it('DatePicker date cells have explicit color token, not browser default', () => {
      render(
        <DatePicker
          today="2026-03-15"
          currentDate="2026-02-15"
          onDateChange={vi.fn()}
        />
      );
      fireEvent.click(screen.getByTestId('time-display'));
      expect(screen.getByTestId('cal-day-15')).toBeInTheDocument();
      expect(screen.getByTestId('cal-day-15')).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(screen.getByTestId('cal-day-15')).toHaveStyle({ cursor: 'pointer' });
    });
  });
});
