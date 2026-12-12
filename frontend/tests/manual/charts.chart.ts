import { test, expect, type APIRequestContext, type Page } from '@playwright/test';

// The manual's diagrams are maps (tests/test_manual_charts.py holds that each click line's target is a section the
// build holds): here, in the browser a reader uses, each click line of a chart, the charts included from method/
// among them, draws a link to its target, the target's page served holds its section, and a node's link navigates
// there. Mermaid draws no link for a click line it cannot use, such as one naming no node of its chart, and says
// nothing, so each chart's links drawn are compared with its click lines. Every chart draws all its labels, of boxes,
// edges and groups, at the one size the page names (--chart-text-px, from manual/conf.py's CHART_TEXT_PX), at the
// window's width, and is no wider at that size than the manual's column, so no page scrolls sideways; and each chart's
// fullscreen button opens a drawn copy of it. Seen failing on a planted click line naming no node, on a planted
// anchor no section holds in the decision method's chart, on the working principles' chart with its groups laid side
// by side again (wider than the column), on a node of the Why chart given a larger font, on the page's size rule
// taken out (each chart at 11.3 to 19.2 px), and on the fullscreen copy hidden.

const CHART = /<pre\s+class="mermaid">([\s\S]*?)<\/pre>/g;
const CLICK = /^\s*click (\w+) href "([^"]+)"/;
const CONTENTS_LINK = /<a class="reference internal" href="([\w-]+\.html)">/g; // a page in the contents' list
const DRAWN_NODE = /flowchart-(\w+)-\d+$/; // the id mermaid gives a node's group, which names the node
const MERMAID_CDN = 'cdn.jsdelivr.net/npm/mermaid';
const DRAW_TIMEOUT = 20_000;
const SETTLE_TIMEOUT = 5_000;
const SIZE_TOLERANCE_PX = 0.05; // how far a label drawn at the charts' one size may stray from it, in rounding
const ENTITIES: Record<string, string> = { '&quot;': '"', '&gt;': '>', '&lt;': '<', '&#39;': "'", '&amp;': '&' };

/** Each page of the built manual, as its contents list them, that holds a chart, by its file name, with its HTML. */
async function chartPages(request: APIRequestContext): Promise<Map<string, string>> {
  const contents = await (await request.get('/index.html')).text();
  const names = new Set([...contents.matchAll(CONTENTS_LINK)].map(([, name]) => name ?? ''));
  const pages = new Map<string, string>();
  for (const name of ['index.html', ...names]) {
    const pageHtml = await (await request.get(`/${name}`)).text();
    if (pageHtml.includes('class="mermaid"')) pages.set(name, pageHtml);
  }
  return pages;
}

/** Each chart's click lines in a page's HTML, by node, with the link each names. */
function clickLines(pageHtml: string): Map<string, string>[] {
  return [...pageHtml.matchAll(CHART)].map(([, chart]) => {
    const text = (chart ?? '').replace(/&quot;|&gt;|&lt;|&#39;|&amp;/g, (entity) => ENTITIES[entity] ?? entity);
    const lines = text.split('\n').flatMap((line) => {
      const click = CLICK.exec(line);
      return click ? [[click[1] ?? '', click[2] ?? ''] as const] : [];
    });
    return new Map(lines);
  });
}

/** Opens a page, recording a failure to load mermaid, so a chart that is not drawn says why. */
async function open(page: Page, name: string): Promise<string[]> {
  const cdnFailures: string[] = [];
  page.on('requestfailed', (request) => {
    if (request.url().includes(MERMAID_CDN)) cdnFailures.push(`${request.url()}: ${request.failure()?.errorText}`);
  });
  await page.goto(`/${name}`, { waitUntil: 'load' });
  return cdnFailures;
}

/** Each chart of the open page drawn, scrolled to so the extension draws it, as the links it holds, by node. */
async function drawnLinks(page: Page, cdnFailures: string[]): Promise<Map<string, string>[]> {
  const charts = page.locator('pre.mermaid');
  const drawn = [];
  for (let index = 0; index < (await charts.count()); index++) {
    const chart = charts.nth(index);
    await chart.scrollIntoViewIfNeeded();
    try {
      await chart.locator('svg').waitFor({ timeout: DRAW_TIMEOUT });
    } catch (error) {
      const cause = cdnFailures.length ? `mermaid did not load (${cdnFailures.join('; ')})` : String(error);
      throw new Error(`chart ${index + 1} was not drawn: ${cause}`);
    }
    const links = await chart.locator('svg a').evaluateAll((anchors) =>
      anchors.map((a) => [a.querySelector('g.node')?.id ?? '', a.getAttribute('xlink:href') ?? a.getAttribute('href') ?? '']),
    );
    drawn.push(new Map(links.map(([id, href]) => [DRAWN_NODE.exec(id ?? '')?.[1] ?? id ?? '', href ?? ''])));
  }
  return drawn;
}

/** How a page's charts as drawn differ from their click lines: a click line that draws no link, or another one. */
function differences(name: string, written: Map<string, string>[], drawn: Map<string, string>[]): string[] {
  return written.flatMap((lines, index) =>
    [...lines].flatMap(([node, href]) => {
      const link = drawn[index]?.get(node);
      if (link === undefined) return [`${name} chart ${index + 1}: click line for ${node} draws no link`];
      return link === href ? [] : [`${name} chart ${index + 1}: ${node} links to ${link}, its click line ${href}`];
    }),
  );
}

/** Each click line of a page's charts whose target page, as served, holds no section of its id. */
async function missingTargets(request: APIRequestContext, name: string, pageHtml: string): Promise<string[]> {
  const pages = new Map<string, string>();
  const missing = [];
  for (const [index, lines] of clickLines(pageHtml).entries()) {
    for (const [node, href] of lines) {
      const target = new URL(href, `http://manual/${name}`);
      const path = target.pathname.slice(1);
      if (!pages.has(path)) pages.set(path, await (await request.get(`/${path}`)).text());
      if (!pages.get(path)?.includes(`<section id="${target.hash.slice(1)}">`)) {
        missing.push(`${name} chart ${index + 1}: ${node} links to ${href}, no section of the page served`);
      }
    }
  }
  return missing;
}

/** How the open page's drawn charts stray from the one text size, the page's --chart-text-px (manual/conf.py's
 * CHART_TEXT_PX): a chart that at that size is wider than the column, which the extension's max-width would shrink
 * to fit, its text smaller; a chart any of whose labels, of a box, an edge or a group, draws at another size; and a
 * page that scrolls sideways. */
async function offSizeCharts(page: Page, name: string): Promise<string[]> {
  const textPx = parseFloat(await page.evaluate(() =>
    getComputedStyle(document.documentElement).getPropertyValue('--chart-text-px')));
  expect(textPx, `${name}: the charts' text size, --chart-text-px`).toBeGreaterThan(0);
  const charts = page.locator('pre.mermaid');
  const found = [];
  for (let index = 0; index < (await charts.count()); index++) {
    const chart = charts.nth(index);
    await chart.scrollIntoViewIfNeeded();
    await chart.locator('svg .nodeLabel').first().waitFor({ timeout: DRAW_TIMEOUT });
    const drawn = await chart.evaluate((el) => {
      const svg = el.querySelector('.nodeLabel')?.closest('svg') as SVGSVGElement; // the chart's, not its button's
      const scale = svg.getBoundingClientRect().width / svg.viewBox.baseVal.width;
      const sizes = [...svg.querySelectorAll('.nodeLabel, .edgeLabel, .cluster-label')]
        .filter((label) => label.textContent?.trim())
        .map((label) => parseFloat(getComputedStyle(label).fontSize));
      return { natural: svg.viewBox.baseVal.width, column: el.getBoundingClientRect().width,
        layout: Math.min(...sizes), least: Math.min(...sizes) * scale, most: Math.max(...sizes) * scale };
    });
    const atSize = drawn.natural * (textPx / drawn.layout);
    const label = `${name} chart ${index + 1}`;
    if (atSize > drawn.column) {
      found.push(`${label}: ${atSize.toFixed(0)} px wide at ${textPx} px, wider than its ${drawn.column.toFixed(0)} px column`);
    } else if (Math.abs(drawn.least - textPx) > SIZE_TOLERANCE_PX || Math.abs(drawn.most - textPx) > SIZE_TOLERANCE_PX) {
      found.push(`${label}: labels drawn at ${drawn.least.toFixed(1)} to ${drawn.most.toFixed(1)} px, not ${textPx} px`);
    }
  }
  const [scrollWidth, clientWidth] = await page.evaluate(() =>
    [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  if (scrollWidth > clientWidth) found.push(`${name}: scrolls sideways, ${scrollWidth} px in a ${clientWidth} px window`);
  return found;
}

/** Each chart of the open page whose fullscreen button opens no drawn copy of it. The extension puts each chart in
 * a container with its button once it has drawn them all, so the containers are awaited, one for each chart. */
async function unopenedFullscreen(page: Page, name: string): Promise<string[]> {
  const count = await page.locator('pre.mermaid').count();
  const charts = page.locator('.mermaid-container');
  await expect(charts, `${name}: charts given a fullscreen button`).toHaveCount(count, { timeout: DRAW_TIMEOUT });
  const modal = page.locator('.mermaid-fullscreen-modal.active');
  const unopened = [];
  for (let index = 0; index < count; index++) {
    const chart = charts.nth(index);
    await chart.scrollIntoViewIfNeeded();
    await chart.locator('.mermaid-fullscreen-btn').click();
    const width = await modal.locator('svg .nodeLabel').first().evaluate(
      (label) => label.closest('svg')?.getBoundingClientRect().width ?? 0, undefined, { timeout: DRAW_TIMEOUT }).catch(() => 0);
    if (!(width > 0)) unopened.push(`${name} chart ${index + 1}: fullscreen shows no chart`);
    await page.locator('.mermaid-fullscreen-close').click();
    await expect(modal).toHaveCount(0);
  }
  return unopened;
}

/** The differences once the page has drawn its charts. A chart has been seen drawn before its links, so they are
 * read until none is left, or SETTLE_TIMEOUT has passed, the last read kept. */
async function brokenClickLines(page: Page, name: string, pageHtml: string): Promise<string[]> {
  const cdnFailures = await open(page, name);
  const written = clickLines(pageHtml);
  let found: string[] = [];
  const settled = Date.now() + SETTLE_TIMEOUT;
  do {
    const drawn = await drawnLinks(page, cdnFailures);
    expect(drawn.length, `${name}: charts drawn and charts written`).toBe(written.length);
    found = differences(name, written, drawn);
    if (found.length) await page.waitForTimeout(200);
  } while (found.length && Date.now() < settled);
  return found;
}

test("each click line of each chart draws its link, and a node's link navigates to its section", async ({ page, request }) => {
  const pages = await chartPages(request);
  expect([...pages.keys()], 'the pages holding charts').toContain('why.html');
  for (const [name, pageHtml] of pages) {
    expect(await brokenClickLines(page, name, pageHtml)).toEqual([]);
    expect(await missingTargets(request, name, pageHtml)).toEqual([]);
    expect(await offSizeCharts(page, name)).toEqual([]);
    expect(await unopenedFullscreen(page, name)).toEqual([]);
    for (const [index, lines] of clickLines(pageHtml).entries()) {
      const first = [...lines][0];
      if (first === undefined) continue;
      const [node, href] = first;
      await open(page, name);
      const chart = page.locator('pre.mermaid').nth(index);
      await chart.scrollIntoViewIfNeeded();
      const target = new URL(href, page.url());
      await chart.locator(`svg a:has(g[id*="flowchart-${node}-"])`).click();
      await expect(page).toHaveURL(target.href);
      await expect(page.locator(`section[id="${target.hash.slice(1)}"]`)).toHaveCount(1);
    }
  }
});

test('a planted click line naming no node of its chart is found', async ({ page, request }) => {
  const pageHtml = (await (await request.get('/why.html')).text()).replace('click Q href', 'click Qx href');
  await page.route('**/why.html', (route) => route.fulfill({ contentType: 'text/html', body: pageHtml }));
  expect(await brokenClickLines(page, 'why.html', pageHtml)).toEqual(['why.html chart 1: click line for Qx draws no link']);
});

test('a planted anchor no section holds, in the decision method\'s chart, is found', async ({ request }) => {
  const pageHtml = (await (await request.get('/decision-method.html')).text())
    .replace('&quot;#weigh&quot;', '&quot;#weight&quot;');
  expect(await missingTargets(request, 'decision-method.html', pageHtml)).toEqual([
    'decision-method.html chart 2: S6 links to #weight, no section of the page served']);
});

test('a planted chart wider than the column at the one size is found', async ({ page, request }) => {
  const pageHtml = (await (await request.get('/working-principles.html')).text()).replace('    SM ~~~ J\n', '');
  await page.route('**/working-principles.html', (route) => route.fulfill({ contentType: 'text/html', body: pageHtml }));
  await open(page, 'working-principles.html');
  expect(await offSizeCharts(page, 'working-principles.html')).toEqual([
    expect.stringMatching(/^working-principles\.html chart 1: \d+ px wide at \d+ px, wider than its \d+ px column$/)]);
});

test('a planted chart one of whose labels draws at another size is found', async ({ page, request }) => {
  const pageHtml = (await (await request.get('/why.html')).text())
    .replace('    click Q href', '    classDef big font-size:20px\n    class Q big\n    click Q href');
  await page.route('**/why.html', (route) => route.fulfill({ contentType: 'text/html', body: pageHtml }));
  await open(page, 'why.html');
  expect(await offSizeCharts(page, 'why.html')).toEqual([
    expect.stringMatching(/^why\.html chart 1: labels drawn at [\d.]+ to [\d.]+ px, not \d+ px$/)]);
});
