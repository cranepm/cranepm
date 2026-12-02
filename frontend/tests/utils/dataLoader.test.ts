// dataLoader.test.ts
// The loader fetches /dashboard-data.json and checks the contract's top level as the schema
// (contract/dashboard-data.schema.json) states it: each required key present and of its type,
// and no other key (the top level is closed).

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { loadDashboardData, DataLoaderError, ValidationError } from '../../src/utils/dataLoader';
import minimal from '../../../contract/fixtures/minimal.json';
import contractSchema from '../../../contract/dashboard-data.schema.json';
import { makeDashboardData } from '../fixtures/factories';

function respondWith(body: unknown) {
  return { ok: true, json: () => Promise.resolve(body) };
}

describe('dataLoader', () => {
  let mockFetch: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    mockFetch = vi.fn();
    vi.stubGlobal('fetch', mockFetch);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  describe('successful loading', () => {
    it('Returns contract/fixtures/minimal.json unchanged', async () => {
      mockFetch.mockResolvedValueOnce(respondWith(minimal));
      const result = await loadDashboardData('/dashboard-data.json');
      expect(result).toEqual(minimal);
    });

    it('Returns valid data when every list is empty', async () => {
      const empty = makeDashboardData();
      mockFetch.mockResolvedValueOnce(respondWith(empty));
      expect(await loadDashboardData('/dashboard-data.json')).toEqual(empty);
    });
  });

  describe('error classes', () => {
    it('Throws FileNotFoundError when fetch returns 404', async () => {
      mockFetch.mockRejectedValue(Object.assign(new Error('Not Found'), { status: 404 }));
      await expect(loadDashboardData('/missing-file.json')).rejects.toThrow('FileNotFoundError');
      await expect(loadDashboardData('/missing-file.json')).rejects.toBeInstanceOf(DataLoaderError);
    });

    it('Throws ParseError when response body is not valid JSON', async () => {
      mockFetch.mockResolvedValue({ ok: true, json: () => Promise.reject(new SyntaxError('Unexpected token n')) });
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow('ParseError');
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toBeInstanceOf(DataLoaderError);
    });

    it('All error classes include the file path that caused the error', async () => {
      mockFetch.mockRejectedValue(Object.assign(new Error('Not Found'), { status: 404 }));
      const err = await loadDashboardData('/bad-data.json').catch((e: unknown) => e);
      expect(err).toBeInstanceOf(DataLoaderError);
      expect((err as DataLoaderError).path).toBe('/bad-data.json');
    });

    it('Throws ValidationError when the parsed JSON root is not an object', async () => {
      mockFetch.mockResolvedValue(respondWith('a string, not an object'));
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow('ValidationError');
    });

    it('Throws ValidationError when the parsed JSON is null', async () => {
      mockFetch.mockResolvedValueOnce(respondWith(null));
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow('ValidationError');
    });
  });

  describe('top-level fields', () => {
    it.each(['dataDate', 'humanName', 'projects', 'tasks', 'today', 'scheduleSpan', 'fixedBlocks', 'availability'])(
      'Throws ValidationError naming %s when it is missing',
      async (field) => {
        const data: Record<string, unknown> = { ...makeDashboardData() };
        delete data[field];
        mockFetch.mockResolvedValueOnce(respondWith(data));
        const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
        expect(err).toBeInstanceOf(ValidationError);
        expect((err as ValidationError).field).toBe(field);
      },
    );

    it.each(['projects', 'tasks', 'today', 'fixedBlocks', 'availability'])(
      'Throws ValidationError naming %s when it is not an array',
      async (field) => {
        const data: Record<string, unknown> = { ...makeDashboardData(), [field]: 'not an array' };
        mockFetch.mockResolvedValueOnce(respondWith(data));
        const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
        expect((err as ValidationError).field).toBe(field);
      },
    );

    it('Throws ValidationError naming dataDate when it is not a string', async () => {
      mockFetch.mockResolvedValueOnce(respondWith({ ...makeDashboardData(), dataDate: 20261116 }));
      const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect((err as ValidationError).field).toBe('dataDate');
    });

    it('Throws ValidationError naming an unknown top-level key (the contract is closed)', async () => {
      mockFetch.mockResolvedValueOnce(respondWith({ ...makeDashboardData(), projectRows: [] }));
      const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect(err).toBeInstanceOf(ValidationError);
      expect((err as ValidationError).field).toBe('projectRows');
    });

    it('Throws ValidationError naming baseline when it is neither an object nor null, or missing', async () => {
      for (const bad of [{ ...makeDashboardData(), baseline: 'plan' }, { ...makeDashboardData(), baseline: [] }]) {
        mockFetch.mockResolvedValueOnce(respondWith(bad));
        const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
        expect((err as ValidationError).field).toBe('baseline');
      }
      const { baseline: _omitted, ...missing } = makeDashboardData();
      mockFetch.mockResolvedValueOnce(respondWith(missing));
      const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect((err as ValidationError).field).toBe('baseline');
    });

    it('Accepts a saved baseline as an object', async () => {
      const data = makeDashboardData({ baseline: { name: 'plan', savedAt: '2026-11-16T14:00:00Z' } });
      mockFetch.mockResolvedValueOnce(respondWith(data));
      expect(await loadDashboardData('/dashboard-data.json')).toEqual(data);
    });

    it('Reports only the first validation failure when several fields are wrong', async () => {
      mockFetch.mockResolvedValueOnce(respondWith({ tasks: 'not an array' }));
      const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect((err as ValidationError).field).toBe('dataDate');
    });
  });

  describe('the top-level keys come from the schema', () => {
    const SCHEMA_MODULE = '../../../contract/dashboard-data.schema.json';

    afterEach(() => {
      vi.doUnmock(SCHEMA_MODULE);
      vi.resetModules();
    });

    /** The loader as it reads a copy of the schema with a required key `plantedKey` of type `type` added. */
    async function loaderOverPlantedSchema(type: string | string[] = 'array') {
      const planted = structuredClone(contractSchema) as unknown as {
        required: string[];
        properties: Record<string, unknown>;
      };
      planted.required.push('plantedKey');
      planted.properties.plantedKey = { type };
      vi.resetModules();
      vi.doMock(SCHEMA_MODULE, () => ({ default: planted }));
      return import('../../src/utils/dataLoader');
    }

    it('requires a key planted in the schema only, checks its type, and accepts a file that carries it', async () => {
      const loader = await loaderOverPlantedSchema();
      mockFetch.mockResolvedValueOnce(respondWith(makeDashboardData()));
      const missing = await loader.loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect(missing).toBeInstanceOf(loader.ValidationError);
      expect((missing as ValidationError).field).toBe('plantedKey');
      mockFetch.mockResolvedValueOnce(respondWith({ ...makeDashboardData(), plantedKey: 'not an array' }));
      const mistyped = await loader.loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect((mistyped as ValidationError).field).toBe('plantedKey');
      const carried = { ...makeDashboardData(), plantedKey: [] };
      mockFetch.mockResolvedValueOnce(respondWith(carried));
      expect(await loader.loadDashboardData('/dashboard-data.json')).toEqual(carried);
    });

    it('reads a list of types, such as an array or null, for a planted key', async () => {
      const loader = await loaderOverPlantedSchema(['array', 'null']);
      const carried = { ...makeDashboardData(), plantedKey: null };
      mockFetch.mockResolvedValueOnce(respondWith(carried));
      expect(await loader.loadDashboardData('/dashboard-data.json')).toEqual(carried);
      mockFetch.mockResolvedValueOnce(respondWith({ ...makeDashboardData(), plantedKey: 'neither' }));
      const mistyped = await loader.loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
      expect((mistyped as ValidationError).field).toBe('plantedKey');
    });

    it.each(contractSchema.required)(
      'requires %s, a key the real schema requires (positive control: the fixture without it)',
      async (key) => {
        const { [key]: _omitted, ...without } = minimal as Record<string, unknown>;
        mockFetch.mockResolvedValueOnce(respondWith(without));
        const err = await loadDashboardData('/dashboard-data.json').catch((e: unknown) => e);
        expect(err).toBeInstanceOf(ValidationError);
        expect((err as ValidationError).field).toBe(key);
      },
    );
  });

  describe('abort handling', () => {
    it('Forwards the AbortSignal option to the underlying fetch call', async () => {
      const controller = new AbortController();
      const empty = makeDashboardData();
      mockFetch.mockResolvedValueOnce(respondWith(empty));
      const result = await loadDashboardData('/dashboard-data.json', { signal: controller.signal });
      expect(mockFetch).toHaveBeenCalledWith('/dashboard-data.json', { signal: controller.signal });
      expect(result).toEqual(empty);
    });

    it('Re-throws AbortError without wrapping it as FileNotFoundError', async () => {
      const abortError = new Error('The operation was aborted');
      abortError.name = 'AbortError';
      mockFetch.mockRejectedValue(abortError);
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow('AbortError');
      await expect(loadDashboardData('/dashboard-data.json')).rejects.not.toBeInstanceOf(DataLoaderError);
    });

    it('Wraps non-abort fetch errors as FileNotFoundError', async () => {
      mockFetch.mockRejectedValue(new TypeError('Failed to fetch'));
      await expect(loadDashboardData('/dashboard-data.json')).rejects.toThrow('FileNotFoundError');
    });
  });
});
