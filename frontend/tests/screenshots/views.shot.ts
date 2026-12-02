import { test, expect } from '@playwright/test';
import { waitForDashboard } from '../e2e/helpers';

// One picture of each view, in the order the dashboard's tabs list them, for manual/views.md. The viewport is
// small, so a picture shows near its real size in the manual: as wide as the manual's content area
// (sphinx_rtd_theme's 800px, its text column 696px of it, measured in the built page), which keeps the views
// in their full-width layout, above the narrow-screen one they take at 768px and below. It is drawn at device
// scale 2, so its details stay crisp.
const VIEWS = ['projects', 'today', 'calendar', 'gantt', 'tasks'] as const;
const VIEWPORT = { width: 800, height: 600 };
// The task whose detail the Tasks picture opens, as a reader would by clicking its card: the showcase's task that
// shows the most a task carries, its typeset title, purpose, done-when, the goal it serves, progress, what holds it
// up, its dates, and a task before and after it.
const OPEN_TASK = '60gbxx8e';

// The zone and the language are the plan's own, and the browser's clock is pinned to the data file's data date,
// the views' today, so every run draws the same pictures.
test.use({
  viewport: VIEWPORT,
  deviceScaleFactor: 2,
  timezoneId: 'America/New_York',
  locale: 'en-US',
});

for (const view of VIEWS) {
  test(view, async ({ page, request }) => {
    const { dataDate, tasks } = (await (await request.get('/dashboard-data.json')).json()) as {
      dataDate: string;
      tasks: { id: string; parent: string | null }[];
    };
    await page.clock.setFixedTime(new Date(dataDate));
    await waitForDashboard(page);
    await page.click(`button[data-tab="${view}"]`);
    await expect(page.locator(`#tab-${view}`)).toBeVisible();
    if (view === 'tasks') {
      // Its groups open first, outermost first, as a reader opens them, each by its chevron.
      const parentOf = new Map(tasks.map((task) => [task.id, task.parent]));
      const groups: string[] = [];
      for (let id = parentOf.get(OPEN_TASK); id && parentOf.has(id); id = parentOf.get(id)) groups.unshift(id);
      for (const group of groups) await page.locator(`[data-testid="chevron-${group}"]`).click();
      await page.locator(`[data-testid="task-card-${OPEN_TASK}"]`).click();
      await expect(page.locator('[data-testid="task-detail"] [data-testid="task-id"]')).toHaveText(OPEN_TASK);
      // The picture grows taller by what the detail holds below the fold, so its dates, what holds it up and its
      // dependencies show whole; its width, and so its size in the manual, stays the others'.
      const below = await page.locator('[data-testid="task-detail-pane"]').evaluate((pane) => pane.scrollHeight - pane.clientHeight);
      await page.setViewportSize({ ...VIEWPORT, height: VIEWPORT.height + below });
    }
    await page.evaluate(() => document.fonts.ready);
    // The pointer rests off the views, so no hover card or tooltip joins a picture.
    await page.mouse.move(0, 0);
    await expect(page).toHaveScreenshot(`${view}.png`);
  });
}
