<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">运行历史</h1>
        <p class="cb-page-sub">所有预测运行结果，按场景分组</p>
      </div>
      <div class="cb-action-row">
        <button class="cb-btn" @click="$router.push('/compare')">→ 进入对比</button>
        <button class="cb-btn cb-btn-primary" @click="$router.push('/scenarios')">+ 新预测</button>
      </div>
    </header>

    <template v-if="groupedRuns.length > 0">
      <div v-for="group in groupedRuns" :key="group.key" class="cb-group">
        <div class="cb-group-header">
          <div class="cb-group-title">{{ group.scenarioName }}</div>
          <div class="cb-group-meta">{{ group.datasource || '未知数据源' }} • {{ group.runs.length }} 次运行</div>
          <button
            v-if="group.runs.length >= 2"
            class="cb-btn cb-btn-ghost cb-btn-sm"
            @click="compareGroup(group)"
          >对比本组 →</button>
        </div>
        <div class="cb-run-list">
          <div
            v-for="r in group.runs"
            :key="r.id"
            class="cb-run-card"
            @click="$router.push(`/runs/${r.id}`)"
          >
            <div class="cb-run-card-top">
              <span class="cb-run-time">{{ formatTime(r.startedAt) }}</span>
              <span class="cb-run-engine">{{ engineLabel(r.engine) }}</span>
            </div>
            <div class="cb-run-summary">{{ getRunSummary(r) }}</div>
            <div class="cb-run-kpi-chips" v-if="getTopKpis(r).length">
              <span v-for="kpi in getTopKpis(r)" :key="kpi.name" class="cb-kpi-chip">
                <span class="cb-kpi-chip-name">{{ kpi.name }}</span>
                <span class="cb-kpi-chip-change" :class="kpi.change_pct >= 0 ? 'up' : 'down'" v-if="kpi.change_pct != null">
                  {{ kpi.change_pct >= 0 ? '↑' : '↓' }}{{ Math.abs(kpi.change_pct).toFixed(1) }}%
                </span>
              </span>
            </div>
          </div>
        </div>
      </div>
    </template>

    <div v-else class="cb-empty-state">
      <div class="cb-empty-icon">⊕</div>
      <div class="cb-empty-text">还没有运行记录</div>
      <button class="cb-btn cb-btn-primary" @click="$router.push('/scenarios')">
        创建并运行第一个预测
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { cbStore, listRuns, listProjectRuns } from '../../store/cbStore'
import { session } from '../../store/sessionStore'

const router = useRouter()

if (!cbStore.compareSelection) cbStore.compareSelection = []

const runs = computed(() =>
  session.currentProject
    ? listProjectRuns(session.currentProject.id)
    : listRuns()
)

// 按场景 + 数据源分组
const groupedRuns = computed(() => {
  const map = {}
  for (const r of runs.value) {
    const key = (r.scenarioId || r.scenarioName || 'unknown') + '|' + (r.datasource || '')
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
  // 按最新运行排序
  return Object.values(map).sort((a, b) => {
    const ta = a.runs[0]?.startedAt || ''
    const tb = b.runs[0]?.startedAt || ''
    return tb.localeCompare(ta)
  })
})

function getRunSummary(r) {
  if (r.forecast?.summary) return r.forecast.summary.slice(0, 80) + (r.forecast.summary.length > 80 ? '...' : '')
  if (r.forecast?.insights?.length) return r.forecast.insights[0].slice(0, 80)
  return '预测已完成'
}

function getTopKpis(r) {
  return (r.forecast?.kpis || []).slice(0, 3)
}

function engineLabel(engine) {
  return { forecast: 'LLM', llm: 'LLM', general: 'Agent', oasis: 'OASIS' }[engine] || '预测'
}

function compareGroup(group) {
  // 选中该组前4个运行进入对比
  cbStore.compareSelection = group.runs.slice(0, 4).map(r => r.id)
  router.push('/compare')
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}
</script>

<style scoped>
.cb-page { padding: 28px 36px; max-width: 1200px; margin: 0 auto; }
.cb-page-header {
  display: flex; justify-content: space-between; align-items: flex-end;
  margin-bottom: 24px;
}
.cb-page-title { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }
.cb-page-sub { color: var(--cb-text-muted); font-size: 13px; margin-top: 4px; }

.cb-group { margin-bottom: 24px; }
.cb-group-header {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 10px; padding-bottom: 8px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-group-title { font-size: 14px; font-weight: 600; }
.cb-group-meta { font-size: 11px; color: var(--cb-text-muted); flex: 1; }

.cb-run-list { display: flex; flex-direction: column; gap: 8px; }
.cb-run-card {
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius);
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-run-card:hover {
  border-color: var(--cb-accent);
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.08);
}
.cb-run-card-top {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 6px;
}
.cb-run-time { font-size: 11px; color: var(--cb-text-muted); font-family: var(--cb-font-mono); }
.cb-run-engine {
  font-size: 10px; padding: 2px 8px;
  background: var(--cb-accent-soft); color: var(--cb-accent);
  border-radius: 4px; font-weight: 600;
}
.cb-run-summary {
  font-size: 13px; color: var(--cb-text-secondary);
  line-height: 1.5; margin-bottom: 8px;
}
.cb-run-kpi-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.cb-kpi-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 8px;
  background: var(--cb-surface-alt);
  border-radius: 4px;
  font-size: 11px;
}
.cb-kpi-chip-name { color: var(--cb-text-muted); }
.cb-kpi-chip-change { font-weight: 600; }
.cb-kpi-chip-change.up { color: var(--cb-success, #10b981); }
.cb-kpi-chip-change.down { color: var(--cb-danger, #ef4444); }

.cb-empty-state {
  text-align: center; padding: 80px 0;
  display: flex; flex-direction: column; align-items: center; gap: 16px;
}
.cb-empty-icon { font-size: 48px; color: var(--cb-border); }
.cb-empty-text { color: var(--cb-text-muted); }
</style>
