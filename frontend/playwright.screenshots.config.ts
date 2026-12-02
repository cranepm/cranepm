import { defineConfig } from '@playwright/test';
import path from 'path';

// The manual's pictures of the views (tests/screenshots), run by `make screenshots`, which writes them, and by
// `make manual`, which fails when one differs from what the views draw now. As the browser tests do
// (playwright.config.ts), each run starts its own dev server on E2E_PORT, a free port the make target picks.
// The server serves SCREENSHOT_DATA, the data file the make target exports from `cranepm example`'s plan in a
// scratch home, never the user's.
const port = Number(process.env.E2E_PORT ?? 5173);
const url = `http://localhost:${port}`;
const data = process.env.SCREENSHOT_DATA;
if (!data) throw new Error('SCREENSHOT_DATA names no data file; run `make screenshots`, which exports one');

export default defineConfig({
  testDir: './tests/screenshots',
  testMatch: '*.shot.ts',
  timeout: 30_000,
  retries: 0,
  forbidOnly: true,
  // Each picture is a file of the manual's, named by its view alone, the one home `manual/views.md` reads.
  snapshotPathTemplate: '../manual/screenshots/{arg}{ext}',
  expect: { toHaveScreenshot: { threshold: 0, maxDiffPixels: 0, scale: 'device', animations: 'disabled' } },
  use: { baseURL: url },
  webServer: {
    command: `npx vite --port ${port} --strictPort`,
    url,
    reuseExistingServer: false,
    timeout: 30_000,
    env: { DASHBOARD_DATA: path.resolve(data) },
  },
});
