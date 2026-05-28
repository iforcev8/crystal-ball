<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">业务画像</h1>
        <p class="cb-page-subtitle">数据特征分析 + AI 因子提取</p>
      </div>
      <div class="cb-header-actions" v-if="profile">
        <button class="cb-btn" @click="doGenerate">🔄 重新生成</button>
        <button class="cb-btn cb-btn-primary" @click="goToSandbox">
          进入仿真 →
        </button>
      </div>
    </header>

    <!-- 加载状态 -->
    <div v-if="loading" class="cb-loading-state">
      <div class="cb-spinner">◌</div>
      <h3>{{ loadingStage }}</h3>
      <p>正在分析数据特征并提取业务因子…</p>
    </div>

    <!-- 错误状态 -->
    <div v-else-if="error" class="cb-error-state">
      <h3>分析失败</h3>
      <p>{{ error }}</p>
      <button class="cb-btn" @click="doGenerate">重试</button>
    </div>

    <!-- 无文件 -->
    <div v-else-if="!fileId" class="cb-empty-state">
      <div class="cb-empty-icon">📊</div>
      <h3>请先上传数据</h3>
      <p>前往数据源页面上传 Excel/CSV 文件</p>
      <button class="cb-btn cb-btn-primary" @click="$router.push('/datasources')">
        前往数据源 →
      </button>
    </div>

    <!-- ═══════════ Profile 结果 ═══════════ -->
    <template v-else-if="profile">

      <!-- 1. 业务摘要（可编辑） -->
      <div class="cb-card cb-summary-card">
        <div class="cb-card-header">
          <div class="cb-card-title">✦ 业务摘要</div>
          <div class="cb-header-right">
            <span class="cb-badge">{{ profile.domain || '未知领域' }}</span>
            <span class="cb-edit-hint" v-if="!summaryEditing" @click="summaryEditing = true">✏️ 编辑</span>
          </div>
        </div>
        <div class="cb-summary-body">
          <textarea
            v-if="summaryEditing"
            v-model="editableSummary"
            class="cb-summary-textarea"
            rows="3"
            @blur="summaryEditing = false"
            ref="summaryInput"
          ></textarea>
          <p v-else class="cb-summary-text" @click="summaryEditing = true">
            {{ editableSummary }}
          </p>
        </div>
        <div class="cb-kpi-chips" v-if="profile.kpi_columns?.length">
          <span class="cb-kpi-label">核心 KPI:</span>
          <span v-for="k in profile.kpi_columns" :key="k" class="cb-chip">{{ k }}</span>
        </div>
      </div>

      <div class="cb-profile-grid">
        <!-- ═══ 左栏：数据概览 ═══ -->
        <div class="cb-profile-left">
          <!-- 数据规模 -->
          <div class="cb-card">
            <div class="cb-card-header">
              <div class="cb-card-title">📊 数据概览</div>
            </div>
            <div class="cb-stat-grid">
              <div class="cb-stat-item">
                <div class="cb-stat-value">{{ formatNum(dp.row_count) }}</div>
                <div class="cb-stat-label">数据行</div>
              </div>
              <div class="cb-stat-item">
                <div class="cb-stat-value">{{ dp.col_count }}</div>
                <div class="cb-stat-label">列数</div>
              </div>
              <div class="cb-stat-item">
                <div class="cb-stat-value">{{ dp.numeric_columns?.length || 0 }}</div>
                <div class="cb-stat-label">数值列</div>
              </div>
              <div class="cb-stat-item">
                <div class="cb-stat-value">{{ dp.categorical_columns?.length || 0 }}</div>
                <div class="cb-stat-label">分类列</div>
              </div>
            </div>
          </div>

          <!-- 关键指标统计 -->
          <div class="cb-card" v-if="keyMetrics.length">
            <div class="cb-card-header">
              <div class="cb-card-title">📈 关键指标</div>
              <span class="cb-text-muted">来自数值列统计</span>
            </div>
            <div class="cb-metrics-grid">
              <div v-for="m in keyMetrics" :key="m.name" class="cb-metric-card">
                <div class="cb-metric-name">{{ m.name }}</div>
                <div class="cb-metric-value">{{ m.display }}</div>
                <div class="cb-metric-sub">
                  <span v-if="m.trend" :class="m.trend > 0 ? 'trend-up' : 'trend-down'">
                    {{ m.trend > 0 ? '↑' : '↓' }} {{ Math.abs(m.trend) }}%
                  </span>
                  <span v-if="m.range" class="cb-metric-range">{{ m.range }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 时间趋势 -->
          <div class="cb-card" v-if="dp.trends?.length">
            <div class="cb-card-header">
              <div class="cb-card-title">📉 时间趋势</div>
              <span class="cb-text-muted" v-if="dp.time_column">时间列: {{ dp.time_column }}</span>
            </div>
            <div class="cb-trend-list">
              <div v-for="t in dp.trends" :key="t.column" class="cb-trend-item">
                <span class="cb-trend-name">{{ t.column }}</span>
                <span class="cb-trend-change" :class="t.change_pct > 0 ? 'up' : t.change_pct < 0 ? 'down' : ''">
                  {{ t.description }}
                </span>
                <span class="cb-text-muted">{{ t.start_avg }} → {{ t.end_avg }}</span>
              </div>
            </div>
          </div>

          <!-- 分类维度分布 -->
          <div class="cb-card" v-if="dp.categorical_columns?.length">
            <div class="cb-card-header">
              <div class="cb-card-title">🏷 分类维度</div>
            </div>
            <div class="cb-dim-list">
              <div v-for="col in dp.categorical_columns" :key="col" class="cb-dim-item">
                <span class="cb-dim-name">{{ col }}</span>
                <span class="cb-dim-count" v-if="catStats[col]">{{ catStats[col].unique }} 个值</span>
                <div class="cb-dim-samples" v-if="catStats[col]?.top">
                  <span v-for="v in catStats[col].top" :key="v" class="cb-dim-tag">{{ v }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ═══ 右栏：影响因子 ═══ -->
        <div class="cb-profile-right">
          <div class="cb-card">
            <div class="cb-card-header">
              <div class="cb-card-title">🎛 影响因子 ({{ factors.length }})</div>
              <button class="cb-btn cb-btn-sm" @click="showAddFactor = true">+ 添加</button>
            </div>
            <div class="cb-factor-list">
              <div v-for="f in factors" :key="f.id" class="cb-factor-item"
                   :class="{ modified: isModified(f) }">
                <div class="cb-factor-header">
                  <span class="cb-factor-name">{{ f.name }}</span>
                  <div class="cb-factor-badges">
                    <span v-if="isModified(f)" class="cb-factor-modified">已调整</span>
                    <span class="cb-factor-source" :class="f.source">{{ sourceLabel(f.source) }}</span>
                  </div>
                </div>
                <div class="cb-factor-desc" v-if="f.description">{{ f.description }}</div>

                <!-- 数值型：slider -->
                <div v-if="f.type === 'numeric'" class="cb-factor-control">
                  <input
                    type="range"
                    :min="f.range?.[0] ?? 0"
                    :max="f.range?.[1] ?? 100"
                    :step="f.step || 1"
                    v-model.number="f.current_value"
                    class="cb-slider"
                  />
                  <span class="cb-factor-value">{{ f.current_value }}{{ f.unit || '' }}</span>
                </div>

                <!-- 分类型：多选 checkbox -->
                <div v-else-if="f.type === 'categorical'" class="cb-factor-control cb-multi-select">
                  <div class="cb-checkbox-group">
                    <label v-for="opt in f.options" :key="opt" class="cb-checkbox-item"
                           :class="{ checked: isSelected(f, opt) }">
                      <input type="checkbox"
                             :checked="isSelected(f, opt)"
                             @change="toggleOption(f, opt)" />
                      <span>{{ opt }}</span>
                    </label>
                  </div>
                  <div class="cb-select-count">
                    已选 {{ selectedCount(f) }}/{{ f.options?.length || 0 }}
                  </div>
                </div>

                <!-- 布尔型 -->
                <div v-else-if="f.type === 'boolean'" class="cb-factor-control">
                  <label class="cb-toggle">
                    <input type="checkbox" v-model="f.current_value" />
                    <span>{{ f.current_value ? '是' : '否' }}</span>
                  </label>
                </div>

                <div v-if="f.impact_hint" class="cb-factor-hint">💡 {{ f.impact_hint }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 原始摘要（可折叠） -->
      <details class="cb-card cb-raw-summary">
        <summary class="cb-card-header clickable">
          <div class="cb-card-title">📋 原始数据摘要（给 LLM 的上下文）</div>
        </summary>
        <pre class="cb-raw-text">{{ profile.summary_text }}</pre>
      </details>
    </template>

    <!-- ═══════════ 添加自定义因子弹窗 ═══════════ -->
    <div v-if="showAddFactor" class="cb-modal-mask" @click.self="showAddFactor = false">
      <div class="cb-modal">
        <header class="cb-modal-header">
          <h2>添加自定义因子</h2>
          <button class="cb-btn cb-btn-ghost" @click="showAddFactor = false">×</button>
        </header>
        <div class="cb-modal-body">
          <div class="cb-form-row">
            <label class="cb-label">因子名称</label>
            <input v-model="newFactor.name" class="cb-input" placeholder="如：竞品是否有大促" />
          </div>
          <div class="cb-form-row">
            <label class="cb-label">类型</label>
            <select v-model="newFactor.type" class="cb-input">
              <option value="boolean">是/否</option>
              <option value="numeric">数值</option>
              <option value="categorical">分类（多选）</option>
            </select>
          </div>
          <div class="cb-form-row" v-if="newFactor.type === 'numeric'">
            <label class="cb-label">范围</label>
            <div class="cb-form-inline">
              <input v-model.number="newFactor.rangeMin" class="cb-input cb-input-sm" placeholder="最小值" />
              <span>~</span>
              <input v-model.number="newFactor.rangeMax" class="cb-input cb-input-sm" placeholder="最大值" />
            </div>
          </div>
          <div class="cb-form-row" v-if="newFactor.type === 'categorical'">
            <label class="cb-label">选项（逗号分隔）</label>
            <input v-model="newFactor.optionsText" class="cb-input" placeholder="抖音, 天猫, 京东" />
          </div>
          <div class="cb-form-row">
            <label class="cb-label">描述（可选）</label>
            <input v-model="newFactor.description" class="cb-input" placeholder="对业务的影响说明" />
          </div>
        </div>
        <footer class="cb-modal-footer">
          <button class="cb-btn" @click="showAddFactor = false">取消</button>
          <button class="cb-btn cb-btn-primary" @click="addCustomFactor" :disabled="!newFactor.name">添加</button>
        </footer>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { generateProfile } from '../../api/profiles'
import { session, setProfile } from '../../store/sessionStore'

const router = useRouter()
const route = useRoute()

const fileId = ref(route.query.fileId || session.dataset?.fileId || '')
const loading = ref(false)
const loadingStage = ref('分析中…')
const error = ref('')
const profile = ref(null)
const showAddFactor = ref(false)
const summaryEditing = ref(false)
const summaryInput = ref(null)
const editableSummary = ref('')

// 记录因子初始值，用于标记 "已调整"
const originalFactorValues = ref({})

const dp = computed(() => profile.value?.data_profile || {})
const factors = computed(() => profile.value?.factors || [])

// ── 关键指标：从 factors 中数值型因子 + trends 合成 ──
const keyMetrics = computed(() => {
  const metrics = []
  const numFactors = factors.value.filter(f => f.type === 'numeric')
  for (const f of numFactors.slice(0, 6)) {
    const trend = dp.value.trends?.find(t => t.column === f.name || t.column === f.id)
    metrics.push({
      name: f.name,
      display: formatMetricValue(f.current_value, f.unit),
      trend: trend?.change_pct || null,
      range: f.range ? `${f.range[0]}${f.unit || ''} ~ ${f.range[1]}${f.unit || ''}` : null,
    })
  }
  return metrics
})

// ── 分类维度统计 ──
const catStats = computed(() => {
  const stats = {}
  for (const f of factors.value.filter(f => f.type === 'categorical')) {
    stats[f.name] = { unique: f.options?.length || 0, top: f.options?.slice(0, 5) || [] }
  }
  for (const col of (dp.value.categorical_columns || [])) {
    if (!stats[col]) stats[col] = { unique: '?', top: [] }
  }
  return stats
})

const newFactor = reactive({
  name: '', type: 'boolean', rangeMin: 0, rangeMax: 100,
  optionsText: '', description: '',
})

// ── 工具函数 ──

function sourceLabel(s) {
  return { data: '数据提取', doc: '文档提取', user: '手动添加' }[s] || s
}

function formatNum(n) {
  if (n == null) return '-'
  if (n >= 10000) return (n / 10000).toFixed(1) + '万'
  return n.toLocaleString()
}

function formatMetricValue(val, unit) {
  if (val == null) return '-'
  const num = typeof val === 'number'
    ? (val >= 10000 ? (val / 10000).toFixed(1) + '万' : val.toLocaleString(undefined, { maximumFractionDigits: 2 }))
    : String(val)
  return num + (unit || '')
}

// ── 分类多选逻辑 ──

function ensureArray(f) {
  if (!Array.isArray(f.current_value)) {
    f.current_value = f.current_value ? [f.current_value] : [...(f.options || [])]
  }
}

function isSelected(f, opt) {
  ensureArray(f)
  return f.current_value.includes(opt)
}

function selectedCount(f) {
  ensureArray(f)
  return f.current_value.length
}

function toggleOption(f, opt) {
  ensureArray(f)
  const idx = f.current_value.indexOf(opt)
  if (idx >= 0) {
    if (f.current_value.length > 1) f.current_value.splice(idx, 1)
  } else {
    f.current_value.push(opt)
  }
}

// ── 因子修改跟踪 ──

function isModified(f) {
  const orig = originalFactorValues.value[f.id]
  if (orig === undefined) return false
  return JSON.stringify(f.current_value) !== JSON.stringify(orig)
}

function snapshotOriginals() {
  const snap = {}
  for (const f of factors.value) {
    snap[f.id] = JSON.parse(JSON.stringify(f.current_value))
  }
  originalFactorValues.value = snap
}

// ── 初始化分类因子为数组 ──

function initCategoricalArrays() {
  for (const f of (profile.value?.factors || [])) {
    if (f.type === 'categorical' && !Array.isArray(f.current_value)) {
      f.current_value = [...(f.options || [])]
    }
  }
}

// ── 生成场景描述（summary + 调整过的因子） ──

function buildScenarioDescription() {
  const parts = []
  parts.push(`【业务背景】\n${editableSummary.value}`)
  if (dp.value.row_count) {
    parts.push(`【数据规模】${formatNum(dp.value.row_count)} 行 × ${dp.value.col_count} 列`)
  }
  const factorLines = []
  for (const f of factors.value) {
    const mod = isModified(f) ? ' ★' : ''
    if (f.type === 'numeric') {
      factorLines.push(`- ${f.name}: ${f.current_value}${f.unit || ''}${mod}`)
    } else if (f.type === 'categorical') {
      ensureArray(f)
      factorLines.push(`- ${f.name}: ${f.current_value.join('、')}${mod}`)
    } else if (f.type === 'boolean') {
      factorLines.push(`- ${f.name}: ${f.current_value ? '是' : '否'}${mod}`)
    }
  }
  if (factorLines.length) {
    parts.push(`【影响因子】（★ 表示用户已调整）\n${factorLines.join('\n')}`)
  }
  return parts.join('\n\n')
}

// ── API 调用 ──

async function doGenerate() {
  if (!fileId.value) return
  loading.value = true
  loadingStage.value = '正在统计数据特征…'
  error.value = ''

  try {
    loadingStage.value = '正在用 AI 提取业务因子…'
    const resp = await generateProfile(fileId.value)
    if (resp.success === false) throw new Error(resp.error || '生成失败')
    profile.value = resp.data || resp
    editableSummary.value = profile.value.business_summary || ''
    initCategoricalArrays()
    snapshotOriginals()
    setProfile(profile.value)
  } catch (e) {
    error.value = e?.message || '生成失败'
  } finally {
    loading.value = false
  }
}

function addCustomFactor() {
  const f = {
    id: `f_user_${Date.now()}`,
    name: newFactor.name,
    source: 'user',
    type: newFactor.type,
    description: newFactor.description,
    impact_hint: '',
  }

  if (newFactor.type === 'numeric') {
    f.current_value = newFactor.rangeMin
    f.range = [newFactor.rangeMin, newFactor.rangeMax]
    f.step = Math.round((newFactor.rangeMax - newFactor.rangeMin) / 20) || 1
    f.unit = ''
  } else if (newFactor.type === 'categorical') {
    f.options = newFactor.optionsText.split(',').map(s => s.trim()).filter(Boolean)
    f.current_value = [...f.options]
  } else {
    f.current_value = false
  }

  profile.value.factors.push(f)
  originalFactorValues.value[f.id] = JSON.parse(JSON.stringify(f.current_value))
  showAddFactor.value = false
  Object.assign(newFactor, { name: '', type: 'boolean', rangeMin: 0, rangeMax: 100, optionsText: '', description: '' })
}

function goToSandbox() {
  if (profile.value) {
    profile.value.business_summary = editableSummary.value
    setProfile(profile.value)
  }
  const desc = buildScenarioDescription()
  router.push({
    path: '/scenarios',
    query: { fileId: fileId.value, desc: encodeURIComponent(desc) },
  })
}

// ── 编辑摘要时自动 focus ──
watch(summaryEditing, (val) => {
  if (val) nextTick(() => summaryInput.value?.focus())
})

onMounted(() => {
  if (session.profile && fileId.value === session.dataset?.fileId) {
    profile.value = session.profile
    editableSummary.value = profile.value.business_summary || ''
    initCategoricalArrays()
    snapshotOriginals()
    return
  }
  if (fileId.value) {
    doGenerate()
  }
})
</script>

<style scoped>
.cb-page {
  padding: 32px 40px;
  max-width: 1400px;
  margin: 0 auto;
}
.cb-page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 24px;
}
.cb-page-title { font-size: 26px; font-weight: 700; letter-spacing: -0.02em; margin-bottom: 4px; }
.cb-page-subtitle { color: var(--cb-text-secondary); font-size: 13px; }

/* Loading */
.cb-loading-state, .cb-empty-state, .cb-error-state {
  text-align: center;
  padding: 80px 20px;
  color: var(--cb-text-secondary);
}
.cb-spinner {
  font-size: 36px;
  animation: spin 1.5s linear infinite;
  margin-bottom: 16px;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* Summary card */
.cb-summary-card { margin-bottom: 20px; }
.cb-header-right { display: flex; align-items: center; gap: 8px; }
.cb-edit-hint {
  font-size: 12px; color: var(--cb-text-muted); cursor: pointer;
  opacity: 0.6; transition: opacity 0.15s;
}
.cb-edit-hint:hover { opacity: 1; }
.cb-summary-body { padding: 0 16px 12px; }
.cb-summary-text {
  font-size: 14px;
  line-height: 1.7;
  color: var(--cb-text);
  cursor: pointer;
  border-radius: 6px;
  padding: 8px;
  margin: -8px;
  transition: background 0.15s;
}
.cb-summary-text:hover { background: var(--cb-accent-soft); }
.cb-summary-textarea {
  width: 100%;
  font-size: 14px;
  line-height: 1.7;
  color: var(--cb-text);
  border: 1px solid var(--cb-accent);
  border-radius: 6px;
  padding: 8px;
  resize: vertical;
  font-family: inherit;
  background: var(--cb-surface);
}
.cb-kpi-chips {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 16px 12px;
}
.cb-kpi-label { font-size: 12px; color: var(--cb-text-muted); }
.cb-chip {
  font-size: 11px;
  padding: 3px 10px;
  background: var(--cb-accent-soft);
  color: var(--cb-accent);
  border-radius: 4px;
  font-weight: 600;
  font-family: var(--cb-font-mono);
}

/* Grid */
.cb-profile-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

/* Stats */
.cb-stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  padding: 12px 16px;
}
.cb-stat-item { text-align: center; }
.cb-stat-value { font-size: 22px; font-weight: 700; color: var(--cb-text); }
.cb-stat-label { font-size: 11px; color: var(--cb-text-muted); margin-top: 2px; }

/* Key Metrics */
.cb-metrics-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  padding: 12px 16px;
}
.cb-metric-card {
  padding: 12px;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  background: var(--cb-surface-alt, #f8fafc);
}
.cb-metric-name {
  font-size: 11px;
  color: var(--cb-text-muted);
  margin-bottom: 4px;
  font-weight: 500;
}
.cb-metric-value {
  font-size: 18px;
  font-weight: 700;
  color: var(--cb-text);
  font-family: var(--cb-font-mono);
}
.cb-metric-sub {
  margin-top: 4px;
  font-size: 11px;
  display: flex; gap: 8px; align-items: center;
}
.cb-metric-range { color: var(--cb-text-muted); }
.trend-up { color: #16a34a; font-weight: 600; }
.trend-down { color: #dc2626; font-weight: 600; }

/* Trends */
.cb-trend-list { padding: 0 16px 12px; }
.cb-trend-item {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid var(--cb-border);
  font-size: 13px;
}
.cb-trend-item:last-child { border-bottom: none; }
.cb-trend-name { font-weight: 500; min-width: 100px; font-family: var(--cb-font-mono); }
.cb-trend-change { font-weight: 600; }
.cb-trend-change.up { color: #16a34a; }
.cb-trend-change.down { color: #dc2626; }
.cb-text-muted { color: var(--cb-text-muted); font-size: 12px; }

/* Dimension stats */
.cb-dim-list { padding: 0 16px 12px; }
.cb-dim-item {
  padding: 8px 0;
  border-bottom: 1px solid var(--cb-border);
}
.cb-dim-item:last-child { border-bottom: none; }
.cb-dim-name { font-size: 13px; font-weight: 500; font-family: var(--cb-font-mono); }
.cb-dim-count { font-size: 11px; color: var(--cb-text-muted); margin-left: 8px; }
.cb-dim-samples { margin-top: 4px; display: flex; flex-wrap: wrap; gap: 4px; }
.cb-dim-tag {
  font-size: 10px; padding: 2px 8px;
  background: var(--cb-surface-alt, #f8fafc); border-radius: 3px;
  color: var(--cb-text-secondary);
}

/* Factor list */
.cb-factor-list { padding: 0 16px 12px; }
.cb-factor-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--cb-border);
}
.cb-factor-item:last-child { border-bottom: none; }
.cb-factor-item.modified {
  background: rgba(59, 130, 246, 0.04);
  margin: 0 -12px;
  padding: 12px;
  border-radius: 6px;
}
.cb-factor-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 4px;
}
.cb-factor-badges { display: flex; gap: 6px; align-items: center; }
.cb-factor-name { font-size: 13px; font-weight: 600; }
.cb-factor-source {
  font-size: 10px; padding: 2px 6px; border-radius: 3px;
  font-weight: 600; letter-spacing: 0.03em;
}
.cb-factor-source.data { background: #DBEAFE; color: #1E40AF; }
.cb-factor-source.doc { background: #FEF3C7; color: #92400E; }
.cb-factor-source.user { background: #D1FAE5; color: #065F46; }
.cb-factor-modified {
  font-size: 10px; padding: 2px 6px; border-radius: 3px;
  background: #FEF3C7; color: #92400E; font-weight: 600;
}
.cb-factor-desc { font-size: 12px; color: var(--cb-text-secondary); margin-bottom: 8px; }
.cb-factor-control {
  display: flex; align-items: center; gap: 10px;
  margin: 8px 0;
}
.cb-slider {
  flex: 1;
  accent-color: var(--cb-accent);
}
.cb-factor-value {
  font-size: 13px; font-weight: 600; font-family: var(--cb-font-mono);
  min-width: 60px; text-align: right;
}

/* Multi-select checkbox group */
.cb-multi-select {
  flex-direction: column;
  align-items: stretch;
}
.cb-checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.cb-checkbox-item {
  display: flex; align-items: center; gap: 4px;
  font-size: 12px;
  padding: 4px 10px;
  border: 1px solid var(--cb-border);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s;
  user-select: none;
}
.cb-checkbox-item input { display: none; }
.cb-checkbox-item.checked {
  background: var(--cb-accent-soft);
  border-color: var(--cb-accent);
  color: var(--cb-accent);
  font-weight: 600;
}
.cb-checkbox-item:hover {
  border-color: var(--cb-accent);
}
.cb-select-count {
  font-size: 11px;
  color: var(--cb-text-muted);
  margin-top: 4px;
}
.cb-toggle {
  display: flex; align-items: center; gap: 8px;
  font-size: 13px; cursor: pointer;
}
.cb-factor-hint {
  font-size: 11px;
  color: var(--cb-text-muted);
  margin-top: 4px;
  line-height: 1.5;
}

/* Raw summary */
.cb-raw-summary { margin-top: 16px; }
.cb-raw-summary summary { cursor: pointer; }
.cb-raw-text {
  font-family: var(--cb-font-mono);
  font-size: 11px;
  line-height: 1.6;
  color: var(--cb-text-secondary);
  white-space: pre-wrap;
  padding: 12px 16px;
  max-height: 300px;
  overflow-y: auto;
}
.clickable { cursor: pointer; }

/* Modal */
.cb-modal-mask {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, 0.4);
  display: flex; align-items: center; justify-content: center;
  z-index: 100;
}
.cb-modal {
  background: var(--cb-surface);
  border-radius: var(--cb-radius);
  width: 440px; max-width: 90vw;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}
.cb-modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 22px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-modal-header h2 { font-size: 15px; font-weight: 600; }
.cb-modal-body { padding: 22px; }
.cb-modal-footer {
  display: flex; justify-content: flex-end; gap: 8px;
  padding: 14px 22px;
  border-top: 1px solid var(--cb-border);
}
.cb-form-row { margin-bottom: 14px; }
.cb-form-inline { display: flex; align-items: center; gap: 8px; }
.cb-input-sm { width: 80px; }
.cb-btn-sm { font-size: 11px; padding: 4px 10px; }
.cb-header-actions { display: flex; gap: 8px; }
</style>
