import api from './index'

export function generateReport(data) {
  return api.post('/reports/generate', data)
}
