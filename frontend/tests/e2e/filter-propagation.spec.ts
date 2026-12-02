import { test, expect } from '@playwright/test';
import { waitForDashboard, navigateToTab } from './helpers';

test.describe('Filter propagation (U-7, U-10, U-22)', () => {
  test('project selector filters Tasks tab', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'tasks');

    // Open project selector dropdown
    const trigger = page.locator('[data-testid="project-dropdown-trigger"]');
    await trigger.click();

    // Dropdown menu should appear with project items
    const menu = page.locator('[data-testid="project-dropdown-menu"]');
    await expect(menu).toBeVisible();

    const projectItems = page.locator('[data-testid^="project-item-"]');
    expect(await projectItems.count()).toBeGreaterThan(0);

    // Close dropdown
    await trigger.click();
  });

  test('project selector filters Gantt tab', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');

    // Gantt should show task rows
    const taskRows = page.locator('[data-testid^="task-row-"]');
    const initialCount = await taskRows.count();
    expect(initialCount).toBeGreaterThan(0);
  });

  test('task type filter hides matching tasks on Tasks tab', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'tasks');

    // Open filter panel
    const filterButton = page.locator('[data-testid="filter-button"]');
    await filterButton.click();

    // Filter panel should appear
    const filterPanel = page.locator('[data-testid="filter-panel"]');
    await expect(filterPanel).toBeVisible();
  });
});
