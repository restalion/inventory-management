<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <!-- Budget slider card -->
    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
      </div>
      <div class="budget-slider-body">
        <div class="budget-display">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
        <input
          type="range"
          min="0"
          max="500000"
          step="1000"
          v-model.number="budget"
          class="budget-slider"
        />
        <div class="slider-labels">
          <span>{{ currencySymbol }}0</span>
          <span>{{ currencySymbol }}500,000</span>
        </div>
      </div>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Summary stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ summary.total_cost.toLocaleString() }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsCount') }}</div>
          <div class="stat-value">{{ summary.items_count }}</div>
        </div>
        <div class="stat-card" :class="remaining >= 0 ? 'success' : 'danger'">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remaining.toLocaleString() }}</div>
        </div>
      </div>

      <!-- Success banner (shown after a successful order submit) -->
      <div v-if="submitSuccess" class="success-banner">
        {{ t('restocking.successMessage') }}
        <router-link to="/orders" class="success-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>

      <!-- Recommendations table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">
            {{ t('restocking.title') }}
            <span v-if="recommendations.length > 0">({{ recommendations.length }})</span>
          </h3>
          <button
            class="btn-primary"
            :disabled="recommendations.length === 0 || submitting"
            @click="submitOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <!-- Use item.sku as key — never index, since items reorder with budget changes -->
              <tr v-for="item in recommendations" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.name }}</td>
                <td>{{ item.category }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ currencySymbol }}{{ item.unit_cost.toLocaleString() }}</td>
                <td><strong>{{ currencySymbol }}{{ item.line_total.toLocaleString() }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    // Mirror the currency symbol pattern used in Orders.vue
    const currencySymbol = computed(() => currentCurrency.value === 'JPY' ? '¥' : '$')

    const budget = ref(50000)
    const loading = ref(false)
    const error = ref(null)
    const recommendations = ref([])
    const summary = ref({ total_cost: 0, items_count: 0 })
    const submitting = ref(false)
    const submitSuccess = ref(false)

    // Remaining budget after all recommended line totals are covered
    const remaining = computed(() => budget.value - summary.value.total_cost)

    const fetchRecommendations = async () => {
      loading.value = true
      error.value = null
      // Clear success banner when the user adjusts the budget (new context, old result is stale)
      submitSuccess.value = false
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        recommendations.value = data.items
        summary.value = { total_cost: data.total_cost, items_count: data.items_count }
      } catch (err) {
        error.value = 'Failed to load restocking recommendations: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    // Debounce slider changes so we don't fire an API request on every pixel of movement.
    // Without debounce, a 1-second drag across the slider could trigger hundreds of requests.
    let debounceTimer = null
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, 250)
    })

    const submitOrder = async () => {
      submitting.value = true
      error.value = null
      try {
        await api.submitRestockingOrder({
          items: recommendations.value.map(r => ({
            sku: r.sku,
            name: r.name,
            quantity: r.quantity,
            unit_price: r.unit_cost
          }))
        })
        submitSuccess.value = true
      } catch (err) {
        error.value = 'Failed to submit restocking order: ' + err.message
        console.error(err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(fetchRecommendations)

    return {
      t,
      currencySymbol,
      budget,
      loading,
      error,
      recommendations,
      summary,
      remaining,
      submitting,
      submitSuccess,
      submitOrder
    }
  }
}
</script>

<style scoped>
.budget-slider-body {
  padding: 0.5rem 0 0.25rem;
}

.budget-display {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  margin-bottom: 1rem;
}

.budget-slider {
  width: 100%;
  height: 6px;
  accent-color: #2563eb;
  cursor: pointer;
}

.slider-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.938rem;
}

/* Success banner uses green palette matching the project's #059669 success color */
.success-banner {
  background: #d1fae5;
  border: 1px solid #6ee7b7;
  color: #065f46;
  border-radius: 8px;
  padding: 1rem 1.25rem;
  margin-bottom: 1.25rem;
  font-size: 0.938rem;
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 1rem;
}

.success-link {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
  flex-shrink: 0;
}

.success-link:hover {
  color: #047857;
}

/* Primary action button — scoped because there is no global .btn class in this project */
.btn-primary {
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-primary:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}
</style>
