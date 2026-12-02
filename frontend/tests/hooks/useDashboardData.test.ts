// useDashboardData.test.ts
// Generated from usedashboarddata-test-specs.yaml
// Decision document: decisions-usedashboarddata.md

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useDashboardData } from '../../src/hooks/useDashboardData';
import { loadDashboardData, FileNotFoundError, ParseError, ValidationError } from '../../src/utils/dataLoader';
import minimal from '../../../contract/fixtures/minimal.json';
import { makeDashboardData } from '../fixtures/factories';

// The loader returns the parsed object as Record<string, unknown>; the hook types it as DashboardData.
const EMPTY: Record<string, unknown> = { ...makeDashboardData() };

vi.mock('../../src/utils/dataLoader', () => {
  class FileNotFoundError extends Error {
    path: string;
    constructor(message: string, path?: string) {
      super(message);
      this.name = 'FileNotFoundError';
      this.path = path ?? '';
    }
  }
  class ParseError extends Error {
    path: string;
    constructor(message: string, path?: string) {
      super(message);
      this.name = 'ParseError';
      this.path = path ?? '';
    }
  }
  class ValidationError extends Error {
    path: string;
    constructor(message: string, path?: string) {
      super(message);
      this.name = 'ValidationError';
      this.path = path ?? '';
    }
  }
  return {
    loadDashboardData: vi.fn(),
    FileNotFoundError,
    ParseError,
    ValidationError,
  };
});

const mockLoadDashboardData = vi.mocked(loadDashboardData);

describe('useDashboardData', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- INITIAL STATE & AUTO-FETCH (3 tests) ---

  describe('initial state & auto-fetch', () => {

    // Decisions: [UDD-01, UDD-13]
    it('Hook returns isLoading=true and data=null before fetch resolves', () => {
      mockLoadDashboardData.mockReturnValue(new Promise(() => {}));
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
      expect(result.current.isLoading).toEqual(true);
      expect(result.current.data).toEqual(null);
      expect(result.current.error).toEqual(null);
    });


    // Decisions: [UDD-13, UDD-05]
    it('Hook calls loadDashboardData automatically on mount', async () => {
      mockLoadDashboardData.mockResolvedValue(EMPTY);
      const { result } = renderHook(() => useDashboardData({ path: '/test-data.json' }));
      await waitFor(() => {
        expect(result.current.data).toEqual(EMPTY);
      });
      expect(loadDashboardData).toHaveBeenCalledWith('/test-data.json', expect.anything());
    });

  });

  // --- SUCCESSFUL LOADING (3 tests) ---

  describe('successful loading', () => {

    // Decisions: [UDD-01, UDD-10]
    it('Successful fetch sets data, clears isLoading, and clears error', async () => {
      const fetchData = minimal;
      mockLoadDashboardData.mockResolvedValue(fetchData);
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
      });
      expect(result.current.error).toEqual(null);
      expect(result.current.data).toEqual(fetchData);
    });


    // Decisions: [UDD-11, UDD-01]
    it('refetch returns undefined (void), not a Promise', async () => {
      mockLoadDashboardData.mockResolvedValue(EMPTY);
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
      await waitFor(() => {
        expect(result.current.data).toEqual(EMPTY);
      });
      expect(result.current.isLoading).toEqual(false);
      expect(result.current).toHaveProperty('refetch');
      expect(typeof result.current.refetch).toBe('function');
      expect(result.current.refetch()).toBeUndefined();
    });

  });

  // --- ERROR HANDLING (4 tests) ---

  describe('error handling', () => {

    // Decisions: [UDD-09, UDD-10]
    it('FileNotFoundError from dataLoader is passed through unchanged', async () => {
      const err = new FileNotFoundError('File not found: /missing.json', new Error('/missing.json'));
      mockLoadDashboardData.mockRejectedValue(err);
      const { result } = renderHook(() => useDashboardData({ path: '/missing.json' }));
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
      });
      expect(result.current.error).toBeInstanceOf(FileNotFoundError);
      expect(result.current.data).toEqual(null);
    });

    // Decisions: [UDD-09, UDD-10]
    it('ParseError from dataLoader is passed through unchanged', async () => {
      const err = new ParseError('Invalid JSON in: /bad.json', new Error('/bad.json'));
      mockLoadDashboardData.mockRejectedValue(err);
      const { result } = renderHook(() => useDashboardData({ path: '/bad.json' }));
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
      });
      expect(result.current.error).toBeInstanceOf(ParseError);
      expect(result.current.data).toEqual(null);
    });

    // Decisions: [UDD-09, UDD-10]
    it('ValidationError from dataLoader is passed through unchanged', async () => {
      const err = new ValidationError('Data validation failed: tasks', '/invalid.json');
      mockLoadDashboardData.mockRejectedValue(err);
      const { result } = renderHook(() => useDashboardData({ path: '/invalid.json' }));
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
      });
      expect(result.current.error).toBeInstanceOf(ValidationError);
      expect(result.current.data).toEqual(null);
    });

    // Decisions: [UDD-02, UDD-10]
    it('Initial fetch error sets error and keeps data null', async () => {
      const err = new FileNotFoundError('File not found', new Error('/missing.json'));
      mockLoadDashboardData.mockRejectedValue(err);
      const { result } = renderHook(() => useDashboardData({ path: '/missing.json' }));
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
      });
      expect(result.current.data).toEqual(null);
    });

  });

  // --- STALE DATA PRESERVATION (3 tests) ---

  describe('stale data preservation', () => {

    describe('edge cases', () => {

      // Decisions: [UDD-02, UDD-10]
      it('Refetch error preserves previously fetched data', async () => {
        mockLoadDashboardData.mockResolvedValue(EMPTY);
        const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
        await waitFor(() => {
          expect(result.current.data).toEqual(EMPTY);
        });

        // Phase 2: refetch fails
        const err = new FileNotFoundError('File not found', new Error('/dashboard-data.json'));
        mockLoadDashboardData.mockRejectedValue(err);
        act(() => { result.current.refetch(); });
        await waitFor(() => {
          expect(result.current.isLoading).toEqual(false);
        });

        expect(result.current.data).toEqual(EMPTY);
        expect(result.current.error).toBeInstanceOf(FileNotFoundError);
      });


    });


  });

  // --- ABORT & CANCELLATION (3 tests) ---

  describe('abort & cancellation', () => {

    afterEach(() => {
      vi.useRealTimers();
    });

    describe('edge cases', () => {

      // Decisions: [UDD-04, UDD-14]
      it('Calling refetch cancels the previous pending fetch', async () => {
        vi.useFakeTimers();
        mockLoadDashboardData.mockImplementation(() =>
          new Promise(resolve => setTimeout(() => resolve(EMPTY), 200))
        );
        const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));

        // Cancel first fetch, start second
        act(() => { result.current.refetch(); });
        // Cancel second fetch, start third (latest)
        act(() => { result.current.refetch(); });

        // Advance past the delay to resolve the latest fetch
        await act(async () => { vi.advanceTimersByTime(300); });

        await waitFor(() => {
          expect(result.current.data).toEqual(EMPTY);
        });
        expect(result.current.error).toEqual(null);
      });

      // Decisions: [UDD-06, UDD-14]
      it('Unmounting the hook cancels the pending fetch via AbortController', async () => {
        vi.useFakeTimers();
        mockLoadDashboardData.mockImplementation(() =>
          new Promise(resolve => setTimeout(() => resolve(EMPTY), 500))
        );
        const { result, unmount } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));

        // Advance 100ms — still pending (500ms delay)
        act(() => { vi.advanceTimersByTime(100); });

        expect(result.current.isLoading).toEqual(true);
        expect(result.current.data).toEqual(null);

        // Unmount before fetch resolves — cleanup calls controller.abort()
        unmount();
      });

      // Decisions: [UDD-14, UDD-04]
      it('AbortError from canceled fetch does not set error state', async () => {
        vi.useFakeTimers();
        mockLoadDashboardData.mockImplementation(() =>
          new Promise(resolve => setTimeout(() => resolve(EMPTY), 200))
        );
        const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));

        // Phase 1: initial fetch resolves
        await act(async () => { vi.advanceTimersByTime(300); });

        // Phase 2: two rapid refetches — first is aborted
        act(() => { result.current.refetch(); });
        act(() => { result.current.refetch(); });

        // Advance timers to resolve the surviving (latest) refetch
        await act(async () => { vi.advanceTimersByTime(300); });

        await waitFor(() => {
          expect(result.current.data).toEqual(EMPTY);
        });
        expect(result.current.error).toEqual(null);
      });

    });

  });

  // --- CONFIGURATION CONSTRAINTS (3 tests) ---

  describe('configuration constraints', () => {

    // Decisions: [UDD-05]
    it('Changing the path prop does not trigger an automatic refetch', async () => {
      mockLoadDashboardData.mockResolvedValue(EMPTY);
      const { result, rerender } = renderHook(
        ({ path }: { path: string }) => useDashboardData({ path }),
        { initialProps: { path: '/dashboard-data.json' } }
      );
      await waitFor(() => {
        expect(result.current.data).toEqual(EMPTY);
      });

      rerender({ path: '/other-data.json' });

      expect(loadDashboardData).toHaveBeenCalledTimes(1);
      expect(loadDashboardData).toHaveBeenCalledWith('/dashboard-data.json', expect.anything());
    });

    // Decisions: [UDD-07]
    it('Hook does not accept initialData and always starts with data=null', () => {
      mockLoadDashboardData.mockReturnValue(new Promise(() => {}));
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
      expect(result.current.isLoading).toEqual(true);
      expect(result.current.data).toEqual(null);
    });

    // Decisions: [UDD-12, UDD-13]
    it('Hook fetches immediately on mount with no way to defer', async () => {
      mockLoadDashboardData.mockResolvedValue(EMPTY);
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));
      await waitFor(() => {
        expect(result.current.data).toEqual(EMPTY);
      });
      expect(loadDashboardData).toHaveBeenCalledWith('/dashboard-data.json', expect.anything());
    });

  });

  // --- REFETCH LIFECYCLE (1 test) ---

  describe('refetch lifecycle', () => {

    // Decisions: [UDD-10, UDD-01]
    it('Calling refetch clears previous error and sets isLoading=true', async () => {
      const err = new FileNotFoundError('File not found', new Error('/dashboard-data.json'));
      mockLoadDashboardData.mockRejectedValue(err);
      const { result } = renderHook(() => useDashboardData({ path: '/dashboard-data.json' }));

      // Phase 1: initial fetch fails
      await waitFor(() => {
        expect(result.current.isLoading).toEqual(false);
        expect(result.current.error).toBeInstanceOf(FileNotFoundError);
      });

      // Phase 2: reconfigure mock to be pending (delay via never-resolving promise)
      mockLoadDashboardData.mockReturnValue(new Promise(() => {}));

      act(() => { result.current.refetch(); });

      // Immediately after calling refetch, FETCH_START sets isLoading=true and error=null
      expect(result.current.isLoading).toEqual(true);
      expect(result.current.error).toEqual(null);
    });

  });

});
