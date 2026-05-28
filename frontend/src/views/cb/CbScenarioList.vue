<template>
  <div class="cb-page">
    <!-- 顶部 -->
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">场景</h1>
        <p class="cb-page-subtitle">基于已有数据进行 What-if 仿真，预演不同决策的结果</p>
      </div>
      <button class="cb-btn cb-btn-primary" @click="showCreateModal = true">
        <span>+</span> 新建场景
      </button>
    </header>

    <!-- 筛选栏 -->
    <div class="cb-toolbar">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="搜索场景名称…"
        class="cb-input cb-search"
      />
      <div class="cb-filter-tabs">
        <button
          v-for="cat in categoryTabs"
          :key="cat.value"
          class="cb-filter-tab"
          :class="{ active: filterCategory === cat.value }"
          @click="filterCategory = cat.value"
        >{{ cat.label }}</button>
      </div>
    </div>

    <!-- 场景卡片网格 -->
    <div class="cb-grid">
      <article
        v-for="sc in filteredScenarios"
        :key="sc.id"
        class="cb-scenario-card"
        @click="$router.push(`/scenarios/${sc.id}`)"
      >
        <div class="cb-card-top">
          <span class="cb-badge" :class="categoryClass(sc.category)">{{ categoryLabel(sc.category) }}</span>
          <span class="cb-badge" :class="statusClass(sc.status)">{{ statusLabel(sc.status) }}</span>
        </div>

        <h3 class="cb-scenario-title">{{ sc.name }}</h3>
        <p class="cb-scenario-meta">
          <span>📊 {{ datasetName(sc.datasetId) }}</span>
        </p>

        <!-- 上次 KPI（动态） -->
        <div v-if="sc.lastKpis && Object.keys(sc.lastKpis).length" class="cb-kpi-strip">
          <div class="cb-kpi" v-for="(val, key) in getTopKpis(sc.lastKpis)" :key="key">
            <div class="cb-kpi-value">{{ formatKpiVal(val) }}</div>
            <div class="cb-kpi-label">{{ key }}</div>
          </div>
        </div>

        <!-- 底部操作 -->
        <div class="cb-card-actions">
          <span class="cb-card-time">{{ sc.lastRunAt || sc.createdAt }}</span>
          <div class="cb-action-btns" @click.stop>
            <button class="cb-btn cb-btn-ghost cb-btn-sm" @click="onClone(sc)" title="克隆">⎘</button>
            <button class="cb-btn cb-btn-ghost cb-btn-sm danger" @click="onDelete(sc)" title="删除">×</button>
          </div>
        </div>
      </article>

      <!-- 空状态 -->
      <div v-if="filteredScenarios.length === 0" class="cb-empty">
        <div class="cb-empty-icon">◇</div>
        <h3>没有匹配的场景</h3>
        <p>试试调整筛选，或新建一个场景开始预演</p>
      </div>
    </div>

    <!-- 新建场景弹窗 -->
    <div v-if="showCreateModal" class="cb-modal-mask" @click.self="showCreateModal = false">
      <div class="cb-modal cb-modal-wide">
        <header class="cb-modal-header">
          <h2>新建场景</h2>
          <button class="cb-btn cb-btn-ghost" @click="showCreateModal = false">×</button>
        </header>

        <!-- Tabs -->
        <div class="cb-tab-bar">
          <button
            class="cb-tab"
            :class="{ active: createMode === 'template' }"
            @click="createMode = 'template'"
          >
            <span class="cb-tab-mark">▦</span> 用模板快速开始
          </button>
          <button
            class="cb-tab"
            :class="{ active: createMode === 'describe' }"
            @click="createMode = 'describe'"
          >
            <span class="cb-tab-mark">✎</span> 自由描述场景
          </button>
        </div>

        <div class="cb-modal-body">
          <!-- ===== 模板模式 ===== -->
          <template v-if="createMode === 'template'">
            <div class="cb-form-row">
              <label class="cb-label">场景名称</label>
              <input v-model="newName" class="cb-input" placeholder="例如：双11母婴大促 A 方案" />
            </div>

            <div class="cb-form-row">
              <label class="cb-label">数据源</label>
              <div class="cb-dataset-list">
                <div
                  v-for="ds in datasets"
                  :key="ds.id"
                  class="cb-dataset-item"
                  :class="{ selected: newDatasetId === ds.id }"
                  @click="newDatasetId = ds.id"
                >
                  <div class="cb-ds-name">{{ ds.name }}</div>
                  <div class="cb-ds-meta">
                    <span class="cb-badge">{{ ds.source === 'csv' ? 'CSV' : 'Databricks' }}</span>
                    <span>{{ ds.rows.toLocaleString() }} 行 · {{ ds.columns }} 列</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 仿真引擎选择 -->
            <div class="cb-form-row">
              <label class="cb-label">仿真引擎</label>
              <div class="cb-engine-group">
                <div
                  v-for="eng in engines"
                  :key="eng.value"
                  class="cb-engine-item"
                  :class="{ selected: newEngine === eng.value }"
                  @click="newEngine = eng.value"
                >
                  <div class="cb-engine-icon">{{ eng.icon }}</div>
                  <div>
                    <div class="cb-engine-title">{{ eng.label }}</div>
                    <div class="cb-engine-desc">{{ eng.desc }}</div>
                  </div>
                </div>
              </div>
            </div>

            <div class="cb-form-row">
              <label class="cb-label">场景类型</label>
              <div class="cb-radio-group">
                <label
                  v-for="cat in categories"
                  :key="cat.value"
                  class="cb-radio-item"
                  :class="{ selected: newCategory === cat.value }"
                >
                  <input type="radio" v-model="newCategory" :value="cat.value" />
                  <div>
                    <div class="cb-radio-title">{{ cat.label }}</div>
                    <div class="cb-radio-desc">{{ cat.desc }}</div>
                  </div>
                </label>
              </div>
            </div>
          </template>

          <!-- ===== 自由描述模式 ===== -->
          <template v-else>
            <!-- 仿真引擎选择 -->
            <div class="cb-form-row">
              <label class="cb-label">仿真引擎</label>
              <div class="cb-engine-group">
                <div
                  v-for="eng in engines"
                  :key="eng.value"
                  class="cb-engine-item"
                  :class="{ selected: newEngine === eng.value }"
                  @click="newEngine = eng.value"
                >
                  <div class="cb-engine-icon">{{ eng.icon }}</div>
                  <div>
                    <div class="cb-engine-title">{{ eng.label }}</div>
                    <div class="cb-engine-desc">{{ eng.desc }}</div>
                  </div>
                </div>
              </div>
            </div>
            <div class="cb-describe-hint">
              <span class="cb-hint-mark">✦</span>
              用自然语言描述你想模拟什么。例如：「<em>下个月双11，主推纸尿裤，对老客打 6 折，找 5 个母婴 KOL 做直播</em>」
            </div>

            <div class="cb-form-row">
              <label class="cb-label">场景描述</label>
              <textarea
                v-model="describeText"
                class="cb-input cb-textarea"
                placeholder="用一段话说明你的业务问题、想测试的策略、关心的指标…"
                rows="5"
                @input="onDescribeInput"
              ></textarea>
              <div class="cb-describe-toolbar">
                <button class="cb-btn cb-btn-ghost cb-btn-sm" @click="applyExample">填示例</button>
                <button
                  class="cb-btn cb-btn-ghost cb-btn-sm"
                  :disabled="!describeText.trim()"
                  @click="runParse"
                >
                  ✨ 解析建议
                </button>
              </div>
            </div>

            <div v-if="parsed" class="cb-parse-card">
              <div class="cb-parse-title"><span class="cb-spark">✦</span> 解析结果</div>
              <div class="cb-parse-row">
                <span class="cb-parse-label">推荐类型</span>
                <span class="cb-badge" :class="categoryClass(parsed.category)">{{ categoryLabel(parsed.category) }}</span>
              </div>
              <div class="cb-parse-row" v-if="parsed.suggestedKeys.length">
                <span class="cb-parse-label">关键变量</span>
                <div class="cb-keychips">
                  <span v-for="k in parsed.suggestedKeys" :key="k" class="cb-keychip">{{ k }}</span>
                </div>
              </div>
              <div class="cb-parse-row">
                <span class="cb-parse-label">建议名称</span>
                <input v-model="newName" class="cb-input cb-input-sm" />
              </div>
            </div>

            <div class="cb-form-row">
              <label class="cb-label">数据源</label>
              <div class="cb-dataset-list cb-dataset-list-compact">
                <div
                  v-for="ds in datasets"
                  :key="ds.id"
                  class="cb-dataset-item"
                  :class="{ selected: newDatasetId === ds.id }"
                  @click="newDatasetId = ds.id"
                >
                  <div class="cb-ds-name">{{ ds.name }}</div>
                  <div class="cb-ds-meta">
                    <span class="cb-badge">{{ ds.source === 'csv' ? 'CSV' : 'Databricks' }}</span>
                    <span>{{ ds.rows.toLocaleString() }} 行</span>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>

        <footer class="cb-modal-footer">
          <button class="cb-btn" @click="showCreateModal = false">取消</button>
          <button
            class="cb-btn cb-btn-primary"
            :disabled="!canCreate"
            @click="onCreate"
          >创建并配置</button>
        </footer>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  listScenarios, listProjectScenarios, listDatasets, createScenario,
  deleteScenario, cloneScenario, getDataset,
  parseScenarioDescription,
} from '../../store/cbStore'
import { session } from '../../store/sessionStore'

const router = useRouter()
const route = useRoute()

const searchQuery = ref('')
const filterCategory = ref('all')
const showCreateModal = ref(false)
const createMode = ref('template') // 'template' | 'describe'
const newName = ref('')
const newDatasetId = ref('')
const newCategory = ref('custom')
const newEngine = ref('forecast')
const describeText = ref('')
const parsed = ref(null)

const engines = [
  { value: 'forecast', label: 'LLM 趋势预测',       desc: '大模型直接预测业务走势，快速轻量', icon: '🧠' },
  { value: 'general',  label: 'Agent 多角色仿真',    desc: '多 Agent 独立决策 + 事件驱动，适合复杂博弈场景', icon: '🎭' },
  { value: 'oasis',    label: 'OASIS 社交媒体仿真',  desc: '多 Agent 社交模拟，含消费者/KOL/品牌互动（即将支持）', icon: '🌐' },
]

const categoryTabs = [
  { value: 'all', label: '全部' },
  { value: 'promotion', label: '大促' },
  { value: 'new_product', label: '新品上市' },
  { value: 'inventory', label: '库存策略' },
  { value: 'custom', label: '自定义' },
]

const categories = [
  { value: 'custom',      label: '自定义',   desc: '自由定义场景变量和预测目标' },
  { value: 'promotion',   label: '大促',     desc: '模拟折扣、KOL、配送对销量的影响' },
  { value: 'new_product', label: '新品上市', desc: '推演定价、首发策略、口碑积累' },
  { value: 'inventory',   label: '库存策略', desc: '清仓、滞销品处理方案' },
]

const datasets = computed(() => {
  const list = listDatasets()
  // 把 session 中真实上传的数据集也加进来（如果有）
  if (session.dataset?.fileId && !list.find(d => d.id === session.dataset.fileId)) {
    list.unshift({
      id: session.dataset.fileId,
      name: session.dataset.filename || '已上传数据',
      rows: session.dataset.rowCount || 0,
      source: 'csv',
    })
  }
  return list
})

// 如果从 profile 导航过来，自动选中对应数据集，并填充场景描述
onMounted(() => {
  const qFileId = route.query.fileId
  if (qFileId) {
    newDatasetId.value = qFileId
  } else if (session.dataset?.fileId) {
    newDatasetId.value = session.dataset.fileId
  }
  // 从 profile 页传来的自动生成描述 → 自动创建场景并跳转
  const qDesc = route.query.desc
  if (qDesc) {
    try {
      const desc = decodeURIComponent(qDesc)
      describeText.value = desc
      createMode.value = 'describe'
      // 自动解析
      runParse()
      // 确保有数据集和名称
      if (!newDatasetId.value && session.dataset?.fileId) {
        newDatasetId.value = session.dataset.fileId
      }
      if (!newName.value && parsed.value?.titleHint) {
        newName.value = parsed.value.titleHint
      }
      // 如果条件满足，自动创建并跳转，无需手动操作
      if (newName.value && newDatasetId.value && parsed.value) {
        onCreate()
        return
      }
      // 条件不满足，退回显示弹窗让用户补充
      showCreateModal.value = true
    } catch { /* ignore */ }
  }
})

const filteredScenarios = computed(() => {
  let list = session.currentProject
    ? listProjectScenarios(session.currentProject.id)
    : listScenarios()
  if (filterCategory.value !== 'all') {
    list = list.filter(s => s.category === filterCategory.value)
  }
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.trim().toLowerCase()
    list = list.filter(s => s.name.toLowerCase().includes(q))
  }
  return list
})

const canCreate = computed(() => {
  if (!newName.value.trim() || !newDatasetId.value) return false
  if (createMode.value === 'template') return !!newCategory.value
  return !!parsed.value
})

function datasetName(id) {
  const ds = getDataset(id)
  if (ds) return ds.name
  if (session.dataset?.fileId === id) return session.dataset.filename || '已上传数据'
  return '未知数据源'
}

function categoryLabel(c) {
  return ({ promotion: '大促', new_product: '新品上市', inventory: '库存策略', custom: '自定义' })[c] || c
}
function categoryClass(c) {
  return ({ promotion: 'cb-badge-info', new_product: 'cb-badge-accent', inventory: 'cb-badge-warning', custom: '' })[c] || ''
}
function statusLabel(s) {
  return ({ draft: '草稿', running: '运行中', completed: '已完成', failed: '失败' })[s] || s
}
function statusClass(s) {
  return ({ draft: '', running: 'cb-badge-info', completed: 'cb-badge-success', failed: 'cb-badge-danger' })[s] || ''
}

function formatNum(n) {
  if (n >= 10000) return (n / 10000).toFixed(1) + '万'
  return n.toLocaleString()
}

function getTopKpis(kpis) {
  const entries = Object.entries(kpis).slice(0, 3)
  return Object.fromEntries(entries)
}

function formatKpiVal(v) {
  if (v == null) return '-'
  if (typeof v === 'number') {
    if (Math.abs(v) >= 10000) return (v / 10000).toFixed(1) + '万'
    if (v < 1 && v > 0) return (v * 100).toFixed(1) + '%'
    if (v % 1 !== 0) return v.toFixed(2)
    return v.toLocaleString()
  }
  return String(v)
}

function onDescribeInput() {
  if (parsed.value) parsed.value = null
}

function runParse() {
  if (!describeText.value.trim()) return
  parsed.value = parseScenarioDescription(describeText.value)
  newCategory.value = parsed.value.category
  if (!newName.value) newName.value = parsed.value.titleHint
}

function applyExample() {
  describeText.value = '下个月双11，主推纸尿裤，对老客打 6 折，再请 5 位育儿 KOL 做 3 场直播。希望看到 GMV、口碑和复购的变化。'
  parsed.value = null
}

function onCreate() {
  // 如果 session 有 profile factors，自动生成 What-if 变量（无论哪种模式）
  let customVarDefs = null
  if (session.profile?.factors?.length) {
    customVarDefs = session.profile.factors.map(f => {
      if (f.type === 'numeric') {
        return {
          key: f.id,
          label: f.name,
          type: 'slider',
          min: f.range?.[0] ?? 0,
          max: f.range?.[1] ?? 100,
          step: f.step || 1,
          default: f.current_value ?? f.range?.[0] ?? 0,
          unit: f.unit || '',
          format: null,
          description: f.description || '',
        }
      } else if (f.type === 'categorical') {
        const vals = Array.isArray(f.current_value) ? f.current_value : (f.options || [])
        return {
          key: f.id,
          label: f.name,
          type: 'multi-select',
          options: f.options || [],
          default: vals,
          description: f.description || '',
        }
      } else {
        return {
          key: f.id,
          label: f.name,
          type: 'toggle',
          default: f.current_value ?? false,
          description: f.description || '',
        }
      }
    })
  }

  const sc = createScenario({
    name: newName.value.trim(),
    datasetId: newDatasetId.value,
    category: createMode.value === 'describe' ? (parsed.value?.category || 'custom') : newCategory.value,
    description: createMode.value === 'describe'
      ? describeText.value
      : (session.profile?.business_summary || ''),
    customVariableDefs: customVarDefs,
    engine: newEngine.value,
    projectId: session.currentProject?.id || null,
  })
  showCreateModal.value = false
  newName.value = ''
  newDatasetId.value = ''
  describeText.value = ''
  parsed.value = null
  createMode.value = 'template'
  router.push(`/scenarios/${sc.id}`)
}

function onClone(sc) {
  const copy = cloneScenario(sc.id)
  if (copy) router.push(`/scenarios/${copy.id}`)
}

function onDelete(sc) {
  if (confirm(`确定删除场景"${sc.name}"？`)) {
    deleteScenario(sc.id)
  }
}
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
  margin-bottom: 28px;
}
.cb-page-title {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin-bottom: 4px;
}
.cb-page-subtitle {
  color: var(--cb-text-secondary);
  font-size: 13px;
}

.cb-toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}
.cb-search {
  max-width: 320px;
}
.cb-filter-tabs {
  display: flex;
  gap: 4px;
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  padding: 3px;
}
.cb-filter-tab {
  padding: 5px 12px;
  border: none;
  background: transparent;
  color: var(--cb-text-secondary);
  font-size: 12px;
  font-weight: 500;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-filter-tab:hover { color: var(--cb-text); }
.cb-filter-tab.active {
  background: var(--cb-accent);
  color: #fff;
}

.cb-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

/* === 场景卡片 === */
.cb-scenario-card {
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius);
  padding: 18px;
  cursor: pointer;
  transition: all 0.15s ease;
  display: flex;
  flex-direction: column;
}
.cb-scenario-card:hover {
  border-color: var(--cb-border-strong);
  box-shadow: var(--cb-shadow-lg);
  transform: translateY(-1px);
}
.cb-card-top {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
}
.cb-scenario-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 6px;
  line-height: 1.4;
}
.cb-scenario-meta {
  font-size: 12px;
  color: var(--cb-text-secondary);
  margin-bottom: 16px;
}

.cb-kpi-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  background: var(--cb-surface-alt);
  border-radius: var(--cb-radius-sm);
  padding: 12px;
  margin-bottom: 14px;
}
.cb-kpi {
  text-align: center;
}
.cb-kpi-value {
  font-size: 14px;
  font-weight: 600;
  font-family: var(--cb-font-mono);
}
.cb-kpi-label {
  font-size: 10px;
  color: var(--cb-text-muted);
  margin-top: 2px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.cb-kpi-empty {
  background: var(--cb-surface-alt);
  border: 1px dashed var(--cb-border-strong);
  border-radius: var(--cb-radius-sm);
  padding: 18px;
  text-align: center;
  font-size: 12px;
  color: var(--cb-text-muted);
  margin-bottom: 14px;
}

.cb-card-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid var(--cb-border);
}
.cb-card-time {
  font-size: 11px;
  color: var(--cb-text-muted);
  font-family: var(--cb-font-mono);
}
.cb-action-btns {
  display: flex;
  gap: 4px;
}
.cb-action-btns .danger:hover {
  color: var(--cb-danger);
}

/* === 空状态 === */
.cb-empty {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px 20px;
  color: var(--cb-text-secondary);
}
.cb-empty-icon {
  font-size: 36px;
  color: var(--cb-text-muted);
  margin-bottom: 12px;
}

/* === 弹窗 === */
.cb-modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  padding: 20px;
}
.cb-modal {
  background: var(--cb-surface);
  border-radius: var(--cb-radius-lg);
  width: 100%;
  max-width: 540px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: var(--cb-shadow-lg);
}
.cb-modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 22px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-modal-header h2 {
  font-size: 16px;
  font-weight: 600;
}
.cb-modal-body {
  padding: 22px;
  overflow-y: auto;
  flex: 1;
}
.cb-modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 16px 22px;
  border-top: 1px solid var(--cb-border);
}

/* === Tabs === */
.cb-modal-wide {
  width: 720px;
  min-width: 420px;
  max-width: 90vw;
  resize: both;
  overflow: auto;
}
.cb-tab-bar {
  display: flex;
  border-bottom: 1px solid var(--cb-border);
  padding: 0 22px;
}
.cb-tab {
  background: none;
  border: none;
  padding: 12px 16px;
  font-size: 13px;
  color: var(--cb-text-muted);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  display: flex; align-items: center; gap: 6px;
  transition: all 0.15s ease;
}
.cb-tab:hover { color: var(--cb-text-secondary); }
.cb-tab.active {
  color: var(--cb-accent);
  border-bottom-color: var(--cb-accent);
  font-weight: 500;
}
.cb-tab-mark { font-size: 14px; }

.cb-textarea {
  resize: vertical;
  min-height: 100px;
  font-family: var(--cb-font-sans);
  line-height: 1.6;
}
.cb-input-sm { padding: 6px 10px; font-size: 12px; }

.cb-describe-hint {
  background: var(--cb-accent-soft);
  border-radius: var(--cb-radius-sm);
  padding: 10px 14px;
  font-size: 12px;
  color: var(--cb-text-secondary);
  line-height: 1.6;
  margin-bottom: 18px;
  display: flex; gap: 8px; align-items: flex-start;
}
.cb-describe-hint em {
  color: var(--cb-text);
  font-style: normal;
  font-weight: 500;
}
.cb-hint-mark {
  color: var(--cb-accent);
  font-size: 14px;
  flex-shrink: 0;
}

.cb-describe-toolbar {
  display: flex; justify-content: flex-end; gap: 8px;
  margin-top: 8px;
}

.cb-parse-card {
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.06), rgba(139, 92, 246, 0.04));
  border: 1px solid rgba(99, 102, 241, 0.18);
  border-radius: var(--cb-radius);
  padding: 14px 16px;
  margin-bottom: 18px;
  display: flex; flex-direction: column; gap: 10px;
}
.cb-parse-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--cb-accent);
  display: flex; align-items: center; gap: 6px;
}
.cb-spark { color: var(--cb-accent); }
.cb-parse-row {
  display: flex; align-items: center; gap: 12px;
  font-size: 12px;
}
.cb-parse-label {
  color: var(--cb-text-muted);
  min-width: 70px;
}
.cb-keychips { display: flex; flex-wrap: wrap; gap: 4px; }
.cb-keychip {
  padding: 2px 8px;
  border-radius: 4px;
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  font-family: var(--cb-font-mono);
  font-size: 11px;
  color: var(--cb-text-secondary);
}
.cb-dataset-list-compact { max-height: 130px; }

.cb-form-row {
  margin-bottom: 18px;
}
.cb-form-row:last-child {
  margin-bottom: 0;
}

.cb-dataset-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
}
.cb-dataset-item {
  padding: 10px 12px;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-dataset-item:hover {
  border-color: var(--cb-border-strong);
}
.cb-dataset-item.selected {
  border-color: var(--cb-accent);
  background: var(--cb-accent-soft);
}
.cb-ds-name {
  font-size: 13px;
  font-weight: 500;
  margin-bottom: 4px;
}
.cb-ds-meta {
  font-size: 11px;
  color: var(--cb-text-muted);
  display: flex;
  gap: 8px;
  align-items: center;
}

.cb-radio-group {
  display: grid;
  grid-template-columns: 1fr;
  gap: 6px;
}
.cb-radio-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-radio-item:hover {
  border-color: var(--cb-border-strong);
}
.cb-radio-item.selected {
  border-color: var(--cb-accent);
  background: var(--cb-accent-soft);
}
.cb-radio-item input {
  margin-top: 3px;
  accent-color: var(--cb-accent);
}
.cb-radio-title {
  font-size: 13px;
  font-weight: 500;
  margin-bottom: 2px;
}
.cb-radio-desc {
  font-size: 11px;
  color: var(--cb-text-muted);
}

/* 引擎选择 */
.cb-engine-group { display: flex; gap: 10px; }
.cb-engine-item {
  flex: 1; display: flex; gap: 10px; align-items: flex-start;
  padding: 12px 14px; border-radius: var(--cb-radius-sm);
  border: 1.5px solid var(--cb-border); cursor: pointer;
  transition: all 0.15s;
}
.cb-engine-item:hover { border-color: var(--cb-accent); }
.cb-engine-item.selected {
  border-color: var(--cb-accent);
  background: var(--cb-accent-soft);
}
.cb-engine-icon { font-size: 22px; line-height: 1; }
.cb-engine-title { font-size: 13px; font-weight: 600; margin-bottom: 2px; }
.cb-engine-desc { font-size: 11px; color: var(--cb-text-muted); line-height: 1.4; }
</style>
