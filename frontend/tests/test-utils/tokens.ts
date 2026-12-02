import { tokenMap } from '@/tokens';

/**
 * Resolve a CSS variable name to its hex value for test assertions.
 * Used by token_value assertion type.
 *
 * @param token CSS variable name (e.g., '--selection')
 * @returns Hex color string (e.g., '#f0e442')
 * @throws If token name is not in the token map
 */
export function resolveToken(token: string): string {
  const value = tokenMap[token];
  if (!value) {
    throw new Error(
      `Unknown design token: ${token}. ` +
      `Valid tokens: ${Object.keys(tokenMap).join(', ')}`
    );
  }
  return value;
}
