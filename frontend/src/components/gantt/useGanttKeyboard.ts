import { useCallback, useState } from 'react';

export interface UseGanttKeyboardArgs {
  visibleTasks: Array<{
    id: string;
    parent: string | null;
  }>;
  selectedTaskSlug: string | null;
  selectTask: (slug: string | null) => void;
  toggleTaskExpanded: (slug: string) => void;
  handleZoomIn: () => void;
  handleZoomOut: () => void;
  /** Whether a task has children; defaults to having a visible child, which misses a collapsed one. */
  isSummary?: (slug: string) => boolean;
}

export default function useGanttKeyboard(args: UseGanttKeyboardArgs) {
  const {
    visibleTasks,
    selectedTaskSlug,
    selectTask,
    toggleTaskExpanded,
    handleZoomIn,
    handleZoomOut,
    isSummary: isSummaryArg,
  } = args;

  const [isDragging] = useState(false);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      if (e.shiftKey && e.key !== 'Tab' && e.key !== '+') return;

      const key = e.key;

      switch (key) {
        case 'ArrowDown': {
          if (visibleTasks.length === 0) return;
          if (selectedTaskSlug === null) {
            selectTask(visibleTasks[0]!.id);
            return;
          }
          const idx = visibleTasks.findIndex(t => t.id === selectedTaskSlug);
          if (idx === -1) return;
          if (idx < visibleTasks.length - 1) {
            selectTask(visibleTasks[idx + 1]!.id);
          }
          return;
        }

        case 'ArrowUp': {
          const idx = visibleTasks.findIndex(t => t.id === selectedTaskSlug);
          if (idx <= 0) return;
          selectTask(visibleTasks[idx - 1]!.id);
          return;
        }

        case 'Tab': {
          const idx = visibleTasks.findIndex(t => t.id === selectedTaskSlug);
          if (idx === -1) return;
          if (e.shiftKey) {
            if (idx > 0) {
              selectTask(visibleTasks[idx - 1]!.id);
            }
          } else if (idx < visibleTasks.length - 1) {
            selectTask(visibleTasks[idx + 1]!.id);
          }
          return;
        }

        case 'Home': {
          if (visibleTasks.length === 0) return;
          selectTask(visibleTasks[0]!.id);
          return;
        }

        case 'End': {
          if (visibleTasks.length === 0) return;
          selectTask(visibleTasks[visibleTasks.length - 1]!.id);
          return;
        }

        case 'Enter': {
          if (selectedTaskSlug === null) return;
          selectTask(selectedTaskSlug);
          return;
        }

        case ' ': {
          if (selectedTaskSlug !== null) {
            selectTask(null);
          } else if (visibleTasks.length > 0) {
            selectTask(visibleTasks[0]!.id);
          }
          return;
        }

        case 'Escape': {
          if (selectedTaskSlug === null) return;
          selectTask(null);
          return;
        }

        case '+': {
          handleZoomIn();
          return;
        }

        case '-': {
          handleZoomOut();
          return;
        }

        case 'ArrowRight':
        case 'ArrowLeft': {
          if (selectedTaskSlug === null) return;
          const isSummary = isSummaryArg
            ? isSummaryArg(selectedTaskSlug)
            : visibleTasks.some(t => t.parent === selectedTaskSlug);
          if (isSummary) {
            toggleTaskExpanded(selectedTaskSlug!);
          }
          return;
        }

        default:
          return;
      }
    },
    [visibleTasks, selectedTaskSlug, selectTask, toggleTaskExpanded, handleZoomIn, handleZoomOut, isSummaryArg],
  );

  return { handleKeyDown, handleKeyUp: handleKeyDown, isDragging };
}
