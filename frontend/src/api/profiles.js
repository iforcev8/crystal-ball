import api from './index'

export function generateProfile(fileId, docContext = '') {
  return api.post('/profiles/generate', {
    file_id: fileId,
    doc_context: docContext,
  }, {
    timeout: 180000,  // 3 分钟，LLM 因子提取可能较慢
  })
}

export function getDataStats(fileId) {
  return api.get(`/profiles/stats/${fileId}`)
}
