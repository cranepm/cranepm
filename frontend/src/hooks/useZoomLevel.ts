// The zoom level, one of five from year to day. Zooming past either end keeps the level, and an
// invalid level, initial or set, is ignored.

import { useState, useCallback } from 'react';
import type { ZoomLevel } from '../utils/dateUtils';

const ZOOM_LEVELS: ZoomLevel[] = ['year', 'quarter', 'month', 'week', 'day'];
const DEFAULT_ZOOM: ZoomLevel = 'month';

function isValidZoomLevel(value: unknown): value is ZoomLevel {
  return typeof value === 'string' && ZOOM_LEVELS.includes(value as ZoomLevel);
}

export interface UseZoomLevelReturn {
  zoomLevel: ZoomLevel;
  setZoomLevel: (level: ZoomLevel) => void;
  zoomIn: () => void;
  zoomOut: () => void;
  canZoomIn: boolean;
  canZoomOut: boolean;
}

export function useZoomLevel(initialLevel?: ZoomLevel | null): UseZoomLevelReturn {
  const validatedInitial = isValidZoomLevel(initialLevel) ? initialLevel : DEFAULT_ZOOM;
  const [zoomLevel, setZoomLevelState] = useState<ZoomLevel>(validatedInitial);

  const setZoomLevel = useCallback((level: ZoomLevel) => {
    if (isValidZoomLevel(level)) {
      setZoomLevelState(level);
    }
  }, []);

  const zoomIn = useCallback(() => {
    setZoomLevelState((current: ZoomLevel) => {
      const idx = ZOOM_LEVELS.indexOf(current);
      return idx < ZOOM_LEVELS.length - 1 ? (ZOOM_LEVELS[idx + 1] ?? current) : current;
    });
  }, []);

  const zoomOut = useCallback(() => {
    setZoomLevelState((current: ZoomLevel) => {
      const idx = ZOOM_LEVELS.indexOf(current);
      return idx > 0 ? (ZOOM_LEVELS[idx - 1] ?? current) : current;
    });
  }, []);

  const canZoomIn = zoomLevel !== 'day';
  const canZoomOut = zoomLevel !== 'year';

  return { zoomLevel, setZoomLevel, zoomIn, zoomOut, canZoomIn, canZoomOut };
}
