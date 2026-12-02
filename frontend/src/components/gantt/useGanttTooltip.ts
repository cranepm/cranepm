import { useState, useRef, useCallback, useEffect } from 'react';
import { type TooltipData } from './gantt-types';

export interface UseGanttTooltipReturn {
  tooltipData: TooltipData | null;
  tooltipVisible: boolean;
  showTooltip: (data: TooltipData) => void;
  hideTooltip: () => void;
  hoveredTaskId: string | null;
  hoveredArrowId: string | null;
}

interface TooltipState {
  tooltipData: TooltipData | null;
  tooltipVisible: boolean;
  hoveredTaskId: string | null;
  hoveredArrowId: string | null;
}

export function useGanttTooltip(): UseGanttTooltipReturn {
  const stateRef = useRef<TooltipState>({
    tooltipData: null,
    tooltipVisible: false,
    hoveredTaskId: null,
    hoveredArrowId: null,
  });
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [, setVersion] = useState(0);

  const rerender = useCallback(() => setVersion(v => v + 1), []);

  const hideTooltip = useCallback(() => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    stateRef.current.tooltipData = null;
    stateRef.current.tooltipVisible = false;
    stateRef.current.hoveredTaskId = null;
    stateRef.current.hoveredArrowId = null;
    rerender();
  }, [rerender]);

  const showTooltip = useCallback((data: TooltipData) => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }

    stateRef.current.tooltipData = data;
    stateRef.current.tooltipVisible = false;

    if (data.type === 'task') {
      stateRef.current.hoveredTaskId = data.task.id;
      stateRef.current.hoveredArrowId = null;
    } else if (data.type === 'arrow' && data.sourceSlug && data.targetSlug) {
      stateRef.current.hoveredArrowId = `${data.sourceSlug}->${data.targetSlug}`;
      stateRef.current.hoveredTaskId = null;
    }

    rerender();

    timerRef.current = setTimeout(() => {
      stateRef.current.tooltipVisible = true;
      rerender();
    }, 300);
  }, [rerender]);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
      stateRef.current.tooltipData = null;
      stateRef.current.tooltipVisible = false;
      stateRef.current.hoveredTaskId = null;
      stateRef.current.hoveredArrowId = null;
    };
  }, []);

  return {
    get tooltipData() { return stateRef.current.tooltipData; },
    get tooltipVisible() { return stateRef.current.tooltipVisible; },
    showTooltip,
    hideTooltip,
    get hoveredTaskId() { return stateRef.current.hoveredTaskId; },
    get hoveredArrowId() { return stateRef.current.hoveredArrowId; },
  };
}
