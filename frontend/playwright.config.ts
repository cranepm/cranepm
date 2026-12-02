import { defineConfig } from '@playwright/test';
import path from 'path';

// The browser tests, run by `make e2e` in the full tier. Each run starts its own dev server on
// E2E_PORT, a free port the make target picks, so a worktree's tests load that worktree's views and
// two runs side by side share no server. The server serves the contract fixture whatever
// DASHBOARD_DATA the caller holds, since the tests' expectations are the fixture's.
const port = Number(process.env.E2E_PORT ?? 5173);
const url = `http://localhost:${port}`;

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30_000,
  retries: 0,
  forbidOnly: true,
  use: {
    baseURL: url,
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: `npx vite --port ${port} --strictPort`,
    url,
    reuseExistingServer: false,
    timeout: 30_000,
    env: { DASHBOARD_DATA: path.resolve(__dirname, '../contract/fixtures/minimal.json') },
  },
});
