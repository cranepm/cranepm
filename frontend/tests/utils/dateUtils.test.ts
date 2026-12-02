// dateUtils.test.ts
// Generated from dateutils-test-specs.yaml
// Decision document: decisions-dateutils.md

import { describe, it, expect } from 'vitest';
import {
  hoursToDays,
  daysToHours,
  formatISODate,
  formatTimeWindow,
  formatTimelineHeader,
  formatTimelineSub,
  getWindowBounds,
  getNextWindow,
  getPreviousWindow,
  dateInNY,
  dayDiff,
  dayDiffNY,
  formatShortDateNY,
  formatLongDateNY,
  formatDateTimeNY,
  parseISO,
  addDays,
  addBusinessDays,
  differenceInDays,
  startOfMonth,
  endOfMonth,
  startOfWeek,
  endOfWeek,
  startOfQuarter,
  endOfQuarter,
  startOfYear,
  endOfYear,
  isWeekend,
} from '../../src/utils/dateUtils';

describe('dateUtils', () => {

  // --- DURATION CONVERSION (4 tests) ---

  describe('duration conversion', () => {

    // id: hours_to_days_rounds_to_nearest
    // Decisions: [DU-02, DU-01]
    it('hoursToDays rounds fractional days using Math.round', () => {
      const result = hoursToDays(20);
      expect(result).toEqual(3);
    });

    // id: hours_to_days_exact_division
    // Decisions: [DU-02, DU-01]
    it('hoursToDays returns exact day count when hours divide evenly', () => {
      const result = hoursToDays(16);
      expect(result).toEqual(2);
    });

    // id: days_to_hours_multiplies_by_constant
    // Decisions: [DU-01]
    it('daysToHours converts days to hours using 8-hour work day', () => {
      const result = daysToHours(3);
      expect(result).toEqual(24);
    });

    describe('edge cases', () => {

      // id: hours_to_days_zero_for_milestone
      // Decisions: [DU-02]
      it('hoursToDays returns 0 for zero-hour milestone tasks', () => {
        const result = hoursToDays(0);
        expect(result).toEqual(0);
      });

    });
  });

  // --- DATE FORMATTING (2 tests) ---

  describe('date formatting', () => {

    // id: format_iso_date_returns_yyyy_mm_dd
    // Decisions: [DU-04]
    it('formatISODate returns date in YYYY-MM-DD ISO 8601 format', () => {
      const date = new Date(2026, 6, 15); // July 15, 2026
      const result = formatISODate(date);
      expect(result).toEqual('2026-07-15');
    });

    describe('edge cases', () => {

      // id: format_iso_date_pads_single_digit_values
      // Decisions: [DU-04]
      it('formatISODate zero-pads single-digit month and day', () => {
        const date = new Date(2026, 0, 5); // January 5, 2026
        const result = formatISODate(date);
        expect(result).toEqual('2026-01-05');
      });

    });
  });

  // --- ZOOM-LEVEL DISPLAY FORMATS (8 tests) ---

  describe('zoom-level display formats', () => {

    // id: format_time_window_year_zoom
    // Decisions: [DU-05]
    it('formatTimeWindow at year zoom returns four-digit year', () => {
      const date = new Date(2026, 0, 15); // January 15, 2026
      const result = formatTimeWindow(date, 'year');
      expect(result).toEqual('2026');
    });

    // id: format_time_window_quarter_zoom
    // Decisions: [DU-05]
    it('formatTimeWindow at quarter zoom returns quarter and year', () => {
      const date = new Date(2026, 0, 15); // January 15, 2026
      const result = formatTimeWindow(date, 'quarter');
      expect(result).toEqual('Q1 2026');
    });

    // id: format_time_window_month_zoom
    // Decisions: [DU-05]
    it('formatTimeWindow at month zoom returns full month name and year', () => {
      const date = new Date(2026, 1, 15); // February 15, 2026
      const result = formatTimeWindow(date, 'month');
      expect(result).toEqual('February 2026');
    });

    // id: format_time_window_week_same_month
    // Decisions: [DU-05]
    it('formatTimeWindow at week zoom returns compact range within same month', () => {
      const date = new Date(2026, 0, 5); // January 5, 2026 (Monday)
      const result = formatTimeWindow(date, 'week');
      expect(result).toEqual('Jan 5-11, 2026');
    });

    // id: format_time_window_day_zoom
    // Decisions: [DU-05]
    it('formatTimeWindow at day zoom returns weekday, month, day, and year', () => {
      const date = new Date(2026, 0, 5); // January 5, 2026 (Monday)
      const result = formatTimeWindow(date, 'day');
      expect(result).toEqual('Mon Jan 5, 2026');
    });

    // id: format_timeline_header_week_zoom
    // Decisions: [DU-05] — F-6 arbitration: WN: prefix
    it('formatTimelineHeader at week zoom returns week-number prefixed Gantt primary range', () => {
      const date = new Date(2026, 0, 5); // January 5, 2026 (Monday, ISO week 2)
      const result = formatTimelineHeader(date, 'week');
      expect(result).toEqual('W2: Jan 5 - Jan 11');
    });

    // id: format_timeline_sub_week_day_name
    // Decisions: [DU-05]
    it('formatTimelineSub at week zoom returns abbreviated day name', () => {
      const date = new Date(2026, 0, 5); // January 5, 2026 (Monday)
      const result = formatTimelineSub(date, 'week');
      expect(result).toEqual('Mon');
    });

    describe('edge cases', () => {

      // id: format_time_window_week_cross_month
      // Decisions: [DU-05]
      it('formatTimeWindow at week zoom uses both month names when week crosses month boundary', () => {
        const date = new Date(2026, 0, 26); // January 26, 2026 (Monday)
        const result = formatTimeWindow(date, 'week');
        expect(result).toEqual('Jan 26 - Feb 1, 2026');
      });

    });
  });

  // --- WINDOW BOUNDS (4 tests) ---

  describe('window bounds', () => {

    // id: get_window_bounds_snaps_to_month
    // Decisions: [DU-08]
    it('getWindowBounds at month zoom returns first and last day of the month', () => {
      const date = new Date(2026, 0, 15); // January 15, 2026
      const result = getWindowBounds(date, 'month');
      expect(result).toEqual({ start: '2026-01-01', end: '2026-01-31' });
    });

    // id: get_window_bounds_week_starts_monday
    // Decisions: [DU-08, DU-03]
    it('getWindowBounds at week zoom returns Monday-Sunday range per DU-03', () => {
      const date = new Date(2026, 0, 7); // January 7, 2026 (Wednesday)
      const result = getWindowBounds(date, 'week');
      expect(result).toEqual({ start: '2026-01-05', end: '2026-01-11' });
    });

    describe('edge cases', () => {

      // id: get_window_bounds_february_28_days
      // Decisions: [DU-08]
      it('getWindowBounds correctly bounds February in a non-leap year', () => {
        const date = new Date(2026, 1, 15); // February 15, 2026
        const result = getWindowBounds(date, 'month');
        expect(result).toEqual({ start: '2026-02-01', end: '2026-02-28' });
      });

      // id: get_window_bounds_february_leap_year
      // Decisions: [DU-08]
      it('getWindowBounds correctly bounds February in a leap year to 29 days', () => {
        const date = new Date(2024, 1, 15); // February 15, 2024
        const result = getWindowBounds(date, 'month');
        expect(result).toEqual({ start: '2024-02-01', end: '2024-02-29' });
      });

    });
  });

  // --- WINDOW NAVIGATION (3 tests) ---

  describe('window navigation', () => {

    // id: get_next_window_advances_by_zoom_unit
    // Decisions: [DU-06]
    it('getNextWindow shifts date forward by one zoom-level unit', () => {
      const date = new Date(2026, 0, 15); // January 15, 2026
      const result = getNextWindow(date, 'month');
      expect(result).toEqual('2026-02-15');
    });

    // id: get_previous_window_retreats_by_zoom_unit
    // Decisions: [DU-06]
    it('getPreviousWindow shifts date backward by one zoom-level unit', () => {
      const date = new Date(2026, 1, 15); // February 15, 2026
      const result = getPreviousWindow(date, 'month');
      expect(result).toEqual('2026-01-15');
    });

    describe('edge cases', () => {

      // id: get_next_window_clamps_to_month_end
      // Decisions: [DU-06]
      it('getNextWindow clamps day-of-month when target month is shorter', () => {
        const date = new Date(2026, 0, 29); // January 29, 2026
        const result = getNextWindow(date, 'month');
        expect(result).toEqual('2026-02-28');
      });

    });
  });

  // --- INSTANTS IN NEW YORK ---

  describe('instants in the display time zone', () => {

    it('dateInNY gives the New York calendar date of a UTC instant', () => {
      expect(dateInNY('2026-11-16T22:00:00Z')).toBe('2026-11-16'); // 17:00 EST
    });

    it('dateInNY moves an evening UTC instant to the previous New York day', () => {
      expect(dateInNY('2026-11-17T03:00:00Z')).toBe('2026-11-16'); // 22:00 EST
    });

    it('dateInNY follows daylight saving time (EDT is UTC-4)', () => {
      expect(dateInNY('2026-07-01T03:30:00Z')).toBe('2026-06-30'); // 23:30 EDT
      expect(dateInNY('2026-07-01T04:30:00Z')).toBe('2026-07-01'); // 00:30 EDT
    });

    it('the contract fixture kvksfbxw runs from 16 to 17 November in New York', () => {
      expect(dateInNY('2026-11-16T20:00:00Z')).toBe('2026-11-16');
      expect(dateInNY('2026-11-17T20:00:00Z')).toBe('2026-11-17');
    });

    it('dayDiff counts whole calendar days between dates, negative when earlier', () => {
      expect(dayDiff('2026-11-16', '2026-11-19')).toBe(3);
      expect(dayDiff('2026-11-19', '2026-11-16')).toBe(-3);
      expect(dayDiff('2026-03-07', '2026-03-09')).toBe(2); // across the DST change
    });

    it('dayDiffNY counts New York days between instants', () => {
      // qm4gpp99 in the contract fixture: finish 16 November, late finish 19 November.
      expect(dayDiffNY('2026-11-16T15:00:00Z', '2026-11-19T16:00:00Z')).toBe(3);
      // f84kdjss: late finish before finish (negative float) gives a negative count.
      expect(dayDiffNY('2026-11-17T15:00:00Z', '2026-11-16T22:00:00Z')).toBe(-1);
    });

    it('formatShortDateNY, formatLongDateNY and formatDateTimeNY format in New York', () => {
      expect(formatShortDateNY('2026-11-16T14:00:00Z')).toBe('Nov 16');
      expect(formatLongDateNY('2026-11-16T14:00:00Z')).toBe('Mon, Nov 16, 2026');
      expect(formatDateTimeNY('2026-11-16T14:00:00Z')).toBe('Nov 16, 9:00 AM');
    });

  });

  // --- RE-EXPORT CONTRACT (DU-07, 4 tests) ---

  describe('re-export contract (DU-07)', () => {

    // id: du_reexports_parseISO
    // Decisions: [DU-07]
    it('re-exports parseISO from date-fns', () => {
      const result = parseISO('2026-01-15');
      expect(result).toBeInstanceOf(Date);
      expect(result.getFullYear()).toBe(2026);
    });

    // id: du_reexports_date_arithmetic
    // Decisions: [DU-07]
    it('re-exports date arithmetic functions (addDays, addBusinessDays, differenceInDays) from date-fns', () => {
      const base = new Date(2026, 0, 15); // Thursday
      expect(addDays(base, 5).getDate()).toBe(20);
      expect(addBusinessDays(base, 1).getDate()).toBe(16);
      expect(differenceInDays(new Date(2026, 0, 20), base)).toBe(5);
    });

    // id: du_reexports_period_boundaries
    // Decisions: [DU-07]
    it('re-exports period boundary functions (startOf/endOf) from date-fns', () => {
      const date = new Date(2026, 0, 15); // January 15, 2026
      expect(startOfMonth(date).getDate()).toBe(1);
      expect(endOfMonth(date).getDate()).toBe(31);
      expect(startOfWeek).toBeDefined();
      expect(endOfWeek).toBeDefined();
      expect(startOfQuarter).toBeDefined();
      expect(endOfQuarter).toBeDefined();
      expect(startOfYear).toBeDefined();
      expect(endOfYear).toBeDefined();
    });

    // id: du_reexports_isWeekend
    // Decisions: [DU-07]
    it('re-exports isWeekend predicate from date-fns', () => {
      expect(isWeekend(new Date(2026, 0, 17))).toBe(true);  // Saturday
      expect(isWeekend(new Date(2026, 0, 15))).toBe(false);  // Thursday
    });

  });

});
