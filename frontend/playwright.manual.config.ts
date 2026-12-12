import { defineConfig } from '@playwright/test';

// The manual's charts in a browser (tests/manual), run by `make manual` on the manual it has just built in
// manual/_build/html, served over HTTP by a static server on E2E_PORT, a free port the make target picks. The page
// draws its charts with mermaid from the extension's pinned CDN copy, so the run needs the network, as a reader's
// browser does.
const port = Number(process.env.E2E_PORT ?? 8000);
const url = `http://127.0.0.1:${port}`;

export default defineConfig({
  testDir: './tests/manual',
  testMatch: '*.chart.ts',
  timeout: 120_000,
  retries: 0,
  forbidOnly: true,
  // A 1280 px window, in which the manual's column is 696 px wide: the width the charts' label size is measured at.
  use: { baseURL: url, viewport: { width: 1280, height: 1000 } },
  webServer: {
    command: `python -m http.server ${port} --bind 127.0.0.1 --directory ../manual/_build/html`,
    url: `${url}/index.html`,
    reuseExistingServer: false,
    timeout: 30_000,
    stderr: 'ignore', // the server's line for each request it serves
  },
});
