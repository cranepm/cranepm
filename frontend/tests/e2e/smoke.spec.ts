import { test, expect } from '@playwright/test';
import { DISPLAY_NAME } from '../../src/brand';
import { waitForDashboard, navigateToTab } from './helpers';

test.describe('Dashboard smoke tests', () => {
  test('dashboard loads with title and project cards', async ({ page }) => {
    await waitForDashboard(page);

    // Title visible
    await expect(page.locator('.dashboard-title')).toHaveText(DISPLAY_NAME);
    await expect(page).toHaveTitle(DISPLAY_NAME);

    // Project cards render on the default Projects tab
    const cards = page.locator('[data-testid^="project-card-"]');
    await expect(cards.first()).toBeVisible();
    expect(await cards.count()).toBeGreaterThan(0);
  });

  test('all three tabs render and switch correctly', async ({ page }) => {
    await waitForDashboard(page);

    // Projects tab is active by default
    const projectsPanel = page.locator('#tab-projects');
    await expect(projectsPanel).toBeVisible();

    // Switch to Gantt tab
    await navigateToTab(page, 'gantt');
    await expect(page.locator('#tab-gantt')).toBeVisible();
    await expect(projectsPanel).toBeHidden();

    // Switch to Tasks tab
    await navigateToTab(page, 'tasks');
    await expect(page.locator('#tab-tasks')).toBeVisible();
    await expect(page.locator('#tab-gantt')).toBeHidden();

    // Switch back to Projects
    await navigateToTab(page, 'projects');
    await expect(projectsPanel).toBeVisible();
  });

  test('SFT appears on all tabs including Projects (U-33)', async ({ page }) => {
    await waitForDashboard(page);

    const sft = page.locator('[data-testid="shared-filter-toolbar"]');

    // Projects tab: SFT visible (U-33 fix: SFT on all tabs)
    await expect(sft).toBeVisible();

    // Gantt tab: SFT visible
    await navigateToTab(page, 'gantt');
    await expect(sft).toBeVisible();

    // Tasks tab: SFT visible
    await navigateToTab(page, 'tasks');
    await expect(sft).toBeVisible();
  });
});
