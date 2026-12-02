import React from 'react';
import { render } from '@testing-library/react';
import type { Task } from '@/context/DashboardContext';
import {
  hoursToDays,
  isSummaryTask,
  getDepth,
  isTaskVisible,
  treeOrder,
  truncateTitle,
  displayZoom,
  normalizeZoom,
  renderMathText,
  daysDiff,
  computeDependencyChain,
  getVisibleAncestor,
  getDescendants,
  ZOOM_ORDER,
  zoomPeriod,
  timelinePeriods,
  UNMEASURED_CHART_WIDTH,
  zoomPxPerDay,
  ZOOM_MIN_BAR_WIDTH,
} from '@/utils/gantt-utils';
import { makeTask } from '../fixtures/factories';

// A task in project p with the given parent and predecessors.
function t(slug: string, parent: string | null = null, predecessors: string[] = []): Task {
  return makeTask({
    id: slug,
    project: 'p',
    title: slug,
    parent,
    dependencies: predecessors.map((predecessor) => ({ predecessor, lagHours: 0 })),
  });
}

describe('gantt-utils', () => {
  // ============================================================
  // TASK QUERIES
  // ============================================================

  describe('hoursToDays', () => {
    it('divides by 8 and rounds fractional result', () => {
      expect(hoursToDays(20)).toBe(3);
    });

    it('returns exact value when hours divide evenly by 8', () => {
      expect(hoursToDays(16)).toBe(2);
    });

    it('returns 0 for zero-hour milestone tasks', () => {
      expect(hoursToDays(0)).toBe(0);
    });
  });

  describe('isSummaryTask', () => {
    it('returns true when another task names this one as parentSlug', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(isSummaryTask(all[0]!, all)).toBe(true);
    });

    it('returns false when no task names this one as parentSlug', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(isSummaryTask(all[1]!, all)).toBe(false);
    });
  });

  describe('getDepth', () => {
    it('returns 0 for a root task with no parent', () => {
      const all = [t('p-1')];
      expect(getDepth(all[0]!, all)).toBe(0);
    });

    it('clamps depth at depthCap when hierarchy is deeper', () => {
      const all = [t('p-1'), t('p-2', 'p-1'), t('p-3', 'p-2')];
      expect(getDepth(all[2]!, all, 1)).toBe(1);
    });

    it('stops counting when parentSlug names a task not in the list', () => {
      const all = [t('p-2', 'p-9')];
      expect(getDepth(all[0]!, all)).toBe(1);
    });

    it('returns correct depth by walking the parent chain', () => {
      const all = [t('p-1'), t('p-2', 'p-1'), t('p-3', 'p-2')];
      expect(getDepth(all[2]!, all)).toBe(2);
    });
  });

  describe('isTaskVisible', () => {
    it('returns true for root tasks regardless of expanded state', () => {
      const all = [t('p-1')];
      expect(isTaskVisible(all[0]!, all, [])).toBe(true);
    });

    it('returns true when all ancestors are expanded', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(isTaskVisible(all[1]!, all, ['p-1'])).toBe(true);
    });

    it('returns false when any ancestor is collapsed', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(isTaskVisible(all[1]!, all, [])).toBe(false);
    });
  });

  describe('treeOrder', () => {
    // A task with a start instant on day d of November 2026.
    const at = (slug: string, parent: string | null, d: number): Task =>
      ({ ...t(slug, parent), start: `2026-11-${String(d).padStart(2, '0')}T14:00:00Z` });

    it('puts each task directly after its parent, even when its id sorts first', () => {
      const order = treeOrder([at('a-child', 'z-group', 2), at('m-grandchild', 'a-child', 3), at('z-group', null, 1), at('b-root', null, 5)]);
      expect(order.map(x => x.id)).toEqual(['z-group', 'a-child', 'm-grandchild', 'b-root']);
    });

    it('orders siblings by start, then id', () => {
      const order = treeOrder([at('a', null, 9), at('c', null, 2), at('b', null, 2)]);
      expect(order.map(x => x.id)).toEqual(['b', 'c', 'a']);
    });

    it('keeps a task whose parent is not in the list, as a root', () => {
      const order = treeOrder([at('k', 'gone', 4), at('j', null, 1)]);
      expect(order.map(x => x.id)).toEqual(['j', 'k']);
    });
  });

  // ============================================================
  // DISPLAY
  // ============================================================

  describe('truncateTitle', () => {
    it('returns a title that fits unchanged', () => {
      expect(truncateTitle('Write draft', 20)).toBe('Write draft');
    });

    it('cuts a long title and ends it with an ellipsis, within maxChars', () => {
      const out = truncateTitle('Draft submitted to co-authors', 12);
      expect(out).toBe('Draft submi\u2026');
      expect(out.length).toBe(12);
    });

    it('returns an empty string when there is no room', () => {
      expect(truncateTitle('Anything', 0)).toBe('');
    });

    it('never cuts inside $…$: a cut that would falls before the maths, so what is left renders', () => {
      expect(truncateTitle('Fit $\\sigma_c$ to the wind', 8)).toBe('Fit\u2026');
      expect(truncateTitle('Fit $\\sigma_c$ to the wind', 18)).toBe('Fit $\\sigma_c$ to\u2026');
    });
  });

  describe('displayZoom', () => {
    // id: gu_display_zoom_capitalizes
    // Decisions: [GD-04]
    it('capitalizes the first letter of the zoom level string', () => {
      expect(displayZoom('month')).toBe('Month');
    });

    // id: gu_display_zoom_already_capitalized
    // Decisions: [GD-04]
    it('preserves already-capitalized input', () => {
      expect(displayZoom('Week')).toBe('Week');
    });
  });

  describe('normalizeZoom', () => {
    // id: gu_normalize_zoom_valid_lowercase
    // Decisions: [GD-04]
    it('returns lowercase zoom level unchanged', () => {
      expect(normalizeZoom('month')).toBe('month');
    });

    // id: gu_normalize_zoom_case_insensitive
    // Decisions: [GD-04]
    it('lowercases input before matching against ZOOM_ORDER', () => {
      expect(normalizeZoom('WEEK')).toBe('week');
    });

    // id: gu_normalize_zoom_invalid_defaults_to_month
    // Decisions: [GD-04]
    it('returns "month" for unrecognized zoom string', () => {
      expect(normalizeZoom('biweekly')).toBe('month');
    });

    describe('edge cases', () => {
      // id: gu_normalize_zoom_undefined_defaults_to_month
      // Decisions: [GD-04]
      it('returns "month" when input is undefined', () => {
        expect(normalizeZoom(undefined)).toBe('month');
      });
    });
  });

  describe('renderMathText', () => {
    // id: gu_render_math_text_plain_string
    // Decisions: [GD-04]
    it('returns plain string when no $ delimiters present', () => {
      expect(renderMathText('Plain text without math')).toBe('Plain text without math');
    });

    // id: gu_render_math_text_splits_on_dollar_signs
    // Decisions: [GD-04]
    it('splits on $...$ and produces math spans', () => {
      const result = renderMathText('Fit $\\chi^2$ model');
      // Result should be an array with length > 1
      expect(Array.isArray(result)).toBe(true);
      const arr = result as unknown[];
      expect(arr.length).toBeGreaterThan(1);
      expect(arr).toContain('Fit ');

      // Render to verify data-math span
      const { container } = render(React.createElement('span', null, result));
      expect(container.querySelector('[data-math]')).not.toBeNull();
    });

    describe('edge cases', () => {
      // id: gu_render_math_text_no_dollar_signs_returns_string
      // Decisions: [GD-04]
      it('returns input unchanged for empty string', () => {
        expect(renderMathText('')).toBe('');
      });
    });
  });

  // ============================================================
  // LAYOUT
  // ============================================================

  describe('daysDiff', () => {
    it('returns positive number when target is after current date', () => {
      expect(daysDiff('2026-02-10', '2026-02-05')).toBe(5);
    });

    it('returns negative number when target is before current date', () => {
      expect(daysDiff('2026-02-01', '2026-02-05')).toBe(-4);
    });

    it('returns 0 when both dates are the same', () => {
      expect(daysDiff('2026-02-05', '2026-02-05')).toBe(0);
    });
  });

  // ============================================================
  // GRAPH (display: the dependency-chain highlight)
  // ============================================================

  describe('computeDependencyChain', () => {
    it('includes the selected task itself', () => {
      const all = [t('p-1')];
      expect([...computeDependencyChain('p-1', all, new Set<string>())]).toContain('p-1');
    });

    it('includes predecessors and successors via BFS', () => {
      const all = [t('p-1'), t('p-2', null, ['p-1']), t('p-3', null, ['p-2'])];
      const chain = [...computeDependencyChain('p-2', all, new Set<string>())];
      expect(chain).toEqual(expect.arrayContaining(['p-1', 'p-2', 'p-3']));
    });

    it('follows a dependency across projects', () => {
      const other = makeTask({ id: 'q-1', project: 'q', title: 'q-1', dependencies: [{ predecessor: 'p-1', lagHours: 0 }] });
      const all = [t('p-1'), other];
      expect([...computeDependencyChain('p-1', all, new Set<string>())]).toContain('q-1');
    });

    it('includes descendants of collapsed summary tasks', () => {
      const all = [t('p-1'), t('p-2', 'p-1'), t('p-3', 'p-1'), t('p-4', null, ['p-2'])];
      const chain = [...computeDependencyChain('p-1', all, new Set<string>())];
      expect(chain).toEqual(expect.arrayContaining(['p-1', 'p-2', 'p-3', 'p-4']));
    });

    it('does not add descendants when summary is expanded', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      const chain = [...computeDependencyChain('p-1', all, new Set(['p-1']))];
      expect(chain).toContain('p-1');
      expect(chain).not.toContain('p-2');
    });

    it('returns empty set for a slug not in the list', () => {
      expect([...computeDependencyChain('p-9', [t('p-1')], new Set<string>())]).toEqual([]);
    });
  });

  describe('getVisibleAncestor', () => {
    it('returns the task itself when it is visible', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(getVisibleAncestor('p-2', all, new Set(['p-1']))).toBe('p-2');
    });

    it('returns nearest visible ancestor when task is hidden', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(getVisibleAncestor('p-2', all, new Set<string>())).toBe('p-1');
    });

    it('returns the slug for a root-level task', () => {
      expect(getVisibleAncestor('p-1', [t('p-1')], new Set<string>())).toBe('p-1');
    });
  });

  describe('getDescendants', () => {
    it('returns all direct and indirect children', () => {
      const all = [t('p-1'), t('p-2', 'p-1'), t('p-3', 'p-1'), t('p-4', 'p-2')];
      expect(getDescendants('p-1', all)).toEqual(expect.arrayContaining(['p-2', 'p-3', 'p-4']));
    });

    it('does not include the input slug in results', () => {
      const all = [t('p-1'), t('p-2', 'p-1')];
      expect(getDescendants('p-1', all)).not.toContain('p-1');
    });

    it('returns empty array for a leaf task', () => {
      expect(getDescendants('p-1', [t('p-1')])).toEqual([]);
    });
  });

  // ============================================================
  // CONSTANTS
  // ============================================================

  describe('ZOOM_ORDER', () => {
    // id: gu_zoom_order_correct_sequence
    // Decisions: [GD-04]
    it('defines zoom levels from coarsest to finest', () => {
      expect(ZOOM_ORDER).toEqual(['year', 'quarter', 'month', 'week', 'day']);
    });

    // id: gu_zoom_order_has_five_levels
    // Decisions: [GD-04]
    it('contains exactly 5 zoom levels', () => {
      expect(ZOOM_ORDER).toHaveLength(5);
      expect(ZOOM_ORDER).toEqual(['year', 'quarter', 'month', 'week', 'day']);
    });
  });

  describe('zoomPxPerDay', () => {
    // A zoom level shows the period its name says across the chart area, whatever the window's width (t4sk0006).
    const PERIOD_DAYS: Record<string, number> = { year: 365, quarter: 92, month: 30, week: 7, day: 1 };
    it.each([['narrow', 1057], ['wide', 2337]])('fills a %s chart area (%i px) with the period holding the date', (_name, width) => {
      for (const zoom of ZOOM_ORDER) {
        expect(width / zoomPxPerDay(zoom, width, '2026-11-16')).toBeCloseTo(PERIOD_DAYS[zoom]!, 9);
      }
    });

    it('spans the days of the period itself: February, a leap year, a 31-day month', () => {
      expect(1000 / zoomPxPerDay('month', 1000, '2027-02-14')).toBeCloseTo(28, 9);
      expect(1000 / zoomPxPerDay('month', 1000, '2026-12-31')).toBeCloseTo(31, 9);
      expect(1000 / zoomPxPerDay('year', 1000, '2028-06-01')).toBeCloseTo(366, 9);
      expect(1000 / zoomPxPerDay('quarter', 1000, '2027-02-14')).toBeCloseTo(90, 9);
    });

    it('takes the unmeasured width until the chart area is laid out', () => {
      expect(zoomPxPerDay('week', 0, '2026-11-16')).toBe(UNMEASURED_CHART_WIDTH / 7);
    });
  });

  describe('zoomPeriod', () => {
    // The period whose start the chart scrolls to the task column's edge (t4sk0006).
    it('is the year, quarter, month, week from Monday, or day holding the date, and the first day after it', () => {
      expect(zoomPeriod('year', '2026-11-16')).toEqual({ start: '2026-01-01', next: '2027-01-01' });
      expect(zoomPeriod('quarter', '2026-11-16')).toEqual({ start: '2026-10-01', next: '2027-01-01' });
      expect(zoomPeriod('month', '2026-11-16')).toEqual({ start: '2026-11-01', next: '2026-12-01' });
      expect(zoomPeriod('week', '2026-11-22')).toEqual({ start: '2026-11-16', next: '2026-11-23' });
      expect(zoomPeriod('day', '2026-11-16')).toEqual({ start: '2026-11-16', next: '2026-11-17' });
    });
  });

  describe('timelinePeriods', () => {
    // Where the timeline begins and ends (t4sk0012, t4sk0007): the periods holding the earliest start
    // and the last finish among the rows shown, by their New York dates.
    const rows = [
      { start: '2026-11-12T14:00:00Z', finish: '2026-11-13T22:00:00Z' },
      { start: null, finish: null },
      { start: '2026-11-16T14:00:00Z', finish: '2027-01-05T03:00:00Z' }, // 4 January 22:00 in New York
    ];
    it('is the period holding the earliest start and the one holding the last finish, at the zoom', () => {
      expect(timelinePeriods('month', rows)).toEqual({
        first: { start: '2026-11-01', next: '2026-12-01' },
        last: { start: '2027-01-01', next: '2027-02-01' },
      });
      expect(timelinePeriods('week', rows)).toEqual({
        first: { start: '2026-11-09', next: '2026-11-16' },
        last: { start: '2027-01-04', next: '2027-01-11' },
      });
    });
    it('is null when no row has dates', () => {
      expect(timelinePeriods('day', [{ start: null, finish: null }])).toBeNull();
      expect(timelinePeriods('day', [])).toBeNull();
    });
  });

  describe('ZOOM_MIN_BAR_WIDTH', () => {
    // id: gu_zoom_min_bar_width_correct_values
    // Decisions: [GD-04]
    it('maps each zoom level to its minimum bar width in pixels', () => {
      expect(ZOOM_MIN_BAR_WIDTH).toEqual({
        year: 8,
        quarter: 12,
        month: 20,
        week: 30,
        day: 40,
      });
    });

    // id: gu_zoom_min_bar_width_day_is_largest
    // Decisions: [GD-04]
    it('day value is the largest minimum', () => {
      expect(ZOOM_MIN_BAR_WIDTH.day!).toBeGreaterThan(ZOOM_MIN_BAR_WIDTH.week!);
    });
  });
});
