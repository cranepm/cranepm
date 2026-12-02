// useGanttTooltip.test.ts
// Generated from ganttprovider-test-specs.yaml (tooltip hook section)
// Decision document: decisions-ganttprovider.md

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useGanttTooltip } from '../../../src/components/gantt/useGanttTooltip';

describe('useGanttTooltip', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  // slug: gtt_initial_state_null
  // Decisions: [GP-05]
  it('returns null tooltipData and false visible initially', () => {
    const { result } = renderHook(() => useGanttTooltip());
    expect(result.current.tooltipData).toBeNull();
    expect(result.current.tooltipVisible).toBe(false);
  });

  // slug: gtt_show_tooltip_sets_data_before_delay
  // Decisions: [GP-05]
  it('showTooltip sets tooltipData immediately but tooltipVisible remains false', () => {
    const { result } = renderHook(() => useGanttTooltip());
    act(() => {
      result.current.showTooltip({
        type: 'task',
        task: { id: 'proj-a-task-1' },
      } as any);
    });
    expect(result.current.tooltipData).toEqual({
      type: 'task',
      task: { id: 'proj-a-task-1' },
    });
    expect(result.current.tooltipVisible).toBe(false);
  });

  // slug: gtt_tooltip_visible_after_300ms
  // Decisions: [GP-05]
  it('tooltipVisible becomes true after 300ms delay', () => {
    const { result } = renderHook(() => useGanttTooltip());
    act(() => {
      result.current.showTooltip({
        type: 'task',
        task: { id: 'proj-a-task-1' },
      } as any);
    });
    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(result.current.tooltipVisible).toBe(true);
    expect(result.current.hoveredTaskId).toBe('proj-a-task-1');
  });

  describe('edge cases', () => {
    // slug: gtt_tooltip_not_visible_at_299ms
    // Decisions: [GP-05]
    it('tooltipVisible remains false at 299ms (one ms before threshold)', () => {
      const { result } = renderHook(() => useGanttTooltip());
      act(() => {
        result.current.showTooltip({
          type: 'task',
          task: { id: 'proj-a-task-1' },
        } as any);
      });
      act(() => {
        vi.advanceTimersByTime(299);
      });
      expect(result.current.tooltipVisible).toBe(false);
      expect(result.current.tooltipData).toEqual({
        type: 'task',
        task: { id: 'proj-a-task-1' },
      });
    });

    // slug: gtt_rapid_hover_cancels_show
    // Decisions: [GP-05]
    it('showTooltip followed by hideTooltip before 300ms prevents tooltip from appearing', () => {
      const { result } = renderHook(() => useGanttTooltip());
      act(() => {
        result.current.showTooltip({
          type: 'task',
          task: { id: 'proj-a-task-1' },
        } as any);
      });
      act(() => {
        vi.advanceTimersByTime(100);
      });
      act(() => {
        result.current.hideTooltip();
      });
      act(() => {
        vi.advanceTimersByTime(400);
      });
      expect(result.current.tooltipVisible).toBe(false);
      expect(result.current.hoveredTaskId).toBeNull();
    });

    // slug: gtt_cleanup_clears_timer_on_unmount
    // Decisions: [GP-05]
    it('pending timer is cleared when hook unmounts without state update error', () => {
      const { result, unmount } = renderHook(() => useGanttTooltip());
      act(() => {
        result.current.showTooltip({
          type: 'task',
          task: { id: 'proj-a-task-1' },
        } as any);
      });
      unmount();
      act(() => {
        vi.advanceTimersByTime(500);
      });
      // After unmount, last state should be pre-visible
      expect(result.current.tooltipVisible).toBe(false);
      expect(result.current.tooltipData).toBeNull();
    });
  });

  // slug: gtt_hide_tooltip_immediately_clears
  // Decisions: [GP-05]
  it('hideTooltip immediately clears visible state and hovered IDs', () => {
    const { result } = renderHook(() => useGanttTooltip());
    act(() => {
      result.current.showTooltip({
        type: 'task',
        task: { id: 'proj-a-task-1' },
      } as any);
    });
    act(() => {
      vi.advanceTimersByTime(300);
    });
    act(() => {
      result.current.hideTooltip();
    });
    expect(result.current.tooltipVisible).toBe(false);
    expect(result.current.hoveredTaskId).toBeNull();
    expect(result.current.hoveredArrowId).toBeNull();
  });

  // slug: gtt_show_tooltip_arrow_sets_hovered_arrow_id
  // Decisions: [GP-05]
  it('showTooltip with arrow data sets hoveredArrowId instead of hoveredTaskId', () => {
    const { result } = renderHook(() => useGanttTooltip());
    act(() => {
      result.current.showTooltip({
        type: 'arrow',
        sourceSlug: 'proj-a-task-1',
        targetSlug: 'proj-a-task-2',
      } as any);
    });
    expect(result.current.hoveredArrowId).toBe('proj-a-task-1->proj-a-task-2');
    expect(result.current.hoveredTaskId).toBeNull();
  });

  // ============================================================
  // CYCLE 4: TOOLTIP BRANCH COVERAGE — GP-04/GP-05
  // ============================================================

  describe('edge cases (cycle 4)', () => {
    // slug: gtt_hide_noop_no_pending_timer
    // Decisions: [GP-05]
    it('hideTooltip without prior showTooltip is a no-op (no error, state unchanged)', () => {
      const { result } = renderHook(() => useGanttTooltip());
      act(() => {
        result.current.hideTooltip();
      });
      expect(result.current.tooltipData).toBeNull();
      expect(result.current.tooltipVisible).toBe(false);
      expect(result.current.hoveredTaskId).toBeNull();
      expect(result.current.hoveredArrowId).toBeNull();
    });

    // slug: gtt_rapid_show_replaces_pending_timer
    // Decisions: [GP-04, GP-05]
    it('showTooltip called twice rapidly clears first timer; only second tooltip appears', () => {
      const { result } = renderHook(() => useGanttTooltip());
      act(() => {
        result.current.showTooltip({
          type: 'task',
          task: { id: 'proj-a-task-1' },
        } as any);
      });
      // Immediately call again with different task (no timer advance)
      act(() => {
        result.current.showTooltip({
          type: 'task',
          task: { id: 'proj-a-task-2' },
        } as any);
      });
      act(() => {
        vi.advanceTimersByTime(300);
      });
      expect(result.current.tooltipData).toEqual({
        type: 'task',
        task: { id: 'proj-a-task-2' },
      });
      expect(result.current.tooltipVisible).toBe(true);
      expect(result.current.hoveredTaskId).toBe('proj-a-task-2');
    });

  });
});
