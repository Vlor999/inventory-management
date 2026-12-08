import { describe, it, expect } from 'vitest'
import { matchesSearch } from './search'

describe('matchesSearch', () => {
  it('matches an empty or blank query', () => {
    expect(matchesSearch('', ['Widget'])).toBe(true)
    expect(matchesSearch('   ', ['Widget'])).toBe(true)
  })

  it('matches case-insensitively after trimming', () => {
    expect(matchesSearch('  wIdG ', ['Widget'])).toBe(true)
  })

  it('matches the translated name when the source name does not', () => {
    expect(matchesSearch('温度', ['Temperature Sensor', '温度センサー'])).toBe(true)
  })

  it('rejects when no candidate contains the query', () => {
    expect(matchesSearch('motor', ['Temperature Sensor', '温度センサー'])).toBe(false)
  })

  it('ignores missing candidates', () => {
    expect(matchesSearch('x', [undefined, null])).toBe(false)
  })
})
