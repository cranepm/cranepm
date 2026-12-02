// Integration tests: S-01 data boundary
// The loader is the frontend's boundary with the data file. The file it receives is
// the contract's (contract/dashboard-data.schema.json), and contract/fixtures/minimal.json
// is a valid one (its one home; imported, never copied). The loader checks the closed top
// level; element shapes are the export's responsibility, checked by the contract tests.

import { loadDashboardData, ValidationError } from '../../src/utils/dataLoader';
import minimal from '../../../contract/fixtures/minimal.json';

const originalFetch = globalThis.fetch;

function mockFetch(responseBody: unknown) {
  globalThis.fetch = async () =>
    ({
      ok: true,
      status: 200,
      json: async () => responseBody,
    }) as Response;
}

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe('S-01: data file → loader boundary', () => {
  it('accepts contract/fixtures/minimal.json unchanged', async () => {
    mockFetch(minimal);
    const result = await loadDashboardData('/dashboard-data.json');
    expect(result).toEqual(minimal);
  });

  it.each(['dataDate', 'projects', 'tasks', 'today', 'scheduleSpan', 'fixedBlocks', 'availability'])(
    'rejects a copy of the fixture without the required key %s',
    async (key) => {
      const copy: Record<string, unknown> = { ...minimal };
      delete copy[key];
      mockFetch(copy);
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow(ValidationError);
    },
  );

  it('rejects a copy of the fixture with an unknown top-level key (the top level is closed)', async () => {
    mockFetch({ ...minimal, projectRows: [] });
    await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow(ValidationError);
  });
});
