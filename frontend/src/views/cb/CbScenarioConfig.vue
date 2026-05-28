<template>
  <div class="cb-page" v-if="scenario">
    <!-- 顶部 -->
    <header class="cb-page-header">
      <div>
        <div class="cb-breadcrumb">
          <router-link to="/scenarios">场景</router-link>
          <span>/</span>
          <span class="cb-badge" :class="categoryClass">{{ categoryLabel }}</span>
          <span class="cb-badge" :class="engineBadgeClass">{{ engineLabel }}</span>
        </div>
        <h1 class="cb-page-title cb-editable" @click="editingName = true">
          <input
            v-if="editingName"
            ref="nameInput"
            v-model="scenario.name"
            class="cb-name-input"
            @blur="saveName"
            @keyup.enter="saveName"
          />
          <template v-else>
            {{ scenario.name }}
            <span class="cb-edit-hint">✎</span>
          </template>
        </h1>
      </div>
      <div class="cb-action-row">
        <button class="cb-btn" @click="$router.push('/scenarios')">取消</button>
        <button class="cb-btn cb-btn-primary" :disabled="forecasting" @click="onRun">
          {{ forecasting ? '预测中…' : isOasis ? '▶ 启动仿真' : '▶ 开始预测' }}
        </button>
      </div>
    </header>

    <!-- 三栏 -->
    <div class="cb-config-layout">
      <!-- 左：场景信息 + 变量 -->
      <aside class="cb-config-left">
        <div class="cb-card">
          <div class="cb-card-header">
            <div class="cb-card-title">场景描述</div>
          </div>
          <div class="cb-side-block">
            <p class="cb-desc-text" v-if="scenario.description">{{ truncateDesc(scenario.description, 200) }}</p>
            <p class="cb-desc-text cb-text-muted" v-else>未提供场景描述</p>
          </div>
        </div>

        <div class="cb-card">
          <div class="cb-card-header">
            <div class="cb-card-title">{{ isOasis ? '仿真配置' : '预测配置' }}</div>
          </div>
          <div class="cb-scale-info">
            <div class="cb-scale-row">
              <span>数据源</span>
              <span class="cb-mono" v-if="dataset">{{ dataset.name }}</span>
              <span class="cb-mono cb-text-muted" v-else>未关联</span>
            </div>
            <div class="cb-scale-row">
              <span>引擎</span>
              <select class="cb-input cb-input-sm" v-model="scenario.engine" @change="onEngineChange" style="width:auto;font-size:12px;">
                <option value="forecast">🧠 LLM 趋势预测</option>
                <option value="general">🎭 Agent 多角色仿真</option>
                <option value="oasis">🌐 OASIS 社交仿真</option>
              </select>
            </div>
            <div class="cb-scale-row">
              <span>{{ isOasis ? '仿真轮次' : '预测轮次' }}</span>
              <span class="cb-mono">{{ maxRounds }} 轮</span>
            </div>
            <div class="cb-scale-row">
              <span>变量数</span>
              <span class="cb-mono">{{ variableDefs.length }} 个</span>
            </div>
            <div v-if="isOasis" class="cb-scale-row">
              <span>Agent 数量</span>
              <span class="cb-mono">{{ agentCount }} 人</span>
            </div>
          </div>
          <div class="cb-rounds-control">
            <label class="cb-label">轮次:</label>
            <input type="range" min="3" max="30" step="1"
                   v-model.number="maxRounds" class="cb-slider cb-slider-sm" />
            <span class="cb-mono">{{ maxRounds }}</span>
          </div>
          <div v-if="isOasis" class="cb-rounds-control">
            <label class="cb-label">Agent:</label>
            <input type="range" min="10" max="200" step="10"
                   v-model.number="agentCount" class="cb-slider cb-slider-sm" />
            <span class="cb-mono">{{ agentCount }}</span>
          </div>
        </div>

        <!-- What-if 变量 -->
        <div class="cb-card">
          <div class="cb-card-header">
            <div class="cb-card-title">What-if 变量</div>
            <button class="cb-btn cb-btn-ghost cb-btn-sm" @click="resetDefaults">重置</button>
          </div>
          <div class="cb-vars">
            <div v-for="vDef in variableDefs" :key="vDef.key" class="cb-var-item">
              <div class="cb-var-header">
                <label class="cb-var-label">{{ vDef.label }}</label>
                <span class="cb-var-value">{{ formatVarValue(vDef, scenario.variables[vDef.key]) }}</span>
              </div>
              <div v-if="vDef.description" class="cb-var-desc">{{ vDef.description }}</div>

              <template v-if="vDef.type === 'slider'">
                <input type="range" :min="vDef.min" :max="vDef.max" :step="vDef.step"
                       v-model.number="scenario.variables[vDef.key]" class="cb-slider" @change="onVarChange" />
                <div class="cb-slider-marks">
                  <span>{{ formatVarValue(vDef, vDef.min) }}</span>
                  <span>{{ formatVarValue(vDef, vDef.max) }}</span>
                </div>
              </template>

              <select v-else-if="vDef.type === 'select'" v-model="scenario.variables[vDef.key]"
                      class="cb-input" @change="onVarChange">
                <option v-for="opt in vDef.options" :key="opt" :value="opt">{{ opt }}</option>
              </select>

              <div v-else-if="vDef.type === 'multi-select'" class="cb-multi-select-var">
                <div class="cb-checkbox-group">
                  <label v-for="opt in vDef.options" :key="opt"
                         class="cb-checkbox-item" :class="{ checked: isVarSelected(vDef.key, opt) }">
                    <input type="checkbox" :checked="isVarSelected(vDef.key, opt)"
                           @change="toggleVarOption(vDef.key, opt)" />
                    <span>{{ opt }}</span>
                  </label>
                </div>
              </div>

              <label v-else-if="vDef.type === 'toggle'" class="cb-toggle">
                <input type="checkbox" v-model="scenario.variables[vDef.key]" @change="onVarChange" />
                <span>{{ scenario.variables[vDef.key] ? '是' : '否' }}</span>
              </label>
            </div>
          </div>
        </div>
      </aside>

      <!-- 中：图谱 + 逐轮结果 -->
      <section class="cb-config-center">
        <!-- 知识图谱 -->
        <div class="cb-card">
          <div class="cb-card-header">
            <div class="cb-card-title">🔗 业务知识图谱</div>
            <span v-if="graphLoading" class="cb-text-muted" style="font-size:12px">加载中…</span>
          </div>
          <div class="cb-graph-container" ref="graphContainer">
            <div v-if="graphLoading" class="cb-graph-placeholder">
              <div class="cb-spinner">◌</div>
              <p>正在加载图谱…</p>
            </div>
            <div v-else-if="!graphData.nodes.length" class="cb-graph-placeholder">
              <p class="cb-text-muted">暂无图谱数据</p>
              <p style="font-size:11px;color:var(--cb-text-muted)">上传数据并构建图谱后将在此展示</p>
            </div>
            <svg v-else ref="graphSvg" class="cb-graph-svg"></svg>
          </div>
          <div v-if="graphData.nodes.length" class="cb-graph-legend">
            <span v-for="(cat, i) in graphCategories" :key="cat">
              <span class="dot" :style="{ background: GRAPH_COLORS[i % GRAPH_COLORS.length] }"></span>
              {{ cat }}
            </span>
          </div>
        </div>

        <!-- 逐轮预测结果 -->
        <div v-if="forecast?.rounds?.length" class="cb-card">
          <div class="cb-card-header">
            <div class="cb-card-title">📊 逐轮{{ isOasis ? '仿真' : '预测' }} ({{ forecast.rounds.length }}轮)</div>
          </div>
          <div class="cb-round-list">
            <div v-for="rd in forecast.rounds" :key="rd.round" class="cb-round-item">
              <div class="cb-round-num">R{{ rd.round }}</div>
              <div class="cb-round-body">
                <div class="cb-round-desc">{{ rd.description }}</div>
                <div v-if="rd.kpi_snapshot" class="cb-round-kpis">
                  <span v-for="(val, key) in rd.kpi_snapshot" :key="key" class="cb-round-kpi">
                    {{ key }}: <strong>{{ formatKpiValue(val) }}</strong>
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 右：预测结果 + 对话 -->
      <aside class="cb-config-right">
        <!-- 预测前提示 -->
        <div v-if="!forecast && !forecasting" class="cb-card cb-tip-card">
          <div class="cb-tip-icon">{{ isOasis ? '🌐' : '🔮' }}</div>
          <div class="cb-tip-text">
            <template v-if="isOasis">
              调整左侧变量和 Agent 数量，然后点击 <strong>启动仿真</strong>。
              OASIS 会启动多个社交媒体 Agent 进行互动模拟。
            </template>
            <template v-else>
              调整左侧变量，然后点击 <strong>开始预测</strong>。
              LLM 会根据数据 profile 和变量设置，预测未来 {{ maxRounds }} 轮业务走势。
            </template>
          </div>
        </div>

        <!-- 预测中 -->
        <div v-if="forecasting" class="cb-card cb-loading-card">
          <div class="cb-spinner">◌</div>
          <p>{{ isOasis ? '正在运行 OASIS 仿真…' : '正在用 LLM 预测趋势…' }}</p>
        </div>

        <!-- 预测结果 -->
        <template v-if="forecast">
          <div class="cb-card cb-estimate-card">
            <div class="cb-card-header">
              <div class="cb-card-title">{{ isOasis ? '仿真结果' : '预测结果' }}</div>
              <span class="cb-badge cb-badge-accent">{{ engineLabel }}</span>
            </div>
            <p class="cb-forecast-summary">{{ forecast.summary }}</p>
            <div class="cb-est-grid" v-if="forecast.kpis?.length">
              <div v-for="kpi in forecast.kpis" :key="kpi.name" class="cb-est-mini">
                <div class="cb-est-mini-label">{{ kpi.name }}</div>
                <div class="cb-est-mini-value">{{ formatKpiValue(kpi.forecast) }}</div>
                <div class="cb-est-delta" :class="kpi.change_pct >= 0 ? 'up' : 'down'" v-if="kpi.change_pct != null">
                  {{ kpi.change_pct >= 0 ? '↑' : '↓' }} {{ Math.abs(kpi.change_pct).toFixed(1) }}%
                </div>
              </div>
            </div>
            <div class="cb-forecast-actions" v-if="lastRunId">
              <button class="cb-btn cb-btn-primary cb-btn-sm" @click="$router.push(`/runs/${lastRunId}`)">
                查看完整报告 →
              </button>
              <button class="cb-btn cb-btn-sm" @click="$router.push('/runs')">
                运行历史
              </button>
            </div>
          </div>

          <!-- 洞察 & 风险 -->
          <div class="cb-card" v-if="forecast.insights?.length || forecast.risks?.length || forecast.recommendations?.length">
            <div v-if="forecast.insights?.length">
              <div class="cb-mini-title">💡 洞察</div>
              <ul class="cb-insight-list">
                <li v-for="(ins, i) in forecast.insights" :key="i">{{ ins }}</li>
              </ul>
            </div>
            <div v-if="forecast.risks?.length">
              <div class="cb-mini-title">⚠️ 风险</div>
              <ul class="cb-risk-list">
                <li v-for="(r, i) in forecast.risks" :key="i">{{ r }}</li>
              </ul>
            </div>
            <div v-if="forecast.recommendations?.length">
              <div class="cb-mini-title">✅ 建议</div>
              <ul class="cb-rec-list">
                <li v-for="(r, i) in forecast.recommendations" :key="i">{{ r }}</li>
              </ul>
            </div>
          </div>
        </template>

        <!-- ═══ OASIS 模式: Agent 角色 Q&A ═══ -->
        <div v-if="isOasis" class="cb-card cb-chat-card">
          <div class="cb-card-header">
            <div class="cb-card-title">🤖 Agent 对话</div>
          </div>
          <!-- Agent 角色切换 -->
          <div class="cb-agent-tabs">
            <button v-for="a in agentPersonas" :key="a.key"
                    class="cb-agent-tab" :class="{ active: activeAgent === a.key }"
                    @click="activeAgent = a.key">
              <span class="cb-agent-tab-icon">{{ a.icon }}</span>
              <span class="cb-agent-tab-name">{{ a.name }}</span>
            </button>
          </div>
          <div class="cb-chat-body" ref="chatBody">
            <div v-if="!currentAgentMessages.length" class="cb-chat-empty">
              <p>选择一个 Agent 角色，然后提问。</p>
              <p style="font-size:11px;color:var(--cb-text-muted)">
                {{ activePersona?.hint || '尝试问：「这个策略对你有吸引力吗？」' }}
              </p>
            </div>
            <div v-for="(msg, i) in currentAgentMessages" :key="i"
                 class="cb-chat-msg" :class="msg.role">
              <div class="cb-chat-bubble">
                <div v-if="msg.role === 'assistant'" class="cb-chat-agent-name">{{ msg.agentName }}</div>
                {{ msg.content }}
              </div>
            </div>
            <div v-if="chatLoading" class="cb-chat-msg assistant">
              <div class="cb-chat-bubble cb-chat-typing">{{ activePersona?.name }} 思考中…</div>
            </div>
          </div>
          <div class="cb-chat-input-row">
            <input v-model="chatInput" class="cb-input cb-chat-input"
                   :placeholder="`向${activePersona?.name || 'Agent'}提问…`"
                   :disabled="chatLoading"
                   @keyup.enter="sendChat" />
            <button class="cb-btn cb-btn-primary cb-btn-sm" :disabled="!chatInput.trim() || chatLoading"
                    @click="sendChat">发送</button>
          </div>
        </div>

        <!-- ═══ LLM 模式: 统一分析助手 ═══ -->
        <div v-else class="cb-card cb-chat-card">
          <div class="cb-card-header">
            <div class="cb-card-title">🤖 分析助手</div>
          </div>
          <div class="cb-chat-body" ref="chatBody">
            <div v-if="!chatMessages.length" class="cb-chat-empty">
              <p>预测完成后，可以在这里深入分析。</p>
              <p style="font-size:11px;color:var(--cb-text-muted)">例如：「影响最大的因素是什么？」「如果提高 X 变量会怎样？」「风险如何规避？」</p>
            </div>
            <div v-for="(msg, i) in chatMessages" :key="i"
                 class="cb-chat-msg" :class="msg.role">
              <div class="cb-chat-bubble">{{ msg.content }}</div>
            </div>
            <div v-if="chatLoading" class="cb-chat-msg assistant">
              <div class="cb-chat-bubble cb-chat-typing">思考中…</div>
            </div>
          </div>
          <div class="cb-chat-input-row">
            <input v-model="chatInput" class="cb-input cb-chat-input"
                   placeholder="输入问题…"
                   :disabled="chatLoading"
                   @keyup.enter="sendChat" />
            <button class="cb-btn cb-btn-primary cb-btn-sm" :disabled="!chatInput.trim() || chatLoading"
                    @click="sendChat">发送</button>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getScenario, getDataset, updateScenario, getScenarioVarDefs,
  getScenarioGraph, chatWithAgent as mockChatWithAgent, saveRun,
} from '../../store/cbStore'
import { session, setLastRun } from '../../store/sessionStore'
import { runForecast, chatWithAnalyst, generateVariables } from '../../api/runs'
import { getGraphData as fetchGraphData, listGraphs } from '../../api/datasources'

const route = useRoute()
const router = useRouter()

const scenario = ref(getScenario(route.params.id))
const dataset = computed(() => {
  if (!scenario.value) return null
  const ds = getDataset(scenario.value.datasetId)
  if (ds) return ds
  if (session.dataset?.fileId === scenario.value.datasetId) {
    return { name: session.dataset.filename || '已上传数据', rows: session.dataset.rowCount, source: 'csv' }
  }
  return null
})
const variableDefs = computed(() => scenario.value ? getScenarioVarDefs(scenario.value) : [])

const isOasis = computed(() => scenario.value?.engine === 'oasis' || scenario.value?.engine === 'general')
const engineLabel = computed(() => ({
  llm: 'LLM 预测', forecast: 'LLM 预测', oasis: 'Agent 仿真', general: 'Agent 仿真', custom: '自定义模型'
})[scenario.value?.engine] || 'LLM 预测')
const engineBadgeClass = computed(() => ({
  llm: 'cb-badge-info', forecast: 'cb-badge-info', oasis: 'cb-badge-accent', general: 'cb-badge-accent', custom: 'cb-badge-warning'
})[scenario.value?.engine] || 'cb-badge-info')

const maxRounds = ref(10)
const agentCount = ref(50)
const forecasting = ref(false)
const forecast = ref(null)
const lastRunId = ref(null)

const editingName = ref(false)
const nameInput = ref(null)

watch(editingName, async v => {
  if (v) { await nextTick(); nameInput.value?.focus() }
})

function saveName() {
  editingName.value = false
  if (scenario.value) updateScenario(scenario.value.id, { name: scenario.value.name })
}

const categoryLabel = computed(() => ({
  promotion: '大促', new_product: '新品上市', inventory: '库存策略', custom: '自定义'
})[scenario.value?.category] || '自定义')

const categoryClass = computed(() => ({
  promotion: 'cb-badge-info', new_product: 'cb-badge-accent', inventory: 'cb-badge-warning'
})[scenario.value?.category] || '')

// ── 变量操作 ──

function formatVarValue(vDef, val) {
  if (val == null) return '-'
  if (vDef.type === 'multi-select') return Array.isArray(val) ? `${val.length}/${vDef.options?.length || 0}` : String(val)
  if (vDef.type === 'toggle') return val ? '是' : '否'
  if (vDef.unit) return `${val}${vDef.unit}`
  return String(val)
}

function isVarSelected(key, opt) {
  const arr = scenario.value?.variables?.[key]
  return Array.isArray(arr) && arr.includes(opt)
}

function toggleVarOption(key, opt) {
  if (!scenario.value?.variables) return
  let arr = scenario.value.variables[key]
  if (!Array.isArray(arr)) arr = []
  const idx = arr.indexOf(opt)
  if (idx >= 0) { if (arr.length > 1) arr.splice(idx, 1) }
  else { arr.push(opt) }
  scenario.value.variables[key] = [...arr]
  onVarChange()
}

function onVarChange() {
  if (scenario.value) updateScenario(scenario.value.id, { variables: scenario.value.variables })
  forecast.value = null
}

function onEngineChange() {
  if (scenario.value) updateScenario(scenario.value.id, { engine: scenario.value.engine })
  forecast.value = null
}

function resetDefaults() {
  if (!scenario.value) return
  variableDefs.value.forEach(v => {
    if (v.default !== undefined) scenario.value.variables[v.key] = JSON.parse(JSON.stringify(v.default))
  })
  onVarChange()
}

function truncateDesc(text, len) {
  return !text ? '' : text.length > len ? text.slice(0, len) + '…' : text
}

function formatKpiValue(val) {
  if (val == null) return '-'
  if (typeof val === 'number') {
    if (val >= 10000) return (val / 10000).toFixed(1) + '万'
    return val.toLocaleString(undefined, { maximumFractionDigits: 2 })
  }
  return String(val)
}

// ── 图谱 ──

const GRAPH_COLORS = ['#6366f1', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#84cc16']
const graphLoading = ref(false)
const graphData = ref({ nodes: [], edges: [] })
const graphContainer = ref(null)
const graphSvg = ref(null)

const graphCategories = computed(() => {
  // 对于后端图谱，用 labels
  const labels = new Set()
  graphData.value.nodes.forEach(n => {
    if (n.labels?.length) n.labels.forEach(l => labels.add(l))
    else if (n.category != null) labels.add(`类型${n.category}`)
  })
  return [...labels]
})

async function loadGraphData() {
  graphLoading.value = true
  try {
    // 先尝试从后端加载真实图谱
    const resp = await listGraphs()
    const graphs = resp?.data || resp || []
    if (graphs.length) {
      const gid = graphs[graphs.length - 1].graph_id || graphs[graphs.length - 1].id
      const gResp = await fetchGraphData(gid)
      const d = gResp?.data || gResp || {}
      if (d.nodes?.length) {
        graphData.value = { nodes: d.nodes, edges: d.edges || [] }
        graphLoading.value = false
        return
      }
    }
  } catch (e) {
    console.warn('后端图谱加载失败，使用场景图谱:', e)
  }

  // 回退到 mock 场景图谱
  try {
    const mock = getScenarioGraph(scenario.value)
    if (mock?.nodes?.length) {
      graphData.value = {
        nodes: mock.nodes.map(n => ({
          uuid: n.id,
          name: n.name,
          labels: [`类型${n.category}`],
          category: n.category,
          value: n.value,
        })),
        edges: mock.links.map((l, i) => ({
          uuid: `e_${i}`,
          source_uuid: l.source,
          target_uuid: l.target,
          relation_type: l.label || '',
        })),
      }
    }
  } catch (e2) {
    console.warn('场景图谱也失败:', e2)
  } finally {
    graphLoading.value = false
  }
}

// 简易 SVG 力导向图
let simTimer = null
function renderGraph() {
  const svg = graphSvg.value
  const container = graphContainer.value
  if (!svg || !container || !graphData.value.nodes.length) return

  const W = container.clientWidth
  const H = 320
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`)
  svg.innerHTML = ''

  const nodes = graphData.value.nodes.map((n, i) => ({
    ...n,
    x: W / 2 + (Math.random() - 0.5) * W * 0.6,
    y: H / 2 + (Math.random() - 0.5) * H * 0.6,
    vx: 0, vy: 0,
    color: GRAPH_COLORS[(n.category ?? i) % GRAPH_COLORS.length],
  }))
  const nodeMap = Object.fromEntries(nodes.map(n => [n.uuid, n]))
  const edges = graphData.value.edges.filter(e => nodeMap[e.source_uuid] && nodeMap[e.target_uuid])

  const ns = 'http://www.w3.org/2000/svg'
  const edgeEls = edges.map(e => {
    const line = document.createElementNS(ns, 'line')
    line.setAttribute('stroke', '#d1d5db')
    line.setAttribute('stroke-width', '1.5')
    svg.appendChild(line)
    const text = document.createElementNS(ns, 'text')
    text.setAttribute('font-size', '9')
    text.setAttribute('fill', '#9ca3af')
    text.setAttribute('text-anchor', 'middle')
    text.textContent = e.relation_type || ''
    svg.appendChild(text)
    return { line, text, edge: e }
  })

  const nodeEls = nodes.map(n => {
    const g = document.createElementNS(ns, 'g')
    g.style.cursor = 'pointer'
    const circle = document.createElementNS(ns, 'circle')
    circle.setAttribute('r', '14')
    circle.setAttribute('fill', n.color)
    circle.setAttribute('opacity', '0.85')
    g.appendChild(circle)
    const text = document.createElementNS(ns, 'text')
    text.setAttribute('font-size', '10')
    text.setAttribute('fill', '#1f2937')
    text.setAttribute('text-anchor', 'middle')
    text.setAttribute('dy', '26')
    text.textContent = (n.name || '').slice(0, 8)
    g.appendChild(text)
    svg.appendChild(g)
    return { g, node: n }
  })

  let iter = 0
  function tick() {
    iter++
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        let dx = nodes[j].x - nodes[i].x
        let dy = nodes[j].y - nodes[i].y
        let dist = Math.sqrt(dx * dx + dy * dy) || 1
        let force = 800 / (dist * dist)
        let fx = (dx / dist) * force, fy = (dy / dist) * force
        nodes[i].vx -= fx; nodes[i].vy -= fy
        nodes[j].vx += fx; nodes[j].vy += fy
      }
    }
    edges.forEach(e => {
      const s = nodeMap[e.source_uuid], t = nodeMap[e.target_uuid]
      if (!s || !t) return
      let dx = t.x - s.x, dy = t.y - s.y
      let dist = Math.sqrt(dx * dx + dy * dy) || 1
      let force = (dist - 100) * 0.01
      let fx = (dx / dist) * force, fy = (dy / dist) * force
      s.vx += fx; s.vy += fy; t.vx -= fx; t.vy -= fy
    })
    nodes.forEach(n => {
      n.vx += (W / 2 - n.x) * 0.002
      n.vy += (H / 2 - n.y) * 0.002
    })
    nodes.forEach(n => {
      n.vx *= 0.85; n.vy *= 0.85
      n.x = Math.max(20, Math.min(W - 20, n.x + n.vx))
      n.y = Math.max(20, Math.min(H - 20, n.y + n.vy))
    })
    edgeEls.forEach(({ line, text, edge }) => {
      const s = nodeMap[edge.source_uuid], t = nodeMap[edge.target_uuid]
      if (!s || !t) return
      line.setAttribute('x1', s.x); line.setAttribute('y1', s.y)
      line.setAttribute('x2', t.x); line.setAttribute('y2', t.y)
      text.setAttribute('x', (s.x + t.x) / 2)
      text.setAttribute('y', (s.y + t.y) / 2 - 4)
    })
    nodeEls.forEach(({ g, node }) => {
      g.setAttribute('transform', `translate(${node.x},${node.y})`)
    })
    if (iter < 150) simTimer = requestAnimationFrame(tick)
  }
  tick()
}

watch(() => graphData.value.nodes.length, (n) => {
  if (n > 0) nextTick(renderGraph)
})

onMounted(async () => {
  loadGraphData()
  // 如果场景没有自定义变量定义（使用默认模板），且有描述，自动生成
  if (scenario.value && !scenario.value.customVariableDefs?.length && scenario.value.description) {
    try {
      const resp = await generateVariables({
        scenario_description: scenario.value.description,
        graph_id: session.dataset?.graphId || '',
      })
      if (resp.success !== false && resp.data?.variable_defs?.length) {
        const defs = resp.data.variable_defs
        scenario.value.customVariableDefs = defs
        // 用新变量的默认值填充 variables
        const vars = {}
        defs.forEach(v => { vars[v.key] = v.default })
        scenario.value.variables = vars
        updateScenario(scenario.value.id, {
          customVariableDefs: defs,
          variables: vars,
        })
      }
    } catch (e) {
      console.warn('动态变量生成失败，使用默认模板:', e)
    }
  }
})
onBeforeUnmount(() => { if (simTimer) cancelAnimationFrame(simTimer) })

// ── LLM 预测 / OASIS 仿真 ──

async function onRun() {
  if (!scenario.value || forecasting.value) return
  forecasting.value = true
  forecast.value = null

  try {
    const payload = {
      scenario_description: scenario.value.description || scenario.value.name,
      variables: scenario.value.variables || {},
      variable_defs: variableDefs.value.map(v => ({
        key: v.key, label: v.label, type: v.type,
        unit: v.unit || '', description: v.description || '',
        options: v.options || null,
      })),
      max_rounds: maxRounds.value,
    }
    if (session.profile) {
      payload.data_profile = session.profile.data_profile || null
      payload.business_summary = session.profile.business_summary || ''
      payload.kpi_columns = session.profile.kpi_columns || null
    }
    // 注入图谱 ID（如果 session 中有）
    if (session.dataset?.graphId) {
      payload.graph_id = session.dataset.graphId
    }
    if (isOasis.value) {
      payload.engine_type = scenario.value?.engine === 'oasis' ? 'general' : 'general'
      payload.agent_count = agentCount.value
    }

    const resp = await runForecast(payload)
    if (resp.success === false) throw new Error(resp.error || '预测失败')
    forecast.value = resp.data || resp

    // 保存到运行历史
    const run = saveRun({
      scenarioId: scenario.value.id,
      scenarioName: scenario.value.name,
      engine: scenario.value.engine || 'forecast',
      variables: { ...scenario.value.variables },
      forecast: forecast.value,
      datasource: dataset.value?.name || session.dataset?.filename || '',
      projectId: session.currentProject?.id || scenario.value.projectId || null,
    })

    // 更新 session 状态
    lastRunId.value = run.id
    setLastRun({
      runId: run.id,
      scenarioId: scenario.value.id,
      scenarioName: scenario.value.name,
    })
  } catch (e) {
    alert((isOasis.value ? '仿真' : '预测') + '失败: ' + (e?.message || '未知错误'))
  } finally {
    forecasting.value = false
  }
}

// ── Agent 角色 (OASIS) — 从图谱动态生成 ──

const DEFAULT_PERSONAS = [
  { key: 'analyst',    name: '分析师',   icon: '📊', hint: '「这个场景的关键风险是什么？」' },
  { key: 'strategist', name: '策略师',   icon: '🧠', hint: '「最优的资源分配方案是？」' },
  { key: 'critic',     name: '质疑者',   icon: '⚡', hint: '「这个假设可能出什么问题？」' },
  { key: 'executor',   name: '执行者',   icon: '🎯', hint: '「落地需要注意什么？」' },
]

// 从图谱节点中推导 agent 角色
const agentPersonas = computed(() => {
  const nodes = graphData.value.nodes
  if (!nodes.length) return DEFAULT_PERSONAS

  // 从图谱实体中提取可作为 agent 的类型
  const labelMap = {}
  nodes.forEach(n => {
    const label = n.labels?.[0] || n.label || 'Entity'
    if (!labelMap[label]) labelMap[label] = []
    labelMap[label].push(n.name)
  })

  const ICONS = ['🏢', '👤', '📣', '🎯', '📦', '🌐', '💰', '🔬']
  const personas = Object.entries(labelMap).slice(0, 5).map(([label, names], i) => {
    const representName = names.length <= 2 ? names.join('、') : `${names[0]} 等${names.length}个`
    return {
      key: label.toLowerCase().replace(/\s+/g, '_'),
      name: `${label} (${representName})`,
      icon: ICONS[i % ICONS.length],
      hint: `「作为${label}角色，你如何看待当前场景？」`,
    }
  })

  // 始终添加一个 "综合分析师" 角色
  personas.push({ key: 'analyst', name: '综合分析师', icon: '📊', hint: '「综合各方视角，给出整体建议」' })
  return personas
})

const activeAgent = ref('')
// 当 personas 变化时重置选中
watch(agentPersonas, (ps) => {
  if (ps.length && !ps.find(p => p.key === activeAgent.value)) {
    activeAgent.value = ps[0].key
  }
}, { immediate: true })

const activePersona = computed(() => agentPersonas.value.find(a => a.key === activeAgent.value) || agentPersonas.value[0])

// 每个 agent 独立对话历史
const agentChatHistory = ref({})
const currentAgentMessages = computed(() => agentChatHistory.value[activeAgent.value] || [])

// ── 对话（统一 + OASIS Agent） ──

const chatMessages = ref([])
const chatInput = ref('')
const chatLoading = ref(false)
const chatBody = ref(null)

async function sendChat() {
  const q = chatInput.value.trim()
  if (!q || chatLoading.value) return

  if (isOasis.value) {
    await sendOasisChat(q)
  } else {
    await sendLlmChat(q)
  }
}

async function sendLlmChat(q) {
  chatMessages.value.push({ role: 'user', content: q })
  chatInput.value = ''
  chatLoading.value = true
  await nextTick()
  scrollChat()

  try {
    const resp = await chatWithAnalyst({
      question: q,
      forecast: forecast.value || {},
      scenario_description: scenario.value?.description || scenario.value?.name || '',
      variables: scenario.value?.variables || {},
      business_summary: session.profile?.business_summary || '',
      graph_id: session.dataset?.graphId || '',
      history: chatMessages.value.slice(-10),
    })
    const reply = resp?.data?.reply || resp?.reply || '暂无回复'
    chatMessages.value.push({ role: 'assistant', content: reply })
  } catch (e) {
    chatMessages.value.push({ role: 'assistant', content: '抱歉，分析失败: ' + (e?.message || '未知错误') })
  } finally {
    chatLoading.value = false
    await nextTick()
    scrollChat()
  }
}

async function sendOasisChat(q) {
  const agentKey = activeAgent.value
  if (!agentChatHistory.value[agentKey]) agentChatHistory.value[agentKey] = []
  const history = agentChatHistory.value[agentKey]
  history.push({ role: 'user', content: q })
  chatInput.value = ''
  chatLoading.value = true
  await nextTick()
  scrollChat()

  try {
    // 先尝试后端 Agent 对话
    const resp = await chatWithAnalyst({
      question: q,
      forecast: forecast.value || {},
      scenario_description: scenario.value?.description || scenario.value?.name || '',
      variables: scenario.value?.variables || {},
      business_summary: session.profile?.business_summary || '',
      graph_id: session.dataset?.graphId || '',
      history: history.filter(m => m.role === 'user' || m.role === 'assistant').slice(-10),
      agent_role: agentKey,
    })
    const reply = resp?.data?.reply || resp?.reply || '暂无回复'
    history.push({ role: 'assistant', content: reply, agentName: activePersona.value?.name })
  } catch (e) {
    // 回退到 mock agent 对话
    if (forecast.value?.kpis) {
      // 构造一个 mock run 用于 chatWithAgent
      const mockRun = {
        kpis: {
          gmv: forecast.value.kpis.find(k => /gmv/i.test(k.name))?.forecast || 100000,
          orders: forecast.value.kpis.find(k => /订单|order/i.test(k.name))?.forecast || 500,
          conversion: (forecast.value.kpis.find(k => /转化|conv/i.test(k.name))?.forecast || 0.15),
          sentiment: 0.65,
          rating: 4.2,
        },
        variables: scenario.value?.variables || {},
      }
      const result = mockChatWithAgent({ run: mockRun, agentType: agentKey, question: q })
      history.push({ role: 'assistant', content: result.text, agentName: result.agent })
    } else {
      history.push({ role: 'assistant', content: '请先运行仿真后再与 Agent 对话。', agentName: activePersona.value?.name })
    }
  } finally {
    chatLoading.value = false
    await nextTick()
    scrollChat()
  }
}

function scrollChat() {
  if (chatBody.value) chatBody.value.scrollTop = chatBody.value.scrollHeight
}
</script>

<style scoped>
.cb-page { padding: 28px 36px; max-width: 1600px; margin: 0 auto; }

.cb-breadcrumb { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--cb-text-muted); margin-bottom: 8px; }
.cb-breadcrumb a { color: var(--cb-text-secondary); text-decoration: none; }
.cb-breadcrumb a:hover { color: var(--cb-accent); }

.cb-page-header { display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 24px; }
.cb-page-title { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; display: flex; align-items: center; gap: 10px; }
.cb-editable { cursor: text; }
.cb-edit-hint { font-size: 13px; color: var(--cb-text-muted); opacity: 0; transition: opacity 0.15s ease; }
.cb-editable:hover .cb-edit-hint { opacity: 1; }
.cb-name-input { font: inherit; border: 1px solid var(--cb-accent); border-radius: var(--cb-radius-sm); padding: 4px 8px; background: var(--cb-surface); outline: none; }
.cb-action-row { display: flex; gap: 8px; }

.cb-config-layout { display: grid; grid-template-columns: 260px 1fr 340px; gap: 16px; align-items: start; }

/* 左 */
.cb-config-left { display: flex; flex-direction: column; gap: 14px; }
.cb-side-block { padding: 4px 0; }
.cb-desc-text { font-size: 12px; line-height: 1.6; color: var(--cb-text-secondary); padding: 0 4px; max-height: 120px; overflow-y: auto; }
.cb-scale-info { display: flex; flex-direction: column; gap: 8px; }
.cb-scale-row { display: flex; justify-content: space-between; font-size: 12px; color: var(--cb-text-secondary); }
.cb-mono { font-family: var(--cb-font-mono); color: var(--cb-text); }
.cb-rounds-control { display: flex; align-items: center; gap: 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--cb-border); font-size: 12px; }
.cb-slider-sm { width: 80px; }

.cb-vars { display: flex; flex-direction: column; gap: 18px; }
.cb-var-item { display: flex; flex-direction: column; gap: 6px; }
.cb-var-header { display: flex; justify-content: space-between; align-items: baseline; }
.cb-var-label { font-size: 13px; font-weight: 500; }
.cb-var-desc { font-size: 11px; color: var(--cb-text-muted); margin-top: -2px; }
.cb-var-value { font-size: 13px; font-weight: 600; color: var(--cb-accent); font-family: var(--cb-font-mono); }

.cb-slider { width: 100%; height: 4px; border-radius: 2px; background: var(--cb-border); appearance: none; outline: none; cursor: pointer; }
.cb-slider::-webkit-slider-thumb { appearance: none; width: 14px; height: 14px; border-radius: 50%; background: var(--cb-accent); border: 2px solid #fff; box-shadow: 0 1px 3px rgba(0,0,0,0.15); cursor: grab; }
.cb-slider::-webkit-slider-thumb:active { cursor: grabbing; }
.cb-slider-marks { display: flex; justify-content: space-between; font-size: 10px; color: var(--cb-text-muted); font-family: var(--cb-font-mono); }

.cb-multi-select-var { margin: 2px 0; }
.cb-checkbox-group { display: flex; flex-wrap: wrap; gap: 4px; }
.cb-checkbox-item { display: flex; align-items: center; gap: 3px; font-size: 11px; padding: 3px 8px; border: 1px solid var(--cb-border); border-radius: 4px; cursor: pointer; transition: all 0.15s; user-select: none; }
.cb-checkbox-item input { display: none; }
.cb-checkbox-item.checked { background: var(--cb-accent-soft); border-color: var(--cb-accent); color: var(--cb-accent); font-weight: 600; }
.cb-checkbox-item:hover { border-color: var(--cb-accent); }
.cb-toggle { display: flex; align-items: center; gap: 8px; font-size: 13px; cursor: pointer; }

/* 中 — 图谱 + 逐轮 */
.cb-config-center { display: flex; flex-direction: column; gap: 16px; }

.cb-graph-container { width: 100%; height: 320px; position: relative; overflow: hidden; border-radius: var(--cb-radius-sm); background: var(--cb-surface-alt, #f8fafc); }
.cb-graph-svg { width: 100%; height: 100%; }
.cb-graph-placeholder { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: var(--cb-text-muted); font-size: 13px; }
.cb-graph-legend { display: flex; flex-wrap: wrap; gap: 10px; font-size: 11px; color: var(--cb-text-muted); padding: 8px 4px 0; }
.cb-graph-legend .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }

.cb-round-list { padding: 0 12px 8px; max-height: 400px; overflow-y: auto; }
.cb-round-item { display: flex; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--cb-border); font-size: 12px; }
.cb-round-item:last-child { border-bottom: none; }
.cb-round-num { font-family: var(--cb-font-mono); font-weight: 600; color: var(--cb-accent); min-width: 32px; padding-top: 1px; }
.cb-round-body { flex: 1; }
.cb-round-desc { color: var(--cb-text-secondary); line-height: 1.5; }
.cb-round-kpis { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 4px; }
.cb-round-kpi { font-size: 11px; color: var(--cb-text-muted); background: var(--cb-surface-alt, #f1f5f9); padding: 2px 6px; border-radius: 3px; }
.cb-round-kpi strong { color: var(--cb-text); font-weight: 600; }

/* 右 */
.cb-config-right { display: flex; flex-direction: column; gap: 14px; }

.cb-tip-card { display: flex; gap: 10px; align-items: flex-start; background: var(--cb-surface-alt, #f8fafc); border-color: var(--cb-border); }
.cb-tip-icon { font-size: 18px; }
.cb-tip-text { font-size: 12px; color: var(--cb-text-secondary); line-height: 1.6; }

.cb-loading-card { text-align: center; padding: 30px 16px; color: var(--cb-text-secondary); }
.cb-spinner { font-size: 28px; animation: spin 1.5s linear infinite; margin-bottom: 8px; }
@keyframes spin { to { transform: rotate(360deg); } }

.cb-estimate-card { background: linear-gradient(180deg, var(--cb-accent-soft) 0%, var(--cb-surface) 60%); }
.cb-forecast-summary { font-size: 13px; line-height: 1.6; color: var(--cb-text-secondary); padding: 0 4px 12px; }
.cb-forecast-actions { display: flex; gap: 8px; padding-top: 12px; border-top: 1px solid var(--cb-border); }
.cb-est-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 0 0 8px; }
.cb-est-mini { background: var(--cb-surface); border: 1px solid var(--cb-border); border-radius: var(--cb-radius-sm); padding: 8px 10px; }
.cb-est-mini-label { font-size: 10px; color: var(--cb-text-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; }
.cb-est-mini-value { font-size: 15px; font-weight: 600; font-family: var(--cb-font-mono); }
.cb-est-delta { font-size: 11px; font-weight: 500; margin-top: 2px; }
.cb-est-delta.up { color: #16a34a; }
.cb-est-delta.down { color: #dc2626; }

.cb-mini-title { font-size: 12px; font-weight: 600; padding: 8px 12px 4px; color: var(--cb-text); }
.cb-insight-list, .cb-risk-list, .cb-rec-list { padding: 0 12px 10px 26px; font-size: 12px; line-height: 1.7; color: var(--cb-text-secondary); }
.cb-insight-list li, .cb-risk-list li, .cb-rec-list li { margin-bottom: 3px; }

/* Agent 角色标签 (OASIS) */
.cb-agent-tabs { display: flex; gap: 2px; padding: 6px 10px; border-bottom: 1px solid var(--cb-border); overflow-x: auto; }
.cb-agent-tab { display: flex; align-items: center; gap: 4px; padding: 6px 10px; border: none; border-radius: 6px; background: transparent; font-size: 12px; cursor: pointer; transition: all 0.15s; white-space: nowrap; }
.cb-agent-tab:hover { background: var(--cb-surface-alt, #f1f5f9); }
.cb-agent-tab.active { background: var(--cb-accent-soft); color: var(--cb-accent); font-weight: 600; }
.cb-agent-tab-icon { font-size: 14px; }
.cb-agent-tab-name { font-size: 11px; }

/* 对话 */
.cb-chat-card { display: flex; flex-direction: column; min-height: 300px; max-height: 480px; }
.cb-chat-body { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
.cb-chat-empty { text-align: center; padding: 30px 10px; font-size: 13px; color: var(--cb-text-muted); }
.cb-chat-msg { display: flex; }
.cb-chat-msg.user { justify-content: flex-end; }
.cb-chat-msg.assistant { justify-content: flex-start; }
.cb-chat-bubble { max-width: 85%; padding: 8px 12px; border-radius: 12px; font-size: 13px; line-height: 1.6; word-break: break-word; }
.cb-chat-msg.user .cb-chat-bubble { background: var(--cb-accent); color: #fff; border-bottom-right-radius: 4px; }
.cb-chat-msg.assistant .cb-chat-bubble { background: var(--cb-surface-alt, #f1f5f9); color: var(--cb-text); border-bottom-left-radius: 4px; }
.cb-chat-agent-name { font-size: 10px; font-weight: 600; color: var(--cb-accent); margin-bottom: 2px; }
.cb-chat-typing { opacity: 0.7; font-style: italic; }
.cb-chat-input-row { display: flex; gap: 6px; padding: 10px 12px; border-top: 1px solid var(--cb-border); }
.cb-chat-input { flex: 1; font-size: 13px; }

.cb-text-muted { color: var(--cb-text-muted); }
</style>
