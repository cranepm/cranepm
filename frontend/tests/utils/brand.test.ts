import { describe, it, expect } from 'vitest';
import { DISPLAY_NAME, withTitle } from '../../src/brand';
import page from '../../index.html?raw';

// The browser tab's title is the display name the header shows, filled from the one constant
// (src/brand.ts) into the empty title index.html carries.
describe('the browser tab title', () => {
  it('is the display name once the build fills index.html', () => {
    expect(withTitle(page)).toContain(`<title>${DISPLAY_NAME}</title>`);
  });

  it('holds no copy of the name in index.html itself', () => {
    expect(page).toContain('<title></title>');
  });

  it('planted: a page that carries a title of its own keeps it, so the check above can fail', () => {
    expect(withTitle(page.replace('<title></title>', '<title>PM' + ' Dashboard</title>'))).not.toContain(
      `<title>${DISPLAY_NAME}</title>`,
    );
  });
});
