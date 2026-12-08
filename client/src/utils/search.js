// True when the trimmed, case-insensitive query is a substring of any candidate.
// Callers pass every displayed form of a value (e.g. English and translated name).
export function matchesSearch(query, candidates) {
  const q = (query || '').trim().toLowerCase()
  if (!q) return true
  return candidates.some(c => typeof c === 'string' && c.toLowerCase().includes(q))
}
