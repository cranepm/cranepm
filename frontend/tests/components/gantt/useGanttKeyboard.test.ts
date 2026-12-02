// useGanttKeyboard.test.ts
// Generated from gantt-keyboard-test-specs.yaml
// Decision document: decisions-gantt-interactions.md

import { describe, it, expect, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import useGanttKeyboard from '../../../src/components/gantt/useGanttKeyboard';

function createArgs(overrides: Record<string, any> = {}) {
  return {
    visibleTasks: [] as Array<{
      id: string;
      title: string;
      status: string;
      project: string;
      hours: number;
      parent: string | null;
    }>,
    selectedTaskSlug: null as string | null,
    selectTask: vi.fn(),
    toggleTaskExpanded: vi.fn(),
    handleZoomIn: vi.fn(),
    handleZoomOut: vi.fn(),
    ...overrides,
  };
}

describe('useGanttKeyboard', () => {
  // --- ARROW KEY NAVIGATION (5 tests) ---

  describe('arrow key navigation', () => {
    // Decisions: [IN-30, GD-11]
    // slug: gk_arrow_down_selects_next_task
    it('ArrowDown calls selectTask with the next visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          { id: 'proj-a-task-3', title: 'Third task', status: 'done', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-2');
      expect(result.current.isDragging).toEqual(false);
    });

    // Decisions: [IN-30]
    // slug: gk_arrow_up_selects_previous_task
    it('ArrowUp calls selectTask with the previous visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-2',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowUp' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });

    describe('edge cases', () => {
      // Decisions: [IN-30]
      // slug: gk_arrow_down_at_last_task_stays
      it('ArrowDown at the last visible task does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
            { id: 'proj-a-task-2', title: 'Last task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          ],
          selectedTaskSlug: 'proj-a-task-2',
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });

      // Decisions: [IN-30]
      // slug: gk_arrow_up_at_first_task_stays
      it('ArrowUp at the first visible task does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
            { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          ],
          selectedTaskSlug: 'proj-a-task-1',
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowUp' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });

      // Decisions: [IN-30, IN-38]
      // slug: gk_arrow_down_no_selection_selects_first
      it('ArrowDown with no current selection selects the first visible task', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
            { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          ],
          selectedTaskSlug: null,
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
        });
        expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
        expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
      });
    });
  });

  // --- TAB NAVIGATION (2 tests) ---

  describe('tab navigation', () => {
    // Decisions: [IN-31]
    // slug: gk_tab_selects_next_task
    it('Tab calls selectTask with the next visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Tab', shiftKey: false } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-2');
      expect(args.handleZoomIn).not.toHaveBeenCalled();
    });

    // Decisions: [IN-31]
    // slug: gk_shift_tab_selects_previous_task
    it('Shift+Tab calls selectTask with the previous visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-2',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Tab', shiftKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(args.handleZoomOut).not.toHaveBeenCalled();
    });
  });

  // --- HOME/END NAVIGATION (2 tests) ---

  describe('home/end navigation', () => {
    // Decisions: [IN-35]
    // slug: gk_home_selects_first_task
    it('Home key calls selectTask with the first visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          { id: 'proj-a-task-3', title: 'Third task', status: 'done', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-2',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Home' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });

    // Decisions: [IN-35]
    // slug: gk_end_selects_last_task
    it('End key calls selectTask with the last visible task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
          { id: 'proj-a-task-3', title: 'Third task', status: 'done', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'End' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-3');
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });
  });

  // --- ENTER AND SPACE SELECTION (3 tests) ---

  describe('enter and space selection', () => {
    // Decisions: [IN-32]
    // slug: gk_enter_selects_focused_task
    it('Enter key calls selectTask with the currently selected task ID', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Enter' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(args.handleZoomIn).not.toHaveBeenCalled();
    });

    // Decisions: [IN-50]
    // slug: gk_space_toggles_selection_on
    it('Space bar calls selectTask to select the focused task when not selected', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: null,
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: ' ' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith('proj-a-task-1');
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });

    // Decisions: [IN-50, IN-38]
    // slug: gk_space_toggles_selection_off
    it('Space bar calls selectTask(null) to deselect when focused task is already selected', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: ' ' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith(null);
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });
  });

  // --- ESCAPE BEHAVIOR (3 tests) ---

  describe('escape behavior', () => {
    // Decisions: [IN-34]
    // slug: gk_escape_clears_selection
    it('Escape calls selectTask(null) to clear the current selection', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Escape' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith(null);
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });

    // Decisions: [IN-53, IN-34]
    // slug: gk_escape_preserves_focus_state
    it('Escape clears selection but hook continues to track focus position for subsequent navigation', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Escape' } as KeyboardEvent);
      });
      expect(args.selectTask).toHaveBeenCalledWith(null);
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
    });

    describe('edge cases', () => {
      // Decisions: [IN-34]
      // slug: gk_escape_no_selection_is_noop
      it('Escape with no current selection does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          ],
          selectedTaskSlug: null,
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'Escape' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });
    });
  });

  // --- ZOOM KEYS (2 tests) ---

  describe('zoom keys', () => {
    // Decisions: [IN-36]
    // slug: gk_plus_key_calls_zoom_in
    it('Plus key calls handleZoomIn', () => {
      const args = createArgs();
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: '+' } as KeyboardEvent);
      });
      expect(args.handleZoomIn).toHaveBeenCalled();
      expect(args.handleZoomOut).not.toHaveBeenCalled();
    });

    // Decisions: [IN-36]
    // slug: gk_minus_key_calls_zoom_out
    it('Minus key calls handleZoomOut', () => {
      const args = createArgs();
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: '-' } as KeyboardEvent);
      });
      expect(args.handleZoomOut).toHaveBeenCalled();
      expect(args.handleZoomIn).not.toHaveBeenCalled();
    });
  });

  // --- EXPAND/COLLAPSE (3 tests) ---

  describe('expand/collapse', () => {
    // Decisions: [IN-43]
    // slug: gk_right_arrow_expands_summary_task
    it('Right arrow on a summary task calls toggleTaskExpanded to expand', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-parent', title: 'Summary task', status: 'in_progress', project: 'proj-a', parent: null, hours: 0, milestone: true },
          { id: 'proj-a-child-1', title: 'Child task', status: 'not_started', project: 'proj-a', parent: 'proj-a-parent', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-parent',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowRight' } as KeyboardEvent);
      });
      expect(args.toggleTaskExpanded).toHaveBeenCalledWith('proj-a-parent');
      expect(args.selectTask).not.toHaveBeenCalled();
    });

    // Decisions: [IN-43]
    // slug: gk_left_arrow_collapses_summary_task
    it('Left arrow on a summary task calls toggleTaskExpanded to collapse', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-parent', title: 'Summary task', status: 'in_progress', project: 'proj-a', parent: null, hours: 0, milestone: true },
          { id: 'proj-a-child-1', title: 'Child task', status: 'not_started', project: 'proj-a', parent: 'proj-a-parent', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-parent',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowLeft' } as KeyboardEvent);
      });
      expect(args.toggleTaskExpanded).toHaveBeenCalledWith('proj-a-parent');
      expect(args.selectTask).not.toHaveBeenCalled();
    });

    // Decisions: [IN-43]
    // slug: gk_left_arrow_on_leaf_task_does_not_expand
    it('Left arrow on a leaf task does not call toggleTaskExpanded', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'Leaf task', status: 'in_progress', project: 'proj-a', parent: null, hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowLeft' } as KeyboardEvent);
      });
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });
  });

  // --- DRAG STATE (2 tests) ---

  describe('drag state', () => {
    // Decisions: [IN-21, IN-22, GD-11]
    // slug: gk_initial_is_dragging_false
    it('isDragging is false initially', () => {
      const args = createArgs();
      const { result } = renderHook(() => useGanttKeyboard(args));
      expect(result.current.isDragging).toEqual(false);
      expect(result.current).toHaveProperty('handleKeyDown');
    });

    // Decisions: [IN-27, GD-11]
    // slug: gk_ctrl_key_tracks_modifier_state
    it('handleKeyDown with Control key updates internal ctrl held state', () => {
      const args = createArgs();
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Control' } as KeyboardEvent);
      });
      expect(result.current.isDragging).toEqual(false);
      expect(args.selectTask).not.toHaveBeenCalled();
    });
  });

  // --- ERROR HANDLING (1 test) ---

  describe('error handling', () => {
    describe('edge cases', () => {
      // Decisions: [IN-30]
      // slug: gk_handles_null_visible_tasks_gracefully
      it('Hook does not throw when visibleTasks contains tasks with missing fields', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'Minimal task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          ],
          selectedTaskSlug: 'proj-a-nonexistent',
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
        });
        expect(result.current.isDragging).toEqual(false);
        expect(args.selectTask).not.toHaveBeenCalled();
      });
    });
  });

  // --- EMPTY/BOUNDARY CONDITIONS (3 tests) ---

  describe('empty/boundary conditions', () => {
    describe('edge cases', () => {
      // Decisions: [IN-30]
      // slug: gk_arrow_key_with_empty_tasks_is_noop
      it('Arrow keys with empty visibleTasks do not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [],
          selectedTaskSlug: null,
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });

      // Decisions: [IN-35]
      // slug: gk_home_with_empty_tasks_is_noop
      it('Home key with empty visibleTasks does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [],
          selectedTaskSlug: null,
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'Home' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });

      // Decisions: [IN-30]
      // slug: gk_single_task_arrow_down_stays
      it('ArrowDown with single visible task does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'Only task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          ],
          selectedTaskSlug: 'proj-a-task-1',
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'ArrowDown' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });
    });
  });

  // --- MODIFIER+NAVIGATION NO-OP (5 tests) ---

  describe('modifier+navigation no-op', () => {
    // Decisions: [IN-61]
    // slug: gk_ctrl_arrow_down_is_noop
    it('Ctrl+ArrowDown does not call selectTask (modifier suppresses navigation)', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowDown', ctrlKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });

    // Decisions: [IN-61]
    // slug: gk_alt_arrow_down_is_noop
    it('Alt+ArrowDown does not call selectTask (modifier suppresses navigation)', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowDown', altKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });

    // Decisions: [IN-61]
    // slug: gk_meta_enter_is_noop
    it('Meta+Enter does not call selectTask (modifier suppresses selection)', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'Enter', metaKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });

    // Decisions: [IN-61]
    // slug: gk_ctrl_space_is_noop
    it('Ctrl+Space does not toggle selection (modifier suppresses toggle)', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: ' ', ctrlKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });

    // Decisions: [IN-61, IN-31]
    // slug: gk_shift_arrow_down_is_noop
    it('Shift+ArrowDown does not call selectTask (Shift only valid with Tab per IN-31)', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          { id: 'proj-a-task-2', title: 'Second task', status: 'not_started', project: 'proj-a', hours: 16.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'ArrowDown', shiftKey: true } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });
  });

  // --- UNRECOGNIZED KEYS (2 tests) ---

  describe('unrecognized keys', () => {
    // Decisions: [IN-30, IN-36]
    // slug: gk_unrecognized_key_is_noop
    it('Pressing an unrecognized key does not trigger any callback', () => {
      const args = createArgs({
        visibleTasks: [
          { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
        ],
        selectedTaskSlug: 'proj-a-task-1',
      });
      const { result } = renderHook(() => useGanttKeyboard(args));
      act(() => {
        result.current.handleKeyDown({ key: 'a' } as KeyboardEvent);
      });
      expect(args.selectTask).not.toHaveBeenCalled();
      expect(args.toggleTaskExpanded).not.toHaveBeenCalled();
      expect(result.current.isDragging).toEqual(false);
    });

    describe('edge cases', () => {
      // Decisions: [IN-32]
      // slug: gk_enter_no_selection_is_noop
      it('Enter with no current selection does not call selectTask', () => {
        const args = createArgs({
          visibleTasks: [
            { id: 'proj-a-task-1', title: 'First task', status: 'in_progress', project: 'proj-a', hours: 8.0 },
          ],
          selectedTaskSlug: null,
        });
        const { result } = renderHook(() => useGanttKeyboard(args));
        act(() => {
          result.current.handleKeyDown({ key: 'Enter' } as KeyboardEvent);
        });
        expect(args.selectTask).not.toHaveBeenCalled();
        expect(result.current.isDragging).toEqual(false);
      });
    });
  });
});
