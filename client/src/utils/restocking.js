import { NICE_CEIL_MULTIPLIERS, BUDGET_STEP_DIVISOR, DEFAULT_BUDGET_FRACTION } from '../constants'

// Round a positive amount up to a "clean" slider bound: the next value of the form
// 1, 2 or 5 times a power of ten (e.g. 18,523 -> 20,000; 3,400 -> 5,000).
export const niceCeil = (value) => {
  if (value <= 0) return 0
  const magnitude = Math.pow(10, Math.floor(Math.log10(value)))
  const step = NICE_CEIL_MULTIPLIERS.find(m => m * magnitude >= value)
  return step * magnitude
}

const hasUnitCost = (item) => typeof item.unitCost === 'number' && item.unitCost > 0

// Items with a positive shortfall (forecasted demand minus current stock).
// Stock and unit cost come from the inventory when the SKU exists there (stock summed
// across warehouses); otherwise from the stock/cost fields of the demand forecast itself.
// Returns the priced candidates and the number of short items left out for lack of a unit cost.
export const buildCandidates = (forecasts, inventory) => {
  const short = forecasts
    .map(forecast => {
      const matches = inventory.filter(item => item.sku === forecast.item_sku)
      const stock = matches.length > 0
        ? matches.reduce((sum, item) => sum + item.quantity_on_hand, 0)
        : (forecast.current_stock ?? 0)
      const unitCost = matches.length > 0 ? matches[0].unit_cost : forecast.unit_cost
      return {
        sku: forecast.item_sku,
        name: forecast.item_name,
        stock,
        forecast: forecast.forecasted_demand,
        shortfall: Math.max(0, forecast.forecasted_demand - stock),
        unitCost
      }
    })
    .filter(item => item.shortfall > 0)

  const candidates = short
    // Items without a known unit cost cannot be priced, so they are left out
    .filter(hasUnitCost)
    // Most urgent first: largest shortfall in units; SKU breaks ties deterministically
    .sort((a, b) => b.shortfall - a.shortfall || a.sku.localeCompare(b.sku))

  return { candidates, excludedCount: short.length - candidates.length }
}

// Cost of covering every shortfall in full: the top of the budget range
export const fullRestockCost = (candidates) => {
  return candidates.reduce((sum, item) => sum + item.shortfall * item.unitCost, 0)
}

export const budgetMax = (fullCost) => niceCeil(fullCost)

export const budgetStep = (max) => Math.max(1, max / BUDGET_STEP_DIVISOR)

// Default budget: a fraction of the full restock cost, snapped to the slider step,
// so the page opens on a real trade-off between items
export const defaultBudget = (fullCost, step) => {
  return Math.round(fullCost * DEFAULT_BUDGET_FRACTION / step) * step
}

// Greedy fill in priority order: each item gets as many units as the remaining budget
// allows (up to its shortfall). An item that only partly fits gets a partial quantity,
// and cheaper items further down the list can still use leftover budget.
// Amounts are compared in integer cents to avoid floating-point drift.
export const fillBudget = (candidates, budget) => {
  let remainingCents = Math.round(budget * 100)
  return candidates.map(item => {
    const unitCents = Math.round(item.unitCost * 100)
    const quantity = Math.min(item.shortfall, Math.floor(remainingCents / unitCents))
    remainingCents -= quantity * unitCents
    return { ...item, quantity, lineTotal: (quantity * unitCents) / 100 }
  })
}
