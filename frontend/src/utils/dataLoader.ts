// Loads the dashboard data file and checks its top level against the contract's schema.

import contractSchema from '../../../contract/dashboard-data.schema.json';

export class DataLoaderError extends Error {
  public readonly path: string;

  constructor(message: string, path: string) {
    super(message);
    this.name = 'DataLoaderError';
    this.path = path;
  }
}

export class FileNotFoundError extends DataLoaderError {
  constructor(path: string, cause?: Error) {
    super(`FileNotFoundError: ${path}`, path);
    this.name = 'FileNotFoundError';
    (this as unknown as { cause: unknown }).cause = cause;
  }
}

export class ParseError extends DataLoaderError {
  constructor(path: string, cause?: Error) {
    super(`ParseError: ${path}`, path);
    this.name = 'ParseError';
    (this as unknown as { cause: unknown }).cause = cause;
  }
}

export class ValidationError extends DataLoaderError {
  public readonly field?: string;

  constructor(path: string, field?: string) {
    super(`ValidationError: ${path}${field ? ` (field: ${field})` : ''}`, path);
    this.name = 'ValidationError';
    this.field = field;
  }
}

// The top-level keys, which of them are required, their JSON types and whether the top level is
// closed are read from contract/dashboard-data.schema.json itself, so a key the schema gains is
// checked here with no edit to this file.

/** A schema node, as far as the loader reads one: its JSON type, a reference, or alternatives. */
interface SchemaNode {
  type?: string | string[];
  $ref?: string;
  oneOf?: SchemaNode[];
  anyOf?: SchemaNode[];
}

/** The schema's top level, as far as the loader reads it. */
interface ContractSchema {
  required?: string[];
  properties: Record<string, SchemaNode>;
  additionalProperties?: boolean;
  $defs?: Record<string, SchemaNode>;
}

const CONTRACT = contractSchema as unknown as ContractSchema;

/** A value's JSON type, as JSON Schema names it. */
function jsonType(value: unknown): string {
  if (value === null) return 'null';
  if (Array.isArray(value)) return 'array';
  if (typeof value === 'number') return Number.isInteger(value) ? 'integer' : 'number';
  return typeof value;
}

/**
 * Whether `value`'s JSON type is one `node` allows, following a reference into the schema's
 * `$defs` and trying each alternative. Only the type is checked, not what lies within it.
 */
function hasSchemaType(node: SchemaNode, value: unknown, defs: Record<string, SchemaNode>): boolean {
  if (node.$ref !== undefined) {
    const target = defs[node.$ref.replace('#/$defs/', '')];
    return target !== undefined && hasSchemaType(target, value, defs);
  }
  const alternatives = node.oneOf ?? node.anyOf;
  if (alternatives !== undefined) return alternatives.some((alt) => hasSchemaType(alt, value, defs));
  if (node.type === undefined) return true;
  const type = jsonType(value);
  const allowed = Array.isArray(node.type) ? node.type : [node.type];
  return allowed.includes(type) || (type === 'integer' && allowed.includes('number'));
}

/**
 * The first top-level key that breaks the schema, or null: a required key missing, a key of the
 * wrong type, then a key the closed top level does not name.
 */
function firstTopLevelError(obj: Record<string, unknown>, contract: ContractSchema): string | null {
  const defs = contract.$defs ?? {};
  const missing = (contract.required ?? []).find((key) => !(key in obj));
  if (missing !== undefined) return missing;
  const mistyped = Object.keys(contract.properties).find(
    (key) => key in obj && !hasSchemaType(contract.properties[key]!, obj[key], defs),
  );
  if (mistyped !== undefined) return mistyped;
  if (contract.additionalProperties === false) {
    const unknown = Object.keys(obj).find((key) => !(key in contract.properties));
    if (unknown !== undefined) return unknown;
  }
  return null;
}

export interface LoadOptions {
  signal?: AbortSignal;
}

export async function loadDashboardData(
  path: string,
  options?: LoadOptions,
): Promise<Record<string, unknown>> {
  let response: Response;
  try {
    response = await fetch(path, options?.signal ? { signal: options.signal } : undefined);
  } catch (err: unknown) {
    // An abort stays an AbortError, so the caller can tell it from a missing file.
    if (err instanceof Error && err.name === 'AbortError') {
      const abortErr = new Error(err.name);
      abortErr.name = err.name;
      throw abortErr;
    }
    // fetch rejects only when the request fails, never on an HTTP error status.
    throw new FileNotFoundError(path, err as Error);
  }

  let data: unknown;
  try {
    data = await response.json();
  } catch (err: unknown) {
    throw new ParseError(path, err as Error);
  }

  if (data === null || typeof data !== 'object' || Array.isArray(data)) {
    throw new ValidationError(path);
  }

  const obj = data as Record<string, unknown>;

  const field = firstTopLevelError(obj, CONTRACT);
  if (field !== null) {
    throw new ValidationError(path, field);
  }

  // The data is returned as the file holds it: nothing is normalized.
  return obj;
}
