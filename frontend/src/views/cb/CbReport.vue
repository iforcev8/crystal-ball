<template>
  <div class="cb-page" v-if="run">
    <!-- 顶部 -->
    <header class="cb-page-header">
      <div>
        <div class="cb-breadcrumb">
          <router-link to="/runs">运行历史</router-link>
          <span>/</span>
          <span>{{ run.scenarioName }}</span>
        </div>
        <h1 class="cb-page-title">预测报告</h1>
        <div class="cb-meta-row">
          <span>运行 ID: <span class="cb-mono">{{ run.id }}</span></span>
          <span>•</span>
          <span>{{ formatTime(run.startedAt) }}</span>
          <span>•</span>
          <span class="cb-badge cb-badge-info">{{ engineLabel }}</span>
          <span v-if="forecastData.rounds?.length">• {{ forecastData.rounds.length }} 轮</span>
        </div>
      </div>
      <div class="cb-action-row">
        <button class="cb-btn" @click="addToCompare">+ 加入对比</button>
        <button class="cb-btn cb-btn-primary" @click="rerun">重新运行</button>
      </div>
    </header>

    <!-- 摘要 -->
    <div v-if="forecastData.summary" class="cb-card cb-summary-card">
      <p class="cb-summary-text">{{ forecastData.summary }}</p>
    </div>

    <!-- KPI 卡片（动态）-->
    <div class="cb-kpi-strip" v-if="forecastData.kpis?.length">
      <div v-for="kpi in forecastData.kpis" :key="kpi.name" class="cb-kpi-tile">
        <div class="cb-kpi-label">{{ kpi.name }}</div>
        <div class="cb-kpi-value">{{ formatKpiValue(kpi.forecast) }}</div>
        <div class="cb-kpi-change" :class="kpi.change_pct >= 0 ? 'up' : 'down'" v-if="kpi.change_pct != null">
          {{ kpi.change_pct >= 0 ? '↑' : '↓' }} {{ Math.abs(kpi.change_pct).toFixed(1) }}%
        </div>
        <div class="cb-kpi-baseline" v-if="kpi.baseline != null">
          基线: {{ formatKpiValue(kpi.baseline) }}
        </div>
      </div>
    </div>

    <!-- 图表 + 洞察 -->
    <div class="cb-report-grid">
      <!-- 逐轮趋势 -->
      <div class="cb-card" v-if="forecastData.rounds?.length">
        <div class="cb-card-header">
          <div class="cb-card-title">📈 逐轮趋势</div>
        </div>
        <v-chart class="cb-chart" :option="trendOption" autoresize />
      </div>

      <!-- 逐轮事件描述 -->
      <div class="cb-card" v-if="forecastData.rounds?.length">
        <div class="cb-card-header">
          <div class="cb-card-title">📋 逐轮事件</div>
        </div>
        <div class="cb-round-timeline">
          <div v-for="rd in forecastData.rounds" :key="rd.round" class="cb-round-event">
            <div class="cb-round-badge">R{{ rd.round }}</div>
            <div class="cb-round-desc">{{ rd.description }}</div>
          </div>
        </div>
      </div>

      <!-- 洞察 -->
      <div class="cb-card cb-insights-card" v-if="forecastData.insights?.length">
        <div class="cb-card-header">
          <div class="cb-card-title">💡 关键洞察</div>
        </div>
        <ul class="cb-insights">
          <li v-for="(ins, idx) in forecastData.insights" :key="idx">
            <span class="cb-insight-num">{{ idx + 1 }}</span>
            <span>{{ ins }}</span>
          </li>
        </ul>
      </div>

      <!-- 风险 -->
      <div class="cb-card" v-if="forecastData.risks?.length">
        <div class="cb-card-header">
          <div class="cb-card-title">⚠️ 风险</div>
        </div>
        <ul class="cb-risk-list">
          <li v-for="(r, idx) in forecastData.risks" :key="idx">{{ r }}</li>
        </ul>
      </div>

      <!-- 建议 -->
      <div class="cb-card" v-if="forecastData.recommendations?.length">
        <div class="cb-card-header">
          <div class="cb-card-title">✅ 建议</div>
        </div>
        <ul class="cb-rec-list">
          <li v-for="(r, idx) in forecastData.recommendations" :key="idx">{{ r }}</li>
        </ul>
      </div>

      <!-- 变量配置 -->
      <div class="cb-card">
        <div class="cb-card-header">
          <div class="cb-card-title">⚙️ 本次变量配置</div>
        </div>
        <div class="cb-vars-list">
          <div v-for="(val, key) in run.variables" :key="key" class="cb-var-row">
            <span class="cb-var-name">{{ key }}</span>
            <span class="cb-var-val">{{ formatVar(val) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 分析对话 -->
    <div class="cb-card cb-chat-card">
      <div class="cb-card-header">
        <div class="cb-card-title">🤖 深入分析</div>
        <span class="cb-text-muted">基于预测结果提问，获得更深入的分析</span>
      </div>
      <div class="cb-chat-body">
        <div class="cb-chat-stream" ref="chatStreamEl">
          <div v-if="messages.length === 0" class="cb-chat-empty">
            <div class="cb-chat-empty-icon">💬</div>
            <div>对预测结果有疑问？在这里提问。</div>
            <div class="cb-chat-suggestions">
              <button v-for="s in suggestions" :key="s" class="cb-suggestion" @click="askQuick(s)">{{ s }}</button>
            </div>
          </div>
          <div v-for="(m, i) in messages" :key="i" class="cb-msg" :class="m.role">
            <div class="cb-msg-bubble">
              <div class="cb-msg-text">{{ m.text }}</div>
            </div>
          </div>
          <div v-if="thinking" class="cb-msg agent">
            <div class="cb-msg-bubble"><div class="cb-typing"><span></span><span></span><span></span></div></div>
          </div>
        </div>
        <div class="cb-chat-input-wrap">
          <input v-model="userInput" class="cb-input"
                 placeholder="输入问题，例如：最大的风险因素是什么？"
                 @keyup.enter="askAgent" />
          <button class="cb-btn cb-btn-primary" :disabled="!userInput.trim() || thinking" @click="askAgent">发送</button>
        </div>
      </div>
    </div>
  </div>

  <div v-else class="cb-empty">
    <div class="cb-empty-text">运行不存在</div>
    <router-link to="/runs" class="cb-btn cb-btn-primary">返回运行列表</router-link>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { getRun, cbStore } from '../../store/cbStore'
import { chatWithAnalyst } from '../../api/runs'

use([CanvasRenderer, LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent])

const route = useRoute()
const router = useRouter()
const rawRun = ref(getRun(route.params.runId))

const run = computed(() => rawRun.value)

// 从 forecast 数据中提取（兼容旧格式）
const forecastData = computed(() => {
  const r = run.value
  if (!r) return {}
  if (r.forecast) return r.forecast
  // 旧 mock 格式
  return {
    summary: '',
    kpis: [],
    rounds: r.rounds || [],
    insights: r.insights || [],
    risks: [],
    recommendations: [],
  }
})

const engineLabel = computed(() => ({
  forecast: 'LLM 预测',
  llm: 'LLM 预测',
  general: 'Agent 仿真',
  oasis: 'OASIS 仿真',
})[run.value?.engine] || '预测')

// === 图表 ===
const COLORS = ['#6366f1', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#06b6d4']

const trendOption = computed(() => {
  const rounds = forecastData.value.rounds || []
  if (!rounds.length) return {}

  // 从 kpi_snapshot 中提取所有 KPI 键
  const firstSnapshot = rounds[0]?.kpi_snapshot || {}
  const kpiKeys = Object.keys(firstSnapshot)
  if (!kpiKeys.length) return {}

  const series = kpiKeys.slice(0, 4).map((key, i) => ({
    name: key,
    type: i === 0 ? 'line' : 'bar',
    smooth: true,
    data: rounds.map(r => r.kpi_snapshot?.[key] || 0),
    lineStyle: i === 0 ? { color: COLORS[i], width: 2 } : undefined,
    itemStyle: { color: COLORS[i % COLORS.length] },
    areaStyle: i === 0 ? {
      color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [{ offset: 0, color: COLORS[i] + '40' }, { offset: 1, color: COLORS[i] + '00' }] }
    } : undefined,
    barWidth: 8,
    yAxisIndex: i === 0 ? 0 : 1,
  }))

  return {
    grid: { left: 60, right: 60, top: 40, bottom: 30 },
    tooltip: { trigger: 'axis' },
    legend: { right: 10, top: 0, textStyle: { color: '#64748B', fontSize: 11 } },
    xAxis: {
      type: 'category',
      data: rounds.map(x => 'R' + x.round),
      axisLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#94A3B8', fontSize: 10 },
    },
    yAxis: [
      { type: 'value', name: kpiKeys[0], position: 'left', axisLine: { show: false },
        axisLabel: { color: '#94A3B8', fontSize: 10, formatter: v => v >= 10000 ? (v / 10000).toFixed(0) + '万' : v >= 1000 ? (v / 1000).toFixed(0) + 'k' : v },
        splitLine: { lineStyle: { color: '#F1F5F9' } } },
      { type: 'value', name: kpiKeys[1] || '', position: 'right', axisLine: { show: false },
        axisLabel: { color: '#94A3B8', fontSize: 10 }, splitLine: { show: false } },
    ],
    series,
  }
})

// === 对话 ===
const userInput = ref('')
const messages = ref([])
const thinking = ref(false)
const chatStreamEl = ref(null)

const suggestions = computed(() => {
  const kpiNames = (forecastData.value.kpis || []).map(k => k.name).slice(0, 2)
  return [
    kpiNames[0] ? `为什么 ${kpiNames[0]} 会这样变化？` : '主要影响因素是什么？',
    '最大的风险是什么？',
    '有哪些改进建议？',
    kpiNames[1] ? `如何提升 ${kpiNames[1]}？` : '下一步应该怎么做？',
  ]
})

async function askAgent() {
  if (!userInput.value.trim() || !run.value) return
  const q = userInput.value.trim()
  messages.value.push({ role: 'user', text: q })
  userInput.value = ''
  thinking.value = true
  scrollChat()

  try {
    const resp = await chatWithAnalyst({
      question: q,
      forecast: forecastData.value,
      scenario_description: run.value.scenarioName || '',
      variables: run.value.variables || {},
      history: messages.value.filter(m => m.role === 'user' || m.role === 'agent').slice(-10).map(m => ({
        role: m.role === 'user' ? 'user' : 'assistant',
        content: m.text,
      })),
    })
    const reply = resp?.data?.reply || resp?.reply || '暂无回复'
    messages.value.push({ role: 'agent', text: reply })
  } catch (e) {
    messages.value.push({ role: 'agent', text: '分析失败: ' + (e?.message || '请稍后再试') })
  } finally {
    thinking.value = false
    scrollChat()
  }
}

function askQuick(q) {
  userInput.value = q
  askAgent()
}

function scrollChat() {
  setTimeout(() => {
    if (chatStreamEl.value) chatStreamEl.value.scrollTop = chatStreamEl.value.scrollHeight
  }, 50)
}

// === 工具函数 ===
function formatKpiValue(val) {
  if (val == null) return '-'
  if (typeof val === 'number') {
    if (Math.abs(val) >= 10000) return (val / 10000).toFixed(1) + '万'
    if (Math.abs(val) >= 1000) return (val / 1000).toFixed(1) + 'k'
    if (val % 1 !== 0) return val.toFixed(2)
    return val.toLocaleString()
  }
  return String(val)
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}

function formatVar(v) {
  if (Array.isArray(v)) return v.join('、')
  if (typeof v === 'boolean') return v ? '是' : '否'
  if (typeof v === 'number') return v % 1 === 0 ? v.toString() : v.toFixed(2)
  return String(v)
}

function addToCompare() {
  if (!cbStore.compareSelection) cbStore.compareSelection = []
  if (!cbStore.compareSelection.includes(run.value.id)) {
    cbStore.compareSelection.push(run.value.id)
  }
  router.push('/compare')
}

function rerun() {
  if (run.value?.scenarioId) {
    router.push(`/scenarios/${run.value.scenarioId}`)
  } else {
    router.push('/scenarios')
  }
}
</script>

<style scoped>
.cb-page { padding: 28px 36px; max-width: 1200px; margin: 0 auto; }
.cb-breadcrumb {
  display: flex; align-items: center; gap: 8px;
  font-size: 12px; color: var(--cb-text-muted); margin-bottom: 8px;
}
.cb-breadcrumb a { color: var(--cb-text-secondary); text-decoration: none; }
.cb-breadcrumb a:hover { color: var(--cb-accent); }
.cb-page-header {
  display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 20px;
}
.cb-page-title { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; margin-bottom: 6px; }
.cb-meta-row { display: flex; gap: 8px; align-items: center; font-size: 12px; color: var(--cb-text-muted); }
.cb-mono { font-family: var(--cb-font-mono); }

.cb-summary-card { margin-bottom: 16px; }
.cb-summary-text { font-size: 14px; line-height: 1.7; color: var(--cb-text); margin: 0; }

.cb-kpi-strip {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px; margin-bottom: 18px;
}
.cb-kpi-tile {
  background: var(--cb-surface); border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius); padding: 14px 16px;
}
.cb-kpi-label {
  font-size: 11px; color: var(--cb-text-muted);
  text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px;
}
.cb-kpi-value { font-size: 20px; font-weight: 700; font-family: var(--cb-font-mono); }
.cb-kpi-change { font-size: 12px; margin-top: 4px; font-weight: 500; }
.cb-kpi-change.up { color: var(--cb-success, #10b981); }
.cb-kpi-change.down { color: var(--cb-danger, #ef4444); }
.cb-kpi-baseline { font-size: 10px; color: var(--cb-text-muted); margin-top: 2px; }

.cb-report-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.cb-chart { width: 100%; height: 300px; }

.cb-round-timeline { max-height: 300px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
.cb-round-event { display: flex; gap: 10px; align-items: flex-start; }
.cb-round-badge {
  flex-shrink: 0; width: 32px; height: 22px;
  background: var(--cb-accent-soft); color: var(--cb-accent);
  font-size: 10px; font-weight: 700; border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
}
.cb-round-desc { font-size: 12px; line-height: 1.5; color: var(--cb-text-secondary); }

.cb-insights { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }
.cb-insights li { display: flex; gap: 10px; font-size: 13px; line-height: 1.6; color: var(--cb-text-secondary); }
.cb-insight-num {
  flex-shrink: 0; width: 20px; height: 20px; border-radius: 50%;
  background: var(--cb-accent-soft); color: var(--cb-accent);
  font-size: 11px; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
}

.cb-risk-list, .cb-rec-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
.cb-risk-list li, .cb-rec-list li { font-size: 13px; line-height: 1.6; color: var(--cb-text-secondary); padding-left: 16px; position: relative; }
.cb-risk-list li::before { content: '⚠'; position: absolute; left: 0; }
.cb-rec-list li::before { content: '✓'; position: absolute; left: 0; color: var(--cb-success, #10b981); }

.cb-vars-list { display: flex; flex-direction: column; gap: 6px; }
.cb-var-row {
  display: flex; justify-content: space-between; font-size: 12px;
  padding: 6px 0; border-bottom: 1px solid var(--cb-border);
}
.cb-var-row:last-child { border-bottom: 0; }
.cb-var-name { color: var(--cb-text-muted); }
.cb-var-val { font-weight: 500; font-family: var(--cb-font-mono); }

.cb-empty { text-align: center; padding: 80px; display: flex; flex-direction: column; align-items: center; gap: 16px; }
.cb-empty-text { color: var(--cb-text-muted); }

/* Chat */
.cb-chat-card { margin-top: 16px; }
.cb-text-muted { color: var(--cb-text-muted); font-size: 11px; }
.cb-chat-body { display: flex; flex-direction: column; height: 360px; }
.cb-chat-stream { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
.cb-chat-empty { margin: auto; text-align: center; color: var(--cb-text-muted); font-size: 13px; }
.cb-chat-empty-icon { font-size: 28px; margin-bottom: 8px; }
.cb-chat-suggestions { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 12px; }
.cb-suggestion {
  padding: 5px 10px; font-size: 11px;
  background: var(--cb-surface-alt); border: 1px solid var(--cb-border);
  border-radius: 999px; cursor: pointer; color: var(--cb-text-secondary);
  transition: all 0.15s;
}
.cb-suggestion:hover { border-color: var(--cb-accent); color: var(--cb-accent); }
.cb-msg { display: flex; gap: 8px; max-width: 85%; }
.cb-msg.user { align-self: flex-end; flex-direction: row-reverse; }
.cb-msg-bubble {
  padding: 8px 12px; border-radius: 12px; font-size: 13px; line-height: 1.5;
}
.cb-msg.user .cb-msg-bubble { background: var(--cb-accent); color: white; }
.cb-msg.agent .cb-msg-bubble { background: var(--cb-surface-alt); color: var(--cb-text); }
.cb-msg-text { white-space: pre-wrap; }
.cb-chat-input-wrap { display: flex; gap: 8px; padding: 12px; border-top: 1px solid var(--cb-border); }
.cb-chat-input-wrap .cb-input { flex: 1; }
.cb-typing span {
  display: inline-block; width: 6px; height: 6px; border-radius: 50%;
  background: var(--cb-text-muted); margin: 0 2px;
  animation: blink 1.2s infinite;
}
.cb-typing span:nth-child(2) { animation-delay: 0.2s; }
.cb-typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink { 0%, 80% { opacity: 0.3; } 40% { opacity: 1; } }
</style>
