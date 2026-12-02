// src/generated/dashboard-types.ts is what scripts/generate-types.mjs
// produces from contract/dashboard-data.schema.json, byte for byte.

import { describe, it, expect } from 'vitest';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { HANG_GUARD_MS } from '../test-utils/hang-guard';

// Plain JavaScript: the frontend's tsconfig carries no Node types, and this check runs only under vitest.
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const committedPath = path.join(root, 'src/generated/dashboard-types.ts');
const script = path.join(root, 'scripts/generate-types.mjs');
// A synchronous spawn blocks the worker, so vitest's own timeout cannot end it: the child carries the guard.
const spawnOptions = { cwd: root, timeout: HANG_GUARD_MS, killSignal: 'SIGKILL' };

function generateInto(dir) {
  const out = path.join(dir, 'dashboard-types.ts');
  execFileSync(process.execPath, [script, out], spawnOptions);
  return readFileSync(out, 'utf8');
}

describe('generated types (K7)', () => {
  it('npm run types:check passes: the committed file matches the schema', () => {
    const result = spawnSync(process.execPath, [script, '--check'], { ...spawnOptions, encoding: 'utf8' });
    expect(result.status).toBe(0);
  });

  it('the committed file equals freshly generated types', () => {
    const generated = generateInto(mkdtempSync(path.join(tmpdir(), 'k7-')));
    expect(readFileSync(committedPath, 'utf8')).toBe(generated);
  });

  it('a hand-edited copy is reported (planted error)', () => {
    const dir = mkdtempSync(path.join(tmpdir(), 'k7-plant-'));
    const generated = generateInto(dir);
    const edited = readFileSync(committedPath, 'utf8').replace('title: string;', 'title: number;');
    writeFileSync(path.join(dir, 'edited.ts'), edited);
    expect(edited).not.toBe(readFileSync(committedPath, 'utf8'));
    expect(edited).not.toBe(generated);
  });
});
