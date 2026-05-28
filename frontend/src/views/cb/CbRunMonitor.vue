<template>
  <div class="cb-page" v-if="scenario">
    <!-- 顶部 -->
    <header class="cb-page-header">
      <div>
        <div class="cb-breadcrumb">
          <router-link to="/scenarios">场景</router-link>
          <span>/</span>
          <router-link :to="`/scenarios/${scenario.id}`">{{ scenario.name }}</router-link>
          <span>/</span>
          <span>运行中</span>
        </div>
        <h1 class="cb-page-title">仿真推演中</h1>
      </div>
      <div class="cb-action-row">
        <button v-if="status === 'running'" class="cb-btn" @click="onCancel">中止</button>
        <button
          v-if="status === 'completed'"
          class="cb-btn cb-btn-primary"
          @click="$router.push(`/runs/${runId}`)"
        >
          查看完整报告 →
        </button>
      </div>
    </header>

    <!-- 进度条 -->
    <div class="cb-card cb-progress-card">
      <div class="cb-progress-header">
        <div class="cb-progress-stage">
          <span class="cb-progress-dot" :class="status"></span>
          <span class="cb-progress-text">
            {{ status === 'running' ? `推演 Round ${currentRound}/${totalRounds}` : status === 'completed' ? '仿真完成' : '已中止' }}
          </span>
        </div>
        <span class="cb-progress-percent">{{ progress }}%</span>
      </div>
      <div class="cb-progress-bar">
        <div class="cb-progress-fill" :style="{ width: progress + '%' }"></div>
      </div>
    </div>

    <!-- 实时 KPI -->
    <div class="cb-kpi-strip">
      <div class="cb-kpi-tile">
        <div class="cb-kpi-label">累计 GMV</div>
        <div class="cb-kpi-value">¥{{ formatNum(liveKpis.gmv) }}</div>
      </div>
      <div class="cb-kpi-tile">
        <div class="cb-kpi-label">累计订单</div>
        <div class="cb-kpi-value">{{ liveKpis.orders }}</div>
      </div>
      <div class="cb-kpi-tile">
        <div class="cb-kpi-label">当前轮次</div>
        <div class="cb-kpi-value">{{ currentRound }} / {{ totalRounds }}</div>
      </div>
      <div class="cb-kpi-tile">
        <div class="cb-kpi-label">耗时</div>
        <div class="cb-kpi-value">{{ elapsed }}s</div>
      </div>
    </div>

    <!-- 双栏：图表 + 日志 -->
    <div class="cb-monitor-grid">
      <div class="cb-card">
        <div class="cb-card-header">
          <div class="cb-card-title">逐轮 GMV 趋势</div>
        </div>
        <v-chart class="cb-chart" :option="chartOption" autoresize />
      </div>

      <div class="cb-card cb-log-card">
        <div class="cb-card-header">
          <div class="cb-card-title">事件流</div>
          <span class="cb-badge">{{ events.length }} 条</span>
        </div>
        <div class="cb-event-stream" ref="streamEl">
          <div v-for="(ev, idx) in events" :key="idx" class="cb-event">
            <span class="cb-event-round">R{{ ev.round }}</span>
            <span class="cb-event-msg">{{ ev.msg }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { getScenario, startRun } from '../../store/cbStore'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const route = useRoute()
const router = useRouter()
const scenario = ref(getScenario(route.params.id))

const status = ref('running')
const currentRound = ref(0)
const totalRounds = ref(20)
const progress = ref(0)
const liveKpis = ref({ gmv: 0, orders: 0 })
const rounds = ref([])
const events = ref([])
const elapsed = ref(0)
const runId = ref(null)
const streamEl = ref(null)

let cancelFn = null
let elapsedTimer = null
const startTime = Date.now()

const chartOption = computed(() => ({
  grid: { left: 40, right: 16, top: 16, bottom: 28 },
  tooltip: { trigger: 'axis' },
  xAxis: {
    type: 'category',
    data: rounds.value.map(r => 'R' + r.round),
    axisLine: { lineStyle: { color: '#E2E8F0' } },
    axisLabel: { color: '#94A3B8', fontSize: 10 },
  },
  yAxis: {
    type: 'value',
    axisLine: { show: false },
    axisLabel: { color: '#94A3B8', fontSize: 10, formatter: v => v >= 1000 ? (v / 1000).toFixed(0) + 'k' : v },
    splitLine: { lineStyle: { color: '#F1F5F9' } },
  },
  series: [{
    type: 'line',
    smooth: true,
    symbol: 'circle',
    symbolSize: 5,
    data: rounds.value.map(r => r.newGmv),
    lineStyle: { width: 2, color: '#6366F1' },
    itemStyle: { color: '#6366F1' },
    areaStyle: {
      color: {
        type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [
          { offset: 0, color: 'rgba(99, 102, 241, 0.25)' },
          { offset: 1, color: 'rgba(99, 102, 241, 0)' },
        ],
      },
    },
  }],
}))

function formatNum(n) {
  if (n >= 10000) return (n / 10000).toFixed(1) + '万'
  return n.toLocaleString()
}

function generateEvent(r) {
  const templates = [
    `KOL @育儿专家张老师 直播带货，引流 ${Math.round(Math.random() * 200 + 50)} 人`,
    `消费者 #${Math.round(Math.random() * 100)} 完成下单（¥${r.newGmv > 0 ? Math.round(r.newGmv / Math.max(r.newOrders, 1)) : 199}）`,
    `品牌方推送优惠券，触达 ${Math.round(Math.random() * 500 + 200)} 用户`,
    `竞品发起价格战，本品转化率波动 ${(Math.random() * 4 - 2).toFixed(1)}%`,
    `新增 ${r.newOrders} 笔订单，本轮 GMV ¥${r.newGmv.toLocaleString()}`,
    `社交媒体好评 +${Math.round(Math.random() * 20 + 5)}，差评 -${Math.round(Math.random() * 5)}`,
  ]
  return templates[Math.floor(Math.random() * templates.length)]
}

function onCancel() {
  cancelFn?.()
  status.value = 'cancelled'
  if (elapsedTimer) clearInterval(elapsedTimer)
}

onMounted(() => {
  if (!scenario.value) {
    router.replace('/scenarios')
    return
  }

  elapsedTimer = setInterval(() => {
    elapsed.value = Math.round((Date.now() - startTime) / 1000)
  }, 200)

  const handle = startRun(scenario.value.id, {
    onProgress(p) {
      currentRound.value = p.currentRound
      totalRounds.value = p.totalRounds
      progress.value = p.progress
      rounds.value = p.rounds
      liveKpis.value = p.partialKpis
      const lastRound = p.rounds[p.rounds.length - 1]
      if (lastRound) {
        events.value.push({ round: lastRound.round, msg: generateEvent(lastRound) })
        // 自动滚到底部
        nextTick(() => {
          if (streamEl.value) streamEl.value.scrollTop = streamEl.value.scrollHeight
        })
      }
    },
    onComplete(result) {
      status.value = 'completed'
      runId.value = result.id
      progress.value = 100
      if (elapsedTimer) clearInterval(elapsedTimer)
      events.value.push({ round: result.totalRounds, msg: '✓ 仿真完成，结果已保存' })
    },
  })
  cancelFn = handle.cancel
  runId.value = handle.runId
})

onUnmounted(() => {
  cancelFn?.()
  if (elapsedTimer) clearInterval(elapsedTimer)
})
</script>

<style scoped>
.cb-page {
  padding: 28px 36px;
  max-width: 1500px;
  margin: 0 auto;
}
.cb-breadcrumb {
  display: flex; align-items: center; gap: 8px;
  font-size: 12px; color: var(--cb-text-muted);
  margin-bottom: 8px;
}
.cb-breadcrumb a {
  color: var(--cb-text-secondary);
  text-decoration: none;
}
.cb-breadcrumb a:hover { color: var(--cb-accent); }
.cb-page-header {
  display: flex; justify-content: space-between; align-items: flex-end;
  margin-bottom: 20px;
}
.cb-page-title {
  font-size: 24px; font-weight: 700; letter-spacing: -0.02em;
}

.cb-progress-card {
  margin-bottom: 16px;
}
.cb-progress-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 10px;
}
.cb-progress-stage {
  display: flex; align-items: center; gap: 8px;
  font-size: 13px; font-weight: 500;
}
.cb-progress-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--cb-accent);
}
.cb-progress-dot.running { animation: pulse 1.2s ease-in-out infinite; }
.cb-progress-dot.completed { background: var(--cb-success); }
.cb-progress-dot.cancelled { background: var(--cb-text-muted); }
@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.4); }
}
.cb-progress-percent {
  font-family: var(--cb-font-mono);
  font-size: 13px; font-weight: 600;
  color: var(--cb-accent);
}
.cb-progress-bar {
  height: 6px; background: var(--cb-border);
  border-radius: 3px; overflow: hidden;
}
.cb-progress-fill {
  height: 100%; background: linear-gradient(90deg, var(--cb-accent), #8B5CF6);
  transition: width 0.3s ease;
}

.cb-kpi-strip {
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 12px; margin-bottom: 16px;
}
.cb-kpi-tile {
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius);
  padding: 16px 18px;
}
.cb-kpi-label {
  font-size: 11px; color: var(--cb-text-muted);
  text-transform: uppercase; letter-spacing: 0.06em;
  margin-bottom: 6px;
}
.cb-kpi-value {
  font-size: 22px; font-weight: 700;
  font-family: var(--cb-font-mono);
  color: var(--cb-text);
}

.cb-monitor-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 16px;
}
.cb-chart { width: 100%; height: 320px; }

.cb-log-card {
  display: flex; flex-direction: column;
  max-height: 380px;
}
.cb-event-stream {
  flex: 1; overflow-y: auto;
  padding-right: 4px;
  display: flex; flex-direction: column; gap: 6px;
  font-size: 12px;
}
.cb-event {
  display: flex; gap: 10px;
  padding: 6px 8px;
  border-radius: var(--cb-radius-sm);
  background: var(--cb-surface-alt);
}
.cb-event-round {
  font-family: var(--cb-font-mono);
  font-weight: 600;
  color: var(--cb-accent);
  min-width: 28px;
}
.cb-event-msg {
  color: var(--cb-text-secondary);
  line-height: 1.5;
}
</style>
