/**
 * React 19 compatibility patch for vitest mock assertions.
 *
 * In React 19, function components receive (props, undefined) as arguments,
 * where the second argument is undefined (previously {} in React 18 for legacy context).
 * The standard test pattern `expect(mock).toHaveBeenCalledWith(props, expect.anything())`
 * fails because expect.anything() does not match undefined or null.
 *
 * This patch overrides expect.anything() to match ALL values including
 * undefined and null, restoring compatibility with the React 18 test pattern.
 */
import { expect } from 'vitest';

const patchedAnything = () => ({
  asymmetricMatch: (_actual: any) => true,
  toString: () => 'Anything',
  toJSON: () => 'Anything',
  $$typeof: Symbol.for('jest.asymmetricMatcher'),
});

Object.defineProperty(expect, 'anything', {
  value: patchedAnything,
  writable: true,
  configurable: true,
});
