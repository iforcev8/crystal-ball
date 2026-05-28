/**
 * Databricks API 封装
 * 所有调用都走后端 /api/databricks/*，token 仅在请求时传输
 */
import service from './index'

function call(path, body) {
  // 响应拦截器已解包 response.data，这里直接返回
  return service.post(`/api/databricks/${path}`, body)
}

export const databricksApi = {
  testConnection: (creds)              => call('test-connection', creds),
  listCatalogs:   (creds)              => call('list-catalogs', creds),
  listSchemas:    (creds, catalog)     => call('list-schemas', { ...creds, catalog }),
  listTables:     (creds, c, s)        => call('list-tables',  { ...creds, catalog: c, schema: s }),
  preview:        (creds, c, s, t, n)  => call('preview',      { ...creds, catalog: c, schema: s, table: t, limit: n || 10 }),
  describeSemantic: (creds, c, s, t)   => call('describe-semantic', { ...creds, catalog: c, schema: s, table: t }),
}
