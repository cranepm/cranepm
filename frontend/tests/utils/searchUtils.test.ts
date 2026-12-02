// searchUtils.test.ts
// matchesSearch: the search box matches a task's title, id or purpose (display filter).

import { describe, it, expect } from 'vitest';
import { matchesSearch } from '../../src/utils/searchUtils';

function task(title: string, slug = 'p-1', purpose = 'Purpose TBD') {
  return { title, id: slug, purpose };
}

describe('searchUtils', () => {
  describe('field matching', () => {
    it('Returns true when query matches the task title', () => {
      expect(matchesSearch(task('Design review meeting'), 'Design review')).toBe(true);
    });

    it('Returns true when query matches the task slug', () => {
      expect(matchesSearch(task('Fitting module', 'fx-12'), 'fx-12')).toBe(true);
    });

    it('Returns true when query matches the task purpose', () => {
      expect(matchesSearch(task('Collect data', 'p-2', 'Feed the anomaly analysis'), 'anomaly')).toBe(true);
    });

    it('Returns false when query matches none of title, slug and purpose', () => {
      expect(matchesSearch(task('Design review', 'p-3', 'Check the figures'), 'telescope')).toBe(false);
    });
  });

  describe('case sensitivity', () => {
    it('Matches when query is lowercase and field value has mixed case', () => {
      expect(matchesSearch(task('Solar Wind Analysis'), 'solar wind')).toBe(true);
    });

    it('Matches when query is uppercase and field value has mixed case', () => {
      expect(matchesSearch(task('Solar Wind Analysis'), 'SOLAR')).toBe(true);
    });

    it('Does not match when case sensitivity is enabled and case differs', () => {
      expect(matchesSearch(task('Solar Wind Analysis'), 'solar', { caseSensitive: true })).toBe(false);
    });
  });

  describe('substring matching', () => {
    it('Matches query appearing in the middle of a field value', () => {
      expect(matchesSearch(task('Proton density fitting'), 'density')).toBe(true);
    });

    it('Matches query appearing at the end of a field value', () => {
      expect(matchesSearch(task('Proton density fitting'), 'fitting')).toBe(true);
    });
  });

  describe('katex stripping', () => {
    it('Strips $...$ KaTeX delimiters from field values before matching', () => {
      expect(matchesSearch(task('Compute $\\chi^2$ fit'), '\\chi^2 fit')).toBe(true);
    });

    it('User query without dollar signs matches task with KaTeX content', () => {
      expect(matchesSearch(task('Plot $T_p$ histogram'), 'T_p histogram')).toBe(true);
    });
  });

  describe('special characters', () => {
    it('Handles regex metacharacters in query without throwing errors', () => {
      expect(() => matchesSearch(task('Regex test'), '.*[(')).not.toThrow();
      expect(matchesSearch(task('Regex test'), '.*[(')).toBe(false);
    });

    it('Matches literal special characters in task fields', () => {
      expect(matchesSearch(task('Fit (v2) [draft]'), '(v2) [draft]')).toBe(true);
    });
  });

  describe('boundary cases', () => {
    it('Empty search query matches every task', () => {
      expect(matchesSearch(task('Anything'), '')).toBe(true);
    });
  });
});
