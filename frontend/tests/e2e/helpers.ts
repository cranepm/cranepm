import { type Page, expect } from '@playwright/test';

/** Wait for the dashboard to fully load (shell visible, data loaded). */
export async function waitForDashboard(page: Page): Promise<void> {
  await page.goto('/');
  await page.waitForSelector('[data-testid="dashboard-shell"]', { timeout: 10_000 });
  // Wait for at least one project card to confirm data loaded
  await page.waitForSelector('[data-testid^="project-card-"]', { timeout: 10_000 });
}

/** Click a tab and wait for its content panel to be visible. */
export async function navigateToTab(
  page: Page,
  tabId: 'projects' | 'gantt' | 'tasks',
): Promise<void> {
  await page.click(`button[data-tab="${tabId}"]`);
  await expect(page.locator(`#tab-${tabId}`)).toBeVisible();
}

/** Count visible elements matching a test ID prefix. */
export async function countByTestIdPrefix(
  page: Page,
  prefix: string,
): Promise<number> {
  return page.locator(`[data-testid^="${prefix}"]`).count();
}
