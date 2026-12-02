import { test, expect, type Page } from '@playwright/test';
import { TODAY_BUTTON_TEST_ID } from '../../src/components/SharedFilterToolbar';
import { waitForDashboard, navigateToTab } from './helpers';
import minimal from '../../../contract/fixtures/minimal.json';
import type { DashboardData } from '../../src/context/DashboardContext';

// t4sk0008: the Gantt opens on today, and a Today button beside the toolbar's date picker, in view
// however the chart scrolls, brings it back in one click. The data is the contract fixture (data date Monday 16
// November 2026, New York) with one more task in progress since Monday 14 September: live work, so the
// timeline begins in September and the chart has months to scroll back over, as a real plan does.
const TODAY = '2026-11-16';
const EARLY_START = '2026-09-14T13:00:00Z';
const ZOOMS = ['Year', 'Quarter', 'Month', 'Week', 'Day'] as const;

/** Serves the fixture with a copy of its in-progress task, renamed, at the top level, started in September. */
async function serveWithEarlyWork(page: Page): Promise<void> {
  const data = structuredClone(minimal) as DashboardData;
  const running = data.tasks.find(t => t.status === 'in_progress' && t.kind === 'task')!;
  data.tasks.push({ ...running, id: 'e0rly0wk', parent: null, title: 'Long-running survey', start: EARLY_START, dependencies: [] });
  await page.route('**/dashboard-data.json', route => route.fulfill({ json: data }));
}

/** Where the today marker sits, in px from the task column's edge, and the chart area's visible width. */
async function todayInArea(page: Page) {
  return page.evaluate(() => {
    const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
    const marker = document.querySelector<HTMLElement>('[data-testid="today-marker"]')!;
    return { x: marker.getBoundingClientRect().left - area.getBoundingClientRect().left, width: area.clientWidth };
  });
}

async function todayInView(page: Page): Promise<boolean> {
  const { x, width } = await todayInArea(page);
  return x >= 0 && x <= width;
}

async function openGantt(page: Page, width: number, height: number): Promise<void> {
  await page.setViewportSize({ width, height });
  await serveWithEarlyWork(page);
  await waitForDashboard(page);
  await navigateToTab(page, 'gantt');
}

test.describe('The Gantt on today (t4sk0008)', () => {
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the Gantt opens with today in view, at each zoom: ${width} px`, async ({ page }) => {
      await openGantt(page, width, height);
      // The timeline reaches back to September: there is somewhere else the chart could open.
      expect(await page.evaluate(() => {
        const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
        return area.scrollWidth - area.clientWidth;
      })).toBeGreaterThan(0);
      await expect.poll(() => todayInView(page), { message: 'opened: today marker in view' }).toBe(true);
      for (const zoom of ZOOMS) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.configure({ soft: true }).poll(() => todayInView(page), { message: `${zoom}: today marker in view` }).toBe(true);
      }
    });
  }

  test('the Today button sits beside the date picker and stays in view as the chart scrolls', async ({ page }) => {
    await openGantt(page, 1280, 420);
    // Every row open, so the chart scrolls down as well as back.
    await page.locator('[data-testid="filter-button"]').click();
    await page.locator('[data-testid="hierarchy-depth-All"]').click();
    await page.locator('[data-testid="filter-button"]').click();
    const button = page.locator(`[data-testid="${TODAY_BUTTON_TEST_ID}"]`);
    await expect(button).toBeVisible();
    const place = async () => page.evaluate((id) => {
      const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
      const b = document.querySelector<HTMLElement>(`[data-testid="${id}"]`)!.getBoundingClientRect();
      const next = document.querySelector<HTMLElement>('[data-testid="time-nav-next"]')!.getBoundingClientRect();
      return {
        left: b.left, top: b.top, middle: b.top + b.height / 2, nextRight: next.right, nextMiddle: next.top + next.height / 2,
        scrollsDown: area.scrollHeight > area.clientHeight, scrollsBack: area.scrollWidth > area.clientWidth,
      };
    }, TODAY_BUTTON_TEST_ID);
    const before = await place();
    expect(before.scrollsDown && before.scrollsBack, 'the chart scrolls both ways').toBe(true);
    // Beside the picker: just right of its step forward, on the same line.
    expect(before.left).toBeGreaterThanOrEqual(before.nextRight);
    expect(before.left - before.nextRight).toBeLessThan(8);
    expect(Math.abs(before.middle - before.nextMiddle)).toBeLessThan(2);
    await page.evaluate(() => {
      const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
      area.scrollLeft = 0;
      area.scrollTop = area.scrollHeight;
    });
    await page.evaluate(() => new Promise(requestAnimationFrame));
    const after = await place();
    expect({ left: after.left, top: after.top }, 'scrolled back and down, the button stays put').toEqual({ left: before.left, top: before.top });
    await expect(button).toBeInViewport();
  });

  for (const zoom of ZOOMS) {
    test(`one click on Today brings today back into view, scrolled away or stepped away: ${zoom}`, async ({ page }) => {
      await openGantt(page, 1280, 800);
      await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
      await expect.poll(() => todayInView(page)).toBe(true);
      const button = page.locator(`[data-testid="${TODAY_BUTTON_TEST_ID}"]`);

      // Scrolled back to the timeline's start, months before today. At Year, September and today share
      // 2026, the one period the timeline holds, so there is nowhere to scroll today away to.
      if (zoom !== 'Year') {
        await page.evaluate(() => { document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!.scrollLeft = 0; });
        expect(await todayInView(page), 'scrolled to the start: today out of view').toBe(false);
        await button.click();
        await expect.poll(() => todayInView(page), { message: 'after Today: today marker in view' }).toBe(true);
      }

      // Stepped two periods ahead with the date picker: Today brings both the chart and the picker back.
      await page.locator('[data-testid="time-nav-next"]').click();
      await page.locator('[data-testid="time-nav-next"]').click();
      await expect.poll(() => todayInView(page)).toBe(false);
      await button.click();
      await expect.poll(() => todayInView(page), { message: 'after Today from a step: today marker in view' }).toBe(true);
      await expect(page.locator('[data-testid="time-display"]')).toHaveText(TODAY);
    });
  }
});
