import { defineConfig, searchForWorkspaceRoot, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import fs from 'fs';
import type { IncomingMessage, ServerResponse } from 'http';
import { withTitle } from './src/brand';

// Serves /dashboard-data.json from one file on disk, so the data file has one home.
// DASHBOARD_DATA names the file (for example an export written by `cranepm export --out ...`);
// by default the dev and preview servers serve the contract fixture.
function dashboardData(): Plugin {
  const dataPath = path.resolve(
    process.env.DASHBOARD_DATA ?? path.resolve(__dirname, '../contract/fixtures/minimal.json'),
  );
  const serve = (req: IncomingMessage, res: ServerResponse, next: () => void) => {
    if (req.method !== 'GET' || req.url?.split('?')[0] !== '/dashboard-data.json') {
      next();
      return;
    }
    fs.readFile(dataPath, (err, body) => {
      if (err) {
        res.statusCode = 404;
        res.setHeader('Content-Type', 'text/plain; charset=utf-8');
        res.end(`dashboard-data.json: no file at ${dataPath} (set DASHBOARD_DATA to a data file)\n`);
        return;
      }
      res.statusCode = 200;
      res.setHeader('Content-Type', 'application/json');
      res.end(body);
    });
  };
  return {
    name: 'dashboard-data',
    configureServer(server) {
      server.middlewares.use(serve);
    },
    configurePreviewServer(server) {
      server.middlewares.use(serve);
    },
  };
}

// The browser tab's title is the display name, from the one constant the header reads (src/brand.ts).
function brandTitle(): Plugin {
  return { name: 'brand-title', transformIndexHtml: withTitle };
}

// The brand's assets (the mark, the favicon, the fonts) stay in brand/, their one home, outside the
// frontend: the build copies what the views import, and the dev server may read the folder.
const BRAND_DIR = path.resolve(__dirname, '../brand');

// The build writes the dashboard into the Python package, the built files' one home: the package carries
// them (pyproject.toml), so an installed cranepm serves them with `cranepm dashboard` and needs no Node,
// and a clone serves the same folder once built. The folder holds the build alone, so it is emptied first.
const DASHBOARD_DIR = path.resolve(__dirname, '../src/cranepm/dashboard');

export default defineConfig({
  plugins: [react(), dashboardData(), brandTitle()],
  build: { outDir: DASHBOARD_DIR, emptyOutDir: true },
  server: { fs: { allow: [searchForWorkspaceRoot(process.cwd()), BRAND_DIR] } },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
});
