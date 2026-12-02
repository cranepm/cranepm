// useZoomLevel.test.ts
// Generated from usezoomlevel-test-specs.yaml
// Decision documents: decisions-usezoomlevel.md, decisions-usezoomlevel-implementation.md

import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useZoomLevel } from '../../src/hooks/useZoomLevel';

describe('useZoomLevel', () => {

  // --- DEFAULT AND INITIALIZATION (5 tests) ---

  describe('default and initialization', () => {

    // Decisions: [UZL-04]
    it('Returns \'month\' as the default zoom level when no argument is provided', () => {
      const { result } = renderHook(() => useZoomLevel());

      expect(result.current.zoomLevel).toEqual('month');
      expect(result.current.canZoomIn).toEqual(true);
    });

    // Decisions: [UZL-05]
    it('Accepts a valid zoom level string as the initial zoom level', () => {
      const { result } = renderHook(() => useZoomLevel('week'));

      expect(result.current.zoomLevel).toEqual('week');
      expect(result.current.canZoomIn).toEqual(true);
    });

    // Decisions: [UZL-05, UZL-01]
    it('Accepts \'year\' as a valid initial zoom level', () => {
      const { result } = renderHook(() => useZoomLevel('year'));

      expect(result.current.zoomLevel).toEqual('year');
      expect(result.current.canZoomOut).toEqual(false);
    });

    describe('edge cases', () => {

      // Decisions: [UZL-06]
      it('Falls back to \'month\' when an invalid zoom level string is provided', () => {
        const { result } = renderHook(() => useZoomLevel('hourly' as any));

        expect(result.current.zoomLevel).toEqual('month');
        expect(result.current.canZoomOut).toEqual(true);
      });

      // Decisions: [UZL-06, UZL-04]
      it('Falls back to \'month\' when null is passed as initial level', () => {
        const { result } = renderHook(() => useZoomLevel(null as any));

        expect(result.current.zoomLevel).toEqual('month');
        expect(result.current.canZoomIn).toEqual(true);
      });

    });

  });

  // --- SET ZOOM LEVEL (3 tests) ---

  describe('set zoom level', () => {

    // Decisions: [UZL-07]
    it('setZoomLevel updates zoomLevel state to the given valid value', () => {
      const { result } = renderHook(() => useZoomLevel());

      act(() => {
        result.current.setZoomLevel('day');
      });

      expect(result.current.zoomLevel).toEqual('day');
      expect(result.current.canZoomIn).toEqual(false);
    });

    // Decisions: [UZL-07, UZL-01]
    it('setZoomLevel successfully updates to \'quarter\' from default \'month\'', () => {
      const { result } = renderHook(() => useZoomLevel());

      act(() => {
        result.current.setZoomLevel('quarter');
      });

      expect(result.current.zoomLevel).toEqual('quarter');
      expect(result.current.canZoomOut).toEqual(true);
    });

    describe('edge cases', () => {

      // Decisions: [UZL-08]
      it('setZoomLevel silently ignores an invalid zoom level string', () => {
        const { result } = renderHook(() => useZoomLevel());

        act(() => {
          result.current.setZoomLevel('hourly' as any);
        });

        expect(result.current.zoomLevel).toEqual('month');
        expect(result.current.canZoomIn).toEqual(true);
      });

    });

  });

  // --- ZOOM NAVIGATION (6 tests) ---

  describe('zoom navigation', () => {

    // Decisions: [UZL-09]
    it('zoomIn moves from \'month\' to \'week\' (one step finer)', () => {
      const { result } = renderHook(() => useZoomLevel());

      act(() => {
        result.current.zoomIn();
      });

      expect(result.current.zoomLevel).toEqual('week');
      expect(result.current.canZoomIn).toEqual(true);
    });

    // Decisions: [UZL-11]
    it('zoomOut moves from \'month\' to \'quarter\' (one step coarser)', () => {
      const { result } = renderHook(() => useZoomLevel());

      act(() => {
        result.current.zoomOut();
      });

      expect(result.current.zoomLevel).toEqual('quarter');
      expect(result.current.canZoomOut).toEqual(true);
    });

    // Decisions: [UZL-09, UZL-02]
    it('zoomIn from \'year\' moves to \'quarter\'', () => {
      const { result } = renderHook(() => useZoomLevel('year'));

      act(() => {
        result.current.zoomIn();
      });

      expect(result.current.zoomLevel).toEqual('quarter');
      expect(result.current.canZoomOut).toEqual(true);
    });

    // Decisions: [UZL-11, UZL-02]
    it('zoomOut from \'day\' moves to \'week\'', () => {
      const { result } = renderHook(() => useZoomLevel('day'));

      act(() => {
        result.current.zoomOut();
      });

      expect(result.current.zoomLevel).toEqual('week');
      expect(result.current.canZoomIn).toEqual(true);
    });

    describe('edge cases', () => {

      // Decisions: [UZL-10]
      it('zoomIn at \'day\' (finest level) does nothing', () => {
        const { result } = renderHook(() => useZoomLevel('day'));

        act(() => {
          result.current.zoomIn();
        });

        expect(result.current.zoomLevel).toEqual('day');
      });

      // Decisions: [UZL-12]
      it('zoomOut at \'year\' (coarsest level) does nothing', () => {
        const { result } = renderHook(() => useZoomLevel('year'));

        act(() => {
          result.current.zoomOut();
        });

        expect(result.current.zoomLevel).toEqual('year');
      });

    });

  });

  // --- DERIVED BOOLEANS (6 tests) ---

  describe('derived booleans', () => {

    // Decisions: [UZL-13]
    it('canZoomIn is true when zoom level is \'month\' (not at finest)', () => {
      const { result } = renderHook(() => useZoomLevel());

      expect(result.current.zoomLevel).toEqual('month');
      expect(result.current.canZoomIn).toEqual(true);
    });

    // Decisions: [UZL-14]
    it('canZoomOut is true when zoom level is \'month\' (not at coarsest)', () => {
      const { result } = renderHook(() => useZoomLevel());

      expect(result.current.zoomLevel).toEqual('month');
      expect(result.current.canZoomOut).toEqual(true);
    });

    // Decisions: [UZL-13]
    it('canZoomIn is true at \'year\' (can zoom finer from coarsest)', () => {
      const { result } = renderHook(() => useZoomLevel('year'));

      expect(result.current.zoomLevel).toEqual('year');
      expect(result.current.canZoomIn).toEqual(true);
    });

    // Decisions: [UZL-14]
    it('canZoomOut is true at \'day\' (can zoom coarser from finest)', () => {
      const { result } = renderHook(() => useZoomLevel('day'));

      expect(result.current.zoomLevel).toEqual('day');
      expect(result.current.canZoomOut).toEqual(true);
    });

    describe('edge cases', () => {

      // Decisions: [UZL-13, UZL-10]
      it('canZoomIn is false when zoom level is \'day\' (at finest)', () => {
        const { result } = renderHook(() => useZoomLevel('day'));

        expect(result.current.zoomLevel).toEqual('day');
        expect(result.current.canZoomIn).toEqual(false);
      });

      // Decisions: [UZL-14, UZL-12]
      it('canZoomOut is false when zoom level is \'year\' (at coarsest)', () => {
        const { result } = renderHook(() => useZoomLevel('year'));

        expect(result.current.zoomLevel).toEqual('year');
        expect(result.current.canZoomOut).toEqual(false);
      });

    });

  });

  // --- STABLE REFERENCES (2 tests) ---

  describe('stable references', () => {

    // Decisions: [UZL-15, UZLI-04]
    it('setZoomLevel function reference is stable across re-renders', () => {
      const { result, rerender } = renderHook(() => useZoomLevel());

      const ref1 = result.current.setZoomLevel;
      rerender();
      const ref2 = result.current.setZoomLevel;

      expect(ref1).toBe(ref2);
      expect(result.current.zoomLevel).toEqual('month');
    });

    // Decisions: [UZL-15, UZLI-04]
    it('zoomIn and zoomOut function references are stable across re-renders', () => {
      const { result, rerender } = renderHook(() => useZoomLevel());

      const zoomInRef1 = result.current.zoomIn;
      const zoomOutRef1 = result.current.zoomOut;
      rerender();
      const zoomInRef2 = result.current.zoomIn;
      const zoomOutRef2 = result.current.zoomOut;

      expect(zoomInRef1).toBe(zoomInRef2);
      expect(zoomOutRef1).toBe(zoomOutRef2);
    });

  });

  // --- RETURN SHAPE (1 test) ---

  describe('return shape', () => {

    // Decisions: [UZL-07, UZL-09, UZL-11, UZL-13, UZL-14]
    it('Hook returns object with all six expected properties', () => {
      const { result } = renderHook(() => useZoomLevel());

      expect(result.current.zoomLevel).toEqual('month');
      expect(result.current.canZoomIn).toEqual(true);
      expect(result.current.canZoomOut).toEqual(true);
      expect(typeof result.current.setZoomLevel).toBe('function');
      expect(typeof result.current.zoomIn).toBe('function');
      expect(typeof result.current.zoomOut).toBe('function');
    });

  });

});
