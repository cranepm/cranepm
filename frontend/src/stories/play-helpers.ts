// Helpers for the play functions of confirmed stories: each play function asserts the
// visual state the user confirmed, so a story fails when that state breaks.

import { expect } from 'storybook/test';

/** A '#rrggbb' token as the browser reports a computed colour: 'rgb(r, g, b)'. */
export function rgb(hex: string): string {
  const n = parseInt(hex.replace('#', ''), 16);
  return `rgb(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255})`;
}

/** A computed style property of an element. */
export function computed(el: Element, property: string): string {
  return getComputedStyle(el).getPropertyValue(property);
}

/** Asserts that a computed colour property equals a colour token. */
export async function expectColour(el: Element, property: string, hex: string): Promise<void> {
  await expect(computed(el, property)).toBe(rgb(hex));
}
