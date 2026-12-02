// The text on a task's fill: of the design
// tokens' light text and dark ground, the one with the higher contrast against the fill, so the rule
// holds for every status colour the tokens hold.
import { describe, expect, it } from 'vitest';
import { contrast, luminance, textOn } from '../../src/utils/taskEncoding';
import {
  bgCard, bgDeep, bgHover, bgPage, bgSelected, cancelled, done, inProgress, link, notStarted, statusColors, textPrimary,
} from '../../src/tokens';

describe('textOn', () => {
  it('reads WCAG luminance and contrast: black on white is 21 to 1', () => {
    expect([luminance('#000000'), luminance('#ffffff')]).toEqual([0, 1]);
    expect(contrast('#000000', '#ffffff')).toBeCloseTo(21, 5);
    expect(contrast('#ffffff', '#000000')).toBeCloseTo(21, 5);
  });

  it('puts dark text on the light fills and light text on the dark one', () => {
    expect([notStarted, done, cancelled, inProgress].map(textOn)).toEqual([bgDeep, bgDeep, bgDeep, textPrimary]);
  });

  it('gives the in-progress fill text that reaches WCAG AA, 4.5:1', () => {
    expect(contrast(inProgress, textOn(inProgress))).toBeGreaterThanOrEqual(4.5);
  });

  it('gives every status colour the text with the higher contrast, at least 3.7 to 1', () => {
    for (const fill of Object.values(statusColors)) {
      const other = textOn(fill) === bgDeep ? textPrimary : bgDeep;
      expect(contrast(fill, textOn(fill))).toBeGreaterThan(contrast(fill, other));
      expect(contrast(fill, textOn(fill))).toBeGreaterThan(3.7);
    }
  });
});

// Links and the ids that open a task (the views-last-fixes dispatch): a token of their own, reading at 3:1
// or more on every ground a link sits on: the task detail's and the card's (bgCard), a hovered card's
// (bgHover), a selected card's (bgSelected), and the page's.
describe('the link colour', () => {
  it('reads at 3:1 or more on every ground a link sits on', () => {
    for (const ground of [bgDeep, bgPage, bgCard, bgHover, bgSelected]) {
      expect(contrast(link, ground)).toBeGreaterThanOrEqual(3);
    }
  });

  it('is its own token, so the in-progress fill keeps its blue and its 4.5:1 with its text', () => {
    expect(link).not.toBe(inProgress);
    expect(contrast(inProgress, textOn(inProgress))).toBeGreaterThanOrEqual(4.5);
  });
});
