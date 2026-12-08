<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card controls">
        <div class="control budget-control">
          <label class="control-label" for="budget-slider">{{ t('restocking.budget') }}</label>
          <div class="budget-value">{{ formatMoney(budget) }}</div>
          <input
            id="budget-slider"
            v-model.number="budget"
            type="range"
            class="budget-slider"
            min="0"
            :max="budgetMax"
            :step="budgetStep"
          />
          <div class="slider-scale">
            <span>{{ formatMoney(0) }}</span>
            <span>{{ formatMoney(budgetMax) }}</span>
          </div>
        </div>
        <div class="control">
          <label class="control-label" for="destination-warehouse">{{ t('restocking.warehouse') }}</label>
          <select id="destination-warehouse" v-model="warehouse" class="warehouse-select">
            <option v-for="wh in warehouseOptions" :key="wh.value" :value="wh.value">
              {{ t(wh.labelKey) }}
            </option>
          </select>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ formatMoney(orderTotal) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(budget - orderTotal) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.itemsFunded') }}</div>
          <div class="stat-value">{{ fundedLines.length }} / {{ recommendations.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }}</h3>
          <button
            class="place-order-btn"
            :disabled="fundedLines.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="successMessage" class="notice success-notice">{{ successMessage }}</div>
        <div v-if="submitError" class="error">{{ submitError }}</div>

        <div v-if="recommendations.length === 0" class="empty">{{ t('restocking.noShortfall') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th class="num">{{ t('restocking.table.currentStock') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.recommendedQty') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="line in recommendations"
                :key="line.sku"
                :class="{ unfunded: line.quantity === 0 }"
              >
                <td>{{ translateProductName(line.name) }}</td>
                <td><strong>{{ line.sku }}</strong></td>
                <td class="num">{{ line.stock.toLocaleString() }}</td>
                <td class="num">{{ line.forecast.toLocaleString() }}</td>
                <td class="num">{{ line.shortfall.toLocaleString() }}</td>
                <td class="num">
                  <span v-if="line.quantity > 0">{{ line.quantity.toLocaleString() }}</span>
                  <span v-else class="badge danger">{{ t('restocking.notFunded') }}</span>
                </td>
                <td class="num">{{ formatMoney(line.unitCost, 2) }}</td>
                <td class="num"><strong>{{ formatMoney(line.lineTotal, 2) }}</strong></td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <td colspan="7" class="num total-label">
                  {{ t('restocking.orderTotal') }} / {{ t('restocking.budget') }}
                </td>
                <td class="num">
                  <strong>{{ formatMoney(orderTotal, 2) }}</strong> / {{ formatMoney(budget) }}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

// Round a positive amount up to a "clean" slider bound: the next value of the form
// 1, 2 or 5 times a power of ten (e.g. 18,523 -> 20,000; 3,400 -> 5,000).
const niceCeil = (value) => {
  if (value <= 0) return 0
  const magnitude = Math.pow(10, Math.floor(Math.log10(value)))
  const step = [1, 2, 5, 10].find(m => m * magnitude >= value)
  return step * magnitude
}

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const inventory = ref([])
    const budget = ref(0)
    const warehouse = ref('San Francisco')
    const submitting = ref(false)
    const submitError = ref(null)
    const successMessage = ref('')

    const warehouseOptions = [
      { value: 'San Francisco', labelKey: 'warehouses.sanFrancisco' },
      { value: 'London', labelKey: 'warehouses.london' },
      { value: 'Tokyo', labelKey: 'warehouses.tokyo' }
    ]

    // Items with a positive shortfall (forecasted demand minus current stock).
    // Stock and unit cost come from /api/inventory when the SKU exists there (stock summed
    // across warehouses); otherwise from the stock/cost fields of the demand forecast itself.
    const candidates = computed(() => {
      return forecasts.value
        .map(forecast => {
          const matches = inventory.value.filter(item => item.sku === forecast.item_sku)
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
        // Items without a known unit cost cannot be priced, so they are left out
        .filter(item => item.shortfall > 0 && typeof item.unitCost === 'number' && item.unitCost > 0)
        // Most urgent first: largest shortfall in units; SKU breaks ties deterministically
        .sort((a, b) => b.shortfall - a.shortfall || a.sku.localeCompare(b.sku))
    })

    // Cost of covering every shortfall in full: the top of the budget range
    const fullRestockCost = computed(() => {
      return candidates.value.reduce((sum, item) => sum + item.shortfall * item.unitCost, 0)
    })

    const budgetMax = computed(() => niceCeil(fullRestockCost.value))
    const budgetStep = computed(() => Math.max(1, budgetMax.value / 100))

    // Greedy fill in priority order: each item gets as many units as the remaining budget
    // allows (up to its shortfall). An item that only partly fits gets a partial quantity,
    // and cheaper items further down the list can still use leftover budget.
    // Amounts are compared in integer cents to avoid floating-point drift.
    const recommendations = computed(() => {
      let remainingCents = Math.round(budget.value * 100)
      return candidates.value.map(item => {
        const unitCents = Math.round(item.unitCost * 100)
        const quantity = Math.min(item.shortfall, Math.floor(remainingCents / unitCents))
        remainingCents -= quantity * unitCents
        return { ...item, quantity, lineTotal: (quantity * unitCents) / 100 }
      })
    })

    const fundedLines = computed(() => recommendations.value.filter(line => line.quantity > 0))

    const orderTotal = computed(() => {
      return fundedLines.value.reduce((sum, line) => sum + Math.round(line.lineTotal * 100), 0) / 100
    })

    const formatMoney = (amount, decimals = 0) => {
      return formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const loadData = async () => {
      try {
        loading.value = true
        error.value = null
        const [demandData, inventoryData] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory()
        ])
        forecasts.value = demandData
        inventory.value = inventoryData
        // Default budget: half of the full restock cost, snapped to the slider step,
        // so the page opens on a real trade-off between items
        budget.value = Math.round(fullRestockCost.value / 2 / budgetStep.value) * budgetStep.value
      } catch (err) {
        error.value = 'Failed to load restocking data: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      try {
        submitting.value = true
        submitError.value = null
        successMessage.value = ''
        const order = await api.createRestockingOrder({
          warehouse: warehouse.value,
          budget: budget.value,
          items: fundedLines.value.map(line => ({
            sku: line.sku,
            name: line.name,
            quantity: line.quantity,
            unit_cost: line.unitCost
          }))
        })
        successMessage.value = t('restocking.orderPlaced', {
          number: order.order_number,
          date: formatDate(order.expected_delivery)
        })
      } catch (err) {
        submitError.value = t('restocking.orderFailed') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadData)

    return {
      t,
      loading,
      error,
      budget,
      budgetMax,
      budgetStep,
      warehouse,
      warehouseOptions,
      recommendations,
      fundedLines,
      orderTotal,
      submitting,
      submitError,
      successMessage,
      placeOrder,
      formatMoney,
      translateProductName
    }
  }
}
</script>

<style scoped>
.controls {
  display: grid;
  grid-template-columns: 1fr 260px;
  gap: 2rem;
  align-items: start;
}

.control {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.control-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
}

.warehouse-select {
  padding: 0.5rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  background: white;
  color: #0f172a;
  font-size: 0.875rem;
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.notice {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.success-notice {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
}

.empty {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}

tr.unfunded td {
  color: #94a3b8;
}

tfoot td {
  border-top: 2px solid #e2e8f0;
  color: #0f172a;
}

.total-label {
  font-weight: 600;
  color: #475569;
}
</style>
