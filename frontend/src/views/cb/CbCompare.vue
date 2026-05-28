<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">方案对比</h1>
        <p class="cb-page-sub">对比同一场景下不同参数运行的预测结果</p>
      </div>
    </header>

    <!-- 选择栏 -->
    <div class="cb-card cb-selector-card">
      <div class="cb-selector-header">
        <div class="cb-card-title">已选择 {{ selectedRuns.length }} 次运行</div>
        <button class="cb-btn cb-btn-ghost cb-btn-sm" @click="cbStore.compareSelection = []">清空</button>
      </div>

      <div v-if="selectedRuns.length === 0" class="cb-selector-empty">
        从下方选择同一场景的运行记录进行对比
      </div>

      <div v-else class="cb-selector-chips">
        <div
          v-for="(r, i) in selectedRuns"
          :key="r.id"
          class="cb-chip"
          :style="{ borderColor: COLORS[i] }"
        >
          <span class="cb-chip-dot" :style="{ background: COLORS[i] }"></span>
          <span class="cb-chip-name">{{ formatTime(r.startedAt) }}</span>
          <span class="cb-chip-id">{{ r.id.slice(-6) }}</span>
          <button class="cb-chip-x" @click="remove(r.id)">×</button>
        </div>

        <button v-if="selectedRuns.length < 4" class="cb-chip cb-chip-add" @click="showPicker = true">
          + 添加
        </button>
      </div>

      <!-- 不同场景警告 -->
      <div v-if="hasMixedScenarios" class="cb-warn-bar">
        ⚠ 当前选中的运行来自不同场景，对比结果可能无意义。建议选择同一场景的运行。
      </div>
    </div>

    <!-- 对比内容 -->
    <template v-if="selectedRuns.length >= 2">
      <!-- KPI 对比表（动态） -->
      <div class="cb-card">
        <div class="cb-card-header">
          <div class="cb-card-title">KPI 对比</div>
        </div>
        <table class="cb-compare-table">
          <thead>
            <tr>
              <th>指标</th>
              <th v-for="(r, i) in selectedRuns" :key="r.id">
                <span class="cb-th-dot" :style="{ background: COLORS[i] }"></span>
                {{ formatTime(r.startedAt) }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="kpiName in commonKpiNames" :key="kpiName">
              <td class="cb-metric-name">{{ kpiName }}</td>
              <td
                v-for="(r, i) in selectedRuns"
                :key="r.id"
                :class="{ 'cb-cell-best': isBest(kpiName, r) }"
              >
                {{ getKpiValue(r, kpiName) }}
                <span v-if="getKpiChange(r, kpiName)" class="cb-change-tag" :class="getKpiChange(r, kpiName) >= 0 ? 'up' : 'down'">
                  {{ getKpiChange(r, kpiName) >= 0 ? '+' : '' }}{{ getKpiChange(r, kpiName).toFixed(1) }}%
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 逐轮趋势对比 -->
      <div class="cb-card" v-if="trendCompareOption.series">
        <div class="cb-card-header">
          <div class="cb-card-title">逐轮趋势对比（{{ primaryKpiName }}）</div>
        </div>
        <v-chart class="cb-chart" :option="trendCompareOption" autoresize />
      </div>

      <!-- 变量差异 -->
      <div class="cb-card" v-if="variableDiffs.length">
        <div class="cb-card-header">
          <div class="cb-card-title">变量差异</div>
        </div>
        <table class="cb-compare-table">
          <thead>
            <tr>
              <th>变量</th>
              <th v-for="(r, i) in selectedRuns" :key="r.id">
                <span class="cb-th-dot" :style="{ background: COLORS[i] }"></span>
                运行 {{ i + 1 }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="v in variableDiffs" :key="v.key">
              <td class="cb-metric-name">{{ v.key }}</td>
              <td v-for="r in selectedRuns" :key="r.id" class="cb-mono">
                {{ formatVar(r.variables?.[v.key]) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- 分组选择器 -->
    <div v-if="selectedRuns.length < 2 || hasMixedScenarios" class="cb-groups-section">
      <h3 class="cb-section-title">按场景选择运行</h3>
      <div v-for="group in groupedRuns" :key="group.key" class="cb-pick-group">
        <div class="cb-pick-group-header">
          <span class="cb-pick-group-name">{{ group.scenarioName }}</span>
          <span class="cb-pick-group-ds">{{ group.datasource || '未知数据源' }}</span>
          <span class="cb-pick-group-count">{{ group.runs.length }} 次</span>
        </div>
        <div class="cb-pick-group-runs">
          <div
            v-for="r in group.runs"
            :key="r.id"
            class="cb-pick-item"
            :class="{ selected: isSelected(r.id), disabled: !canAdd(r) }"
            @click="toggleRun(r)"
          >
            <div class="cb-pick-item-time">{{ formatTime(r.startedAt) }}</div>
            <div class="cb-pick-item-summary">{{ getRunSummary(r) }}</div>
            <div class="cb-pick-item-check">{{ isSelected(r.id) ? '✓' : '+' }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Picker modal (from old page, kept for "add" button) -->
    <div v-if="showPicker" class="cb-modal-mask" @click.self="showPicker = false">
      <div class="cb-modal">
        <div class="cb-modal-header">
          <h3>添加同场景运行</h3>
          <button class="cb-modal-close" @click="showPicker = false">×</button>
        </div>
        <div class="cb-modal-body">
          <div v-if="compatibleRuns.length === 0" class="cb-empty-mini">没有同场景的可选运行</div>
          <div
            v-for="r in compatibleRuns"
            :key="r.id"
            class="cb-pick-row"
            @click="add(r.id)"
          >
            <div>
              <div class="cb-pick-name">{{ formatTime(r.startedAt) }}</div>
              <div class="cb-pick-meta">{{ getRunSummary(r) }}</div>
            </div>
            <div class="cb-pick-add">+</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { cbStore, listRuns, listProjectRuns, getRun } from '../../store/cbStore'
import { session } from '../../store/sessionStore'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, LegendComponent])

const COLORS = ['#6366F1', '#EC4899', '#10B981', '#F59E0B']

if (!cbStore.compareSelection) cbStore.compareSelection = []

const showPicker = ref(false)

const selectedRuns = computed(() => {
  const runs = (cbStore.compareSelection || []).map(id => getRun(id)).filter(Boolean)
  // 在项目内只显示属于当前项目的运行
  if (session.currentProject) {
    return runs.filter(r => r.projectId === session.currentProject.id)
  }
  return runs
})

// 检测是否来自不同场景（在项目内不视为问题）
const hasMixedScenarios = computed(() => {
  if (session.currentProject) return false // 项目内所有运行可对比
  const runs = selectedRuns.value
  if (runs.length < 2) return false
  const key = r => (r.scenarioId || r.scenarioName || '') + '|' + (r.datasource || r.datasetName || '')
  const first = key(runs[0])
  return runs.some(r => key(r) !== first)
})

// 所有运行按场景分组
const groupedRuns = computed(() => {
  const allRuns = session.currentProject
    ? listProjectRuns(session.currentProject.id)
    : listRuns()
  const map = {}
  for (const r of allRuns) {
    const key = (r.scenarioId || r.scenarioName || 'unknown') + '|' + (r.datasource || r.datasetName || '')
    if (!map[key]) {
      map[key] = {
        key,
        scenarioName: r.scenarioName || '未命名场景',
        datasource: r.datasource || r.datasetName || '',
        runs: [],
      }
    }
    map[key].runs.push(r)
  }
  return Object.values(map).filter(g => g.runs.length >= 1)
})

// 同场景的可添加运行（在项目内，不限制场景）
const compatibleRuns = computed(() => {
  const allRuns = session.currentProject
    ? listProjectRuns(session.currentProject.id)
    : listRuns()
  return allRuns.filter(r => !cbStore.compareSelection.includes(r.id))
})

// 所有选中运行的公共 KPI 名称
const commonKpiNames = computed(() => {
  const runs = selectedRuns.value
  if (!runs.length) return []
  const allNames = runs.map(r => (r.forecast?.kpis || []).map(k => k.name))
  if (!allNames[0]) return []
  return allNames[0].filter(name => allNames.every(names => names.includes(name)))
})

const primaryKpiName = computed(() => commonKpiNames.value[0] || '')

// 变量差异
const variableDiffs = computed(() => {
  const runs = selectedRuns.value
  if (runs.length < 2) return []
  const allKeys = new Set()
  runs.forEach(r => Object.keys(r.variables || {}).forEach(k => allKeys.add(k)))
  return [...allKeys]
    .filter(key => {
      const vals = runs.map(r => JSON.stringify(r.variables?.[key]))
      return new Set(vals).size > 1 // 只显示有差异的
    })
    .map(key => ({ key }))
})

function getKpiValue(run, kpiName) {
  const kpi = (run.forecast?.kpis || []).find(k => k.name === kpiName)
  if (!kpi) return '-'
  const v = kpi.forecast
  if (v == null) return '-'
  if (typeof v === 'number') {
    if (Math.abs(v) >= 10000) return (v / 10000).toFixed(1) + '万'
    if (v % 1 !== 0) return v.toFixed(2)
    return v.toLocaleString()
  }
  return String(v)
}

function getKpiChange(run, kpiName) {
  const kpi = (run.forecast?.kpis || []).find(k => k.name === kpiName)
  return kpi?.change_pct ?? null
}

function isBest(kpiName, run) {
  if (selectedRuns.value.length < 2) return false
  const values = selectedRuns.value.map(r => {
    const kpi = (r.forecast?.kpis || []).find(k => k.name === kpiName)
    return kpi?.forecast ?? -Infinity
  })
  const runVal = (run.forecast?.kpis || []).find(k => k.name === kpiName)?.forecast ?? -Infinity
  return runVal === Math.max(...values) && values.filter(v => v === runVal).length === 1
}

function isSelected(id) { return (cbStore.compareSelection || []).includes(id) }

function canAdd(r) {
  if (isSelected(r.id)) return true
  if (cbStore.compareSelection.length >= 4) return false
  // 在项目内不限制场景（同项目共享数据源）
  if (session.currentProject) return true
  if (selectedRuns.value.length === 0) return true
  const first = selectedRuns.value[0]
  const key = x => (x.scenarioId || x.scenarioName || '') + '|' + (x.datasource || x.datasetName || '')
  return key(r) === key(first)
}

function toggleRun(r) {
  if (isSelected(r.id)) {
    remove(r.id)
  } else if (canAdd(r)) {
    add(r.id)
  }
}

function add(id) {
  if (!cbStore.compareSelection.includes(id) && cbStore.compareSelection.length < 4) {
    cbStore.compareSelection.push(id)
  }
  showPicker.value = false
}

function remove(id) {
  const idx = cbStore.compareSelection.indexOf(id)
  if (idx >= 0) cbStore.compareSelection.splice(idx, 1)
}

function getRunSummary(r) {
  if (r.forecast?.summary) return r.forecast.summary.slice(0, 60) + (r.forecast.summary.length > 60 ? '...' : '')
  return '预测已完成'
}

function formatVar(v) {
  if (v == null) return '-'
  if (Array.isArray(v)) return v.join('、')
  if (typeof v === 'boolean') return v ? '是' : '否'
  if (typeof v === 'number') return v % 1 === 0 ? v.toString() : v.toFixed(2)
  return String(v)
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const trendCompareOption = computed(() => {
  const runs = selectedRuns.value
  if (runs.length < 2) return {}
  const kpiName = primaryKpiName.value
  if (!kpiName) return {}

  // 找出最大轮数
  const maxRounds = Math.max(...runs.map(r => (r.forecast?.rounds || []).length))
  if (!maxRounds) return {}

  return {
    grid: { left: 60, right: 16, top: 30, bottom: 30 },
    tooltip: { trigger: 'axis' },
    legend: { right: 10, top: 0, textStyle: { color: '#64748B', fontSize: 11 } },
    xAxis: {
      type: 'category',
      data: Array.from({ length: maxRounds }, (_, i) => 'R' + (i + 1)),
      axisLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#94A3B8', fontSize: 10 },
    },
    yAxis: {
      type: 'value', axisLine: { show: false },
      axisLabel: { color: '#94A3B8', fontSize: 10, formatter: v => v >= 10000 ? (v / 10000).toFixed(0) + '万' : v >= 1000 ? (v / 1000).toFixed(0) + 'k' : v },
      splitLine: { lineStyle: { color: '#F1F5F9' } },
    },
    series: runs.map((r, i) => ({
      name: '运行 ' + (i + 1),
      type: 'line', smooth: true, symbol: 'circle', symbolSize: 4,
      data: (r.forecast?.rounds || []).map(rd => rd.kpi_snapshot?.[kpiName] || 0),
      lineStyle: { width: 2, color: COLORS[i] },
      itemStyle: { color: COLORS[i] },
    })),
  }
})
</script>

<style scoped>
.cb-page { padding: 28px 36px; max-width: 1200px; margin: 0 auto; }
.cb-page-header { margin-bottom: 20px; }
.cb-page-title { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }
.cb-page-sub { color: var(--cb-text-muted); font-size: 13px; margin-top: 4px; }

.cb-selector-card { margin-bottom: 16px; }
.cb-selector-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 12px;
}
.cb-selector-empty {
  padding: 16px; text-align: center;
  color: var(--cb-text-muted); font-size: 13px;
  background: var(--cb-surface-alt);
  border-radius: var(--cb-radius-sm);
}
.cb-selector-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.cb-chip {
  display: flex; align-items: center; gap: 8px;
  padding: 6px 10px;
  border: 1.5px solid var(--cb-border);
  border-radius: 999px;
  background: var(--cb-surface);
  font-size: 12px;
}
.cb-chip-dot { width: 8px; height: 8px; border-radius: 50%; }
.cb-chip-name { font-weight: 500; }
.cb-chip-id { color: var(--cb-text-muted); font-family: var(--cb-font-mono); font-size: 10px; }
.cb-chip-x {
  background: none; border: none; cursor: pointer;
  color: var(--cb-text-muted); font-size: 16px; line-height: 1; margin-left: 4px;
}
.cb-chip-x:hover { color: var(--cb-danger); }
.cb-chip-add { border-style: dashed; color: var(--cb-accent); cursor: pointer; }
.cb-chip-add:hover { background: var(--cb-accent-soft); }

.cb-warn-bar {
  margin-top: 10px; padding: 10px 14px;
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.3);
  border-radius: var(--cb-radius-sm);
  font-size: 12px; color: #92400e;
}

.cb-compare-table {
  width: 100%; border-collapse: collapse; font-size: 13px;
}
.cb-compare-table th, .cb-compare-table td {
  text-align: left; padding: 10px 14px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-compare-table th {
  font-size: 11px; font-weight: 600;
  color: var(--cb-text-muted); text-transform: uppercase; letter-spacing: 0.05em;
}
.cb-th-dot {
  display: inline-block; width: 8px; height: 8px;
  border-radius: 50%; margin-right: 6px; vertical-align: middle;
}
.cb-metric-name { font-weight: 500; color: var(--cb-text-secondary); }
.cb-mono { font-family: var(--cb-font-mono); font-size: 12px; }
.cb-cell-best { background: rgba(16, 185, 129, 0.06); font-weight: 600; color: var(--cb-success, #10b981); }
.cb-change-tag { font-size: 10px; margin-left: 4px; font-weight: 600; }
.cb-change-tag.up { color: var(--cb-success, #10b981); }
.cb-change-tag.down { color: var(--cb-danger, #ef4444); }

.cb-chart { width: 100%; height: 300px; margin-top: 8px; }

/* Groups section */
.cb-groups-section { margin-top: 24px; }
.cb-section-title { font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.cb-pick-group { margin-bottom: 16px; }
.cb-pick-group-header {
  display: flex; align-items: center; gap: 10px;
  margin-bottom: 8px; padding-bottom: 6px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-pick-group-name { font-size: 13px; font-weight: 600; }
.cb-pick-group-ds { font-size: 11px; color: var(--cb-text-muted); flex: 1; }
.cb-pick-group-count { font-size: 11px; color: var(--cb-text-muted); }
.cb-pick-group-runs { display: flex; flex-direction: column; gap: 4px; }
.cb-pick-item {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 12px; border-radius: var(--cb-radius-sm);
  cursor: pointer; border: 1px solid transparent;
  transition: all 0.15s;
}
.cb-pick-item:hover { background: var(--cb-surface-alt); }
.cb-pick-item.selected { background: var(--cb-accent-soft); border-color: var(--cb-accent); }
.cb-pick-item.disabled { opacity: 0.4; cursor: not-allowed; }
.cb-pick-item-time { font-size: 11px; color: var(--cb-text-muted); font-family: var(--cb-font-mono); min-width: 100px; }
.cb-pick-item-summary { flex: 1; font-size: 12px; color: var(--cb-text-secondary); }
.cb-pick-item-check {
  width: 22px; height: 22px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 600;
  background: var(--cb-surface-alt); color: var(--cb-accent);
}

/* Modal */
.cb-modal-mask {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, 0.4);
  display: flex; align-items: center; justify-content: center; z-index: 100;
}
.cb-modal {
  background: var(--cb-surface); border-radius: var(--cb-radius);
  width: 480px; max-width: 90vw; max-height: 70vh;
  display: flex; flex-direction: column;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}
.cb-modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--cb-border);
}
.cb-modal-header h3 { font-size: 14px; font-weight: 600; }
.cb-modal-close { background: none; border: none; cursor: pointer; font-size: 20px; color: var(--cb-text-muted); }
.cb-modal-body { padding: 8px; overflow-y: auto; }
.cb-pick-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 12px; border-radius: var(--cb-radius-sm);
  cursor: pointer; transition: background 0.15s;
}
.cb-pick-row:hover { background: var(--cb-surface-alt); }
.cb-pick-name { font-size: 13px; font-weight: 500; }
.cb-pick-meta { font-size: 11px; color: var(--cb-text-muted); margin-top: 2px; }
.cb-pick-add {
  width: 24px; height: 24px; border-radius: 50%;
  background: var(--cb-accent-soft); color: var(--cb-accent);
  display: flex; align-items: center; justify-content: center; font-weight: 600;
}
.cb-empty-mini { text-align: center; padding: 30px; color: var(--cb-text-muted); font-size: 13px; }
</style>
