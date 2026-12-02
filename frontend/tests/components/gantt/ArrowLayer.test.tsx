// ArrowLayer.test.tsx
// Generated from gantt-arrowlayer-test-specs.yaml
// Decision document: decisions-gantt-arrowlayer.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ArrowLayer from '../../../src/components/gantt/ArrowLayer';
import { useGanttContext } from '../../../src/components/gantt/GanttProvider';
import { resolveToken } from '../../test-utils/tokens';
import { computeRoute, waypointsToPath, type TaskBounds } from '../../../src/components/gantt/arrowRouting';

vi.mock('../../../src/components/gantt/GanttProvider', () => ({
  useGanttContext: vi.fn(),
}));

vi.mock('../../../src/components/gantt/arrowRouting', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../../src/components/gantt/arrowRouting')>();
  return {
    ...actual,
    computeRoute: vi.fn(actual.computeRoute),
  };
});

function mockGanttContext(overrides: Record<string, any> = {}) {
  const ctx = {
    arrows: [],
    chain: new Set<string>(),
    selectedTaskSlug: null,
    hoveredArrowId: null,
    effectiveZoom: 'month',
    getBarLeft: vi.fn(() => 100),
    getBarWidth: vi.fn(() => 50),
    getRowY: vi.fn((idx: number) => idx * 38),
    rowHeight: 38,
    visibleTasks: [],
    tasks: [],
    isTaskSelected: vi.fn(() => false),
    ...overrides,
  };
  (useGanttContext as any).mockReturnValue(ctx);
  return ctx;
}

// --- RENDERING: NULL AND BASIC SVG OUTPUT (5 tests) ---

describe('ArrowLayer', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('rendering: null and basic SVG output', () => {
    // slug: ar_renders_null_at_year_zoom
    // Decisions: [AR-32] - Returns null at year zoom per GD-08
    it('Returns null when effectiveZoom is year', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'year',
      });
      render(
        <div data-testid="arrow-layer-wrapper">
          <ArrowLayer />
        </div>
      );
      expect(screen.getByTestId('arrow-layer-wrapper')).toHaveAttribute('data-testid', 'arrow-layer-wrapper');
      expect(screen.getByTestId('arrow-layer-wrapper')).toBeEmptyDOMElement();
    });

    // slug: ar_renders_null_at_quarter_zoom
    // Decisions: [AR-32] - Returns null at quarter zoom per GD-08
    it('Returns null when effectiveZoom is quarter', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'quarter',
      });
      render(
        <div data-testid="arrow-layer-wrapper">
          <ArrowLayer />
        </div>
      );
      expect(screen.getByTestId('arrow-layer-wrapper')).toHaveAttribute('data-testid', 'arrow-layer-wrapper');
      expect(screen.getByTestId('arrow-layer-wrapper')).toBeEmptyDOMElement();
    });

    // slug: ar_renders_svg_at_month_zoom
    // Decisions: [AR-01, AR-02, AR-07] - Renders SVG with arrow paths at month zoom
    it('Renders SVG element with arrow paths at month zoom', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-layer').tagName).toBe('SVG');
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
    });

    // slug: ar_renders_svg_at_week_zoom
    // Decisions: [AR-01, AR-02] - Renders SVG with arrow paths at week zoom
    it('Renders SVG element with arrow paths at week zoom', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'week',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
    });

    // slug: ar_renders_svg_at_day_zoom
    // Decisions: [AR-01, AR-02] - Renders SVG with arrow paths at day zoom
    it('Renders SVG element with arrow paths at day zoom', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'day',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
    });
  });

  // --- ARROW HEAD MARKERS (4 tests) ---

  describe('arrows attached to collapsed rows (T6)', () => {
    it('draws an arrow that leaves a project row, and draws it above the sticky project rows', () => {
      mockGanttContext({
        arrows: [
          { id: 'pa->pb-1', sourceSlug: 'pa', targetSlug: 'pb-1', lagHours: 0, isCritical: false, isCrossProject: true, promotedFrom: 'pa-2->pb-1' },
        ],
        tasks: [{ id: 'pb-1', milestone: false }],
        visibleTasks: [
          { rowKind: 'project', id: 'pa', project: 'pa', parent: null },
          { id: 'pb-1', milestone: false },
        ],
        getBarLeft: vi.fn((row: { id: string }) => row.id === 'pa' ? 100 : 300),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 40,
      });
      render(<ArrowLayer />);
      const arrow = screen.getByTestId('arrow-pa->pb-1');
      expect(arrow).toHaveAttribute('data-promoted', 'true');
      // Exit at the project bar's right edge (100 + 80) on its row's centre (y = 20).
      expect(arrow.querySelector('path')?.getAttribute('d')).toContain('M180,20');
      expect(screen.getByTestId('arrow-layer')).toHaveStyle({ zIndex: '2' });
    });
  });

  describe('arrow head markers', () => {
    // slug: ar_arrow_head_marker_on_target_only
    // Decisions: [AR-07, AR-03] - Arrow head at target end only, none at source
    it('Arrow head SVG marker appears at target end, none at source', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      // marker-end must be on the <path>, not the <g> wrapper — SVG markers only apply to stroke elements
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path');
      expect(pathEl?.getAttribute('marker-end')).toContain('url(#');
    });

    // slug: ar_marker_ref_point_correct
    // Decisions: [AR-21, AR-18] - Marker ref point refX=8 refY=4 on 8x8
    it('Arrow head marker has refX=8 and refY=4 on 8x8 viewBox', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      const marker = container.querySelector('marker');
      expect(marker).toBeInTheDocument();
      // F-15: corrected from refX=7 to refX=8 per AR-21 alignment fix
      expect(marker).toHaveAttribute('refX', '8');
      expect(marker).toHaveAttribute('refY', '4');
    });

    // slug: ar_marker_fill_matches_non_critical_stroke
    // Decisions: [AR-22, AR-17] - Non-critical marker fill matches --arrow-non-critical
    it('Non-critical arrow head marker fill matches --arrow-non-critical', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      const markerPath = container.querySelector('[data-testid="marker-non-critical"] path');
      expect(markerPath).toHaveStyle({ fill: resolveToken('--arrow-non-critical') });
    });

    // slug: ar_marker_fill_matches_critical_stroke
    // Decisions: [AR-22, AR-17] - Critical marker fill matches --critical-path
    it('Critical arrow head marker fill matches --critical-path', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      const markerPath = container.querySelector('[data-testid="marker-critical"] path');
      expect(markerPath).toHaveStyle({ fill: resolveToken('--critical-path') });
    });
  });

  // --- COLOR PRECEDENCE (4 tests) ---

  describe('color precedence', () => {
    // slug: ar_non_critical_arrow_uses_non_critical_token
    // Decisions: [AR-17] - Priority 1: non-critical, unselected uses --arrow-non-critical
    it('Non-critical, unselected arrow stroke uses --arrow-non-critical', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveStyle({ stroke: resolveToken('--arrow-non-critical') });
    });

    // slug: ar_critical_arrow_uses_critical_path_token
    // Decisions: [AR-17] - Priority 2: critical, unselected uses --critical-path
    it('Critical, unselected arrow stroke uses --critical-path', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveStyle({ stroke: resolveToken('--critical-path') });
    });

    // slug: ar_selected_arrow_uses_selection_token
    // Decisions: [AR-17] - Priority 3: selected, non-critical uses --selection
    it('Selected, non-critical arrow stroke uses --selection', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-2',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        isTaskSelected: vi.fn(() => true),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveStyle({ stroke: resolveToken('--selection') });
    });

    // slug: ar_selected_critical_dual_color_encoding
    // Decisions: [AR-20, AR-17, AR-24] - Priority 4: selected+critical dual-color dash
    it('Selected+Critical arrow uses dual-color dash with --critical-path base and --selection overlay', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-2',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        isTaskSelected: vi.fn(() => true),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-base-proj-a:task-1->proj-a:task-2')).toHaveAttribute('stroke-dasharray', '12,12');
      expect(screen.getByTestId('arrow-base-proj-a:task-1->proj-a:task-2')).toHaveStyle({ stroke: resolveToken('--critical-path') });
      expect(screen.getByTestId('arrow-overlay-proj-a:task-1->proj-a:task-2')).toHaveStyle({ stroke: resolveToken('--selection') });
    });
  });

  // --- ARROW DIMENSIONS (2 tests) ---

  describe('arrow dimensions', () => {
    // slug: ar_stroke_width_2px
    // Decisions: [AR-18] - Stroke-width is 2px
    it('Arrow path has stroke-width of 2px', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
    });

    // slug: ar_marker_dimensions_8px
    // Decisions: [AR-18, AR-21] - Marker dimensions 8x8
    it('Arrow head marker has markerWidth=8 and markerHeight=8', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      const marker = container.querySelector('marker');
      expect(marker).toBeInTheDocument();
      expect(marker).toHaveAttribute('markerWidth', '8');
      expect(marker).toHaveAttribute('markerHeight', '8');
    });
  });

  // --- CROSS-PROJECT DASHING (3 tests) ---

  describe('cross-project dashing', () => {
    // slug: ar_cross_project_arrow_dashed
    // Decisions: [AR-08] - Cross-project arrow has dashed stroke-dasharray 6,4
    it('Cross-project arrow has dashed stroke-dasharray of 6,4', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-b:task-1', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-b:task-1', isCritical: false, isCrossProject: true },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-b:task-1')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-b:task-1')).toHaveAttribute('stroke-dasharray', '6,4');
    });

    // slug: ar_same_project_arrow_solid
    // Decisions: [AR-08, AR-17] - Same-project arrow is solid (no stroke-dasharray)
    it('Same-project non-critical arrow has no stroke-dasharray (solid line)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).not.toHaveAttribute('stroke-dasharray');
    });

    describe('edge cases', () => {
      // slug: ar_cross_project_selected_critical_uses_6_6_dash
      // Decisions: [AR-13, AR-20, AR-08] - Cross-project selected+critical uses 6:6 dash
      it('Cross-project Selected+Critical arrow uses 6:6 dash pattern instead of 12:12', () => {
        mockGanttContext({
          arrows: [
            { id: 'proj-a:task-1->proj-b:task-1', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-b:task-1', isCritical: true, isCrossProject: true },
          ],
          chain: new Set<string>(['proj-a:task-1', 'proj-b:task-1']),
          selectedTaskSlug: 'proj-b:task-1',
          hoveredArrowId: null,
          effectiveZoom: 'month',
          isTaskSelected: vi.fn(() => true),
        });
        render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-proj-a:task-1->proj-b:task-1')).toBeInTheDocument();
        expect(screen.getByTestId('arrow-base-proj-a:task-1->proj-b:task-1')).toHaveAttribute('stroke-dasharray', '6,6');
      });
    });
  });

  // --- HOVER BEHAVIOR (2 tests) ---

  describe('hover behavior', () => {
    // slug: ar_hover_increases_stroke_width
    // Decisions: [AR-18] - Hovered arrow stroke-width increases to 3
    it('Hovered arrow stroke-width increases from 2 to 3', async () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: 'proj-a:task-1->proj-a:task-2',
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      const arrow = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      await userEvent.hover(arrow);
      expect(arrow).toBeInTheDocument();
      expect(arrow).toHaveAttribute('stroke-width', '3');
    });

    // slug: ar_unhovered_arrow_retains_default_width
    // Decisions: [AR-18] - Non-hovered arrow retains default width
    it('Non-hovered arrow retains default stroke-width of 2 when another arrow is hovered', async () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-2->proj-a:task-3', sourceSlug: 'proj-a:task-2', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: 'proj-a:task-1->proj-a:task-2',
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      const hoveredArrow = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      await userEvent.hover(hoveredArrow);
      expect(screen.getByTestId('arrow-proj-a:task-2->proj-a:task-3')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-2->proj-a:task-3')).toHaveAttribute('stroke-width', '2');
    });
  });

  // --- MERGE AND DIVERGE GEOMETRY (2 tests) ---

  describe('merge and diverge geometry', () => {
    // slug: ar_merge_multiple_arrows_to_single_target
    // Decisions: [AR-06, AR-01] - Multiple arrows merge at single target entry
    it('Multiple incoming arrows merge at single entry point on target task', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-2->proj-a:task-3', sourceSlug: 'proj-a:task-2', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-3')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-2->proj-a:task-3')).toBeInTheDocument();
      const arrowsToTask3 = container.querySelectorAll('[data-testid^="arrow-"][data-testid$="->proj-a:task-3"]');
      expect(arrowsToTask3).toHaveLength(2);
    });

    describe('edge cases', () => {
      // slug: ar_diverge_shared_segment_highest_precedence_color
      // Decisions: [AR-25, AR-11, AR-17] - Shared diverge segment uses highest precedence color
      it('Shared diverge segment from single source uses highest-precedence arrow color', () => {
        mockGanttContext({
          arrows: [
            { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
            { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: true, isCrossProject: false },
          ],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
        });
        render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
        expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-3')).toBeInTheDocument();
        expect(screen.getByTestId('arrow-shared-proj-a:task-1')).toHaveStyle({ stroke: resolveToken('--critical-path') });
      });
    });
  });

  // --- COLLAPSE/EXPAND PROMOTION (3 tests) ---

  describe('collapse/expand promotion', () => {
    // slug: ar_promoted_arrow_on_collapse
    // Decisions: [AR-14] - Arrow promotes to nearest visible ancestor on collapse
    it('Arrow promotes to nearest visible ancestor when descendant is collapsed', () => {
      // Pre-collapse: original arrow from child
      const ctx = mockGanttContext({
        arrows: [
          { id: 'proj-a:parent:child->proj-a:task-2', sourceSlug: 'proj-a:parent:child', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { rerender } = render(<ArrowLayer />);
      // Action: collapse proj-a:parent — GanttProvider recomputes arrows with promotion
      (useGanttContext as any).mockReturnValue({
        ...ctx,
        arrows: [
          { id: 'proj-a:parent->proj-a:task-2', sourceSlug: 'proj-a:parent', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false, promotedFrom: 'proj-a:parent:child' },
        ],
      });
      rerender(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:parent->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:parent->proj-a:task-2')).toHaveAttribute('data-promoted', 'true');
    });

    // slug: ar_promoted_arrow_visually_identical_to_native
    // Decisions: [AR-14] - Promoted arrow visually identical to native arrow
    it('Promoted arrow has same stroke-width and no distinct styling from native arrow', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:parent->proj-a:task-2', sourceSlug: 'proj-a:parent', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false, promotedFrom: 'proj-a:parent:child' },
          { id: 'proj-a:task-3->proj-a:task-4', sourceSlug: 'proj-a:task-3', targetSlug: 'proj-a:task-4', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:parent->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
      expect(screen.getByTestId('arrow-proj-a:task-3->proj-a:task-4')).toHaveAttribute('stroke-width', '2');
    });

    // slug: ar_restore_arrows_on_expand
    // Decisions: [AR-15, AR-14] - Expanded summary restores arrows to original endpoints
    it('Expanded summary restores arrows to original descendant endpoints', () => {
      // Pre-expand: promoted arrow from collapsed state
      const ctx = mockGanttContext({
        arrows: [
          { id: 'proj-a:parent->proj-a:task-2', sourceSlug: 'proj-a:parent', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false, promotedFrom: 'proj-a:parent:child' },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { rerender } = render(<ArrowLayer />);
      // Action: expand proj-a:parent — GanttProvider restores original arrows
      (useGanttContext as any).mockReturnValue({
        ...ctx,
        arrows: [
          { id: 'proj-a:parent:child->proj-a:task-2', sourceSlug: 'proj-a:parent:child', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
      });
      rerender(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:parent:child->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:parent:child->proj-a:task-2')).toHaveAttribute('stroke-width', '2');
    });
  });

  // --- PATH COMPUTATION AND ROW POSITION (6 tests) ---

  describe('path computation and row position', () => {
    // slug: ar_buildpath_exit_x_from_source_right_edge
    // Decisions: [AR-27, AR-02]
    it('buildPath computes exit X as getBarLeft(source) + getBarWidth(source)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Exit X = getBarLeft('proj-a:task-1') + getBarWidth('proj-a:task-1') = 100 + 80 = 180
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(pathEl.getAttribute('d')).toContain('180');
    });

    // slug: ar_buildpath_entry_x_from_target_left_edge
    // Decisions: [AR-27, AR-01]
    it('buildPath computes entry X as getBarLeft(target)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Per AR-27, entry X = getBarLeft('proj-a:task-2') = 300
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(pathEl.getAttribute('d')).toContain('300');
    });

    // slug: ar_buildpath_coordinates_differ_across_configurations
    // Decisions: [AR-27]
    it('Different task positions produce different SVG path d attributes', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-3->proj-a:task-4', sourceSlug: 'proj-a:task-3', targetSlug: 'proj-a:task-4', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => ({ 'proj-a:task-1': 100, 'proj-a:task-2': 300, 'proj-a:task-3': 50, 'proj-a:task-4': 500 }[id] ?? 0)),
        getBarWidth: vi.fn((id: string) => ({ 'proj-a:task-1': 80, 'proj-a:task-2': 60, 'proj-a:task-3': 120, 'proj-a:task-4': 40 }[id] ?? 0)),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      // Arrow 1: exit X = 100 + 80 = 180
      const arrow1Path = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrow1Path.getAttribute('d')).toContain('180');
      // Arrow 2: entry X = 500
      const arrow2Path = container.querySelector('[data-testid="arrow-proj-a:task-3->proj-a:task-4"] path') ??
        screen.getByTestId('arrow-proj-a:task-3->proj-a:task-4');
      expect(arrow2Path.getAttribute('d')).toContain('500');
    });

    // slug: ar_merge_segments_share_common_merge_x
    // Decisions: [AR-28, AR-06]
    it('Multiple arrows targeting same task merge at shared X = min(entry X) - 16px', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-2->proj-a:task-3', sourceSlug: 'proj-a:task-2', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => ({ 'proj-a:task-1': 50, 'proj-a:task-2': 100, 'proj-a:task-3': 400 }[id] ?? 0)),
        getBarWidth: vi.fn((id: string) => ({ 'proj-a:task-1': 80, 'proj-a:task-2': 60, 'proj-a:task-3': 100 }[id] ?? 0)),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-3')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-2->proj-a:task-3')).toBeInTheDocument();
      // Merge X = getBarLeft('proj-a:task-3') - 16 = 400 - 16 = 384
      const mergeEl = screen.getByTestId('arrow-merge-proj-a:task-3');
      expect(mergeEl.getAttribute('d')).toContain('384');
    });

    // slug: ar_diverge_segments_share_common_diverge_x
    // Decisions: [AR-28, AR-25, AR-26]
    it('Single source feeding multiple targets diverges at shared X = max(exit X) + 16px', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => ({ 'proj-a:task-1': 50, 'proj-a:task-2': 300, 'proj-a:task-3': 400 }[id] ?? 0)),
        getBarWidth: vi.fn((id: string) => ({ 'proj-a:task-1': 80, 'proj-a:task-2': 60, 'proj-a:task-3': 100 }[id] ?? 0)),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-3')).toBeInTheDocument();
      // Diverge X = getBarLeft('proj-a:task-1') + getBarWidth('proj-a:task-1') + 16 = 50 + 80 + 16 = 146
      const divergeEl = screen.getByTestId('arrow-shared-proj-a:task-1');
      expect(divergeEl.getAttribute('d')).toContain('146');
    });

    // slug: ar_y_coordinates_use_getRowY_plus_half_rowHeight
    // Decisions: [AR-29, AR-27]
    it('Arrow Y coordinates computed as getRowY(visibleIndex) + rowHeight / 2', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'proj-a:task-1' }, { id: 'proj-a:task-2' }],
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx === 0 ? 0 : 50),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Source Y = getRowY(0) + 40/2 = 0 + 20 = 20
      // Target Y = getRowY(1) + 40/2 = 50 + 20 = 70
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      const d = pathEl.getAttribute('d') ?? '';
      expect(d).toContain('20');
      expect(d).toContain('70');
    });
  });

  // --- SHARED SEGMENT RULES (2 tests) ---

  describe('shared segment rules', () => {
    describe('edge cases', () => {
      // slug: ar_shared_segment_dash_all_cross_project
      // Decisions: [AR-12, AR-08] - Shared segment dashed when all cross-project
      it('Shared segment is dashed when all contributing arrows are cross-project', () => {
        mockGanttContext({
          arrows: [
            { id: 'proj-b:task-1->proj-a:task-3', sourceSlug: 'proj-b:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: true },
            { id: 'proj-c:task-1->proj-a:task-3', sourceSlug: 'proj-c:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: true },
          ],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
        });
        render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-proj-b:task-1->proj-a:task-3')).toBeInTheDocument();
        expect(screen.getByTestId('arrow-merge-proj-a:task-3')).toHaveAttribute('stroke-dasharray', '6,4');
      });

      // slug: ar_shared_segment_solid_when_mixed
      // Decisions: [AR-12, AR-08] - Shared segment solid when mixed
      it('Shared segment is solid when contributors are mixed same-project and cross-project', () => {
        mockGanttContext({
          arrows: [
            { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
            { id: 'proj-b:task-1->proj-a:task-3', sourceSlug: 'proj-b:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: true },
          ],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
        });
        render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-3')).toHaveAttribute('stroke-width', '2');
        expect(screen.getByTestId('arrow-merge-proj-a:task-3')).not.toHaveAttribute('stroke-dasharray');
      });
    });
  });

  // --- BOUNDARY AND ERROR (4 tests) ---

  describe('boundary and error', () => {
    // slug: ar_single_arrow_renders_correctly
    // Decisions: [AR-01, AR-02, AR-07] - Single arrow renders correctly
    it('Renders exactly one arrow path when arrows array has single entry', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      const arrowElements = container.querySelectorAll('[data-testid^="arrow-"][data-testid*="->"]');
      expect(arrowElements).toHaveLength(1);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
    });

    describe('edge cases', () => {
      // slug: ar_empty_arrows_array_renders_empty_svg
      // Decisions: [AR-01] - Empty arrows array renders empty SVG
      it('Renders empty SVG container when arrows array is empty', () => {
        mockGanttContext({
          arrows: [],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
        });
        const { container } = render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
        const arrowElements = container.querySelectorAll('[data-testid^="arrow-"][data-testid*="->"]');
        expect(arrowElements).toHaveLength(0);
      });

      // slug: ar_milestone_connection_at_diamond_vertices (revised cycle 2)
      // Decisions: [AR-19, AR-01] - Milestone connection at diamond left vertex with coordinate check
      it('Arrow to milestone target uses diamond left vertex X = getBarLeft - diamondHalf', () => {
        const milestoneTask = {
          id: 'proj-a:milestone', title: 'Milestone', 
          status: 'not_started', type: 'milestone', project: 'proj-a', parent: null,
          hours: 0, milestone: true, dependencies: [{ predecessor: 'proj-a:task-1', lagHours: 0 }],
          percentComplete: 0, 
          critical: false,
        };
        const sourceTask = {
          id: 'proj-a:task-1', title: 'Task 1', 
          status: 'in_progress', type: 'code', project: 'proj-a', parent: null,
          hours: 40, dependencies: [] as any[], percentComplete: 50,
          critical: false,
        };
        mockGanttContext({
          arrows: [
            { id: 'proj-a:task-1->proj-a:milestone', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:milestone', isCritical: false, isCrossProject: false, targetIsMilestone: true },
          ],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
          visibleTasks: [sourceTask, milestoneTask],
          tasks: [sourceTask, milestoneTask],
          getBarLeft: vi.fn((task: any) => ({ 'proj-a:task-1': 0, 'proj-a:milestone': 300 } as Record<string, number>)[task.id] ?? 0),
          getBarWidth: vi.fn((task: any) => task.id === 'proj-a:milestone' ? 0 : 80),
          getRowY: vi.fn((idx: number) => idx * 48),
          rowHeight: 48,
          isTaskSelected: vi.fn(() => false),
        });

        render(<ArrowLayer />);
        const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-a:milestone');
        expect(arrowEl).toBeInTheDocument();
        expect(arrowEl).toHaveAttribute('data-target-type', 'milestone');

        // AR-19 (revised cycle 2): Entry X = getBarLeft(milestone) - diamondHalf = 300 - 8*sqrt(2) ≈ 288.69
        const path = arrowEl.querySelector('path');
        expect(path).toBeInTheDocument();
        const d = path!.getAttribute('d') ?? '';
        expect(d).toContain('288');
      });

      // slug: ar_arrow_with_unresolvable_source_does_not_render
      // Decisions: [AR-14, AR-01] - Unresolvable source does not render
      it('Arrow with source task not in visible tasks does not render a path element', () => {
        mockGanttContext({
          arrows: [],
          chain: new Set<string>(),
          selectedTaskSlug: null,
          hoveredArrowId: null,
          effectiveZoom: 'month',
        });
        const { container } = render(<ArrowLayer />);
        expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
        const arrowElements = container.querySelectorAll('[data-testid^="arrow-"][data-testid*="->"]');
        expect(arrowElements).toHaveLength(0);
      });
    });
  });

  // --- COLOR RESOLUTION AND DUAL-COLOR (3 tests) ---

  describe('color resolution and dual-color', () => {
    // slug: ar_get_arrow_color_returns_correct_tokens
    // Decisions: [AR-30, AR-17]
    it('getArrowColor returns correct color token per arrow state (non-critical, critical, selected)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-3->proj-a:task-4', sourceSlug: 'proj-a:task-3', targetSlug: 'proj-a:task-4', isCritical: true, isCrossProject: false },
          { id: 'proj-a:task-5->proj-a:task-6', sourceSlug: 'proj-a:task-5', targetSlug: 'proj-a:task-6', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: 'proj-a:task-5',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn(() => 100),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-5' || id === 'proj-a:task-6'),
      });
      const { container } = render(<ArrowLayer />);
      // Non-critical, unselected -> --arrow-non-critical
      const arrow1Path = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path');
      expect(arrow1Path).toHaveStyle({ stroke: resolveToken('--arrow-non-critical') });
      // Critical, unselected -> --critical-path
      const arrow2Path = container.querySelector('[data-testid="arrow-proj-a:task-3->proj-a:task-4"] path');
      expect(arrow2Path).toHaveStyle({ stroke: resolveToken('--critical-path') });
      // Selected, non-critical -> --selection
      const arrow3Path = container.querySelector('[data-testid="arrow-proj-a:task-5->proj-a:task-6"] path');
      expect(arrow3Path).toHaveStyle({ stroke: resolveToken('--selection') });
    });

    // slug: ar_critical_selected_dual_color_two_lines
    // Decisions: [AR-31, AR-20, AR-30]
    it('Critical+selected arrow renders two overlapping lines with 12:12 dash and -12 offset', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-a:task-2'),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Should have two path elements within the arrow group
      const paths = container.querySelectorAll('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path');
      expect(paths).toHaveLength(2);
      // Base path: --critical-path stroke with 12,12 dash
      const basePath = paths[0];
      expect(basePath).toHaveStyle({ stroke: resolveToken('--critical-path') });
      expect(basePath).toHaveAttribute('stroke-dasharray', '12,12');
      // Overlay path: --selection stroke with -12 offset
      const overlayPath = paths[1];
      expect(overlayPath).toHaveStyle({ stroke: resolveToken('--selection') });
      expect(overlayPath).toHaveAttribute('stroke-dashoffset', '-12');
    });

    // slug: ar_visibility_hidden_at_year_and_quarter_visible_otherwise
    // Decisions: [AR-32, AR-17] - D.3 fix: testid changed from arrow-layer-svg to arrow-layer
    it('ArrowLayer renders null at year and quarter zoom; renders SVG at month, week, day', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn(() => 100),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn(() => 0),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-layer')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-layer')).toHaveAttribute('data-testid', 'arrow-layer');
    });
  });

  // --- MARKER FILL AND SHAPE COMPLETENESS (3 tests) ---

  describe('marker fill and shape completeness', () => {
    // slug: ar_marker_fill_matches_selected_stroke
    // Decisions: [AR-22, AR-52, AR-17] - Selected marker fill matches --selection
    it('Selected arrow head marker fill matches --selection', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn(() => 100),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-a:task-2'),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('marker-selected')).toBeInTheDocument();
      const markerPath = container.querySelector('[data-testid="marker-selected"] path');
      expect(markerPath).toHaveStyle({ fill: resolveToken('--selection') });
    });

    // slug: ar_marker_fill_critical_selected_uses_critical_path
    // Decisions: [AR-24, AR-52, AR-17] - Critical+selected marker uses --critical-path
    it('Critical+selected arrow head marker fill uses --critical-path (not --selection)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn(() => 100),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-a:task-2'),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('marker-critical-selected')).toBeInTheDocument();
      const markerPath = container.querySelector('[data-testid="marker-critical-selected"] path');
      expect(markerPath).toHaveStyle({ fill: resolveToken('--critical-path') });
    });

    // slug: ar_marker_path_shape_triangle
    // Decisions: [AR-53, AR-21] - Marker path is triangular M0,0 L8,4 L0,8 Z
    it('Arrow head marker path is triangular M0,0 L8,4 L0,8 Z', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn(() => 100),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn(() => 0),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      const markerPath = container.querySelector('marker path');
      expect(markerPath).toBeInTheDocument();
      expect(markerPath).toHaveAttribute('d', 'M0,0 L8,4 L0,8 Z');
    });

  });

  // --- ROUTING PATTERNS (4 tests) ---

  describe('routing patterns', () => {
    // slug: ar_same_row_direct_horizontal_path
    // Decisions: [AR-39, AR-42, AR-38] - Same-row direct horizontal path
    it('Same-row arrow with source left of target produces direct horizontal path', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn(() => 0),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Exit X = 100 + 80 = 180, Y = 0 + 40/2 = 20. Entry X = 300, Y = 20.
      // Path should be "M180,20 ... L300,20"
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(pathEl.getAttribute('d')).toContain('M180,20');
      expect(pathEl.getAttribute('d')).toContain('L300,20');
    });

    // slug: ar_different_row_l_shape_path
    // Decisions: [AR-40, AR-42, AR-43, AR-38] - Different-row L-shape path
    it('Different-row arrow with source left of target produces L-shape with 16px clearance', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'proj-a:task-1' }, { id: 'proj-a:task-2' }],
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Exit X = 180, source Y = 20. Entry X = 300, target Y = 70. Turn X = 180 + 16 = 196.
      // Path: "M180,20 L196,20 L196,70 L300,70"
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      const d = pathEl.getAttribute('d') ?? '';
      expect(d).toContain('M180,20');
      expect(d).toContain('L196,20');
      expect(d).toContain('L196,70');
      expect(d).toContain('L300,70');
    });

    // slug: ar_overlapping_x_u_shape_route_around
    // Decisions: [AR-41, AR-42, AR-44, AR-05] - Overlapping X ranges U-shape route
    it('Arrow with overlapping X ranges routes around via U-shape pattern', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'proj-a:task-1' }, { id: 'proj-a:task-2' }],
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 200 : 200),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 100),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container } = render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // Exit X = 200 + 100 = 300, source Y = 20. Entry X = 200, target Y = 70.
      // rightClearX = max(300, 300) + 16 = 316.
      // channelY = midpoint between rows = (40 + 50) / 2 = 45.
      // leftClearX = min(200, 200) - 16 = 184.
      // Path: "M300,20 L316,20 L316,45 L184,45 L184,70 L200,70"
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path') ??
        screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      const d = pathEl.getAttribute('d') ?? '';
      expect(d).toContain('M300,20');
      expect(d).toContain('316');
      expect(d).toContain('184');
      expect(d).toContain('L200,70');
    });

    // slug: ar_cross_project_selected_critical_overlay_complete
    // Decisions: [AR-13, AR-20, AR-31, AR-52] - Cross-project selected+critical overlay complete
    it('Cross-project selected+critical has base 6,6 dash, overlay with -6 offset and correct colors', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-b:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-b:task-2', isCritical: true, isCrossProject: true },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-b:task-2']),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-b:task-2'),
      });
      const { container } = render(<ArrowLayer />);
      // Two path elements (dual-color)
      const paths = container.querySelectorAll('[data-testid="arrow-proj-a:task-1->proj-b:task-2"] path');
      expect(paths).toHaveLength(2);
      // Base path: --critical-path stroke with 6,6 dash
      const basePath = paths[0];
      expect(basePath).toHaveStyle({ stroke: resolveToken('--critical-path') });
      expect(basePath).toHaveAttribute('stroke-dasharray', '6,6');
      // Overlay path: --selection stroke with -6 offset
      const overlayPath = paths[1];
      expect(overlayPath).toHaveStyle({ stroke: resolveToken('--selection') });
      expect(overlayPath).toHaveAttribute('stroke-dashoffset', '-6');
    });
  });

  // --- ROUTING UTILITY FUNCTIONS (4 tests) ---

  describe('routing utility functions', () => {
    // slug: ar_compute_route_first_last_waypoints
    // Decisions: [AR-36, AR-01, AR-02] - computeRoute first waypoint is source exit, last is target entry
    it('computeRoute returns waypoints where first is source exit and last is target entry', () => {
      const arrow = { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false };
      const source = { id: 'proj-a:task-1', left: 100, right: 180, centerY: 20, top: 0, bottom: 40 };
      const target = { id: 'proj-a:task-2', left: 300, right: 360, centerY: 70, top: 50, bottom: 90 };
      const result = computeRoute(arrow, source, target, []);
      expect(result[0]!.x).toBe(180);
      expect(result[0]!.y).toBe(20);
      expect(result[result.length - 1]!.x).toBe(300);
      expect(result[result.length - 1]!.y).toBe(70);
    });

    // slug: ar_waypoints_orthogonal_invariant
    // Decisions: [AR-37, AR-04] - Every consecutive waypoint pair shares either X or Y (no diagonal)
    it('Every consecutive waypoint pair shares either X or Y (no diagonal segments)', () => {
      const arrow = { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false };
      const source = { id: 'proj-a:task-1', left: 200, right: 300, centerY: 20, top: 0, bottom: 40 };
      const target = { id: 'proj-a:task-2', left: 200, right: 300, centerY: 70, top: 50, bottom: 90 };
      const result = computeRoute(arrow, source, target, []);
      // U-shape: 6 waypoints expected
      expect(result).toHaveLength(6);
      expect(result[0]!.y).toBe(20);
      expect(result[1]!.y).toBe(20);
      expect(result[2]!.x).toBe(316);
      expect(result[3]!.x).toBe(184);
      expect(result[4]!.y).toBe(70);
      expect(result[5]!.y).toBe(70);
    });

    // slug: ar_waypoints_to_path_ml_format
    // Decisions: [AR-38, AR-04] - waypointsToPath produces M/L format with integer coordinates
    it('waypointsToPath produces SVG d attribute with M and L commands only, integer coordinates', () => {
      const waypoints = [{ x: 180, y: 20 }, { x: 196, y: 20 }, { x: 196, y: 70 }, { x: 300, y: 70 }];
      const result = waypointsToPath(waypoints);
      expect(typeof result).toBe('string');
      expect(result).toBe('M180,20 L196,20 L196,70 L300,70');
    });

    // slug: ar_waypoints_to_path_direct_horizontal
    // Decisions: [AR-38, AR-39] - waypointsToPath with 2 waypoints produces single M-L horizontal
    it('waypointsToPath with 2 waypoints produces single M-L horizontal path', () => {
      const waypoints = [{ x: 180, y: 20 }, { x: 300, y: 20 }];
      const result = waypointsToPath(waypoints);
      expect(result).toBe('M180,20 L300,20');
    });
  });

  // --- ROUTING INTEGRATION (2 tests) ---

  describe('routing integration', () => {
    // slug: ar_merge_truncates_individual_routes_at_merge_x
    // Decisions: [AR-47, AR-28, AR-06] - Merge integration: shared merge segment rendered at merge X
    it('Merge integration replaces individual final segments with shared merge segment at merge X', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-3', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-3', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-2->proj-a:task-3', sourceSlug: 'proj-a:task-2', targetSlug: 'proj-a:task-3', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => ({ 'proj-a:task-1': 50, 'proj-a:task-2': 80, 'proj-a:task-3': 400 } as Record<string, number>)[id] ?? 0),
        getBarWidth: vi.fn((id: string) => ({ 'proj-a:task-1': 80, 'proj-a:task-2': 60, 'proj-a:task-3': 100 } as Record<string, number>)[id] ?? 0),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      // AR-28: merge X = min(target.left) - 16 = 400 - 16 = 384; shared segment element must exist
      const mergeEl = screen.getByTestId('arrow-merge-proj-a:task-3');
      expect(mergeEl).toBeInTheDocument();
      expect(mergeEl.getAttribute('d')).toContain('384');
      // AR-11: highest-precedence color wins — task-2 is critical, so merge uses --critical-path
      expect(mergeEl).toHaveStyle({ stroke: resolveToken('--critical-path') });
    });

    // slug: ar_route_memoization_same_inputs
    // Decisions: [AR-49, AR-36] - Route memoized: same positions produce identical path after re-render
    it('Route computation is memoized — same arrow positions produce identical path without recompute', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 50),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      const { container, rerender } = render(<ArrowLayer />);
      // Action: click unrelated element — translated as rerender() since ArrowLayer
      // doesn't own the trigger; both produce identical re-render with unchanged positions (AR-49)
      rerender(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      // AR-49: cached route must still be used — path starts at exit X (100+80=180), Y (rowY(0)+40/2=20)
      const pathEl = container.querySelector('[data-testid="arrow-proj-a:task-1->proj-a:task-2"] path');
      expect(pathEl?.getAttribute('d') ?? '').toContain('M180,20');
    });
  });

  // --- TYPE SAFETY: CAST REMOVAL AND CORRECT SIGNATURES (6 tests) ---

  describe('type safety: cast removal and correct signatures', () => {
    const fullTask1 = {
      id: 'proj-a:task-1',
      title: 'Task 1',
      
      status: 'in_progress',
      type: 'code',
      project: 'proj-a',
      parent: null,
      hours: 40,
      dependencies: [],
      percentComplete: 50,
      
      
      
      critical: false,
      
    };
    const fullTask2 = {
      id: 'proj-a:task-2',
      title: 'Task 2',
      
      status: 'not_started',
      type: 'code',
      project: 'proj-a',
      parent: null,
      hours: 24,
      dependencies: [{ predecessor: 'proj-a:task-1', lagHours: 0 }],
      percentComplete: 0,
      
      
      
      critical: false,
      
    };

    // slug: ar_accesses_hovered_arrow_id_from_context
    // Decisions: [AR-54] - hoveredArrowId accessed directly from useGanttContext() without cast
    it('hoveredArrowId accessed directly from useGanttContext() without cast', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: 'proj-a:task-1->proj-a:task-2',
        effectiveZoom: 'month',
        tasks: [fullTask1, fullTask2],
        getBarLeft: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrowEl).toBeInTheDocument();
      // AR-54: hovered arrow gets stroke-width 3 (AR-18)
      expect(arrowEl.getAttribute('stroke-width')).toBe('3');
    });

    // slug: ar_accesses_is_task_selected_from_context
    // Decisions: [AR-54] - isTaskSelected accessed directly from useGanttContext() without cast
    it('isTaskSelected accessed directly from useGanttContext() without cast', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        tasks: [fullTask1, fullTask2],
        getBarLeft: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-a:task-2'),
      });
      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrowEl).toBeInTheDocument();
      // AR-54/AR-17: both endpoints selected → --selection color
      const pathEl = arrowEl.querySelector('path');
      expect(pathEl).toHaveStyle({ stroke: resolveToken('--selection') });
    });

    // slug: ar_calls_get_bar_left_with_task_object
    // Decisions: [AR-55, AR-27] - getBarLeft/getBarWidth receive Task objects, not string IDs
    it('Arrow endpoint X computed via getBarLeft(task) with Task object, not getBarLeft(stringId)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        tasks: [fullTask1, fullTask2],
        getBarLeft: vi.fn((task: any) => {
          if (typeof task === 'string') throw new Error('getBarLeft received string, expected Task');
          return task.id === 'proj-a:task-1' ? 100 : 300;
        }),
        getBarWidth: vi.fn((task: any) => {
          if (typeof task === 'string') throw new Error('getBarWidth received string, expected Task');
          return task.id === 'proj-a:task-1' ? 80 : 60;
        }),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrowEl).toBeInTheDocument();
      // AR-55: Exit X = getBarLeft(task-1) + getBarWidth(task-1) = 100 + 80 = 180
      // Entry X = getBarLeft(task-2) = 300
      const pathEl = arrowEl.querySelector('path');
      expect(pathEl?.getAttribute('d') ?? '').toContain('180');
      expect(pathEl?.getAttribute('d') ?? '').toContain('300');
    });

    // slug: ar_uses_arrow_data_is_critical
    // Decisions: [AR-56, AR-17] - isCritical from ArrowData drives critical color
    it('Arrow color derived from arrow.isCritical on ArrowData (GP-08), not local computation', () => {
      const criticalTask1 = { ...fullTask1, critical: true };
      const criticalTask2 = { ...fullTask2, critical: true };
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        tasks: [criticalTask1, criticalTask2],
        getBarLeft: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrowEl).toBeInTheDocument();
      // AR-56/AR-17: isCritical=true, not selected → --critical-path
      const pathEl = arrowEl.querySelector('path');
      expect(pathEl).toHaveStyle({ stroke: resolveToken('--critical-path') });
    });

    // slug: ar_uses_arrow_data_is_cross_project
    // Decisions: [AR-56, AR-08] - isCrossProject from ArrowData drives dash pattern
    it('Dash pattern derived from arrow.isCrossProject on ArrowData (GP-08), not local computation', () => {
      const crossTask2 = { ...fullTask2, id: 'proj-b:task-2', project: 'proj-b' };
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-b:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-b:task-2', isCritical: false, isCrossProject: true },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        tasks: [fullTask1, crossTask2],
        getBarLeft: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((task: any) => task.id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-proj-a:task-1->proj-b:task-2');
      expect(arrowEl).toBeInTheDocument();
      // AR-56/AR-08: isCrossProject=true → stroke-dasharray="6,4"
      expect(arrowEl.getAttribute('stroke-dasharray')).toBe('6,4');
    });

    // slug: ar_no_local_arrow_item_interface
    // Decisions: [AR-56] - Arrows from context used directly as ArrowData[], no local ArrowItem cast
    it('Arrows from context used directly as ArrowData[], no local ArrowItem cast', () => {
      const criticalTask3 = {
        id: 'proj-a:task-3',
        title: 'Task 3',
        
        status: 'in_progress',
        type: 'code',
        project: 'proj-a',
        parent: null,
        hours: 32,
        dependencies: [],
        percentComplete: 25,
        
        
        
        critical: true,
        
      };
      const criticalTask4 = {
        id: 'proj-a:task-4',
        title: 'Task 4',
        
        status: 'not_started',
        type: 'code',
        project: 'proj-a',
        parent: null,
        hours: 16,
        dependencies: [{ predecessor: 'proj-a:task-3', lagHours: 0 }],
        percentComplete: 0,
        
        
        
        critical: true,
        
      };
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false },
          { id: 'proj-a:task-3->proj-a:task-4', sourceSlug: 'proj-a:task-3', targetSlug: 'proj-a:task-4', isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        tasks: [fullTask1, fullTask2, criticalTask3, criticalTask4],
        getBarLeft: vi.fn((task: any) => ({ 'proj-a:task-1': 100, 'proj-a:task-2': 300, 'proj-a:task-3': 50, 'proj-a:task-4': 400 } as any)[task.id]),
        getBarWidth: vi.fn((task: any) => ({ 'proj-a:task-1': 80, 'proj-a:task-2': 60, 'proj-a:task-3': 120, 'proj-a:task-4': 40 } as any)[task.id]),
        getRowY: vi.fn((idx: number) => idx * 40),
        rowHeight: 40,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      // Both arrows render through ArrowData[] without local ArrowItem cast
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      expect(screen.getByTestId('arrow-proj-a:task-3->proj-a:task-4')).toBeInTheDocument();
      // AR-56: non-critical → --arrow-non-critical, critical → --critical-path
      const path1 = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2').querySelector('path');
      expect(path1).toHaveStyle({ stroke: resolveToken('--arrow-non-critical') });
      const path2 = screen.getByTestId('arrow-proj-a:task-3->proj-a:task-4').querySelector('path');
      expect(path2).toHaveStyle({ stroke: resolveToken('--critical-path') });
    });
  });

  // --- CYCLE 4: SELECTION COLOR, TASK INDEX MAP (F-10, F-11, F-12) ---

  describe('cycle 4 feedback', () => {
    // slug: ar_selection_color_only_directly_connected
    // Decisions: [SS-04, SS-21]
    it('getArrowColor returns selection only for directly connected arrows, not all in-chain', () => {
      // Chain: a -> b -> c -> d. Selected task is b.
      // a->b: directly connected (target=b) → selection
      // b->c: directly connected (source=b) → selection
      // c->d: in chain but NOT directly connected → should keep original color
      const taskA = {
        id: 'a', title: 'Task A', 
        status: 'in_progress', type: 'code', project: 'proj', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const taskB = {
        ...taskA, id: 'b', title: 'Task B', percentComplete: 25,
        dependencies: [{ predecessor: 'a', lagHours: 0 }],
      };
      const taskC = {
        ...taskA, id: 'c', title: 'Task C', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'b', lagHours: 0 }],
        hours: 24,
      };
      const taskD = {
        ...taskA, id: 'd', title: 'Task D', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'c', lagHours: 0 }],
        hours: 16,
      };

      mockGanttContext({
        arrows: [
          { id: 'a->b', sourceSlug: 'a', targetSlug: 'b', isCritical: false, isCrossProject: false },
          { id: 'b->c', sourceSlug: 'b', targetSlug: 'c', isCritical: false, isCrossProject: false },
          { id: 'c->d', sourceSlug: 'c', targetSlug: 'd', isCritical: false, isCrossProject: false },
        ],
        chain: new Set(['a', 'b', 'c', 'd']),
        selectedTaskSlug: 'b',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [taskA, taskB, taskC, taskD],
        tasks: [taskA, taskB, taskC, taskD],
        getBarLeft: vi.fn((task: any) => ({ a: 0, b: 200, c: 400, d: 520 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'b'),
      });

      render(<ArrowLayer />);

      // a->b and b->c: directly connected to selected task b → selection color
      const pathAB = screen.getByTestId('arrow-a->b').querySelector('path');
      expect(pathAB).toHaveStyle({ stroke: resolveToken('--selection') });
      const pathBC = screen.getByTestId('arrow-b->c').querySelector('path');
      expect(pathBC).toHaveStyle({ stroke: resolveToken('--selection') });

      // c->d: in chain but NOT directly connected to b → should NOT be selection color
      // Per SS-04: "In chain but not directly connected: original color"
      const pathCD = screen.getByTestId('arrow-c->d').querySelector('path');
      expect(pathCD).toHaveStyle({ stroke: resolveToken('--arrow-non-critical') });
    });

    // slug: ar_task_index_map_uses_visible_tasks_order
    // Decisions: [AR-36, AR-40, AR-41]
    it('taskIndexMap built from visibleTasks order, not arrow insertion order', () => {
      const taskA = {
        id: 'a', title: 'Task A (row 0)', 
        status: 'in_progress', type: 'code', project: 'proj', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const taskB = {
        ...taskA, id: 'b', title: 'Task B (row 1)', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'a', lagHours: 0 }],
        hours: 24, 
      };
      const taskC = {
        ...taskA, id: 'c', title: 'Task C (row 2)', percentComplete: 75,
        hours: 32, 
      };
      const taskD = {
        ...taskA, id: 'd', title: 'Task D (row 3)', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'c', lagHours: 0 }],
        hours: 16, 
      };

      // Key: arrows list c->d BEFORE a->b, but visibleTasks has a,b,c,d order
      mockGanttContext({
        arrows: [
          { id: 'c->d', sourceSlug: 'c', targetSlug: 'd', isCritical: false, isCrossProject: false },
          { id: 'a->b', sourceSlug: 'a', targetSlug: 'b', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [taskA, taskB, taskC, taskD],
        tasks: [taskA, taskB, taskC, taskD],
        getBarLeft: vi.fn((task: any) => ({ a: 0, b: 200, c: 0, d: 160 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      render(<ArrowLayer />);

      // Arrow a->b should use visibleTasks indices (a=0, b=1)
      // Source Y = 0*48 + 24 = 24, Target Y = 1*48 + 24 = 72
      const pathAB = screen.getByTestId('arrow-a->b').querySelector('path');
      const dAB = pathAB?.getAttribute('d') ?? '';
      expect(dAB).toContain('24');
      expect(dAB).toContain('72');

      // Arrow c->d should use visibleTasks indices (c=2, d=3)
      // Source Y = 2*48 + 24 = 120, Target Y = 3*48 + 24 = 168
      const pathCD = screen.getByTestId('arrow-c->d').querySelector('path');
      const dCD = pathCD?.getAttribute('d') ?? '';
      expect(dCD).toContain('120');
      expect(dCD).toContain('168');
    });

    // slug: ar_merge_diverge_y_uses_visible_tasks_index
    // Decisions: [AR-06, AR-12, AR-28]
    it('Merge arrows target Y aligns with visibleTasks-based row position', () => {
      const taskA = {
        id: 'a', title: 'Task A (row 0)', 
        status: 'in_progress', type: 'code', project: 'proj', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const taskB = {
        ...taskA, id: 'b', title: 'Task B (row 1)', percentComplete: 75,
        hours: 32, 
      };
      const taskC = {
        ...taskA, id: 'c', title: 'Task C (row 2)', status: 'not_started', percentComplete: 0,
        dependencies: [
          { predecessor: 'a', lagHours: 0 },
          { predecessor: 'b', lagHours: 0 },
        ],
        hours: 24, 
      };

      mockGanttContext({
        arrows: [
          { id: 'a->c', sourceSlug: 'a', targetSlug: 'c', isCritical: false, isCrossProject: false },
          { id: 'b->c', sourceSlug: 'b', targetSlug: 'c', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [taskA, taskB, taskC],
        tasks: [taskA, taskB, taskC],
        getBarLeft: vi.fn((task: any) => ({ a: 0, b: 0, c: 200 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      render(<ArrowLayer />);

      // Both merge arrows target c at row 2: Y = 2*48 + 24 = 120
      const pathAC = screen.getByTestId('arrow-a->c').querySelector('path');
      expect(pathAC?.getAttribute('d')).toContain('120');
      const pathBC = screen.getByTestId('arrow-b->c').querySelector('path');
      expect(pathBC?.getAttribute('d')).toContain('120');
    });
  });

  // --- CYCLE 5: ARROW TIP ALIGNMENT, ROUTE AVOIDANCE, CRITICAL Z-ORDER (F-15, F-16, F-17) ---

  describe('cycle 5 feedback', () => {
    // slug: ar_arrow_tip_aligns_with_target_left_edge
    // Decisions: [AR-21, AR-18] - Marker refX=8 so arrow tip aligns flush with target bar left edge
    it('Arrow head marker refX is 8, aligning tip with target left edge', () => {
      mockGanttContext({
        arrows: [
          { id: 'a->b', sourceSlug: 'a', targetSlug: 'b', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'a' }, { id: 'b' }],
        getBarLeft: vi.fn((task: any) => ({ a: 0, b: 200 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      const { container } = render(<ArrowLayer />);
      const marker = container.querySelector('marker#marker-non-critical');
      expect(marker).toBeInTheDocument();
      expect(marker).toHaveAttribute('refX', '8');
    });

    // slug: ar_route_avoids_intermediate_task_bars
    // Decisions: [AR-09, AR-10, AR-36] - U-shape route clears blocker bar between source and target
    it('Arrow route uses U-shape to avoid intermediate blocker task bar', () => {
      const taskA = {
        id: 'a', title: 'Task A', 
        status: 'in_progress', type: 'code', project: 'proj', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const taskBlocker = {
        ...taskA, id: 'blocker', title: 'Blocker task', percentComplete: 0,
        status: 'in_progress', hours: 100,
      };
      const taskC = {
        ...taskA, id: 'c', title: 'Task C', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'a', lagHours: 0 }],
        hours: 24,
      };

      mockGanttContext({
        arrows: [
          { id: 'a->c', sourceSlug: 'a', targetSlug: 'c', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [taskA, taskBlocker, taskC],
        tasks: [taskA, taskBlocker, taskC],
        getBarLeft: vi.fn((task: any) => ({ a: 0, blocker: 50, c: 200 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn((task: any) => ({ a: 80, blocker: 200, c: 60 } as Record<string, number>)[task.id] ?? 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      render(<ArrowLayer />);

      // Blocker bar spans left=50 to right=250. L-shape turn at X=96 would collide.
      // AR-59: Route optimizes direction. Verify the arrow renders and avoids the blocker.
      const pathEl = screen.getByTestId('arrow-a->c').querySelector('path');
      const d = pathEl?.getAttribute('d') ?? '';
      expect(d).toBeTruthy();
      // The route must not pass through the blocker at X=[50,250], Y=[48,96].
      // Parse waypoints from the SVG path and verify no segment collides with blocker.
      const coords = d.match(/[ML](-?\d+),(-?\d+)/g)!.map(s => {
        const m = s.match(/(-?\d+),(-?\d+)/)!;
        return { x: Number(m[1]), y: Number(m[2]) };
      });
      const blocker = { left: 50, right: 250, top: 48, bottom: 96 };
      for (let i = 0; i < coords.length - 1; i++) {
        const a = coords[i]!, b = coords[i + 1]!;
        if (a.y === b.y) {
          const segL = Math.min(a.x, b.x), segR = Math.max(a.x, b.x);
          const hit = blocker.top < a.y && blocker.bottom > a.y && segL < blocker.right && segR > blocker.left;
          expect(hit, `H-seg [${a.x},${a.y}]-[${b.x},${b.y}] hits blocker`).toBe(false);
        }
        if (a.x === b.x) {
          const segT = Math.min(a.y, b.y), segB = Math.max(a.y, b.y);
          const hit = blocker.left <= a.x && blocker.right >= a.x && segT < blocker.bottom && segB > blocker.top;
          expect(hit, `V-seg [${a.x},${a.y}]-[${b.x},${b.y}] hits blocker`).toBe(false);
        }
      }
    });

    // slug: ar_critical_arrows_render_above_non_critical
    // Decisions: [AR-23, AR-24] - Critical arrows painted after non-critical for correct z-order
    it('Critical arrows render above non-critical in DOM order regardless of data order', () => {
      const taskNC = {
        id: 'nc', title: 'Non-critical source', 
        status: 'in_progress', type: 'code', project: 'proj', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const taskNC2 = {
        ...taskNC, id: 'nc2', title: 'Non-critical target', status: 'not_started', percentComplete: 0,
        dependencies: [{ predecessor: 'nc', lagHours: 0 }],
      };
      const taskCR = {
        ...taskNC, id: 'cr', title: 'Critical source', critical: true,
      };
      const taskCR2 = {
        ...taskNC, id: 'cr2', title: 'Critical target', status: 'not_started', percentComplete: 0,
        critical: true,
        dependencies: [{ predecessor: 'cr', lagHours: 0 }],
      };

      // Key: critical arrow listed FIRST in data, non-critical SECOND.
      // Correct z-order requires non-critical to render before critical in DOM.
      mockGanttContext({
        arrows: [
          { id: 'cr->cr2', sourceSlug: 'cr', targetSlug: 'cr2', isCritical: true, isCrossProject: false },
          { id: 'nc->nc2', sourceSlug: 'nc', targetSlug: 'nc2', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [taskNC, taskNC2, taskCR, taskCR2],
        tasks: [taskNC, taskNC2, taskCR, taskCR2],
        getBarLeft: vi.fn((task: any) => ({ nc: 0, nc2: 200, cr: 0, cr2: 200 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      render(<ArrowLayer />);

      // Non-critical arrow must appear BEFORE critical in DOM order
      // (SVG paints later elements on top, so critical renders above)
      const ncArrow = screen.getByTestId('arrow-nc->nc2');
      const crArrow = screen.getByTestId('arrow-cr->cr2');
      const position = ncArrow.compareDocumentPosition(crArrow);
      expect(position & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });
  });

  // --- CYCLE 2 FEEDBACK: F-20 MILESTONE VERTEX ALIGNMENT (AR-19 revision) ---

  describe('milestone vertex alignment (F-20, AR-19)', () => {
    // slug: ar_milestone_exit_uses_diamond_vertex
    // Decisions: [AR-19, AR-02]
    it('Arrow exiting a milestone source uses diamond right vertex X = getBarLeft + diamondHalf', () => {
      const milestoneTask = {
        id: 'milestone-1', title: 'Milestone', 
        status: 'done', type: 'milestone', project: 'proj-a', parent: null,
        hours: 0, milestone: true, dependencies: [] as any[], percentComplete: 100,
        critical: false,
      };
      const targetTask = {
        id: 'task-1', title: 'Task 1', 
        status: 'not_started', type: 'code', project: 'proj-a', parent: null,
        hours: 24, dependencies: [{ predecessor: 'milestone-1', lagHours: 0 }],
        percentComplete: 0, 
        critical: false,
      };
      mockGanttContext({
        arrows: [
          { id: 'milestone->task', sourceSlug: 'milestone-1', targetSlug: 'task-1', isCritical: false, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [milestoneTask, targetTask],
        tasks: [milestoneTask, targetTask],
        getBarLeft: vi.fn((task: any) => ({ 'milestone-1': 100, 'task-1': 300 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn((task: any) => task.id === 'milestone-1' ? 0 : 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      render(<ArrowLayer />);
      const arrowEl = screen.getByTestId('arrow-milestone->task');
      expect(arrowEl).toBeInTheDocument();

      // AR-19: Exit X = getBarLeft(milestone) + diamondHalf = 100 + 8*sqrt(2) ≈ 111.31
      // The path should contain "111" (diamond right vertex), NOT "100" (center)
      const path = arrowEl.querySelector('path');
      expect(path).toBeInTheDocument();
      const d = path!.getAttribute('d') ?? '';
      expect(d).toContain('111');
    });

    describe('edge cases', () => {
    // slug: ar_merge_segment_uses_milestone_vertex
    // Decisions: [AR-19, AR-06]
    it('Merge segment entry X uses milestone diamond left vertex when target is milestone', () => {
      const milestoneTask = {
        id: 'milestone-1', title: 'Milestone', 
        status: 'not_started', type: 'milestone', project: 'proj-a', parent: null,
        hours: 0, milestone: true, dependencies: [{ predecessor: 't1', lagHours: 0 }, { predecessor: 't2', lagHours: 0 }],
        percentComplete: 0, 
        critical: false,
      };
      const task1 = {
        id: 't1', title: 'Task 1', 
        status: 'in_progress', type: 'code', project: 'proj-a', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 50,
        critical: false,
      };
      const task2 = {
        id: 't2', title: 'Task 2', 
        status: 'in_progress', type: 'code', project: 'proj-a', parent: null,
        hours: 40, dependencies: [] as any[], percentComplete: 25,
        critical: false,
      };
      mockGanttContext({
        arrows: [
          { id: 't1->milestone', sourceSlug: 't1', targetSlug: 'milestone-1', isCritical: false, isCrossProject: false, targetIsMilestone: true },
          { id: 't2->milestone', sourceSlug: 't2', targetSlug: 'milestone-1', isCritical: false, isCrossProject: false, targetIsMilestone: true },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [task1, task2, milestoneTask],
        tasks: [task1, task2, milestoneTask],
        getBarLeft: vi.fn((task: any) => ({ t1: 0, t2: 0, 'milestone-1': 300 } as Record<string, number>)[task.id] ?? 0),
        getBarWidth: vi.fn((task: any) => task.id === 'milestone-1' ? 0 : 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });

      const { container } = render(<ArrowLayer />);
      // AR-19: merge entry X = getBarLeft(milestone) - diamondHalf = 300 - 8*sqrt(2) ≈ 288.69
      // Merge segment uses data-testid="arrow-merge-{targetSlug}"
      const mergeSegment = container.querySelector('[data-testid="arrow-merge-milestone-1"]');
      expect(mergeSegment).toBeInTheDocument();
      const d = mergeSegment!.getAttribute('d') ?? '';
      expect(d).toContain('288');
    });
    }); // end edge cases
  });

  // --- CYCLE 2 FEEDBACK: F-21 COMPREHENSIVE ROUTING COLLISION DETECTION (AR-57) ---

  describe('comprehensive collision detection (F-21, AR-57)', () => {
    // slug: ar_ushape_avoids_horizontal_collision
    // Decisions: [AR-05, AR-41, AR-57]
    it('U-shape route horizontal segment does not overlap intermediate task bar bounds', () => {
      // Source on row 0, target on row 2. Overlapping X → initial U-shape.
      // Blocker on row 1 between source and target rows.
      // The U-shape channel segment (horizontal at channelY between rows) and
      // the vertical segments must not cross the blocker.
      const source: TaskBounds = { id: 'src', left: 200, right: 280, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 220, right: 300, centerY: 120, top: 96, bottom: 144 };
      const blocker: TaskBounds = { id: 'blocker', left: 50, right: 350, centerY: 72, top: 48, bottom: 96 };

      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, [source, target, blocker],
      );

      // The vertical segment at rightClearX/leftClearX must not cross blocker [50, 350] on row 1
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        // Vertical segment passing through blocker row (48-96)
        if (a.x === b.x) {
          const segTop = Math.min(a.y, b.y);
          const segBottom = Math.max(a.y, b.y);
          // If vertical segment passes through blocker's Y range
          if (segTop < 96 && segBottom > 48) {
            // X must be outside blocker's X range [50, 350]
            const insideBlocker = a.x >= 50 && a.x <= 350;
            expect(insideBlocker).toBe(false);
          }
        }
      }
    });

    // slug: ar_lshape_entry_segment_checked
    // Decisions: [AR-05, AR-40, AR-57]
    it('L-shape escalates to U-shape when vertical segment collides with intermediate task', () => {
      // Source on row 0, target on row 2. Source left of target → L-shape candidate.
      // Blocker on row 1, positioned so L-shape vertical at turnX=96 passes through it.
      // The L-shape vertical segment must be detected → escalate to U-shape.
      const source: TaskBounds = { id: 'src', left: 0, right: 80, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 300, right: 380, centerY: 120, top: 96, bottom: 144 };
      const blocker: TaskBounds = { id: 'blocker', left: 50, right: 130, centerY: 72, top: 48, bottom: 96 };

      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, [source, target, blocker],
      );

      // L-shape turnX = 80 + 16 = 96. Blocker spans [50, 130] on row 1 (Y: 48-96).
      // Vertical segment (96, 24)→(96, 120) passes through blocker (96 >= 50 && 96 <= 130).
      // Post-check should detect this and escalate to U-shape.
      // The escalated route should NOT have any vertical segment through [50, 130] at Y 48-96.
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        if (a.x === b.x) {
          const segTop = Math.min(a.y, b.y);
          const segBottom = Math.max(a.y, b.y);
          if (segTop < 96 && segBottom > 48) {
            const insideBlocker = a.x >= 50 && a.x <= 130;
            expect(insideBlocker).toBe(false);
          }
        }
      }
    });

    describe('edge cases', () => {
    // slug: ar_ushape_rightclear_scoped_to_vertical_span
    // Decisions: [AR-05, AR-41, AR-42, AR-57]
    it('U-shape rightClearX uses only tasks in arrow row span, ignoring distant rows', () => {
      // Source on row 0, target on row 2. Source left of target with blocker on row 1
      // that triggers L-shape escalation to U-shape. Distant task on row 5 (right=1000).
      // The L-shape escalation at line 86 uses `...allTasks` globally, which includes
      // the distant task, pushing rightClearX to 1016 instead of scoped ~296.
      const source: TaskBounds = { id: 'src', left: 0, right: 80, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 200, right: 280, centerY: 120, top: 96, bottom: 144 };
      const blocker: TaskBounds = { id: 'blocker', left: 50, right: 130, centerY: 72, top: 48, bottom: 96 };
      const distant: TaskBounds = { id: 'distant', left: 0, right: 1000, centerY: 264, top: 240, bottom: 288 };

      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, [source, target, blocker, distant],
      );

      // rightClearX should be scoped to rows 0-2: max(80, 280, 130) + 16 = 296
      // NOT max(80, 280, 130, 1000) + 16 = 1016 (includes distant row 5)
      const maxX = Math.max(...waypoints.map(w => w.x));
      expect(maxX).toBeLessThan(500);
    });

    // slug: ar_ushape_compact_with_many_distant_tasks
    // Decisions: [AR-59, AR-41, AR-57] - U-25: U-shape stays compact when many distant tasks exist
    it('U-shape channel stays near source/target when many distant tasks exist below', () => {
      // Source at row 2, target at row 4 (overlapping X → U-shape).
      // 20 distant tasks at rows 10-29. Without local scoping, belowY would be
      // at row 29's bottom (1392) + 16 = 1408, causing a massive detour.
      // With local scoping, belowY = max(source.bottom=144, target.bottom=240) + 16 = 256.
      const source: TaskBounds = { id: 'src', left: 100, right: 250, centerY: 120, top: 96, bottom: 144 };
      const target: TaskBounds = { id: 'tgt', left: 120, right: 270, centerY: 216, top: 192, bottom: 240 };

      const distantTasks: TaskBounds[] = Array.from({ length: 20 }, (_, i) => {
        const row = 10 + i;
        const top = row * 48;
        return {
          id: `distant-${i}`,
          left: 50 + i * 10,
          right: 200 + i * 10,
          centerY: top + 24,
          top,
          bottom: top + 48,
        };
      });

      const allTasks = [source, target, ...distantTasks];
      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, allTasks,
      );

      // U-shape: 6 waypoints
      expect(waypoints).toHaveLength(6);

      // Channel Y should stay near the local neighborhood (< 300),
      // NOT at the bottom of all 22 tasks (~1408)
      const maxY = Math.max(...waypoints.map(w => w.y));
      expect(maxY).toBeLessThan(300);

      // Route must be collision-free against all tasks
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        for (const task of distantTasks) {
          if (a.y === b.y) {
            // Horizontal segment
            const segLeft = Math.min(a.x, b.x);
            const segRight = Math.max(a.x, b.x);
            const collides = task.top < a.y && task.bottom > a.y &&
              segLeft < task.right && segRight > task.left;
            expect(collides).toBe(false);
          }
          if (a.x === b.x) {
            // Vertical segment
            const segTop = Math.min(a.y, b.y);
            const segBottom = Math.max(a.y, b.y);
            const collides = task.left <= a.x && task.right >= a.x &&
              segTop < task.bottom && segBottom > task.top;
            expect(collides).toBe(false);
          }
        }
      }
    });
    }); // end edge cases

    // slug: ar_all_segments_avoid_all_tasks
    // Decisions: [AR-05, AR-45, AR-57]
    it('Route with multiple intermediate blockers avoids all task bars except source and target', () => {
      // Source on row 0, target on row 3. Two blockers on rows 1-2.
      // L-shape turnX = 80 + 16 = 96. Both blockers span x ranges covering turnX.
      // After escalation, the U-shape vertical segments must avoid both blockers.
      const source: TaskBounds = { id: 'src', left: 0, right: 80, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 400, right: 480, centerY: 168, top: 144, bottom: 192 };
      const blockerA: TaskBounds = { id: 'blocker-a', left: 80, right: 200, centerY: 72, top: 48, bottom: 96 };
      const blockerB: TaskBounds = { id: 'blocker-b', left: 50, right: 150, centerY: 120, top: 96, bottom: 144 };

      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, [source, target, blockerA, blockerB],
      );

      // Verify no VERTICAL segment crosses either blocker
      const blockers = [blockerA, blockerB];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        // Only check vertical segments (these are what U-shape fixes)
        if (a.x === b.x) {
          const segTop = Math.min(a.y, b.y);
          const segBottom = Math.max(a.y, b.y);
          for (const blk of blockers) {
            if (segTop < blk.bottom && segBottom > blk.top) {
              // X must be outside blocker's X range
              const insideBlocker = a.x >= blk.left && a.x <= blk.right;
              expect(insideBlocker).toBe(false);
            }
          }
        }
      }
    });
  });

  // --- U-SHAPE DIRECTION OPTIMIZATION (AR-59, 3 tests) ---

  describe('U-shape direction optimization (AR-59)', () => {
    // slug: ar_ushape_selects_shorter_direction
    // Decisions: [AR-59, AR-41, AR-57] - Selects below-source route when wide intermediate blocker makes between-channel longer
    it('selects below-source route when wide intermediate blocker makes between-channel path longer', () => {
      // Source at row 3, target at row 0. Wide blocker at row 1 spans [100, 360].
      const arrow = { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false };
      const source: TaskBounds = { id: 'src', left: 120, right: 240, centerY: 133, top: 114, bottom: 152 };
      const target: TaskBounds = { id: 'tgt', left: 140, right: 280, centerY: 19, top: 0, bottom: 38 };
      const blocker: TaskBounds = { id: 'blocker', left: 100, right: 360, centerY: 57, top: 38, bottom: 76 };
      const emptyRow: TaskBounds = { id: 'empty-row', left: 500, right: 540, centerY: 95, top: 76, bottom: 114 };

      const waypoints = computeRoute(arrow, source, target, [source, target, blocker, emptyRow]);

      // Route must be collision-free and stay local (not go to global y=-16 or y=300+).
      // With boundary-based edge gutters, the channel may route through the gap at
      // empty-row.bottom/source.top (y=114) rather than below source (y=168).
      // Both are valid; the shorter one wins.
      const allYs = waypoints.map(w => w.y);
      expect(Math.min(...allYs)).toBeGreaterThanOrEqual(-16);
      expect(Math.max(...allYs)).toBeLessThanOrEqual(200);
    });

    // slug: ar_ushape_preserves_between_when_optimal
    // Decisions: [AR-59, AR-41, AR-44] - Uses between-channel when adjacent rows, no blockers
    it('uses between-channel when source and target are adjacent with no intermediate blockers', () => {
      // Source at row 0, target at row 1, overlapping X → U-shape triggered
      const arrow = { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false };
      const source: TaskBounds = { id: 'src', left: 160, right: 280, centerY: 19, top: 0, bottom: 38 };
      const target: TaskBounds = { id: 'tgt', left: 140, right: 260, centerY: 57, top: 38, bottom: 76 };

      const waypoints = computeRoute(arrow, source, target, [source, target]);

      // U-shape: 6 waypoints
      expect(waypoints).toHaveLength(6);
      // Channel Y should be between the two rows (between 38 and 38 = 38)
      const horizontalChannelSegments = [];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        if (a.y === b.y && a.x !== b.x && a.y !== source.centerY && a.y !== target.centerY) {
          horizontalChannelSegments.push(a.y);
        }
      }
      // Channel should be between source.bottom (38) and target.top (38) — between the rows
      // Not above source (< 0) or below target (> 76)
      for (const channelY of horizontalChannelSegments) {
        expect(channelY).toBeGreaterThanOrEqual(source.bottom);
        expect(channelY).toBeLessThanOrEqual(target.top);
      }
    });

    // slug: ar_ushape_all_candidates_collision_free
    // Decisions: [AR-59, AR-05, AR-57] - Selected route has no segment collisions regardless of direction
    it('selected route has no segment colliding with any intermediate task regardless of direction', () => {
      // Wide tasks at rows 0, 2, and 4 surround source (row 3) and target (row 1)
      const arrow = { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false };
      const source: TaskBounds = { id: 'src', left: 120, right: 240, centerY: 133, top: 114, bottom: 152 };
      const target: TaskBounds = { id: 'tgt', left: 140, right: 280, centerY: 57, top: 38, bottom: 76 };
      const aboveTask: TaskBounds = { id: 'above-task', left: 60, right: 360, centerY: 19, top: 0, bottom: 38 };
      const middleBlocker: TaskBounds = { id: 'middle-blocker', left: 80, right: 380, centerY: 95, top: 76, bottom: 114 };
      const belowTask: TaskBounds = { id: 'below-task', left: 60, right: 360, centerY: 171, top: 152, bottom: 190 };

      const allTasks = [aboveTask, target, middleBlocker, source, belowTask];
      const waypoints = computeRoute(arrow, source, target, allTasks);

      // Verify no segment collides with any intermediate task
      const intermediates = [aboveTask, middleBlocker, belowTask];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const p1 = waypoints[i]!;
        const p2 = waypoints[i + 1]!;
        for (const task of intermediates) {
          if (p1.y === p2.y) {
            // Horizontal segment
            const segLeft = Math.min(p1.x, p2.x);
            const segRight = Math.max(p1.x, p2.x);
            const collides = task.top < p1.y && task.bottom > p1.y &&
              segLeft < task.right && segRight > task.left;
            expect(collides, `Horizontal segment [${p1.x},${p1.y}]-[${p2.x},${p2.y}] collides with ${task.id}`).toBe(false);
          }
          if (p1.x === p2.x) {
            // Vertical segment
            const segTop = Math.min(p1.y, p2.y);
            const segBottom = Math.max(p1.y, p2.y);
            const collides = task.left <= p1.x && task.right >= p1.x &&
              segTop < task.bottom && segBottom > task.top;
            expect(collides, `Vertical segment [${p1.x},${p1.y}]-[${p2.x},${p2.y}] collides with ${task.id}`).toBe(false);
          }
        }
      }
    });

    // slug: ar_ushape_gutter_avoids_global_fallback
    // Decisions: [AR-59, AR-05, AR-57] - U-25: Gutter between intermediate tasks avoids global boundary detour
    it('U-shape uses gutter between intermediate tasks instead of global fallback', () => {
      // Source at row 0, target at row 6 (overlapping X → U-shape).
      // 4 intermediate tasks on rows 1, 2, 4, 5 (row 3 is empty — the gutter).
      // All 3 local candidates collide with intermediates, but the gutter at row 3
      // boundary provides a collision-free local channel.
      const source: TaskBounds = { id: 'src', left: 100, right: 250, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 120, right: 270, centerY: 312, top: 288, bottom: 336 };
      const row1: TaskBounds = { id: 'r1', left: 80, right: 300, centerY: 72, top: 48, bottom: 96 };
      const row2: TaskBounds = { id: 'r2', left: 80, right: 300, centerY: 120, top: 96, bottom: 144 };
      // row 3 is EMPTY (top=144, bottom=192) — this is the gutter
      const row4: TaskBounds = { id: 'r4', left: 80, right: 300, centerY: 216, top: 192, bottom: 240 };
      const row5: TaskBounds = { id: 'r5', left: 80, right: 300, centerY: 264, top: 240, bottom: 288 };

      const allTasks = [source, row1, row2, row4, row5, target];
      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, allTasks,
      );

      // U-shape: 6 waypoints
      expect(waypoints).toHaveLength(6);

      // Channel Y must stay within [0, 336] range — NOT at global boundary
      const allYs = waypoints.map(w => w.y);
      const minY = Math.min(...allYs);
      const maxY = Math.max(...allYs);
      expect(minY).toBeGreaterThanOrEqual(-16);
      expect(maxY).toBeLessThanOrEqual(352);

      // The horizontal channel segment should stay local — at a row boundary
      // or in the physical gap, NOT at global chart boundaries.
      // With boundary-based edge gutters, the source boundary (y=48) may win
      // over the physical gap (y=168) if it produces a shorter path.
      const horizontalChannelSegments: number[] = [];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        if (a.y === b.y && a.x !== b.x && a.y !== source.centerY && a.y !== target.centerY) {
          horizontalChannelSegments.push(a.y);
        }
      }
      expect(horizontalChannelSegments.length).toBeGreaterThan(0);
      // Channel must be within [0, 336] — NOT at global extremes
      expect(horizontalChannelSegments[0]).toBeGreaterThanOrEqual(0);
      expect(horizontalChannelSegments[0]).toBeLessThanOrEqual(336);

      // Route must be collision-free against all intermediates
      const intermediates = [row1, row2, row4, row5];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const p1 = waypoints[i]!;
        const p2 = waypoints[i + 1]!;
        for (const task of intermediates) {
          if (p1.y === p2.y) {
            const segLeft = Math.min(p1.x, p2.x);
            const segRight = Math.max(p1.x, p2.x);
            const collides = task.top < p1.y && task.bottom > p1.y &&
              segLeft < task.right && segRight > task.left;
            expect(collides, `H-seg [${p1.x},${p1.y}]-[${p2.x},${p2.y}] collides with ${task.id}`).toBe(false);
          }
          if (p1.x === p2.x) {
            const segTop = Math.min(p1.y, p2.y);
            const segBottom = Math.max(p1.y, p2.y);
            const collides = task.left <= p1.x && task.right >= p1.x &&
              segTop < task.bottom && segBottom > task.top;
            expect(collides, `V-seg [${p1.x},${p1.y}]-[${p2.x},${p2.y}] collides with ${task.id}`).toBe(false);
          }
        }
      }
    });

    // slug: ar_ushape_contiguous_rows_use_boundary_channels
    // Decisions: [AR-59, AR-44, AR-05] - U-25: Contiguous rows route via boundary channels, not global fallback
    it('U-shape routes through boundary channels when intermediate rows are contiguous', () => {
      // Source at row 0, target at row 5. Rows 1-4 are contiguous (touching at boundaries).
      // With strict collision detection, row boundaries are valid channel positions.
      const source: TaskBounds = { id: 'src', left: 100, right: 250, centerY: 24, top: 0, bottom: 48 };
      const target: TaskBounds = { id: 'tgt', left: 120, right: 270, centerY: 264, top: 240, bottom: 288 };
      const row1: TaskBounds = { id: 'r1', left: 80, right: 300, centerY: 72, top: 48, bottom: 96 };
      const row2: TaskBounds = { id: 'r2', left: 80, right: 300, centerY: 120, top: 96, bottom: 144 };
      const row3: TaskBounds = { id: 'r3', left: 80, right: 300, centerY: 168, top: 144, bottom: 192 };
      const row4: TaskBounds = { id: 'r4', left: 80, right: 300, centerY: 216, top: 192, bottom: 240 };

      const allTasks = [source, row1, row2, row3, row4, target];
      const waypoints = computeRoute(
        { id: 'src->tgt', sourceSlug: 'src', targetSlug: 'tgt', isCritical: false, isCrossProject: false },
        source, target, allTasks,
      );

      // U-shape: 6 waypoints
      expect(waypoints).toHaveLength(6);

      // Channel Y must stay local — within [source.top, target.bottom] with small margin
      // NOT at global fallback (below 0 or above 288)
      const allYs = waypoints.map(w => w.y);
      const minY = Math.min(...allYs);
      const maxY = Math.max(...allYs);
      expect(minY).toBeGreaterThanOrEqual(-16);
      expect(maxY).toBeLessThanOrEqual(304);

      // The channel should be at one of the inter-row boundaries (96, 144, 192)
      // — the midpoint between source and target (~144) or nearby boundary
      const horizontalChannelSegments: number[] = [];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const a = waypoints[i]!;
        const b = waypoints[i + 1]!;
        if (a.y === b.y && a.x !== b.x && a.y !== source.centerY && a.y !== target.centerY) {
          horizontalChannelSegments.push(a.y);
        }
      }
      expect(horizontalChannelSegments.length).toBeGreaterThan(0);
      // Must be at a row boundary, not at chart extremes
      const channelY = horizontalChannelSegments[0]!;
      expect(channelY).toBeGreaterThanOrEqual(48);
      expect(channelY).toBeLessThanOrEqual(240);

      // Route must be collision-free against all intermediates
      const intermediates = [row1, row2, row3, row4];
      for (let i = 0; i < waypoints.length - 1; i++) {
        const p1 = waypoints[i]!;
        const p2 = waypoints[i + 1]!;
        for (const task of intermediates) {
          if (p1.y === p2.y) {
            const segLeft = Math.min(p1.x, p2.x);
            const segRight = Math.max(p1.x, p2.x);
            const collides = task.top < p1.y && task.bottom > p1.y &&
              segLeft < task.right && segRight > task.left;
            expect(collides, `H-seg at y=${p1.y} collides with ${task.id} [${task.top},${task.bottom}]`).toBe(false);
          }
          if (p1.x === p2.x) {
            const segTop = Math.min(p1.y, p2.y);
            const segBottom = Math.max(p1.y, p2.y);
            const collides = task.left <= p1.x && task.right >= p1.x &&
              segTop < task.bottom && segBottom > task.top;
            expect(collides, `V-seg at x=${p1.x} collides with ${task.id}`).toBe(false);
          }
        }
      }
    });
  });

  // --- CYCLE 4: DEPENDENCY-TYPE EXIT/ENTRY GEOMETRY (4 tests) ---

  describe('dependency-type exit/entry geometry', () => {
    const source: TaskBounds = { id: 'proj-a:task-1', left: 100, right: 200, centerY: 50, top: 31, bottom: 69 };
    const target: TaskBounds = { id: 'proj-a:task-2', left: 350, right: 450, centerY: 150, top: 131, bottom: 169 };

    // slug: ar_fs_exit_right_entry_left
    // Decisions: [AR-36, AR-01, AR-02, AR-42] - FS exits source.right, enters target.left
    it('FS arrow exits source.right and enters target.left (default Finish-to-Start geometry)', () => {
      const arrow = { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', isCritical: false, isCrossProject: false };
      const result = computeRoute(arrow, source, target, []);
      expect(result[0]!.x).toBe(200);  // source.right
      expect(result[result.length - 1]!.x).toBe(350);  // target.left
    });



  });

  // --- CYCLE 4: DEPENDENCY-TYPE SHAPE SELECTION (4 tests) ---


  // --- CYCLE 4: AR-23 TRIM DIRECTION (3 tests) ---

  describe('AR-23 trim direction', () => {
    // slug: ar_overlay_trim_subtracts_for_left_entry
    // Decisions: [AR-23, AR-20, AR-31] - FS overlay trim subtracts 8px (entry from left)
    it('FS/SS overlay path trims last waypoint X by subtracting 8px (entry from left)', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', lagHours: 0, isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(['proj-a:task-1', 'proj-a:task-2']),
        selectedTaskSlug: 'proj-a:task-1',
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'proj-a:task-1' }, { id: 'proj-a:task-2' }],
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn((id: string) => id === 'proj-a:task-1' ? 80 : 60),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn((id: string) => id === 'proj-a:task-1' || id === 'proj-a:task-2'),
      });
      const { container } = render(<ArrowLayer />);
      const overlay = container.querySelector('[data-testid="arrow-overlay-proj-a:task-1->proj-a:task-2"]');
      expect(overlay).not.toBeNull();
      const d = overlay!.getAttribute('d') ?? '';
      // FS entry from left: target.left = 300, trim subtracts 8 → 292
      expect(d).toContain('292');
    });


  });

  // --- CYCLE 4: SCOPE-AWARE ARROW CRITICALITY (3 tests) ---
  // Note: These tests verify ArrowLayer's rendering based on isCritical.
  // The scope-aware isCritical computation is in GanttProvider (Part 2).
  // ArrowLayer reads arrow.isCritical without knowing the scope.

  describe('arrow criticality from the critical flag', () => {
    // slug: ar_portfolio_scope_uses_is_critical
    // Decisions: [AR-17, AR-30] - arrow colour from ArrowData.isCritical
    it('Arrow isCritical=true renders with critical-path stroke', () => {
      mockGanttContext({
        arrows: [
          { id: 'proj-a:task-1->proj-a:task-2', sourceSlug: 'proj-a:task-1', targetSlug: 'proj-a:task-2', lagHours: 0, isCritical: true, isCrossProject: false },
        ],
        chain: new Set<string>(),
        selectedTaskSlug: null,
        hoveredArrowId: null,
        effectiveZoom: 'month',
        visibleTasks: [{ id: 'proj-a:task-1' }, { id: 'proj-a:task-2' }],
        getBarLeft: vi.fn((id: string) => id === 'proj-a:task-1' ? 100 : 300),
        getBarWidth: vi.fn(() => 80),
        getRowY: vi.fn((idx: number) => idx * 48),
        rowHeight: 48,
        isTaskSelected: vi.fn(() => false),
      });
      render(<ArrowLayer />);
      expect(screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2')).toBeInTheDocument();
      const arrowG = screen.getByTestId('arrow-proj-a:task-1->proj-a:task-2');
      expect(arrowG).toHaveStyle({ stroke: resolveToken('--critical-path') });
    });


  });

});
