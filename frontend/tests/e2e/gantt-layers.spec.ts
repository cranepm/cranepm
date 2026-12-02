import { test, expect, type Page } from '@playwright/test';
import { waitForDashboard, navigateToTab } from './helpers';
import { DATE_HEADER_HEIGHT } from '../../src/components/gantt/sections';

// t4sk0003: scrolled down, an arrow passes beneath the date header and beneath each pinned project
// row, as the bars do, and stays drawn above an unpinned project row it crosses. The fixture's work
// project holds the paper and the talk; with both open, the rows run: work 0, paper 1, Analysis 2,
// ..., Write draft 6, talk 8, ..., Make slides 10. Scrolled so Analysis's centre lies under the
// header, the work and paper rows are pinned, the arrow from Analysis to Archive analysis data runs
// down under the header and both pinned rows, and the arrow from Write draft to Make slides crosses
// the talk's row, which is still in its place. Year and Quarter draw no arrows (ArrowLayer).

/**
 * What is on top at points along an arrow's path inside a band, the header or a row, with the
 * chart area scrolled across so the first of those points lies 40 px inside its left edge.
 */
async function topAlong(page: Page, arrowId: string, band: { kind: 'header' } | { kind: 'row'; id: string }) {
  return page.evaluate(([id, b]) => {
    const g = document.querySelector<SVGGElement>(`g[data-testid="arrow-${id}"]`);
    if (!g) throw new Error(`no arrow ${id}`);
    const areaEl = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
    const bandEl = b.kind === 'header'
      ? document.querySelector<HTMLElement>('[data-testid="gantt-timeline-header"]')!
      : document.querySelector<HTMLElement>(`[data-testid="task-row-${b.id}"]`)!;
    /** The path's points, 1 px apart, inside the band clear of its edges and below the area's top. */
    const inBand = () => {
      const area = areaEl.getBoundingClientRect();
      const rect = bandEl.getBoundingClientRect();
      return [...g.querySelectorAll('path')].flatMap(path => {
        const ctm = path.getScreenCTM()!;
        return Array.from({ length: Math.floor(path.getTotalLength()) + 1 }, (_, s) => path.getPointAtLength(s).matrixTransform(ctm))
          .filter(p => p.y > rect.top + 2 && p.y < rect.bottom - 2 && p.y > area.top);
      });
    };
    const first = inBand()[0];
    if (first) areaEl.scrollLeft += first.x - areaEl.getBoundingClientRect().left - 40;
    const area = areaEl.getBoundingClientRect();
    return inBand().filter(p => p.x > area.left && p.x < area.right).map(p => {
      const el = document.elementFromPoint(p.x, p.y);
      return el?.closest('[data-testid^="arrow-"]') ? 'arrow'
        : el?.closest('[data-testid="gantt-timeline-header"]') ? 'header'
        : el?.closest('[data-testid^="task-row-"]')?.getAttribute('data-testid') ?? el?.tagName ?? 'none';
    });
  }, [arrowId, band] as const);
}

for (const zoom of ['Month', 'Week', 'Day']) {
  test(`arrows pass under the date header and the pinned project rows, over an unpinned one: ${zoom} (t4sk0003)`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 560 });
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');
    await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
    await page.click('[data-testid="gantt-chevron-0ga8bnxh"]');
    await page.click('[data-testid="gantt-chevron-ta3jcmwy"]');
    await page.locator('[data-testid="task-row-yqkddq13"]').waitFor();
    const rowHeight = (await page.locator('[data-testid="task-row-hnc9x8q1"]').boundingBox())!.height;
    // Analysis (row 2) has its centre under the header, and the talk's row (8) is not yet pinned.
    await page.evaluate((top) => {
      document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!.scrollTop = top;
    }, 2.5 * rowHeight + DATE_HEADER_HEIGHT / 2);
    // Each pinned row has left its place at the top of its section.
    await expect.poll(() => page.evaluate(() => ['xbsm4k8p', '0ga8bnxh', 'ta3jcmwy'].map(id => {
      const row = document.querySelector(`[data-testid="task-row-${id}"]`)!.getBoundingClientRect().top;
      const section = document.querySelector(`[data-testid="gantt-section-chart-${id}"]`)!.getBoundingClientRect().top;
      return row - section > 1;
    }))).toEqual([true, true, false]);

    // Each band's points, and what is on top at each that is not the band's own element, polled so a
    // row's layer has followed the scroll.
    const covered = async (band: { kind: 'header' } | { kind: 'row'; id: string }) => {
      const own = band.kind === 'header' ? 'header' : `task-row-${band.id}`;
      const tops = await topAlong(page, 'hnc9x8q1->24z3375t', band);
      return { points: tops.length > 0, over: tops.filter(t => t !== own) };
    };
    await expect.poll(() => covered({ kind: 'header' }), { message: 'the header is on top of the arrow' })
      .toEqual({ points: true, over: [] });
    for (const id of ['xbsm4k8p', '0ga8bnxh']) {
      await expect.poll(() => covered({ kind: 'row', id }), { message: `the pinned row ${id} is on top of the arrow` })
        .toEqual({ points: true, over: [] });
    }
    const overTalk = await topAlong(page, 's45tvwmk->vzqq7f7r', { kind: 'row', id: 'ta3jcmwy' });
    expect(overTalk.filter(t => t === 'arrow').length, 'the arrow is on top of the unpinned talk row').toBeGreaterThan(0);
  });
}
