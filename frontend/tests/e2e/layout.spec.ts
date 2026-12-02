import { test, expect } from '@playwright/test';
import { DISPLAY_NAME } from '../../src/brand';
import { waitForDashboard, navigateToTab } from './helpers';

test.describe('Layout and navigation fixes', () => {
  test('SFT stays visible when scrolling Gantt (U-14)', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');

    const sft = page.locator('[data-testid="shared-filter-toolbar"]');
    await expect(sft).toBeVisible();

    // SFT is inside the sticky header, so it should remain visible after scroll
    await page.evaluate(() => window.scrollBy(0, 300));
    await expect(sft).toBeVisible();
  });

  test('keyboard legend opens as popover near button (U-16)', async ({ page }) => {
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');

    // Click the shortcuts button (?)
    const shortcutsButton = page.locator('[data-testid="sft-shortcuts-button"]');
    await shortcutsButton.click();

    // KeyboardLegend should be visible as a popover
    const legend = page.locator('[data-testid="keyboard-legend"]');
    await expect(legend).toBeVisible();

    // Dashboard should still be visible behind the popover (no full-screen backdrop)
    const dashboardShell = page.locator('[data-testid="dashboard-shell"]');
    await expect(dashboardShell).toBeVisible();

    // Popover should have constrained width (not full screen)
    const box = await legend.boundingBox();
    expect(box?.width).toBeLessThan(400);

    // Escape closes the popover
    await page.keyboard.press('Escape');
    await expect(legend).toBeHidden();
  });

  test('header is compact with title and tabs inline (U-23)', async ({ page }) => {
    await waitForDashboard(page);

    // Title should be visible
    await expect(page.locator('.dashboard-title')).toHaveText(DISPLAY_NAME);

    // Subtitle should NOT exist
    const subtitle = page.locator('text=Project Management Overview');
    await expect(subtitle).toHaveCount(0);

    // Header includes title + tabs + SFT (U-14 moved SFT into header)
    const header = page.locator('header');
    const box = await header.boundingBox();
    // With SFT in header, allow up to 120px (title row ~40 + SFT row ~40-60)
    expect(box?.height).toBeLessThan(120);
  });

  // t4sk0006: on a laptop's window, a 1440 px one and a 2560 px monitor, the Gantt's header, rows and
  // scrollbars stay inside the window with nothing reachable only by scrolling the page, and each zoom
  // level shows the period its name says: the period holding the data date starts at the task column's
  // edge and the next one starts at the chart area's right edge, and one step brings the next period's
  // start to the task column's edge. The fixture's data date is Monday 16 November 2026, New York.
  const PERIODS: Record<string, [string, string, string]> = {
    Year: ['2026', '2027', '2028'],
    Quarter: ['Q4 2026', 'Q1 2027', 'Q2 2027'],
    Month: ['November 2026', 'December 2026', 'January 2027'],
    Week: ['W47: Nov 16 - Nov 22', 'W48: Nov 23 - Nov 29', 'W49: Nov 30 - Dec 6'],
    Day: ['Monday, Nov 16', 'Tuesday, Nov 17', 'Wednesday, Nov 18'],
  };
  /** Where each named period starts, in px from the task column's edge, and the chart area's width. The
   *  period's box marks its start: its name pins at the edge while the period is in view (t4sk0013). */
  async function periodEdges(page: import('@playwright/test').Page, names: string[]) {
    return page.evaluate((labels) => {
      const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
      const left = area.getBoundingClientRect().left;
      const primaries = [...document.querySelectorAll<HTMLElement>('[data-testid^="gantt-date-label-primary-"]')];
      const at = (name: string) => {
        const box = primaries.find(p => p.textContent === name)?.closest('[data-testid^="gantt-header-period-"]');
        return box ? box.getBoundingClientRect().left - left : null;
      };
      return { width: area.clientWidth, edges: labels.map(at) };
    }, names);
  }
  for (const [width, height] of [[1280, 800], [1440, 900], [2560, 1440]] as const) {
    test(`Gantt stays in the window and each zoom spans its period from the task column's edge: ${width} px (t4sk0006)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, [first, second, third]] of Object.entries(PERIODS)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [first]))!.edges[0], { message: `${zoom}: ${first} at the task column's edge` })
          .toBeCloseTo(0, 0);
        const m = await page.evaluate(() => {
          const chart = document.querySelector('[data-testid="gantt-chart"]')!.getBoundingClientRect();
          const main = document.querySelector('main')!;
          return {
            chartBottom: chart.bottom, chartRight: chart.right,
            mainOverflow: main.scrollHeight - main.clientHeight,
            pageOverflow: document.documentElement.scrollHeight - window.innerHeight,
          };
        });
        expect(m.chartBottom).toBeLessThanOrEqual(height);
        expect(m.chartRight).toBeLessThanOrEqual(width);
        expect(m.mainOverflow).toBe(0);
        expect(m.pageOverflow).toBe(0);
        const shown = await periodEdges(page, [first, second]);
        expect(shown.edges[1], `${zoom}: ${second} at the chart area's right edge`).toBeCloseTo(shown.width, 0);

        await page.locator('[data-testid="time-nav-next"]').click();
        await expect.poll(async () => (await periodEdges(page, [second]))!.edges[0], { message: `${zoom}: a step brings ${second} to the task column's edge` })
          .toBeCloseTo(0, 0);
        const stepped = await periodEdges(page, [second, third]);
        expect(stepped.edges[1], `${zoom}: ${third} at the chart area's right edge`).toBeCloseTo(stepped.width, 0);
        await page.locator('[data-testid="time-nav-prev"]').click();
      }
    });
  }

  // t4sk0007: the timeline ends with the period, at each zoom, holding the last finish among the rows
  // shown: scrolled as far right as it goes, that period starts at the task column's edge and fills
  // the chart area, with no empty dates after it. The fixture's rows shown at the start are its
  // projects, the last finishing on Thursday 19 November 2026, inside the data date's period at
  // every zoom but Day.
  const LAST_PERIOD: Record<string, string> = {
    Year: '2026', Quarter: 'Q4 2026', Month: 'November 2026', Week: 'W47: Nov 16 - Nov 22', Day: 'Thursday, Nov 19',
  };
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the timeline ends with the period holding the last finish, at each zoom: ${width} px (t4sk0007)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, last] of Object.entries(LAST_PERIOD)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [PERIODS[zoom]![0]])).edges[0]).toBeCloseTo(0, 0);
        await page.evaluate(() => {
          const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
          area.scrollLeft = area.scrollWidth;
        });
        // Soft, so each zoom reports.
        expect.soft((await periodEdges(page, [last])).edges[0], `${zoom}: scrolled to the end, ${last} at the task column's edge`)
          .toBeCloseTo(0, 0);
      }
    });
  }

  // t4sk0004: a scroll made right after a zoom, before the chart's deferred scroll to the focus period
  // runs two frames later, is kept: the deferred scroll only finishes a scroll that did not take. The
  // test above failed under load when its scroll to the end landed inside those two frames (Day at
  // 2560 px: 7056 px, three days of 2352, the area back on the data date's Monday).
  test('a scroll made inside the two frames after a zoom is kept (t4sk0004)', async ({ page }) => {
    await page.setViewportSize({ width: 2560, height: 1440 });
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');
    await page.locator('[data-testid="zoom-dropdown"]').selectOption('Week');
    await expect.poll(async () => (await periodEdges(page, [PERIODS.Week![0]])).edges[0]).toBeCloseTo(0, 0);
    await page.evaluate(async () => {
      // A discrete event: React runs the zoom's effects before dispatchEvent returns, so the scroll
      // below lands before the effect's animation frames, as a busy machine lets the test's own scroll do.
      const zoom = document.querySelector<HTMLSelectElement>('[data-testid="zoom-dropdown"]')!;
      zoom.value = 'Day';
      zoom.dispatchEvent(new Event('change', { bubbles: true }));
      const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
      area.scrollLeft = area.scrollWidth;
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
    });
    expect((await periodEdges(page, [LAST_PERIOD.Day!])).edges[0], 'Day: the scroll to the end kept').toBeCloseTo(0, 0);
  });

  // t4sk0004: showing the Gantt tab again brings the focus period back to the task column's edge, at
  // the zoom it was left on, whether the area was scrolled away or not, now that the chart's deferred
  // scroll runs only when its first scroll did not take.
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the Gantt tab shown again puts the focus period at the edge, scrolled away or not: ${width} px (t4sk0004)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const zoom of ['Month', 'Day'] as const) {
        const first = PERIODS[zoom]![0];
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [first])).edges[0], { message: `${zoom}: ${first} at the edge` }).toBeCloseTo(0, 0);
        for (const scrolled of [false, true]) {
          if (scrolled) await page.evaluate(() => { document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!.scrollLeft += 300; });
          await navigateToTab(page, 'projects');
          await navigateToTab(page, 'gantt');
          await expect.poll(async () => (await periodEdges(page, [first])).edges[0], { message: `${zoom}, shown again${scrolled ? ' after a scroll' : ''}: ${first} at the edge` })
            .toBeCloseTo(0, 0);
        }
      }
    });
  }

  // t4sk0012, t4sk0008: the timeline begins with the period, at each zoom, holding the earliest start
  // among the rows shown, each summary row spanning the tasks the filters show beneath it: scrolled as
  // far left as it goes, that period starts at the task column's edge, with no date before it. The
  // fixture's rows shown at the start are its projects; the paper's file rollup starts on Thursday 12
  // November from its done task, which the status filter hides, so its row starts with its earliest
  // open task, Friday 13 November 2026; the talk's alone start on Monday 16 November.
  const FIRST_PERIOD: Record<string, string> = {
    Year: '2026', Quarter: 'Q4 2026', Month: 'November 2026', Week: 'W46: Nov 9 - Nov 15', Day: 'Friday, Nov 13',
  };
  const TALK_FIRST_PERIOD: Record<string, string> = { ...FIRST_PERIOD, Week: 'W47: Nov 16 - Nov 22', Day: 'Monday, Nov 16' };
  /** Steps back from the data date's period to one before the earliest start's, and that period. */
  const BEFORE_FIRST: Record<string, [number, string]> = {
    Year: [1, '2025'], Quarter: [1, 'Q3 2026'], Month: [1, 'October 2026'], Week: [2, 'W45: Nov 2 - Nov 8'], Day: [5, 'Wednesday, Nov 11'],
  };
  /** Scrolls the chart area as far left as it goes and reads where the named period starts. */
  async function startEdge(page: import('@playwright/test').Page, name: string) {
    await page.evaluate(() => { document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!.scrollLeft = 0; });
    return (await periodEdges(page, [name])).edges[0];
  }
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the timeline begins with the period holding the earliest start shown, at each zoom: ${width} px (t4sk0012)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, first] of Object.entries(FIRST_PERIOD)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [PERIODS[zoom]![0]])).edges[0]).toBeCloseTo(0, 0);
        expect.soft(await startEdge(page, first), `${zoom}: scrolled to the start, ${first} at the task column's edge`).toBeCloseTo(0, 0);
      }
      // The done chip on shows the done task, the paper's row spans it, and the start moves back to its day.
      await page.locator('[data-testid="filter-button"]').click();
      await page.locator('[data-testid="filter-toggle-status-done"]').click();
      await page.locator('[data-testid="filter-button"]').click();
      // The loop above ends at Day.
      await expect.configure({ soft: true }).poll(() => startEdge(page, 'Thursday, Nov 12'), { message: 'Day, done shown: scrolled to the start, Thursday, Nov 12 at the task column\'s edge' })
        .toBeCloseTo(0, 0);
      await page.locator('[data-testid="filter-button"]').click();
      await page.locator('[data-testid="filter-toggle-status-done"]').click();
      await page.locator('[data-testid="filter-button"]').click();
      // A filter to the talk alone hides the earliest rows: the start moves to the talk's first period.
      await page.locator('[data-testid="project-dropdown-trigger"]').click();
      await page.locator('[data-testid="project-item-ta3jcmwy"]').click();
      await expect(page.locator('[data-testid^="task-row-"]')).toHaveCount(1);
      for (const [zoom, first] of Object.entries(TALK_FIRST_PERIOD)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [PERIODS[zoom]![0]])).edges[0]).toBeCloseTo(0, 0);
        expect.soft(await startEdge(page, first), `${zoom}, the talk alone: scrolled to the start, ${first} at the task column's edge`).toBeCloseTo(0, 0);
      }
    });

    test(`the focus date's period stays in reach before the earliest start, at each zoom: ${width} px (t4sk0012)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, [steps, before]] of Object.entries(BEFORE_FIRST)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        for (let i = 0; i < steps; i++) await page.locator('[data-testid="time-nav-prev"]').click();
        // Soft, so each zoom reports.
        await expect.configure({ soft: true }).poll(async () => (await periodEdges(page, [before])).edges[0], { message: `${zoom}: ${before} at the task column's edge` })
          .toBeCloseTo(0, 0);
        expect.soft(await startEdge(page, before), `${zoom}: scrolled to the start, ${before} at the task column's edge`).toBeCloseTo(0, 0);
        for (let i = 0; i < steps; i++) await page.locator('[data-testid="time-nav-next"]').click();
      }
    });
  }

  // t4sk0013: the header stays readable at every zoom. Each period's name pins at the task column's
  // edge while its time scrolls past, and is pushed out by the next period's rather than overlapping
  // it; no two labels in a row overlap. One step forward leaves the period before in reach, so the
  // chart scrolls back into it.
  /** Each header label's text as drawn: its extent, cut by the box that clips it and by the chart area. */
  async function headerTexts(page: import('@playwright/test').Page) {
    return page.evaluate(() => {
      const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
      const areaLeft = area.getBoundingClientRect().left;
      const read = (row: string, clipOf: (el: HTMLElement) => HTMLElement) =>
        [...document.querySelectorAll<HTMLElement>(`[data-testid="${row}"] [data-testid^="gantt-date-label-"]`)]
          .filter(el => getComputedStyle(el).visibility !== 'hidden' && el.firstChild)
          .map(el => {
            const range = document.createRange();
            range.selectNodeContents(el);
            const text = range.getBoundingClientRect();
            const clip = clipOf(el).getBoundingClientRect();
            const left = Math.max(text.left, clip.left, areaLeft) - areaLeft;
            const right = Math.min(text.right, clip.right, areaLeft + area.clientWidth) - areaLeft;
            return { name: el.textContent!, left, right, textLeft: text.left - areaLeft, textRight: text.right - areaLeft };
          })
          .filter(t => t.right - t.left > 0.5);
      return {
        width: area.clientWidth,
        primary: read('gantt-header-primary', el => el.closest<HTMLElement>('[data-testid^="gantt-header-period-"]')!),
        secondary: read('gantt-header-secondary', el => el),
      };
    });
  }
  type Texts = Awaited<ReturnType<typeof headerTexts>>;
  function overlaps(texts: Texts): string[] {
    const found: string[] = [];
    for (const row of [texts.primary, texts.secondary]) {
      const sorted = [...row].sort((a, b) => a.left - b.left);
      for (let i = 1; i < sorted.length; i++) {
        if (sorted[i]!.left < sorted[i - 1]!.right - 0.5) found.push(`${sorted[i - 1]!.name} | ${sorted[i]!.name}`);
      }
    }
    return found;
  }
  /** Scrolls the chart area so the named period starts at x px from the task column's edge. */
  async function scrollPeriodTo(page: import('@playwright/test').Page, name: string, x: number) {
    const now = (await periodEdges(page, [name])).edges[0]!;
    await page.evaluate((by) => { document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!.scrollLeft += by; }, now - x);
    await page.evaluate(() => new Promise(requestAnimationFrame));
  }
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the header names the period in view, and no two labels overlap, at each zoom: ${width} px (t4sk0013)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, [first, second]] of Object.entries(PERIODS)) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await page.locator('[data-testid="time-nav-next"]').click();
        await expect.poll(async () => (await periodEdges(page, [second])).edges[0]).toBeCloseTo(0, 0);
        // Scrolled back into the period before, its name pins at the task column's edge, whole.
        await scrollPeriodTo(page, second, 0.3 * width);
        const mid = await headerTexts(page);
        const named = mid.primary.find(t => t.name === first);
        expect.soft(named && [Math.round(named.textLeft), named.textRight <= mid.width],
          `${zoom}: scrolled 30% into ${first}, its name at the task column's edge`).toEqual([4, true]);
        expect.soft(overlaps(mid), `${zoom}: no labels overlap, scrolled into ${first}`).toEqual([]);
        // As the next period's start comes to the edge, it pushes the pinned name out, never over its own.
        for (const x of [60, 20, 5]) {
          await scrollPeriodTo(page, second, x);
          expect.soft(overlaps(await headerTexts(page)), `${zoom}: no labels overlap, ${second} at ${x} px`).toEqual([]);
        }
        await page.locator('[data-testid="time-nav-prev"]').click();
      }
    });

    // November 2026 begins on a Sunday: its 1st is folded into the week after, as its 30th, a Monday,
    // is into the week before, so no week label spans fewer than four days.
    test(`at Month, a week cut by the month's edge reads as part of its month's weeks: ${width} px (t4sk0013)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      await page.locator('[data-testid="zoom-dropdown"]').selectOption('Month');
      await expect.poll(async () => (await periodEdges(page, ['November 2026'])).edges[0]).toBeCloseTo(0, 0);
      const weeks = await page.evaluate(() => {
        const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
        const left = area.getBoundingClientRect().left;
        return [...document.querySelectorAll<HTMLElement>('[data-testid="gantt-header-secondary"] [data-testid^="gantt-date-label-"]')]
          .map(el => ({ name: el.textContent, x: el.getBoundingClientRect().left - left, w: el.getBoundingClientRect().width }))
          .filter(w => w.x > -1 && w.x < area.clientWidth - 1);
      });
      const day = (await periodEdges(page, [])).width / 30;
      expect(weeks.map(w => w.name)).toEqual(['W1', 'W2', 'W3', 'W4']);
      // + 0 reads -0 as 0.
      expect(weeks.map(w => Math.round(w.x / day) + 0)).toEqual([0, 8, 15, 22]);
      expect(weeks.map(w => Math.round(w.w / day))).toEqual([8, 7, 7, 8]);
    });

    // A resize or a drag of the label column keeps the date at the task column's edge where it was,
    // rather than jumping back to the focus date: the share of November scrolled past holds.
    test(`a label-column drag and a resize keep the dates in view: from ${width} px (t4sk0013)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      await page.locator('[data-testid="zoom-dropdown"]').selectOption('Month');
      await page.locator('[data-testid="time-nav-next"]').click();
      await expect.poll(async () => (await periodEdges(page, ['December 2026'])).edges[0]).toBeCloseTo(0, 0);
      await scrollPeriodTo(page, 'December 2026', 0.4 * width);
      const share = async () => {
        const shown = await periodEdges(page, ['November 2026', 'December 2026']);
        return -shown.edges[0]! / (shown.edges[1]! - shown.edges[0]!);
      };
      const before = await share();
      expect(before).toBeGreaterThan(0.2);
      const handle = (await page.locator('[data-testid="gantt-label-resize-handle"]').boundingBox())!;
      await page.mouse.move(handle.x + 2, handle.y + 100);
      await page.mouse.down();
      await page.mouse.move(handle.x + 102, handle.y + 100, { steps: 5 });
      await page.mouse.up();
      await expect.poll(share, { message: 'after a drag of the label column' }).toBeCloseTo(before, 3);
      const other = width === 1280 ? [2560, 1440] as const : [1280, 800] as const;
      await page.setViewportSize({ width: other[0], height: other[1] });
      await expect.poll(share, { message: `after a resize to ${other[0]} px` }).toBeCloseTo(before, 3);
    });
  }

  // t4sk0013: the scrollbar's track shows only where the content scrolls. On the fixture the rows shown
  // run from 12 to 19 November 2026, inside one period at Year, Quarter and Month, so nothing scrolls
  // sideways there; at Week (W46 and W47) and Day (12 to 19 November) the timeline is wider than the area.
  for (const [width, height] of [[1280, 800], [2560, 1440]] as const) {
    test(`the chart area scrolls sideways only where its timeline is wider: ${width} px (t4sk0013)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      for (const [zoom, scrolls] of [['Year', false], ['Quarter', false], ['Month', false], ['Week', true], ['Day', true]] as const) {
        await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
        await expect.poll(async () => (await periodEdges(page, [PERIODS[zoom]![0]])).edges[0]).toBeCloseTo(0, 0);
        const overflow = await page.evaluate(() => {
          const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
          return area.scrollWidth - area.clientWidth;
        });
        expect.soft(overflow > 0, `${zoom}: ${overflow} px to scroll sideways`).toBe(scrolls);
      }
    });
  }

  // t4sk0006: when the window moves to a screen of another size, the period still starts at the task
  // column's edge and the next one at the chart area's right edge.
  test('each zoom keeps its period from the task column\'s edge when the window changes size (t4sk0006)', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await waitForDashboard(page);
    await navigateToTab(page, 'gantt');
    for (const zoom of ['Month', 'Day']) {
      const [first, second] = PERIODS[zoom]!;
      await page.locator('[data-testid="zoom-dropdown"]').selectOption(zoom);
      for (const [width, height] of [[2560, 1440], [1280, 800]] as const) {
        await page.setViewportSize({ width, height });
        await expect.poll(async () => {
          const shown = await periodEdges(page, [first, second]);
          // + 0 reads -0 as 0.
          return [Math.round(shown.edges[0]!) + 0, Math.round(shown.edges[1]! - shown.width) + 0];
        }, { message: `${zoom} at ${width} px: ${first} at the task column's edge, ${second} at the right edge` }).toEqual([0, 0]);
      }
    }
  });

  // t4sk0006: at Day the reader reads each of the 24 hours, hour 0 at the task column's edge.
  for (const width of [1280, 2560]) {
    test(`Day labels each hour, 00 at the task column's edge: ${width} px (t4sk0006)`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await waitForDashboard(page);
      await navigateToTab(page, 'gantt');
      await page.locator('[data-testid="zoom-dropdown"]').selectOption('Day');
      await expect.poll(async () => (await periodEdges(page, ['Monday, Nov 16'])).edges[0]).toBeCloseTo(0, 0);
      const hours = await page.evaluate(() => {
        const area = document.querySelector<HTMLElement>('[data-testid="gantt-chart-area"]')!;
        const left = area.getBoundingClientRect().left;
        return [...document.querySelectorAll<HTMLElement>('[data-testid="gantt-header-secondary"] span')]
          .map(el => ({ text: el.textContent, x: el.getBoundingClientRect().left - left, w: el.getBoundingClientRect().width, shown: getComputedStyle(el).visibility !== 'hidden' }))
          .filter(h => h.x > -1 && h.x < area.clientWidth - 1);
      });
      expect(hours.map(h => h.text)).toEqual(Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0')));
      expect(hours[0]!.x).toBeCloseTo(0, 0);
      for (const h of hours) expect(h.shown && h.w >= 15, `hour ${h.text} legible`).toBe(true);
    });
  }
});
