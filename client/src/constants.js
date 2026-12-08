// Locale keys under `months.*`, indexed by zero-based month number
export const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

// Height of the tallest bar in the Reports monthly revenue chart
export const REPORTS_BAR_MAX_HEIGHT_PX = 200

// Restocking budget slider: the upper bound is rounded up to 1, 2, 5 or 10 times a power of ten
export const NICE_CEIL_MULTIPLIERS = [1, 2, 5, 10]

// Restocking budget slider step = max / divisor (100 -> 1% of the range)
export const BUDGET_STEP_DIVISOR = 100

// Restocking default budget, as a fraction of the full restock cost
export const DEFAULT_BUDGET_FRACTION = 1 / 2
