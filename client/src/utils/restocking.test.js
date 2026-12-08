import { describe, it, expect } from 'vitest'
import {
  niceCeil,
  buildCandidates,
  fullRestockCost,
  budgetMax,
  budgetStep,
  defaultBudget,
  fillBudget
} from './restocking'

const forecast = (sku, demand, extra = {}) => ({
  item_sku: sku,
  item_name: `Item ${sku}`,
  forecasted_demand: demand,
  ...extra
})

const stock = (sku, quantity, unitCost, location = 'San Francisco') => ({
  sku,
  quantity_on_hand: quantity,
  unit_cost: unitCost,
  location
})

const candidate = (sku, shortfall, unitCost) => ({ sku, shortfall, unitCost })

describe('buildCandidates', () => {
  it('orders by largest shortfall, then SKU on ties', () => {
    const { candidates } = buildCandidates(
      [forecast('C', 10), forecast('B', 50), forecast('A', 10)],
      [stock('A', 0, 1), stock('B', 0, 1), stock('C', 0, 1)]
    )
    expect(candidates.map(c => c.sku)).toEqual(['B', 'A', 'C'])
  })

  it('sums stock across warehouses and drops items without a shortfall', () => {
    const { candidates } = buildCandidates(
      [forecast('A', 100), forecast('B', 10)],
      [stock('A', 30, 2), stock('A', 20, 2, 'London'), stock('B', 10, 2)]
    )
    expect(candidates).toHaveLength(1)
    expect(candidates[0]).toMatchObject({ sku: 'A', stock: 50, shortfall: 50 })
  })

  it('prefers inventory stock and cost over the forecast fields', () => {
    const { candidates } = buildCandidates(
      [forecast('A', 100, { current_stock: 90, unit_cost: 99 })],
      [stock('A', 40, 3)]
    )
    expect(candidates[0]).toMatchObject({ stock: 40, shortfall: 60, unitCost: 3 })
  })

  it('falls back to the forecast fields when the SKU is not in inventory', () => {
    const { candidates } = buildCandidates(
      [forecast('A', 100, { current_stock: 90, unit_cost: 4 })],
      []
    )
    expect(candidates[0]).toMatchObject({ stock: 90, shortfall: 10, unitCost: 4 })
  })

  it('excludes short items without a unit cost and counts them', () => {
    const { candidates, excludedCount } = buildCandidates(
      [forecast('A', 10), forecast('B', 10, { unit_cost: 0 }), forecast('C', 10, { unit_cost: 5 }), forecast('D', 0)],
      []
    )
    expect(candidates.map(c => c.sku)).toEqual(['C'])
    expect(excludedCount).toBe(2)
  })

  it('reports zero excluded items when every short item is priced', () => {
    const { excludedCount } = buildCandidates([forecast('A', 10)], [stock('A', 0, 1)])
    expect(excludedCount).toBe(0)
  })
})

describe('fillBudget', () => {
  it('gives a partial quantity to the item that only partly fits', () => {
    const lines = fillBudget([candidate('A', 10, 10), candidate('B', 5, 10)], 125)
    expect(lines.map(l => l.quantity)).toEqual([10, 2])
    expect(lines.map(l => l.lineTotal)).toEqual([100, 20])
  })

  it('lets cheaper items further down use the leftover budget', () => {
    const lines = fillBudget(
      [candidate('A', 10, 10), candidate('B', 10, 50), candidate('C', 10, 1)],
      130
    )
    expect(lines.map(l => l.quantity)).toEqual([10, 0, 10])
  })

  it('funds nothing with a zero budget', () => {
    const lines = fillBudget([candidate('A', 10, 10), candidate('B', 5, 1)], 0)
    expect(lines.map(l => l.quantity)).toEqual([0, 0])
    expect(lines.every(l => l.lineTotal === 0)).toBe(true)
  })

  it('compares amounts in cents without floating-point drift', () => {
    const lines = fillBudget([candidate('A', 3, 0.1)], 0.3)
    expect(lines[0].quantity).toBe(3)
    expect(lines[0].lineTotal).toBe(0.3)
  })
})

describe('niceCeil', () => {
  it('rounds up to 1, 2 or 5 times a power of ten', () => {
    expect(niceCeil(18523)).toBe(20000)
    expect(niceCeil(3400)).toBe(5000)
    expect(niceCeil(1000)).toBe(1000)
    expect(niceCeil(6000)).toBe(10000)
  })

  it('returns 0 for non-positive values', () => {
    expect(niceCeil(0)).toBe(0)
    expect(niceCeil(-5)).toBe(0)
  })
})

describe('budget range', () => {
  it('sums the full restock cost', () => {
    expect(fullRestockCost([candidate('A', 10, 2.5), candidate('B', 4, 10)])).toBe(65)
  })

  it('uses a 1% slider step of the nice maximum', () => {
    expect(budgetMax(18523)).toBe(20000)
    expect(budgetStep(20000)).toBe(200)
    expect(budgetStep(0)).toBe(1)
  })

  it('defaults to half the full cost snapped to the step', () => {
    // 18,523 / 2 = 9,261.5 -> nearest multiple of 200 is 9,200
    expect(defaultBudget(18523, budgetStep(budgetMax(18523)))).toBe(9200)
    expect(defaultBudget(0, 1)).toBe(0)
  })
})
