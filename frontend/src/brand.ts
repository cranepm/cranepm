// The brand's values the dashboard shows, each taken from brand/README.md (Name), their one home;
// tests/test_brand.py checks each against it. The header and the browser tab's title read
// DISPLAY_NAME; the keys the dashboard keeps in the browser start with TECHNICAL_NAME; the header's
// link to the manual opens MANUAL_URL, the Website.
export const DISPLAY_NAME = 'CranePM';
export const TECHNICAL_NAME = 'cranepm';
export const MANUAL_URL = 'https://docs.cranepm.org';

// index.html's <title> as the build writes it: the display name, filled into the empty title
// the page carries, so the name has no second copy there (vite.config.ts).
export function withTitle(html: string): string {
  return html.replace('<title></title>', `<title>${DISPLAY_NAME}</title>`);
}
