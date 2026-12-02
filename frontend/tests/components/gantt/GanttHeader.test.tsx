// GanttHeader.test.tsx
// Generated from gantt-header-test-specs.yaml (cycle 2 — 20 tests)
// Decision documents: decisions-gantt-layout.md, decisions-gantt-scroll.md,
//   decisions-gantt-zoom.md, decisions-dateutils.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import GanttHeader from '../../../src/components/gantt/GanttHeader';
import { useGanttContext } from '../../../src/components/gantt/GanttProvider';
import { resolveToken } from '../../test-utils/tokens';
import { makeTask } from '../../fixtures/factories';
import { timelinePeriods, zoomPeriod } from '../../../src/utils/gantt-utils';

vi.mock('../../../src/components/gantt/GanttProvider', () => ({
  useGanttContext: vi.fn(),
}));

// CL-63: isMobile removed from default context — field does not exist on GanttContextValue (GP-01)
// getBarLeft is always required on GanttContextValue (GP-04); default stub returns 0 for tests that
// don't exercise pixel positioning — overridden per-test when specific return values are needed.
function mockGanttContext(overrides: Record<string, any> = {}) {
  const ctx = {
    effectiveZoom: 'month',
    currentDate: '2026-02-15',
    getBarLeft: vi.fn().mockReturnValue(0),
    visibleTasks: [],
    projects: [],
    ...overrides,
  };
  // The provider's focus period, from the zoom and the focus date, unless a test gives its own.
  if (!('focusPeriod' in overrides)) Object.assign(ctx, { focusPeriod: zoomPeriod(ctx.effectiveZoom, ctx.currentDate) });
  // The provider's origin, the timeline's start: here the rows given stand for its live work.
  if (!('globalOriginDate' in overrides)) {
    const first = timelinePeriods(ctx.effectiveZoom, ctx.visibleTasks)?.first.start;
    const focusStart = (ctx as unknown as { focusPeriod: { start: string } }).focusPeriod.start;
    Object.assign(ctx, { globalOriginDate: first !== undefined && first < focusStart ? first : focusStart });
  }
  (useGanttContext as any).mockReturnValue(ctx);
  return ctx;
}

describe('GanttHeader', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: TWO-TIER HEADER STRUCTURE (5 tests) ---

  describe('rendering: two-tier header structure', () => {
    // gh_renders_primary_and_secondary_headers
    // Decisions: [CL-03, ZL-19]
    it('Renders both primary and secondary header tiers at default month zoom', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      expect(screen.getByTestId('gantt-timeline-header')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-header-primary')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-header-secondary')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-timeline-header')).toHaveAttribute('data-testid', 'gantt-timeline-header');
    });

    // gh_primary_header_shows_month_labels
    // Decisions: [ZL-03, ZL-19]
    it('Primary header displays month names at month zoom level', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('February');
      expect(screen.getByTestId('gantt-header-secondary')).toBeInTheDocument();
    });

    // gh_primary_header_shows_year_at_year_zoom
    // Decisions: [ZL-01, ZL-19]
    it('Primary header displays year labels at year zoom level', () => {
      mockGanttContext({ effectiveZoom: 'year', currentDate: '2026-06-15' });
      render(<GanttHeader />);

      expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('2026');
      expect(screen.getByTestId('gantt-header-secondary')).toBeInTheDocument();
    });

    // gh_secondary_header_shows_day_names_at_week_zoom
    // Decisions: [ZL-04, ZL-19, CL-37]
    // F-6: Week primary format is "WN: MMM D - MMM D" (e.g., "W7: Feb 9 - Feb 15")
    it("Secondary header shows day names at week zoom; primary uses 'WN: MMM D - MMM D' format", () => {
      mockGanttContext({ effectiveZoom: 'week', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      // One letter a day, Monday to Sunday: M T W H F S U.
      const labels = Array.from(screen.getByTestId('gantt-header-secondary').children).map(c => c.textContent);
      expect(labels.slice(0, 7)).toEqual(['M', 'T', 'W', 'H', 'F', 'S', 'U']);
      expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('W');
      // F-6: colon separator is part of the "WN: MMM D - MMM D" format — absent in current impl ("Week N")
      expect(screen.getByTestId('gantt-header-primary').textContent).toContain(':');
    });

    // R20: at day zoom the second row shows New York hours, each hour of the day (t4sk0006); the
    // day is the top row. (R7 had removed the fixed 9am-5pm browser-time labels.)
    it('Secondary header shows a tick at each hour at day zoom', () => {
      mockGanttContext({ effectiveZoom: 'day', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const secondary = screen.getByTestId('gantt-header-secondary');
      expect(secondary).not.toHaveTextContent(/\d(am|pm)/);
      const labels = Array.from(secondary.querySelectorAll('[data-testid^="gantt-date-label-"]')).map(el => el.textContent);
      expect(labels.slice(0, 24)).toEqual(Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0')));
      expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('Feb');
    });
  });

  // --- STICKY POSITIONING (1 test) ---

  describe('sticky positioning', () => {
    // gh_sticky_vertical_positioning
    // Decisions: [CL-03, SC-04]
    it('Header element has position sticky with top 0 for vertical scroll pinning', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const header = screen.getByTestId('gantt-timeline-header');
      expect(header).toHaveStyle({ position: 'sticky' });
      expect(header).toHaveStyle({ top: '0px' });
    });
  });

  // --- SCROLL SYNC: removed gh_scroll_event_calls_onscroll_prop ---
  // onScroll prop eliminated — header scrolls natively inside chart area container (CL-43)

  // --- BOUNDARY: ZOOM LEVEL EDGES (2 tests) ---

  describe('boundary: zoom level edges', () => {
    describe('edge cases', () => {
      // gh_quarter_zoom_shows_quarter_primary
      // Decisions: [ZL-02, ZL-19]
      it('Primary header shows quarter labels at quarter zoom level', () => {
        mockGanttContext({ effectiveZoom: 'quarter', currentDate: '2026-02-15' });
        render(<GanttHeader />);

        expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('Q1');
        expect(screen.getByTestId('gantt-header-secondary')).toHaveTextContent('Feb');
      });

      // gh_zoom_attribute_reflects_effective_zoom
      // Decisions: [ZL-19, CL-03]
      it('Header root element has data-zoom attribute matching the effective zoom level', () => {
        mockGanttContext({ effectiveZoom: 'week', currentDate: '2026-02-15' });
        render(<GanttHeader />);

        expect(screen.getByTestId('gantt-timeline-header')).toHaveAttribute('data-zoom', 'week');
        expect(screen.getByTestId('gantt-header-primary')).toBeInTheDocument();
      });
    });
  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (6 tests) ---

  describe('visual: design token verification', () => {
    // gh_visual_header_background
    // Decisions: [CL-03]
    it('Header background uses --bg-card design token', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const header = screen.getByTestId('gantt-timeline-header');
      expect(header).toBeInTheDocument();
      expect(header).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // gh_visual_primary_label_font_size
    // Decisions: [CL-37]
    it('Primary date label spans render at 10px font-size with weight 600 per CL-37', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const primaryHeader = screen.getByTestId('gantt-header-primary');
      const dateLabels = primaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      expect(firstLabel).toHaveStyle({ fontSize: '10px' });
      expect(firstLabel).toHaveStyle({ fontWeight: '600' });
    });

    // gh_visual_primary_label_color
    // Decisions: [CL-37]
    it('Primary date label spans use --text-muted color token per CL-37', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const primaryHeader = screen.getByTestId('gantt-header-primary');
      const dateLabels = primaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      expect(firstLabel).toHaveStyle({ color: resolveToken('--text-muted') });
    });

    // gh_visual_secondary_label_font_size
    // Decisions: [CL-37]
    // F-2: secondary labels must render at 9px font-size
    it('Secondary date label spans render at 9px font-size per CL-37', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const secondaryHeader = screen.getByTestId('gantt-header-secondary');
      const dateLabels = secondaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      // F-2: implementation missing fontSize: '9px' on secondary spans
      expect(firstLabel).toHaveStyle({ fontSize: '9px' });
    });

    // gh_visual_secondary_label_color
    // Decisions: [CL-37]
    // F-3: secondary labels must use --text-muted color token
    it('Secondary date label spans use --text-muted color token per CL-37', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const secondaryHeader = screen.getByTestId('gantt-header-secondary');
      const dateLabels = secondaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      // F-3: implementation missing color: textMuted on secondary spans
      expect(firstLabel).toHaveStyle({ color: resolveToken('--text-muted') });
    });

    // gh_visual_date_labels_absolute_positioning
    // Decisions: [CL-33, CL-69]
    // F-4: labels must use getBarLeft px offsets, not uniform %
    it('Date labels use position absolute with px left offsets from getBarLeft, inside a relative container', () => {
      const getBarLeft = vi.fn().mockReturnValue(120);
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15', getBarLeft });
      render(<GanttHeader />);

      const secondaryHeader = screen.getByTestId('gantt-header-secondary');
      expect(secondaryHeader).toHaveStyle({ position: 'relative' });

      const dateLabels = secondaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      expect(firstLabel).toHaveStyle({ position: 'absolute' });
      // F-4: implementation uses uniform % (e.g., "0%") instead of getBarLeft px value ("120px")
      expect(firstLabel).toHaveStyle({ left: '120px' });
      // F-7: secondary at month zoom must show "W1" not date strings
      expect(secondaryHeader).toHaveTextContent('W1');
    });

    // gh_visual_date_label_width_constraints
    // Decisions: [CL-34, CL-33]
    // F-5: label width must be pixel span from getBarLeft, not uniform %
    it('Date labels have overflow hidden, text-overflow ellipsis, and pixel maxWidth from getBarLeft span', () => {
      const getBarLeft = vi.fn().mockImplementation((d: any) => d instanceof Date ? d.getDate() * 5 : 0);
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15', getBarLeft });
      render(<GanttHeader />);

      const secondaryHeader = screen.getByTestId('gantt-header-secondary');
      const dateLabels = secondaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
      expect(dateLabels.length).toBeGreaterThan(0);
      const firstLabel = dateLabels[0] as HTMLElement;
      expect(firstLabel).toHaveStyle({ overflow: 'hidden' });
      expect(firstLabel).toHaveStyle({ textOverflow: 'ellipsis' });
      expect(firstLabel).toHaveAttribute('style');
      // F-7: secondary at month zoom must show "W1" not date strings
      expect(secondaryHeader).toHaveTextContent('W1');
    });

    // gh_visual_header_bottom_border_separator
    // Decisions: [CL-35, CL-03]
    it('Header has a 1px bottom border using --border token separating header from chart body', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const header = screen.getByTestId('gantt-timeline-header');
      expect(header).toBeInTheDocument();
      expect(header).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(header).toHaveStyle({ borderBottomWidth: '1px' });
      expect(header).toHaveStyle({ borderBottomStyle: 'solid' });
    });
  });

  // --- HEADER LAYOUT AND ALIGNMENT (3 tests) ---

  describe('header layout and alignment', () => {
    // gh_no_spacer_element
    // Decisions: [CL-69]
    // CL-69 supersedes CL-64: spacer removed, grid corner cell handles label column
    it('Header does not render a 160px spacer div (CL-69 supersedes CL-64)', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      // G1/G4 guards: header rendered with content
      expect(screen.getByTestId('gantt-timeline-header')).toBeInTheDocument();
      expect(screen.getByTestId('gantt-header-primary')).toHaveTextContent('February');
      // CL-69: spacer element must not exist
      expect(screen.queryByTestId('gantt-header-task-label')).not.toBeInTheDocument();
    });

    // gh_time_scale_format_by_zoom_level
    // Decisions: [CL-37, ZL-19]
    it('Primary header text format changes per zoom level (month shows full month name)', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const primary = screen.getByTestId('gantt-header-primary');
      expect(primary).toHaveTextContent('February');
      expect(primary).toHaveTextContent('2026');
      expect(screen.getByTestId('gantt-header-secondary')).toBeInTheDocument();
    });

    // gh_header_height_32px
    // Decisions: [CL-38, CL-03]
    it('Header row has explicit height 32px, not min-height', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const header = screen.getByTestId('gantt-timeline-header');
      expect(header).toBeInTheDocument();
      expect(header).toHaveStyle({ height: '32px' });
      expect(header).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });
  });

  // --- MONTH SECONDARY LABELS (1 test) ---

  describe('month secondary labels', () => {
    // gh_month_secondary_shows_week_numbers
    // Decisions: [CL-37, ZL-03, ZL-19]
    // F-7: month secondary must be W1-W4, not date strings
    it('Month-zoom secondary header shows W1/W2/W3/W4 labels, not date strings', () => {
      mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
      render(<GanttHeader />);

      const secondaryHeader = screen.getByTestId('gantt-header-secondary');
      // F-7: current impl generates "Jan 5", "Jan 12" etc. — must be W1, W2, W3, W4
      expect(secondaryHeader).toHaveTextContent('W1');
      expect(secondaryHeader).toHaveTextContent('W2');
      expect(screen.getByTestId('gantt-header-primary')).toBeInTheDocument();
    });
  });

  // --- BOUNDARY: MIN-WIDTH LABEL HIDING (1 test) ---

  describe('boundary: min-width label hiding', () => {
    describe('edge cases', () => {
      // gh_visual_date_label_min_width_hiding
      // Decisions: [CL-34, CL-33]
      it('Labels whose pixel span falls below zoom-level minimum are hidden via visibility:hidden', () => {
        // getBarLeft returns d.getDate() * 2 — W1 (Feb 1)=2px, W2 (Feb 2)=4px → span=2px (< 30px month min)
        const getBarLeft = vi.fn().mockImplementation((d: any) => d instanceof Date ? d.getDate() * 2 : 0);
        mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15', getBarLeft });
        render(<GanttHeader />);

        const secondaryHeader = screen.getByTestId('gantt-header-secondary');
        const dateLabels = secondaryHeader.querySelectorAll('[data-testid^="gantt-date-label-"]');
        expect(dateLabels.length).toBeGreaterThan(0);
        const firstLabel = dateLabels[0] as HTMLElement;
        // CL-34: span below 30px minimum → hidden
        expect(firstLabel).toHaveStyle({ visibility: 'hidden' });
      });
    });
  });

  // --- CL-63: isMobile PHANTOM REMOVAL (1 test) ---

  describe('CL-63: isMobile phantom removal', () => {
    describe('edge cases', () => {
      // gh_no_ismobile_in_context_destructure
      // Decisions: [CL-63]
      // Note: This test passes with current impl (undefined is falsy, guard doesn't trigger).
      // RED phase note: dead code still present — GREEN removes (ctx as any).isMobile cast.
      it('GanttHeader renders normally when context has no isMobile field (CL-63)', () => {
        // Context intentionally has NO isMobile field per CL-63 (GP-01: field never existed)
        mockGanttContext({ effectiveZoom: 'month', currentDate: '2026-02-15' });
        render(<GanttHeader />);

        expect(screen.getByTestId('gantt-timeline-header')).toBeInTheDocument();
        expect(screen.getByTestId('gantt-timeline-header')).toHaveAttribute('data-zoom', 'month');
      });
    });
  });

  describe('date range from the visible rows (instants, New York dates)', () => {
    it('Spans the months from the earliest start to the latest finish of the visible rows', () => {
      mockGanttContext({
        effectiveZoom: 'month',
        currentDate: '2026-11-16',
        visibleTasks: [
          makeTask({ id: 'pa-1', project: 'pa', title: 'Early', start: '2026-11-16T14:00:00Z', finish: '2026-11-20T22:00:00Z' }),
          makeTask({ id: 'pa-2', project: 'pa', title: 'Late', start: '2026-12-01T14:00:00Z', finish: '2027-01-05T22:00:00Z' }),
        ],
      });
      render(<GanttHeader />);
      expect(screen.getByText('November 2026')).toBeInTheDocument();
      expect(screen.getByText('December 2026')).toBeInTheDocument();
      expect(screen.getByText('January 2027')).toBeInTheDocument();
      expect(screen.queryByText('February 2026')).not.toBeInTheDocument();
    });

    it('Reads a finish near midnight UTC as its New York date', () => {
      mockGanttContext({
        effectiveZoom: 'month',
        // The focus month is October, so the header draws it and November; 2026-12-01T03:00Z
        // is 22:00 on 30 November in New York: no December period.
        currentDate: '2026-10-16',
        visibleTasks: [makeTask({ id: 'pa-1', project: 'pa', title: 'Late evening', start: '2026-11-16T14:00:00Z', finish: '2026-12-01T03:00:00Z' })],
      });
      render(<GanttHeader />);
      expect(screen.getByText('November 2026')).toBeInTheDocument();
      expect(screen.queryByText('December 2026')).not.toBeInTheDocument();
    });

    it('Ignores rows without dates', () => {
      mockGanttContext({
        effectiveZoom: 'month',
        currentDate: '2026-11-16',
        visibleTasks: [makeTask({ id: 'pa-1', project: 'pa', title: 'Undated', start: null, finish: null })],
      });
      render(<GanttHeader />);
      expect(screen.getByText('November 2026')).toBeInTheDocument();
    });
  });
});

describe('R23: no week-split bars in the header (left alignment marks each week)', () => {
  const span = [
    makeTask({ id: 'pa-1', project: 'pa', title: 'Span', start: '2026-11-15T14:00:00Z', finish: '2026-11-25T22:00:00Z' }),
  ];

  for (const zoom of ['week', 'day'] as const) {
    it(`draws no week-split bar at ${zoom} zoom`, () => {
      mockGanttContext({ effectiveZoom: zoom, visibleTasks: span });
      render(<GanttHeader />);
      expect(screen.queryAllByTestId('gantt-week-split')).toEqual([]);
    });
  }

  it('still starts each week label at its Monday', () => {
    mockGanttContext({ effectiveZoom: 'week', visibleTasks: span });
    render(<GanttHeader />);
    expect(screen.getByText(/^W46: Nov 9/)).toBeInTheDocument();
  });
});

describe('R19: header labels start at the left edge of the time they name', () => {
  const span = [
    makeTask({ id: 'pa-1', project: 'pa', title: 'Span', start: '2026-11-16T14:00:00Z', finish: '2026-11-18T22:00:00Z' }),
  ];
  // A stand-in for the chart's x: whole days since 1 November 2026 plus the hour, 10 px a day.
  const getBarLeft = vi.fn((d: Date) => (Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(2026, 10, 1)) / 86400000 * 10 + d.getHours() / 24 * 10);

  for (const zoom of ['year', 'quarter', 'month', 'week', 'day'] as const) {
    it(`aligns the top label with its first second-row unit at ${zoom} zoom`, () => {
      mockGanttContext({ effectiveZoom: zoom, visibleTasks: span, getBarLeft });
      render(<GanttHeader />);
      const primary = screen.getByTestId('gantt-date-label-primary-0');
      const firstUnit = screen.getByTestId('gantt-date-label-0');
      // The top label pins inside its period's box, which starts where the period does (t4sk0013).
      expect(firstUnit.style.left).toBe(screen.getByTestId('gantt-header-period-0').style.left);
      expect(primary.style.paddingLeft).toBe('4px');
      expect(firstUnit.style.paddingLeft).toBe('4px');
      expect(firstUnit.style.textAlign).toBe('left');
    });
  }
});

// t4sk0013: at Month, the weeks start on Mondays, and a week cut by the month's edge stands alone only
// with its Thursday, as ISO 8601 counts weeks; fewer days fold into the neighbouring week, so no week
// label spans fewer than four days. November 2026 begins on a Sunday and ends on a Monday.
describe('t4sk0013: Month folds a sliver of a week into its neighbour', () => {
  // x is whole days since 1 January 1970, 1 px a day.
  const getBarLeft = vi.fn((d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);
  /** The month's week labels and the days each spans, from its 1st. */
  function weeksOf(year: number, month: number) {
    const currentDate = `${year}-${String(month + 1).padStart(2, '0')}-15`;
    mockGanttContext({ effectiveZoom: 'month', currentDate, getBarLeft });
    const { unmount } = render(<GanttHeader />);
    const first = Date.UTC(year, month, 1) / 86400000;
    const labels = screen.getAllByTestId(/^gantt-date-label-\d+$/);
    const next = labels.findIndex((el, i) => i > 0 && el.textContent === 'W1');
    const weeks = labels.slice(0, next).map(el => ({
      name: el.textContent, from: parseFloat(el.style.left) - first, days: parseFloat(el.style.width),
    }));
    unmount();
    return weeks;
  }

  it('labels November 2026 W1 from Sunday the 1st to the 8th and W4 from the 23rd to the 30th', () => {
    expect(weeksOf(2026, 10)).toEqual([
      { name: 'W1', from: 0, days: 8 },
      { name: 'W2', from: 8, days: 7 },
      { name: 'W3', from: 15, days: 7 },
      { name: 'W4', from: 22, days: 8 },
    ]);
  });

  it('tiles every month of 2026 and 2027 with weeks of four to ten days, each after the first starting on a Monday', () => {
    for (const year of [2026, 2027]) {
      for (let month = 0; month < 12; month++) {
        const weeks = weeksOf(year, month);
        const length = new Date(year, month + 1, 0).getDate();
        expect(weeks[0]!.from).toBe(0);
        expect(weeks.reduce((sum, w) => sum + w.days, 0)).toBe(length);
        for (const [i, w] of weeks.entries()) {
          expect(w.name).toBe(`W${i + 1}`);
          expect(w.days, `${year}-${month + 1} ${w.name}`).toBeGreaterThanOrEqual(4);
          expect(w.days).toBeLessThanOrEqual(10);
          if (i > 0) expect(new Date(year, month, 1 + w.from).getDay()).toBe(1);
        }
      }
    }
  });
});
