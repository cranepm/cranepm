// The dashboard data file, fetched on mount and on refetch. A fetch that a newer one supersedes,
// or that outlives the component, is aborted and its result dropped.

import { useReducer, useEffect, useCallback, useRef } from 'react';
import { loadDashboardData } from '../utils/dataLoader';
import type { DashboardData } from '../context/DashboardContext';

export interface UseDashboardDataOptions {
  path?: string;
}

export interface UseDashboardDataResult {
  isLoading: boolean;
  data: DashboardData | null;
  error: Error | null;
  refetch: () => void;
}

interface State {
  isLoading: boolean;
  data: DashboardData | null;
  error: Error | null;
}

type Action =
  | { type: 'FETCH_START' }
  | { type: 'FETCH_SUCCESS'; data: DashboardData }
  | { type: 'FETCH_ERROR'; error: Error };

const initialState: State = {
  isLoading: true,
  data: null,
  error: null,
};

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'FETCH_START':
      return { ...state, isLoading: true, error: null };
    case 'FETCH_SUCCESS':
      return {
        isLoading: false,
        data: action.data,
        error: null,
      };
    case 'FETCH_ERROR':
      return { ...state, isLoading: false, error: action.error };
  }
}

export function useDashboardData(options: UseDashboardDataOptions): UseDashboardDataResult {
  const [state, dispatch] = useReducer(reducer, initialState);
  const controllerRef = useRef<AbortController | null>(null);
  const pathRef = useRef(options.path);
  pathRef.current = options.path;

  const fetchData = useCallback(() => {
    controllerRef.current?.abort();

    const controller = new AbortController();
    controllerRef.current = controller;

    dispatch({ type: 'FETCH_START' });

    const path = pathRef.current!;

    const onSettled = (result: Record<string, unknown> | Error, isError: boolean) => {
      if (controller.signal.aborted) return;
      if (isError) {
        dispatch({ type: 'FETCH_ERROR', error: result as Error });
      } else {
        // loadDashboardData checks the contract's top level (closed, typed);
        // element shapes are the export's responsibility, checked by the
        // contract tests against contract/dashboard-data.schema.json.
        dispatch({ type: 'FETCH_SUCCESS', data: result as unknown as DashboardData });
      }
    };

    loadDashboardData(path, { signal: controller.signal }).then(
      (data) => onSettled(data, false),
      (error: Error) => onSettled(error, true),
    );
  }, []);

  // Fetches once on mount: a later change of `path` takes effect only on refetch.
  useEffect(() => {
    fetchData();
    return () => {
      controllerRef.current?.abort();
    };
  }, [fetchData]);

  const refetch = useCallback((): void => {
    fetchData();
  }, [fetchData]);

  return {
    isLoading: state.isLoading,
    data: state.data,
    error: state.error,
    refetch,
  };
}
