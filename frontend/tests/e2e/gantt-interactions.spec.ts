import { test, expect } from '@playwright/test';
import { waitForDashboard, navigateToTab } from './helpers';

test.describe('Gantt interactions', () => {
  test.beforeEach(async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');
  });

  test('chevron expand/collapse toggles children (U-11)', async ({ page }) => {
    // The contract fixture's projects start collapsed, each with a chevron.
    const chevrons = page.locator('[data-testid^="gantt-label-"] span').filter({ hasText: /[▶▼]/ });
    expect(await chevrons.count()).toBeGreaterThan(0);
    const firstChevron = chevrons.first();
    const initialText = await firstChevron.textContent();

    await firstChevron.click();

    // Chevron should change direction
    await expect(firstChevron).not.toHaveText(initialText ?? '');
  });

  test('GanttHeader shows two-tier labels (U-15, U-20)', async ({ page }) => {
    const header = page.locator('[data-testid="gantt-timeline-header"]');
    await expect(header).toBeVisible();

    // Primary row (period names like "Q2 2026") should be visible
    const primaryRow = header.locator('[data-testid="gantt-header-primary"]');
    await expect(primaryRow).toBeVisible();

    // Secondary row (sub-period labels like month names) should be visible
    const secondaryRow = header.locator('[data-testid="gantt-header-secondary"]');
    await expect(secondaryRow).toBeVisible();

    // Secondary labels should exist
    const dateLabels = header.locator('[data-testid^="gantt-date-label-"]');
    expect(await dateLabels.count()).toBeGreaterThan(0);
  });

  test('tooltip appears on task bar hover (U-19)', async ({ page }) => {
    const bars = page.locator('[data-testid^="gantt-taskbar-"]');
    expect(await bars.count()).toBeGreaterThan(0);

    // The tooltip opens after useGanttTooltip's 300 ms delay.
    await bars.first().hover();
    await expect(page.locator('[data-testid="gantt-tooltip"]')).toBeVisible();
  });

  test('task bars show names when wide enough (U-21)', async ({ page }) => {
    // At day zoom (160px per day) the contract fixture's bars (one to three days) are wide
    // enough for their names; at month zoom (6px per day) none is.
    await page.getByTestId('zoom-dropdown').selectOption('Day');
    // Projects start collapsed, and a project row draws no in-bar name: expand them so task bars show.
    const collapsed = page.locator('[data-testid^="gantt-label-"] span').filter({ hasText: '▶' });
    while ((await collapsed.count()) > 0) {
      await collapsed.first().click();
    }
    const taskBars = page.locator('[data-testid^="task-row-"]');
    const barCount = await taskBars.count();
    expect(barCount).toBeGreaterThan(0);

    // Check if any bar has visible text content
    let hasTextLabel = false;
    for (let i = 0; i < Math.min(barCount, 20); i++) {
      const bar = taskBars.nth(i);
      const text = await bar.locator('span').allTextContents();
      if (text.some(t => t.trim().length > 0)) {
        hasTextLabel = true;
        break;
      }
    }
    // At day zoom, at least some bars show their names
    expect(hasTextLabel).toBe(true);
  });
});
