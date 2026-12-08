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
            <option v-for="wh in warehouseOptions" :key="wh.name" :value="wh.name">
              {{ translateWarehouse(wh.name) }}
            </option>
          </select>
          <div v-if="selectedWarehouse" class="lead-time">
            {{ t('restocking.leadTime', { days: selectedWarehouse.lead_time_days }) }}
          </div>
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
        <div v-if="excludedCount > 0" class="excluded-note">
          {{ t('restocking.excludedNoCost', { count: excludedCount }) }}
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
import {
  buildCandidates,
  fullRestockCost as computeFullRestockCost,
  budgetMax as computeBudgetMax,
  budgetStep as computeBudgetStep,
  defaultBudget,
  fillBudget
} from '../utils/restocking'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const inventory = ref([])
    const budget = ref(0)
    const warehouseOptions = ref([])
    const warehouse = ref('')
    const submitting = ref(false)
    const submitError = ref(null)
    const successMessage = ref('')

    const selectedWarehouse = computed(() => {
      return warehouseOptions.value.find(wh => wh.name === warehouse.value) || null
    })

    const candidateResult = computed(() => buildCandidates(forecasts.value, inventory.value))
    const candidates = computed(() => candidateResult.value.candidates)
    const excludedCount = computed(() => candidateResult.value.excludedCount)

    const fullRestockCost = computed(() => computeFullRestockCost(candidates.value))
    const budgetMax = computed(() => computeBudgetMax(fullRestockCost.value))
    const budgetStep = computed(() => computeBudgetStep(budgetMax.value))

    const recommendations = computed(() => fillBudget(candidates.value, budget.value))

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
        const [demandData, inventoryData, warehouseData] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory(),
          api.getRestockingWarehouses()
        ])
        forecasts.value = demandData
        inventory.value = inventoryData
        warehouseOptions.value = warehouseData
        warehouse.value = warehouseData[0]?.name ?? ''
        budget.value = defaultBudget(fullRestockCost.value, budgetStep.value)
      } catch (err) {
        error.value = t('restocking.loadError', { message: err.message })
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
            quantity: line.quantity
          }))
        })
        successMessage.value = t('restocking.orderPlaced', {
          number: order.order_number,
          date: formatDate(order.expected_delivery)
        })
      } catch (err) {
        submitError.value = t('restocking.orderFailed', { message: err.response?.data?.detail || err.message })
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
      selectedWarehouse,
      recommendations,
      excludedCount,
      fundedLines,
      orderTotal,
      submitting,
      submitError,
      successMessage,
      placeOrder,
      formatMoney,
      translateProductName,
      translateWarehouse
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

.lead-time {
  font-size: 0.813rem;
  color: #64748b;
}

.excluded-note {
  margin-top: 0.75rem;
  font-size: 0.813rem;
  color: #64748b;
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
