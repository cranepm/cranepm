// Renders brand/social-preview.png, the 1280 x 640 image GitHub shows for the repository, from the
// horizontal lockup for dark surfaces on the brand's navy, the ground the dark app icon stands on.
// `make brand` runs it after brand/wordmark.py, so the image follows the wordmark's face; the maintainer
// sets it in the repository's settings. Headless Chromium, from the frontend's Playwright.
import { readFileSync } from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { chromium } from 'playwright';

const brand = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../brand');
const lockup = readFileSync(path.join(brand, 'svg/horizontal-dark.svg'), 'utf8');
const navy = /^\| Navy \| `(#[0-9A-Fa-f]{6})`/m.exec(readFileSync(path.join(brand, 'README.md'), 'utf8'))[1];

const WIDTH = 1280;
const HEIGHT = 640;
const LOCKUP_WIDTH = 800; // the lockup's share of the width, clear of the edges GitHub's cards crop

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
await page.setContent(
  `<body style="margin:0;width:${WIDTH}px;height:${HEIGHT}px;background:${navy};display:flex;` +
    `align-items:center;justify-content:center">` +
    `<img style="width:${LOCKUP_WIDTH}px" src="data:image/svg+xml;base64,${Buffer.from(lockup).toString('base64')}"></body>`,
);
await page.screenshot({ path: path.join(brand, 'social-preview.png') });
await browser.close();
console.log('rendered brand/social-preview.png');
