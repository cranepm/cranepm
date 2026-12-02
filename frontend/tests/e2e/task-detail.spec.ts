import { test, expect } from '@playwright/test';
import { waitForDashboard, navigateToTab } from './helpers';

// The Given/When/Then keywords' bold face (U-4) is checked by tests/components/TaskDetail.test.tsx,
// since no task in the contract fixture states its criteria in that form.
test.describe('TaskDetail', () => {
  test('a dependency id opens that task (U-9)', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'tasks');

    // In the contract fixture, vzqq7f7r (Make slides) depends on s45tvwmk (Write draft).
    await page.locator('[data-testid="task-card-vzqq7f7r"]').click();
    const detail = page.locator('[data-testid="task-detail"]');
    await expect(detail.locator('[data-testid="task-id"]')).toHaveText('vzqq7f7r');

    const dependency = detail.locator('[data-testid="dependency-id"]', { hasText: 's45tvwmk' });
    await expect(dependency).toHaveCSS('cursor', 'pointer');
    await dependency.click();
    await expect(detail.locator('[data-testid="task-id"]')).toHaveText('s45tvwmk');
  });
});
