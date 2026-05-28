/**
 * Crystal Ball — 会话级状态管理
 *
 * 保存当前会话中用户上传的数据集和生成的 profile，
 * 跨页面导航保持状态，刷新后通过 sessionStorage 恢复。
 */

import { reactive, watch } from 'vue'

const STORAGE_KEY = 'cb_session'

function loadFromStorage() {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

const saved = loadFromStorage()

export const session = reactive({
  // 当前项目
  currentProject: saved?.currentProject || null,
  // { id: 'proj_xxx', name: '...' }

  // 当前数据集（上传后填充）
  dataset: saved?.dataset || null,
  // {
  //   fileId: 'tbl_xxx',
  //   filename: 'xxx.csv',
  //   rowCount: 48366,
  //   columns: [{name, dtype, sample}],
  //   preview: [...],
  //   mapping: null | {...},
  //   graphId: null | 'cb_xxx',
  // }

  // 当前业务画像（profile 生成后填充）
  profile: saved?.profile || null,
  // {
  //   business_summary: '...',
  //   data_profile: {...},
  //   factors: [...],
  // }

  // 最近一次运行结果
  lastRun: saved?.lastRun || null,
  // {
  //   runId: 'run_xxx',
  //   scenarioId: 'sc_xxx',
  //   scenarioName: '...',
  //   completedAt: '...',
  // }
})

// 自动持久化到 sessionStorage
watch(
  () => ({ currentProject: session.currentProject, dataset: session.dataset, profile: session.profile, lastRun: session.lastRun }),
  (val) => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(val))
  },
  { deep: true }
)

// ── 便捷方法 ──

export function setCurrentProject(proj) {
  const prevId = session.currentProject?.id
  session.currentProject = proj ? { id: proj.id, name: proj.name } : null
  // 切换项目时清除旧的数据源/画像/运行状态
  if (proj?.id !== prevId) {
    session.dataset = null
    session.profile = null
    session.lastRun = null
  }
}

export function setDataset(info) {
  session.dataset = info
  // 换数据集时清除旧 profile
  session.profile = null
}

export function setProfile(profileData) {
  session.profile = profileData
}

export function setLastRun({ runId, scenarioId, scenarioName }) {
  session.lastRun = {
    runId,
    scenarioId,
    scenarioName,
    completedAt: new Date().toISOString(),
  }
}

export function clearSession() {
  session.currentProject = null
  session.dataset = null
  session.profile = null
  session.lastRun = null
  sessionStorage.removeItem(STORAGE_KEY)
}
