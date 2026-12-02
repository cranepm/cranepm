// Generates the frontend's data types from the contract schema, the one home of the contract.
//
//   node scripts/generate-types.mjs [out-path]    write the types (default: src/generated/dashboard-types.ts)
//   node scripts/generate-types.mjs --check       regenerate into a temp file and diff against the committed file
//
// `npm run types` and `npm run types:check` run the two forms.
import { compile } from 'json-schema-to-typescript';
import { readFile, writeFile, mkdtemp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const schemaPath = path.resolve(root, '../contract/dashboard-data.schema.json');
const committedPath = path.resolve(root, 'src/generated/dashboard-types.ts');

const HEADER =
  '// Generated from contract/dashboard-data.schema.json by scripts/generate-types.mjs; do not edit; run npm run types\n';

async function generate() {
  const schema = JSON.parse(await readFile(schemaPath, 'utf8'));
  // The schema has no title; naming the root here, in memory, keeps contract/ unchanged.
  schema.title = 'DashboardData';
  const body = await compile(schema, 'DashboardData', {
    bannerComment: '',
    additionalProperties: false,
    cwd: path.dirname(schemaPath),
    style: { singleQuote: true },
  });
  return HEADER + body;
}

async function main() {
  const args = process.argv.slice(2);
  const text = await generate();
  if (args[0] === '--check') {
    const dir = await mkdtemp(path.join(tmpdir(), 'dashboard-types-'));
    const fresh = path.join(dir, 'dashboard-types.ts');
    await writeFile(fresh, text);
    let committed = '';
    try {
      committed = await readFile(committedPath, 'utf8');
    } catch {
      committed = '';
    }
    if (committed === text) {
      console.log(`types:check: ${path.relative(root, committedPath)} matches the schema`);
      return;
    }
    const { spawnSync } = await import('node:child_process');
    const diff = spawnSync('diff', ['-u', committedPath, fresh], { encoding: 'utf8' });
    process.stdout.write(diff.stdout);
    console.error(
      `types:check: ${path.relative(root, committedPath)} differs from the types generated from the schema; run npm run types`,
    );
    process.exit(1);
  }
  const out = path.resolve(root, args[0] ?? committedPath);
  await writeFile(out, text);
  console.log(`types: wrote ${path.relative(root, out)}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});
