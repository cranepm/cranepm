// R15: an arrow's last segment is horizontal and clears the arrowhead, so
// the vertical run turns before the head and the head never cuts across the tail.
import { describe, it, expect } from 'vitest';
import {
  computeRoute,
  ARROWHEAD,
  HEAD_GAP,
  MIN_EXIT,
  type TaskBounds,
  type Waypoint,
} from '../../../src/components/gantt/arrowRouting';

const ROW = 40;

function bar(id: string, row: number, left: number, right: number): TaskBounds {
  const top = row * ROW + 8;
  return { id, left, right, top, bottom: top + 24, centerY: row * ROW + ROW / 2 };
}

function route(source: TaskBounds, target: TaskBounds, others: TaskBounds[] = []): Waypoint[] {
  return computeRoute(
    { id: `${source.id}->${target.id}`, sourceSlug: source.id, targetSlug: target.id, isCritical: true, isCrossProject: false },
    source,
    target,
    [source, target, ...others],
  );
}

function lastSegment(w: Waypoint[]): { horizontal: boolean; length: number } {
  const a = w[w.length - 2]!;
  const b = w[w.length - 1]!;
  return { horizontal: a.y === b.y, length: b.x - a.x };
}

describe('R15: arrow tails meet the back of the arrowhead', () => {
  it('turns before the head when the target starts just past the L-shape clearance', () => {
    // 18 px between the source's end and the target's start: the old L-shape turned at
    // exit + 16, two pixels before the target, so the vertical met the head's side.
    const w = route(bar('a', 0, 20, 100), bar('b', 1, 118, 200));
    const last = lastSegment(w);
    expect(last.horizontal).toBe(true);
    expect(last.length).toBeGreaterThanOrEqual(ARROWHEAD + HEAD_GAP);
  });

  it('enters every target along a horizontal run at least the head plus its gap long', () => {
    for (let gap = -60; gap <= 80; gap += 1) {
      for (const targetRow of [1, 3]) {
        const others = targetRow === 3 ? [bar('m', 2, 400, 500)] : [];
        const w = route(bar('a', 0, 20, 100), bar('b', targetRow, 100 + gap, 100 + gap + 60), others);
        const last = lastSegment(w);
        expect(last.horizontal, `gap ${gap}, row ${targetRow}`).toBe(true);
        expect(last.length, `gap ${gap}, row ${targetRow}`).toBeGreaterThanOrEqual(ARROWHEAD + HEAD_GAP);
        expect(w[1]!.x - w[0]!.x, `exit stub, gap ${gap}`).toBeGreaterThanOrEqual(MIN_EXIT);
      }
    }
  });
});
