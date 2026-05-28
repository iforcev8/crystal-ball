import api from './index'

export function getConfig() {
  return api.get('/config/')
}

export function updateLLMConfig(data) {
  return api.put('/config/llm', data)
}

export function testLLMConnection(data = {}) {
  return api.post('/config/llm/test', data)
}

export function updateSimulationConfig(data) {
  return api.put('/config/simulation', data)
}
