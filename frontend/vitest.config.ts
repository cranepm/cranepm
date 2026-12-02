import { defineConfig } from 'vitest/config';
import { searchForWorkspaceRoot } from 'vite';
import react from '@vitejs/plugin-react';
import { storybookTest } from '@storybook/addon-vitest/vitest-plugin';
import { playwright } from '@vitest/browser-playwright';
import path from 'path';
import { HANG_GUARD_MS } from './tests/test-utils/hang-guard';

export default defineConfig({
  plugins: [react()],
  // The stories' browser loads the brand's assets from brand/, outside the frontend (vite.config.ts).
  server: { fs: { allow: [searchForWorkspaceRoot(process.cwd()), path.resolve(__dirname, '../brand')] } },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  test: {
    globals: true,
    // Both projects inherit these through extends: true.
    testTimeout: HANG_GUARD_MS,
    hookTimeout: HANG_GUARD_MS,
    coverage: {
      provider: 'v8',
    },
    projects: [
      {
        extends: true,
        test: {
          name: 'unit',
          environment: 'jsdom',
          exclude: ['**/node_modules/**', '**/.claude/**', '**/tests/e2e/**'],
          setupFiles: ['./tests/setup.ts', './src/testing/vitest-compat.ts', './src/testing/react19-compat.ts'],
          fakeTimers: {
            toFake: [
              'setTimeout',
              'clearTimeout',
              'setInterval',
              'clearInterval',
              'Date',
            ],
          },
        },
      },
      {
        // Stories join the test suite only once the user confirms them: a story runs here when it
        // carries the tag `confirmed`. Converted and new stories carry `unconfirmed` until then.
        extends: true,
        plugins: [
          storybookTest({
            configDir: path.join(__dirname, '.storybook'),
            tags: { include: ['confirmed'], exclude: [], skip: [] },
          }),
        ],
        test: {
          name: 'storybook',
          browser: {
            enabled: true,
            headless: true,
            provider: playwright(),
            instances: [{ browser: 'chromium' }],
          },
          setupFiles: ['./.storybook/vitest.setup.ts'],
        },
      },
    ],
  },
});
