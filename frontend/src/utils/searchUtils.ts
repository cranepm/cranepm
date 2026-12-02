// Task search matching: the search box filters what the views show.

interface SearchableTask {
  id: string;
  title: string;
  purpose: string | null;
}

interface SearchOptions {
  caseSensitive?: boolean;
}

// Inline math searches as its plain text: the $ delimiters go, and backslashes go from
// both the text and the query, so "\\chi^2" and "chi^2" both find "$\\chi^2$".
function normalize(value: string): string {
  return value.replace(/\$([^$]*)\$/g, '$1').replace(/\\/g, '');
}

/** True when the query occurs in any of the given texts, honouring match case. */
export function matchesAnyText(
  texts: readonly string[],
  query: string,
  options?: SearchOptions,
): boolean {
  if (!query) return true;
  const caseSensitive = options?.caseSensitive ?? false;
  const plainQuery = normalize(query);
  const normalizedQuery = caseSensitive ? plainQuery : plainQuery.toLowerCase();
  return texts.some((text) => {
    let value = normalize(text);
    if (!caseSensitive) value = value.toLowerCase();
    return value.includes(normalizedQuery);
  });
}

/** True when the query occurs in the task's title, id or purpose (a group may state no purpose). */
export function matchesSearch(
  task: SearchableTask,
  query: string,
  options?: SearchOptions,
): boolean {
  return matchesAnyText([task.title, task.id, task.purpose ?? ''], query, options);
}
