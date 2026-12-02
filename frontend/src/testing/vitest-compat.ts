// Expose `jest` global for @testing-library compatibility.
// @testing-library/react's asyncWrapper and waitFor use `jest.advanceTimersByTime`
// to drain faked setTimeout timers. Without this, waitFor hangs when
// vi.useFakeTimers() is active because the library can't detect Vitest's
// fake timers (it checks for a `jest` global that Vitest doesn't provide).
import { vi, afterEach } from 'vitest';

(globalThis as Record<string, unknown>).jest = vi;

// Polyfill MessageChannel for jsdom.
// jsdom 28 does not provide MessageChannel, but React 18's scheduler
// requires it. Without it, React falls back to setTimeout for scheduling.
// When vi.useFakeTimers() fakes setTimeout, React's scheduler hangs because
// its internal setTimeout callbacks never fire. Import Node.js native
// MessageChannel which is NOT affected by fake timers.
// @ts-expect-error Node.js built-in module; @types/node not installed
import { MessageChannel as NodeMessageChannel } from 'node:worker_threads';
if (typeof globalThis.MessageChannel === 'undefined') {
  (globalThis as any).MessageChannel = NodeMessageChannel;
}


// Restore real timers after each test to prevent cascading failures.
// If a test calls vi.useFakeTimers() and then times out before calling
// vi.useRealTimers(), subsequent tests using userEvent.click() would hang
// because userEvent internally uses setTimeout which remains faked.
afterEach(() => {
  vi.useRealTimers();
});

// Normalize named CSS colors in CSSStyleDeclaration property getters.
// jsdom 28+ preserves named colors (e.g. 'white') in element.style but
// normalizes them to rgb() in getComputedStyle. jest-dom's toHaveStyle
// compares element.style (expected) against getComputedStyle (received),
// causing named-color assertions like toHaveStyle({ color: 'white' }) to
// fail. This patch normalizes the getter so both sides return rgb().
const namedColorRgb: Record<string, string> = {
  white: 'rgb(255, 255, 255)',
  black: 'rgb(0, 0, 0)',
  transparent: 'rgba(0, 0, 0, 0)',
};

const colorProps = ['color', 'backgroundColor', 'borderColor'] as const;
for (const prop of colorProps) {
  const desc = Object.getOwnPropertyDescriptor(CSSStyleDeclaration.prototype, prop);
  if (desc?.get) {
    const origGet = desc.get;
    Object.defineProperty(CSSStyleDeclaration.prototype, prop, {
      get() {
        const val = origGet.call(this);
        return namedColorRgb[val] ?? val;
      },
      set: desc.set,
      configurable: true,
      enumerable: true,
    });
  }
}

// Patch getComputedStyle to fall back to inline style for CSS variable
// values on shorthand border properties. jsdom 28 does not resolve CSS
// variables in getComputedStyle for shorthand properties like borderColor
// (it returns the initial value instead). jest-dom's toHaveStyle uses
// getComputedStyle, so assertions like toHaveStyle({ borderColor: 'var(--x)' })
// fail even when the element has borderColor set to 'var(--x)' in its
// inline style. This patch wraps getComputedStyle to return a Proxy that
// falls back to the element's inline style for CSS variable values.
const origGetComputedStyle = window.getComputedStyle;
window.getComputedStyle = function patchedGetComputedStyle(
  element: Element,
  pseudoElt?: string | null,
): CSSStyleDeclaration {
  const computed = origGetComputedStyle.call(this, element, pseudoElt);
  const inlineStyle = (element as HTMLElement).style;

  return new Proxy(computed, {
    get(target, prop, receiver) {
      const val = Reflect.get(target, prop, receiver);
      // For borderColor: if the computed value is NOT a var() reference
      // but the inline style IS, prefer the inline value.
      if (prop === 'borderColor') {
        const inlineVal = inlineStyle.borderColor;
        if (inlineVal && inlineVal.startsWith('var(') &&
            (!val || !val.startsWith?.('var('))) {
          return inlineVal;
        }
      }
      // For border shorthand: jsdom's getComputedStyle does not return
      // shorthand properties (returns ''). Fall back to inline style
      // value so toHaveStyle({ border: 'none' }) works correctly.
      if (prop === 'border') {
        if (!val && inlineStyle.border) {
          return inlineStyle.border;
        }
      }
      // For getPropertyValue, wrap to also handle border-color and border
      if (prop === 'getPropertyValue') {
        return function patchedGetPropertyValue(name: string): string {
          const result = target.getPropertyValue(name);
          if (name === 'border-color' || name === 'borderColor') {
            const inlineVal = inlineStyle.borderColor;
            if (inlineVal && inlineVal.startsWith('var(') &&
                (!result || !result.startsWith('var('))) {
              return inlineVal;
            }
          }
          if (name === 'border') {
            if (!result && inlineStyle.border) {
              return inlineStyle.border;
            }
          }
          return result;
        };
      }
      return typeof val === 'function' ? val.bind(target) : val;
    },
  });
};
