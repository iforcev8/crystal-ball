import api from './index'

export function listEngines() {
  return api.get('/runs/engines')
}

export function createRun(data) {
  return api.post('/runs/', data)
}

export function startRun(runId) {
  return api.post(`/runs/${runId}/start`)
}

export function getRunStatus(runId) {
  return api.get(`/runs/${runId}/status`)
}

export function cancelRun(runId) {
  return api.post(`/runs/${runId}/cancel`)
}

export function getRunResult(runId) {
  return api.get(`/runs/${runId}/result`)
}

/**
 * LLM 趋势预测（轻量级，不需要多 Agent）
 */
export function runForecast(data, { timeout = 120000 } = {}) {
  return api.post('/runs/forecast', data, { timeout })
}

/**
 * LLM 动态生成 What-if 变量定义
 */
export function generateVariables(data, { timeout = 60000 } = {}) {
  return api.post('/runs/generate-variables', data, { timeout })
}

/**
 * 分析 Agent 对话 — 基于预测结果回答用户问题
 */
export function chatWithAnalyst(data, { timeout = 60000 } = {}) {
  return api.post('/runs/chat', data, { timeout })
}
