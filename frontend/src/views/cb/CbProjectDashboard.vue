<template>
  <div class="cb-page" v-if="project">
    <header class="cb-page-header">
      <div>
        <div class="cb-breadcrumb">
          <router-link to="/projects">项目</router-link>
          <span>/</span>
          <span>{{ project.name }}</span>
        </div>
        <h1 class="cb-page-title">{{ project.name }}</h1>
        <div class="cb-meta-row">
          <span v-if="project.datasourceName">📊 {{ project.datasourceName }}</span>
          <span v-else class="cb-text-warn">⚠ 未关联数据源</span>
          <span>•</span>
          <span>{{ scenarios.length }} 个场景</span>
          <span>•</span>
          <span>{{ runs.length }} 次运行</span>
        </div>
      </div>
      <div class="cb-action-row">
        <button v-if="runs.length >= 2" class="cb-btn" @click="goCompare">📊 对比运行</button>
        <button class="cb-btn cb-btn-primary" @click="goNewScenario">+ 新场景</button>
      </div>
    </header>

    <!-- 步骤引导（没数据源时） -->
    <div v-if="!project.datasourceId" class="cb-card cb-onboard">
      <div class="cb-onboard-title">🚀 开始使用</div>
      <p class="cb-onboard-text">上传数据源后即可创建场景、运行预测、对比结果</p>
      <button class="cb-btn cb-btn-primary" @click="goDataSource">上传数据源</button>
    </div>

    <!-- 场景列表 -->
    <template v-if="scenarios.length">
      <div class="cb-section-header">
        <h3 class="cb-section-title">场景</h3>
      </div>
      <div class="cb-scenario-list">
        <div
          v-for="sc in scenarios"
          :key="sc.id"
          class="cb-scenario-card"
          @click="$router.push(`/scenarios/${sc.id}`)"
        >
          <div class="cb-scenario-card-top">
            <div class="cb-scenario-name">{{ sc.name }}</div>
            <span class="cb-badge" :class="sc.status === 'completed' ? 'cb-badge-success' : 'cb-badge-info'">
              {{ sc.status === 'completed' ? '已运行' : '草稿' }}
            </span>
          </div>
          <div class="cb-scenario-desc" v-if="sc.description">{{ sc.description.slice(0, 60) }}</div>
          <div class="cb-scenario-meta">
            {{ getScenarioRunCount(sc.id) }} 次运行
            <span v-if="sc.lastRunAt">• 最后运行 {{ sc.lastRunAt }}</span>
          </div>
        </div>
      </div>
    </template>

    <!-- 最近运行 -->
    <template v-if="runs.length">
      <div class="cb-section-header">
        <h3 class="cb-section-title">最近运行</h3>
        <button class="cb-btn cb-btn-ghost cb-btn-sm" @click="$router.push('/runs')">查看全部 →</button>
      </div>
      <div class="cb-run-list">
        <div
          v-for="r in runs.slice(0, 5)"
          :key="r.id"
          class="cb-run-item"
          @click="$router.push(`/runs/${r.id}`)"
        >
          <div class="cb-run-item-left">
            <span class="cb-run-item-name">{{ r.scenarioName }}</span>
            <span class="cb-run-item-time">{{ formatTime(r.startedAt) }}</span>
          </div>
          <div class="cb-run-item-right">
            <span class="cb-kpi-chip" v-for="kpi in getTopKpis(r)" :key="kpi.name">
              {{ kpi.name }}
              <span v-if="kpi.change_pct != null" :class="kpi.change_pct >= 0 ? 'up' : 'down'">
                {{ kpi.change_pct >= 0 ? '↑' : '↓' }}{{ Math.abs(kpi.change_pct).toFixed(0) }}%
              </span>
            </span>
          </div>
        </div>
      </div>
    </template>
  </div>

  <div v-else class="cb-empty">
    <div>项目不存在</div>
    <router-link to="/projects" class="cb-btn cb-btn-primary">返回项目列表</router-link>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProject, listProjectScenarios, listProjectRuns } from '../../store/cbStore'
import { setCurrentProject, session } from '../../store/sessionStore'

const route = useRoute()
const router = useRouter()

const project = computed(() => getProject(route.params.projectId))

// 进入项目时设置 session
if (project.value) {
  setCurrentProject(project.value)
}

const scenarios = computed(() => project.value ? listProjectScenarios(project.value.id) : [])
const runs = computed(() => project.value ? listProjectRuns(project.value.id) : [])

function getScenarioRunCount(scId) {
  return runs.value.filter(r => r.scenarioId === scId).length
}

function getTopKpis(r) {
  return (r.forecast?.kpis || []).slice(0, 2)
}

function goCompare() {
  // 预选该项目的所有运行
  router.push('/compare')
}

function goNewScenario() {
  router.push({ path: '/scenarios', query: { project: project.value.id } })
}

function goDataSource() {
  router.push('/datasources')
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false, month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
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
  display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 24px;
}
.cb-page-title { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; margin-bottom: 4px; }
.cb-meta-row { display: flex; gap: 8px; align-items: center; font-size: 12px; color: var(--cb-text-muted); }
.cb-text-warn { color: var(--cb-warning, #f59e0b); }

.cb-onboard {
  text-align: center; padding: 40px;
  background: var(--cb-accent-soft); border-color: var(--cb-accent);
}
.cb-onboard-title { font-size: 16px; font-weight: 600; margin-bottom: 8px; }
.cb-onboard-text { font-size: 13px; color: var(--cb-text-secondary); margin-bottom: 16px; }

.cb-section-header {
  display: flex; justify-content: space-between; align-items: center;
  margin: 24px 0 12px;
}
.cb-section-title { font-size: 14px; font-weight: 600; }

.cb-scenario-list { display: flex; flex-direction: column; gap: 8px; }
.cb-scenario-card {
  background: var(--cb-surface); border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius); padding: 14px 16px;
  cursor: pointer; transition: all 0.15s;
}
.cb-scenario-card:hover { border-color: var(--cb-accent); }
.cb-scenario-card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
.cb-scenario-name { font-size: 14px; font-weight: 500; }
.cb-scenario-desc { font-size: 12px; color: var(--cb-text-muted); margin-bottom: 4px; }
.cb-scenario-meta { font-size: 11px; color: var(--cb-text-muted); }

.cb-run-list { display: flex; flex-direction: column; gap: 4px; }
.cb-run-item {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 14px; border-radius: var(--cb-radius-sm);
  cursor: pointer; transition: background 0.15s;
}
.cb-run-item:hover { background: var(--cb-surface-alt); }
.cb-run-item-left { display: flex; align-items: center; gap: 12px; }
.cb-run-item-name { font-size: 13px; font-weight: 500; }
.cb-run-item-time { font-size: 11px; color: var(--cb-text-muted); font-family: var(--cb-font-mono); }
.cb-run-item-right { display: flex; gap: 6px; }
.cb-kpi-chip {
  font-size: 11px; padding: 2px 8px;
  background: var(--cb-surface-alt); border-radius: 4px;
}
.cb-kpi-chip .up { color: var(--cb-success, #10b981); font-weight: 600; }
.cb-kpi-chip .down { color: var(--cb-danger, #ef4444); font-weight: 600; }

.cb-empty { text-align: center; padding: 80px; display: flex; flex-direction: column; align-items: center; gap: 16px; }
</style>
