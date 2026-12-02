// The shared factories build contract objects: every default object, the
// assembly fixture and contract/fixtures/minimal.json validate against
// contract/dashboard-data.schema.json.
//
// Validator: ajv 6, already installed as a dependency of the toolchain. It
// implements JSON Schema draft-07; the contract's keywords ($defs references,
// enum, pattern, multipleOf, minimum, maximum, required, additionalProperties)
// mean the same in draft-07, so the schema compiles once its 2020-12 `$schema`
// and `$id` keys are set aside.

import { describe, it, expect } from 'vitest';
import Ajv from 'ajv';
import schemaJson from '../../../contract/dashboard-data.schema.json';
import minimal from '../../../contract/fixtures/minimal.json';
import { makeTask, makeProject, makeDashboardData } from '../fixtures/factories';
import { fixtureData } from '../assembly/fixtures/gantt-assembly-data';

function compileContract() {
  const schema: Record<string, unknown> = { ...schemaJson };
  delete schema.$schema;
  delete schema.$id;
  const ajv = new Ajv({ allErrors: true });
  return ajv.compile(schema);
}

const validate = compileContract();

function errorsOf(data: unknown): string[] {
  const ok = validate(data);
  if (ok) return [];
  return (validate.errors ?? []).map((e) => `${e.dataPath} ${e.message ?? ''}`);
}

describe('contract factories', () => {
  it('validator accepts contract/fixtures/minimal.json (positive control)', () => {
    expect(errorsOf(minimal)).toEqual([]);
  });

  it('validator rejects a planted error: a task without its title', () => {
    const broken = JSON.parse(JSON.stringify(minimal)) as { tasks: Record<string, unknown>[] };
    delete broken.tasks[0]!.title;
    expect(errorsOf(broken).length).toBeGreaterThan(0);
  });

  it('validator rejects a planted error: an instant without Z', () => {
    const data = makeDashboardData({ dataDate: '2026-11-16T14:00:00' });
    expect(errorsOf(data).length).toBeGreaterThan(0);
  });

  it('makeDashboardData with a default task and project validates', () => {
    const data = makeDashboardData({
      projects: [makeProject({ id: 'p0000000', name: 'P' })],
      tasks: [makeTask({ id: 'p0000001', project: 'p0000000', title: 'T' })],
    });
    expect(errorsOf(data)).toEqual([]);
  });

  it('an empty makeDashboardData validates', () => {
    expect(errorsOf(makeDashboardData())).toEqual([]);
  });

  it('the assembly fixture validates', () => {
    expect(errorsOf(fixtureData)).toEqual([]);
  });
});
