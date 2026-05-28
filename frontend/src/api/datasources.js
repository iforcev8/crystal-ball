import api from './index'

export function uploadTable(file, domain = '') {
  const form = new FormData()
  form.append('file', file)
  if (domain) form.append('domain', domain)
  return api.post('/datasources/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 300000,  // 5 分钟，大文件上传+解析需要时间
  })
}

export function uploadDocument(file, { domain = '', autoGraph = true, graphName = '' } = {}) {
  const form = new FormData()
  form.append('file', file)
  form.append('auto_graph', autoGraph ? 'true' : 'false')
  if (domain) form.append('domain', domain)
  if (graphName) form.append('graph_name', graphName)
  return api.post('/datasources/upload-doc', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 300000,
  })
}

export function buildGraphFromDoc(fileId, { domain = '', graphName = '', chunkSize = 500 } = {}) {
  return api.post(`/datasources/doc/${fileId}/build-graph`, {
    domain, graph_name: graphName, chunk_size: chunkSize,
  })
}

export function previewTable(fileId) {
  return api.get(`/datasources/preview/${fileId}`)
}

export function previewDoc(fileId) {
  return api.get(`/datasources/preview-doc/${fileId}`)
}

export function deleteDatasource(fileId) {
  return api.delete(`/datasources/delete/${fileId}`)
}

export function buildGraphFromTable(fileId, mapping, graphName = '') {
  return api.post('/datasources/build-graph', {
    file_id: fileId,
    mapping,
    graph_name: graphName || '表格知识图谱',
  })
}

export function analyzeMapping(fileId, domain = '') {
  return api.post('/datasources/analyze-mapping', {
    file_id: fileId,
    domain,
  })
}

export function getGraphData(graphId) {
  return api.get(`/datasources/graph/${graphId}`)
}

export function listGraphs() {
  return api.get('/datasources/graphs')
}
