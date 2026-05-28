/**
 * Crystal Ball — 前端状态管理
 * 数据持久化到 localStorage
 */

import { reactive, computed } from 'vue'

// ───────── Demo 数据集 ─────────
const SAMPLE_DATASETS = [
  {
    id: 'ds_baby_sales',
    name: '母婴电商销售数据 2024-2025',
    source: 'csv',
    rows: 48366,
    columns: 31,
    updatedAt: '2026-05-20',
    tags: ['母婴', '电商', '全渠道'],
    preview: [
      { date: '2024-01-01', brand: '萌芽时光', category: '纸尿裤', sku_name: '纸尿裤NB码', channel: '京东自营', region: '华东', units_sold: 21, gmv: 1392.3 },
      { date: '2024-01-01', brand: '棉初', category: '湿巾', sku_name: '婴儿湿巾80抽', channel: '天猫旗舰店', region: '华南', units_sold: 15, gmv: 418.6 },
      { date: '2024-06-15', brand: '小蓝象', category: '洗护', sku_name: '婴儿洗发沐浴露', channel: '抖音电商', region: '华北', units_sold: 42, gmv: 1854.0 },
    ],
  },
  {
    id: 'ds_blog_traffic',
    name: '博客流量与转化数据',
    source: 'csv',
    rows: 5200,
    columns: 18,
    updatedAt: '2026-05-18',
    tags: ['内容', '博客', '流量'],
    preview: [
      { date: '2024-03-01', article_type: '育儿知识', views: 3200, shares: 145, conversions: 28, revenue: 1680 },
      { date: '2024-03-02', article_type: '产品评测', views: 5800, shares: 320, conversions: 56, revenue: 3920 },
      { date: '2024-03-03', article_type: '活动推广', views: 12400, shares: 890, conversions: 124, revenue: 8680 },
    ],
  },
]

// ───────── Demo 场景 ─────────
const SAMPLE_SCENARIOS = [
  {
    id: 'sc_demo_promo',
    name: '618大促投放优化',
    datasetId: 'ds_baby_sales',
    projectId: 'proj_demo_baby',
    category: 'promotion',
    status: 'completed',
    createdAt: '2026-05-20',
    lastRunAt: '2026-05-20',
    description: '分析618大促期间不同渠道投放策略对GMV的影响，优化媒体预算分配',
    engine: 'forecast',
    variables: {
      media_budget_multiplier: 2.5,
      discount_intensity: 0.7,
      channel_focus: '抖音电商',
      promotion_duration_days: 20,
    },
    lastKpis: { GMV: 285600, 订单量: 3420, 毛利率: 0.42, ROI: 2.8 },
  },
  {
    id: 'sc_demo_brand',
    name: '新品牌"棉初"推广策略',
    datasetId: 'ds_baby_sales',
    projectId: 'proj_demo_baby',
    category: 'new_product',
    status: 'completed',
    createdAt: '2026-05-21',
    lastRunAt: '2026-05-21',
    description: '评估提升"棉初"品牌曝光和市场份额的不同策略方案',
    engine: 'forecast',
    variables: {
      brand_awareness_spend: 50,
      influencer_count: 8,
      price_adjustment: -0.1,
      target_region: '华东',
    },
    lastKpis: { GMV: 98400, 市场份额: 0.22, 新客获取: 1840, ROI: 1.9 },
  },
  {
    id: 'sc_demo_blog_growth',
    name: '内容增长策略对比',
    datasetId: 'ds_blog_traffic',
    projectId: 'proj_demo_blog',
    category: 'custom',
    status: 'completed',
    createdAt: '2026-05-22',
    lastRunAt: '2026-05-22',
    description: '对比不同内容类型和发布频率对流量和转化的影响',
    engine: 'forecast',
    variables: {
      publish_frequency: 5,
      content_mix_review_pct: 0.4,
      seo_investment: 30,
      social_share_boost: 1.5,
    },
    lastKpis: { 日均PV: 18500, 转化率: 0.038, 月收入: 42800, 分享率: 0.065 },
  },
]

// ───────── Demo 项目 ─────────
const SAMPLE_PROJECTS = [
  {
    id: 'proj_demo_baby',
    name: '母婴电商2024分析',
    datasourceId: 'ds_baby_sales',
    datasourceName: '母婴电商销售数据 2024-2025',
    graphId: null,
    createdAt: '2026-05-20',
    updatedAt: '2026-05-21',
  },
  {
    id: 'proj_demo_blog',
    name: '博客运营增长',
    datasourceId: 'ds_blog_traffic',
    datasourceName: '博客流量与转化数据',
    graphId: null,
    createdAt: '2026-05-22',
    updatedAt: '2026-05-22',
  },
]

// ───────── Demo 运行结果 ─────────
const SAMPLE_RUNS = [
  {
    id: 'run_demo_promo_a',
    scenarioId: 'sc_demo_promo',
    scenarioName: '618大促投放优化',
    projectId: 'proj_demo_baby',
    engine: 'forecast',
    datasource: '母婴电商销售数据 2024-2025',
    startedAt: '2026-05-20T10:30:00',
    variables: { media_budget_multiplier: 2.5, discount_intensity: 0.7, channel_focus: '抖音电商', promotion_duration_days: 20 },
    forecast: {
      kpis: [
        { name: 'GMV', baseline: 180000, forecast: 285600, change_pct: 58.7 },
        { name: '订单量', baseline: 2100, forecast: 3420, change_pct: 62.9 },
        { name: '毛利率', baseline: 0.48, forecast: 0.42, change_pct: -12.5 },
        { name: 'ROI', baseline: 2.1, forecast: 2.8, change_pct: 33.3 },
      ],
      rounds: [
        { round: 1, GMV: 220000, 订单量: 2650 },
        { round: 2, GMV: 255000, 订单量: 3100 },
        { round: 3, GMV: 285600, 订单量: 3420 },
      ],
    },
  },
  {
    id: 'run_demo_promo_b',
    scenarioId: 'sc_demo_promo',
    scenarioName: '618大促投放优化',
    projectId: 'proj_demo_baby',
    engine: 'forecast',
    datasource: '母婴电商销售数据 2024-2025',
    startedAt: '2026-05-20T14:15:00',
    variables: { media_budget_multiplier: 1.5, discount_intensity: 0.85, channel_focus: '天猫旗舰店', promotion_duration_days: 15 },
    forecast: {
      kpis: [
        { name: 'GMV', baseline: 180000, forecast: 231000, change_pct: 28.3 },
        { name: '订单量', baseline: 2100, forecast: 2730, change_pct: 30.0 },
        { name: '毛利率', baseline: 0.48, forecast: 0.51, change_pct: 6.3 },
        { name: 'ROI', baseline: 2.1, forecast: 3.2, change_pct: 52.4 },
      ],
      rounds: [
        { round: 1, GMV: 198000, 订单量: 2350 },
        { round: 2, GMV: 215000, 订单量: 2540 },
        { round: 3, GMV: 231000, 订单量: 2730 },
      ],
    },
  },
  {
    id: 'run_demo_brand_a',
    scenarioId: 'sc_demo_brand',
    scenarioName: '新品牌"棉初"推广策略',
    projectId: 'proj_demo_baby',
    engine: 'forecast',
    datasource: '母婴电商销售数据 2024-2025',
    startedAt: '2026-05-21T09:00:00',
    variables: { brand_awareness_spend: 50, influencer_count: 8, price_adjustment: -0.1, target_region: '华东' },
    forecast: {
      kpis: [
        { name: 'GMV', baseline: 62000, forecast: 98400, change_pct: 58.7 },
        { name: '市场份额', baseline: 0.15, forecast: 0.22, change_pct: 46.7 },
        { name: '新客获取', baseline: 900, forecast: 1840, change_pct: 104.4 },
        { name: 'ROI', baseline: 1.5, forecast: 1.9, change_pct: 26.7 },
      ],
      rounds: [
        { round: 1, GMV: 75000, 市场份额: 0.17 },
        { round: 2, GMV: 88000, 市场份额: 0.20 },
        { round: 3, GMV: 98400, 市场份额: 0.22 },
      ],
    },
  },
  {
    id: 'run_demo_blog_a',
    scenarioId: 'sc_demo_blog_growth',
    scenarioName: '内容增长策略对比',
    projectId: 'proj_demo_blog',
    engine: 'forecast',
    datasource: '博客流量与转化数据',
    startedAt: '2026-05-22T11:00:00',
    variables: { publish_frequency: 5, content_mix_review_pct: 0.4, seo_investment: 30, social_share_boost: 1.5 },
    forecast: {
      kpis: [
        { name: '日均PV', baseline: 8500, forecast: 18500, change_pct: 117.6 },
        { name: '转化率', baseline: 0.022, forecast: 0.038, change_pct: 72.7 },
        { name: '月收入', baseline: 18000, forecast: 42800, change_pct: 137.8 },
        { name: '分享率', baseline: 0.04, forecast: 0.065, change_pct: 62.5 },
      ],
      rounds: [
        { round: 1, 日均PV: 12000, 转化率: 0.028 },
        { round: 2, 日均PV: 15500, 转化率: 0.033 },
        { round: 3, 日均PV: 18500, 转化率: 0.038 },
      ],
    },
  },
  {
    id: 'run_demo_blog_b',
    scenarioId: 'sc_demo_blog_growth',
    scenarioName: '内容增长策略对比',
    projectId: 'proj_demo_blog',
    engine: 'forecast',
    datasource: '博客流量与转化数据',
    startedAt: '2026-05-22T15:30:00',
    variables: { publish_frequency: 3, content_mix_review_pct: 0.7, seo_investment: 50, social_share_boost: 1.0 },
    forecast: {
      kpis: [
        { name: '日均PV', baseline: 8500, forecast: 14200, change_pct: 67.1 },
        { name: '转化率', baseline: 0.022, forecast: 0.045, change_pct: 104.5 },
        { name: '月收入', baseline: 18000, forecast: 38400, change_pct: 113.3 },
        { name: '分享率', baseline: 0.04, forecast: 0.052, change_pct: 30.0 },
      ],
      rounds: [
        { round: 1, 日均PV: 10500, 转化率: 0.030 },
        { round: 2, 日均PV: 12800, 转化率: 0.038 },
        { round: 3, 日均PV: 14200, 转化率: 0.045 },
      ],
    },
  },
]

// ───────── 变量定义模板 ─────────
export const VARIABLE_DEFS = {
  promotion: [
    { key: 'global_discount', label: '全场折扣力度', type: 'slider', min: 0.3, max: 1.0, step: 0.05, default: 0.6, format: v => `${Math.round(v * 100)}%` },
    { key: 'kol_count', label: 'KOL投放数量', type: 'slider', min: 0, max: 20, step: 1, default: 3, format: v => `${v} 位` },
    { key: 'consumer_count', label: '模拟消费者数', type: 'slider', min: 5, max: 100, step: 5, default: 20, format: v => `${v} 人` },
    { key: 'delivery_days', label: '平均配送天数', type: 'slider', min: 0.5, max: 5.0, step: 0.1, default: 1.8, format: v => `${v.toFixed(1)} 天` },
  ],
  new_product: [
    { key: 'base_price', label: '基础版定价', type: 'slider', min: 99, max: 499, step: 10, default: 299, format: v => `¥${v}` },
    { key: 'launch_discount', label: '首发折扣', type: 'slider', min: 0.5, max: 1.0, step: 0.05, default: 1.0, format: v => `${Math.round(v * 100)}%` },
    { key: 'kol_count', label: 'KOL合作数量', type: 'slider', min: 0, max: 20, step: 1, default: 6, format: v => `${v} 位` },
    { key: 'live_stream_count', label: '直播场次', type: 'slider', min: 0, max: 15, step: 1, default: 3, format: v => `${v} 场` },
    { key: 'kol_strategy', label: 'KOL策略', type: 'select', options: ['纯头部带货', '纯素人种草', '专家+达人+素人', '医生背书+素人'], default: '专家+达人+素人' },
  ],
  inventory: [
    { key: 'global_discount', label: '清仓折扣', type: 'slider', min: 0.2, max: 0.9, step: 0.05, default: 0.5, format: v => `${Math.round(v * 100)}%` },
    { key: 'kol_count', label: 'KOL推广数量', type: 'slider', min: 0, max: 15, step: 1, default: 5, format: v => `${v} 位` },
    { key: 'consumer_count', label: '消费者池规模', type: 'slider', min: 10, max: 200, step: 10, default: 30, format: v => `${v} 人` },
    { key: 'delivery_days', label: '配送时效', type: 'slider', min: 1, max: 7, step: 0.5, default: 2.0, format: v => `${v.toFixed(1)} 天` },
  ],
}

// ───────── 全局 store ─────────
const STORAGE_KEY = 'cb_state_v1'

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
  } catch (e) { /* ignore */ }
  return null
}

function saveToStorage(state) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      datasets: state.datasets,
      scenarios: state.scenarios,
      runs: state.runs,
      projects: state.projects,
      demoMode: state.demoMode,
    }))
  } catch (e) { /* ignore */ }
}

const persisted = loadFromStorage()

// 如果 persisted 里是空数组，应回退到 SAMPLE 数据
function fallback(arr, sample) {
  return (arr && arr.length > 0) ? arr : sample
}

export const cbStore = reactive({
  datasets: fallback(persisted?.datasets, SAMPLE_DATASETS),
  scenarios: fallback(persisted?.scenarios, SAMPLE_SCENARIOS),
  runs: fallback(persisted?.runs, SAMPLE_RUNS),
  projects: fallback(persisted?.projects, SAMPLE_PROJECTS),
  // 全局：Demo 模式（true=纯前端 mock，false=调真实后端）
  demoMode: persisted?.demoMode ?? true,
})

// ─────── helper: 持久化 ───────
function persist() { saveToStorage(cbStore) }

export function setDemoMode(v) {
  const toDemo = !!v
  cbStore.demoMode = toDemo
  if (toDemo) {
    // 切换到 Demo 模式：恢复 SAMPLE 数据
    cbStore.datasets = [...SAMPLE_DATASETS]
    cbStore.scenarios = [...SAMPLE_SCENARIOS]
    cbStore.runs = [...SAMPLE_RUNS]
    cbStore.projects = [...SAMPLE_PROJECTS]
  } else {
    // 切换到 Live 模式：清空 demo 数据，用户从后端加载
    cbStore.datasets = []
    cbStore.scenarios = []
    cbStore.runs = []
    cbStore.projects = []
  }
  persist()
}

/** 重置 Demo 数据（清除 localStorage 并恢复 SAMPLE 数据） */
export function resetDemoData() {
  cbStore.datasets = [...SAMPLE_DATASETS]
  cbStore.scenarios = [...SAMPLE_SCENARIOS]
  cbStore.runs = [...SAMPLE_RUNS]
  cbStore.projects = [...SAMPLE_PROJECTS]
  cbStore.demoMode = true
  persist()
}

// ───────── 业务方法 ─────────
export function listDatasets() {
  return cbStore.datasets
}

export function getDataset(id) {
  return cbStore.datasets.find(d => d.id === id)
}

export function addDataset(file, parsedRows = 0, columns = []) {
  const id = 'ds_' + Math.random().toString(36).slice(2, 10)
  const ds = {
    id,
    name: file.name.replace(/\.[^.]+$/, ''),
    source: 'csv',
    rows: parsedRows,
    columns: columns.length,
    columnList: columns,
    updatedAt: new Date().toISOString().slice(0, 10),
    tags: ['用户上传'],
    preview: [],
  }
  cbStore.datasets.unshift(ds)
  persist()
  return ds
}

/**
 * 从 Databricks 导入一张表（mock）
 */
export function addDatabricksTable({ host, catalog, schema, table, rows = 0, columns = [], preview = [] }) {
  const id = 'ds_dbr_' + Math.random().toString(36).slice(2, 8)
  const ds = {
    id,
    name: `${catalog}.${schema}.${table}`,
    source: 'databricks',
    rows,
    columns: columns.length,
    columnList: columns,
    updatedAt: new Date().toISOString().slice(0, 10),
    tags: ['Databricks', schema],
    preview,
    connection: { host, catalog, schema, table },
  }
  cbStore.datasets.unshift(ds)
  persist()
  return ds
}

/** Mock 列出 Databricks 表 */
export function mockDatabricksListTables(catalog, schema) {
  const samples = {
    'sales.public': [
      { table: 'orders_fact',         rows: 1284530, columns: 22 },
      { table: 'product_dim',         rows: 8420,    columns: 14 },
      { table: 'customer_dim',        rows: 312080,  columns: 18 },
      { table: 'kol_campaign_log',    rows: 4520,    columns: 11 },
    ],
    'marketing.events': [
      { table: 'live_stream_session', rows: 920,     columns: 16 },
      { table: 'social_mention',      rows: 256430,  columns: 9  },
    ],
  }
  return samples[`${catalog}.${schema}`] || samples['sales.public']
}

export function mockDatabricksPreview(table) {
  return [
    { order_id: 'O-0001', sku: 'SKU-001', qty: 2, amount: 178, ts: '2026-04-21 09:12' },
    { order_id: 'O-0002', sku: 'SKU-007', qty: 1, amount: 299, ts: '2026-04-21 09:14' },
    { order_id: 'O-0003', sku: 'SKU-002', qty: 3, amount: 204, ts: '2026-04-21 09:18' },
    { order_id: 'O-0004', sku: 'SKU-001', qty: 1, amount: 89,  ts: '2026-04-21 09:22' },
    { order_id: 'O-0005', sku: 'SKU-015', qty: 2, amount: 456, ts: '2026-04-21 09:25' },
  ]
}

// ───────── 项目管理 ─────────

export function listProjects() {
  return cbStore.projects
}

export function getProject(id) {
  return cbStore.projects.find(p => p.id === id)
}

export function createProject({ name, datasourceId, datasourceName, graphId }) {
  const id = 'proj_' + Math.random().toString(36).slice(2, 10)
  const proj = {
    id,
    name: name || '未命名项目',
    datasourceId: datasourceId || null,
    datasourceName: datasourceName || '',
    graphId: graphId || null,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  }
  cbStore.projects.unshift(proj)
  persist()
  return proj
}

export function updateProject(id, patch) {
  const proj = getProject(id)
  if (!proj) return null
  Object.assign(proj, patch, { updatedAt: new Date().toISOString() })
  persist()
  return proj
}

export function deleteProject(id) {
  const idx = cbStore.projects.findIndex(p => p.id === id)
  if (idx >= 0) {
    cbStore.projects.splice(idx, 1)
    // 删除关联的场景和运行
    cbStore.scenarios = cbStore.scenarios.filter(s => s.projectId !== id)
    cbStore.runs = cbStore.runs.filter(r => r.projectId !== id)
    persist()
  }
}

export function listProjectScenarios(projectId) {
  return cbStore.scenarios.filter(s => s.projectId === projectId)
}

export function listProjectRuns(projectId) {
  return cbStore.runs.filter(r => r.projectId === projectId)
}

// ───────── 场景管理 ─────────

export function listScenarios() {
  return cbStore.scenarios
}

export function getScenario(id) {
  return cbStore.scenarios.find(s => s.id === id)
}

export function createScenario({ name, datasetId, category, customVariableDefs, description, engine, projectId }) {
  const id = 'sc_' + Math.random().toString(36).slice(2, 10)
  const defs = customVariableDefs || VARIABLE_DEFS[category] || []
  const defaults = {}
  defs.forEach(v => { defaults[v.key] = v.default })
  const sc = {
    id, name, datasetId, category,
    projectId: projectId || null,
    description: description || '',
    engine: engine || 'llm',  // 'llm' | 'oasis' | 'custom'
    status: 'draft',
    createdAt: new Date().toISOString().slice(0, 10),
    lastRunAt: null,
    variables: defaults,
    customVariableDefs: customVariableDefs || null,
    lastKpis: null,
  }
  cbStore.scenarios.unshift(sc)
  persist()
  return sc
}

/**
 * 获取场景的有效变量定义（优先用自定义，否则用模板）
 */
export function getScenarioVarDefs(scenario) {
  if (!scenario) return []
  if (scenario.customVariableDefs?.length) return scenario.customVariableDefs
  return VARIABLE_DEFS[scenario.category] || []
}

/**
 * 自然语言解析场景描述（mock）：返回建议的 category / 变量
 */
export function parseScenarioDescription(text) {
  const t = (text || '').toLowerCase()
  let category = 'custom'
  if (/新品|首发|上市|launch|new product/i.test(text)) category = 'new_product'
  else if (/清仓|库存|滞销|inventory|clearance/i.test(text)) category = 'inventory'
  else if (/大促|双.?11|618|促销|折扣|promo/i.test(text)) category = 'promotion'

  // 提取关键词作为推荐变量
  const suggested = []
  if (/折扣|降价|discount/i.test(text)) suggested.push('global_discount')
  if (/kol|达人|主播|网红/i.test(text)) suggested.push('kol_count')
  if (/直播|live/i.test(text)) suggested.push('live_stream_count')
  if (/配送|物流|delivery/i.test(text)) suggested.push('delivery_days')
  if (/价格|定价|pricing/i.test(text)) suggested.push('base_price')

  // 提取场景标题（取前 20 字）
  const titleHint = text.trim().slice(0, 20).replace(/[，。,.\n]/g, '') || '未命名场景'

  return { category, suggestedKeys: suggested, titleHint }
}

/** 给场景生成一个 mock 知识图谱（实体 + 关系） */
export function getScenarioGraph(scenario) {
  if (!scenario) return { nodes: [], links: [] }
  const ds = getDataset(scenario.datasetId)
  const dsName = ds?.name || '业务数据'
  const v = scenario.variables || {}
  const kolCount = v.kol_count ?? 3

  const nodes = [
    { id: 'brand',    name: '品牌方',   category: 0, value: 30 },
    { id: 'dataset',  name: dsName,    category: 1, value: 25 },
    { id: 'product',  name: '主推商品', category: 2, value: 28 },
    { id: 'consumer', name: `消费者池 (${v.consumer_count ?? 20})`, category: 3, value: 26 },
    { id: 'kol',      name: `KOL 群体 (${kolCount})`, category: 4, value: 22 },
    { id: 'comp1',    name: '竞品 A',   category: 5, value: 18 },
    { id: 'comp2',    name: '竞品 B',   category: 5, value: 18 },
    { id: 'channel',  name: '电商渠道', category: 6, value: 20 },
  ]
  const links = [
    { source: 'brand',    target: 'product',  label: '生产' },
    { source: 'product',  target: 'channel',  label: '上架' },
    { source: 'dataset',  target: 'product',  label: '销售数据' },
    { source: 'consumer', target: 'channel',  label: '浏览/下单' },
    { source: 'kol',      target: 'consumer', label: '种草' },
    { source: 'brand',    target: 'kol',      label: '合作' },
    { source: 'comp1',    target: 'consumer', label: '抢占心智' },
    { source: 'comp2',    target: 'consumer', label: '抢占心智' },
  ]
  return { nodes, links }
}

/**
 * 生成 Agent 对话回复（mock，基于 run 数据）
 */
export function chatWithAgent({ run, agentType, question }) {
  const k = run.kpis
  const v = run.variables
  const q = (question || '').toLowerCase()

  const personas = {
    consumer: { name: '消费者代表', tone: '我作为这次推演的消费者池代表' },
    kol:      { name: 'KOL 代表',   tone: '我代表本次合作的 KOL 群体' },
    brand:    { name: '品牌方',     tone: '我是品牌方策略 Agent' },
    competitor:{name: '竞品分析师', tone: '我从竞品视角分析本次推演' },
  }
  const p = personas[agentType] || personas.brand

  // 根据问题关键词产出针对性回答
  let answer = ''
  if (/为什么|原因|why|哪里出/i.test(question)) {
    if (k.conversion < 0.18) {
      answer = `${p.tone}。本次转化率 ${(k.conversion * 100).toFixed(1)}% 偏低，主要原因：` +
        `① 折扣力度 ${Math.round((v.global_discount ?? v.launch_discount ?? 0.7) * 100)}% 在同品类中竞争力不足；` +
        `② KOL 数量 ${v.kol_count ?? 3} 位带来的曝光峰值集中在 R5-R7，后续缺乏接力；` +
        `③ 配送 ${v.delivery_days ?? 2} 天对部分用户造成观望。`
    } else {
      answer = `${p.tone}。本次表现尚可（转化 ${(k.conversion * 100).toFixed(1)}%），但 GMV ¥${k.gmv.toLocaleString()} 离最优还有空间。` +
        `主要瓶颈是消费者池规模 ${v.consumer_count ?? 20}，扩大投放可线性提升订单。`
    }
  } else if (/改进|建议|怎么|如何|how/i.test(question)) {
    answer = `${p.tone}。基于本次推演，三条建议：` +
      `① 把折扣从 ${Math.round((v.global_discount ?? 0.7) * 100)}% 调到 ${Math.round((v.global_discount ?? 0.7) * 100) - 5}%，预计 GMV 提升 8-12%；` +
      `② KOL 投放从 ${v.kol_count ?? 3} 位增至 ${(v.kol_count ?? 3) + 2} 位（重点补头部）；` +
      `③ 在 R10-R15 加一次直播促单防止势能下降。`
  } else if (/竞品|对手|竞争/i.test(question)) {
    answer = `${p.tone}。竞品在本次推演中分流了约 ${Math.round(15 + Math.random() * 10)}% 的潜在订单，主要发生在第 ${Math.round(8 + Math.random() * 5)} 轮（其低价策略上线后）。建议增强差异化卖点而非跟价。`
  } else if (/口碑|评分|好评|差评|sentiment/i.test(question)) {
    answer = `${p.tone}。最终舆情得分 ${k.sentiment.toFixed(2)} / 评分 ${k.rating}。${k.sentiment > 0.6 ? '整体口碑健康，KOL 内容传播形成了正向闭环。' : '口碑有压力，主要负面集中在配送时效与售后响应，建议优化承诺。'}`
  } else {
    answer = `${p.tone}。这次推演 GMV ¥${k.gmv.toLocaleString()}、订单 ${k.orders}、转化率 ${(k.conversion * 100).toFixed(1)}%。请问您想从哪个角度深入了解？例如：原因诊断 / 改进建议 / 竞品对比 / 口碑分析。`
  }

  return {
    agent: p.name,
    text: answer,
    timestamp: Date.now(),
  }
}

export function updateScenario(id, patch) {
  const sc = getScenario(id)
  if (!sc) return null
  Object.assign(sc, patch)
  persist()
  return sc
}

export function deleteScenario(id) {
  const idx = cbStore.scenarios.findIndex(s => s.id === id)
  if (idx >= 0) {
    cbStore.scenarios.splice(idx, 1)
    persist()
  }
}

export function cloneScenario(id) {
  const original = getScenario(id)
  if (!original) return null
  const copy = JSON.parse(JSON.stringify(original))
  copy.id = 'sc_' + Math.random().toString(36).slice(2, 10)
  copy.name = original.name + ' (副本)'
  copy.status = 'draft'
  copy.createdAt = new Date().toISOString().slice(0, 10)
  copy.lastRunAt = null
  copy.lastKpis = null
  cbStore.scenarios.unshift(copy)
  persist()
  return copy
}

// ───────── 仿真运行 (mock，本地模拟) ─────────

/**
 * 保存预测/仿真结果到运行历史
 */
export function saveRun({ scenarioId, scenarioName, engine, variables, forecast, datasource, projectId }) {
  const id = 'run_' + Math.random().toString(36).slice(2, 10)

  const run = {
    id,
    scenarioId,
    scenarioName: scenarioName || '未命名场景',
    projectId: projectId || null,
    datasource: datasource || '',
    engine: engine || 'forecast',
    startedAt: new Date().toISOString(),
    variables: variables || {},
    forecast,
  }
  cbStore.runs.unshift(run)
  persist()

  // 更新场景的 lastRunAt
  const sc = cbStore.scenarios.find(s => s.id === scenarioId)
  if (sc) {
    sc.lastRunAt = run.startedAt.slice(0, 10)
    sc.status = 'completed'
    persist()
  }

  return run
}

export function listRuns(scenarioId = null) {
  if (scenarioId) return cbStore.runs.filter(r => r.scenarioId === scenarioId)
  return cbStore.runs
}

export function getRun(id) {
  return cbStore.runs.find(r => r.id === id)
}

/**
 * 生成 mock 运行结果（基于变量值用简单公式推导）
 */
function generateMockRun(scenario) {
  const v = scenario.variables
  const totalRounds = 20
  // 基于变量计算"基线" KPI
  const discount = v.global_discount ?? v.launch_discount ?? 0.7
  const kolCount = v.kol_count ?? 3
  const consumers = v.consumer_count ?? 20
  const delivery = v.delivery_days ?? 2.0

  // 简单公式：折扣越低订单越多但单价越低；KOL越多转化率越高
  const baseConv = 0.12 + 0.015 * kolCount + (1 - discount) * 0.1
  const conversion = Math.min(0.45, baseConv + (Math.random() - 0.5) * 0.02)
  const orders = Math.round(consumers * 8 * conversion + Math.random() * 30)
  const aov = (v.base_price ?? 180) * discount * (0.85 + Math.random() * 0.3)
  const gmv = Math.round(orders * aov)
  const sentiment = Math.max(0, Math.min(1, 0.5 + 0.05 * kolCount - 0.1 * (delivery - 1.8) + (Math.random() - 0.5) * 0.1))
  const rating = (3.2 + sentiment * 1.6).toFixed(1)

  // 每轮趋势
  const rounds = []
  let cumOrders = 0, cumGmv = 0
  for (let r = 1; r <= totalRounds; r++) {
    // 中段有爆点（模拟 KOL 直播）
    let mult = 1.0
    if (r >= 5 && r <= 7) mult = 1.4
    if (r >= 12 && r <= 14) mult = 1.2
    const newOrders = Math.max(0, Math.round((orders / totalRounds) * mult + (Math.random() - 0.5) * 4))
    const newGmv = Math.round(newOrders * aov * (0.9 + Math.random() * 0.2))
    cumOrders += newOrders
    cumGmv += newGmv
    rounds.push({ round: r, newOrders, newGmv, cumOrders, cumGmv, conversion: +(conversion * (0.85 + Math.random() * 0.3)).toFixed(3) })
  }

  // Agent 行为分布
  const agentTypes = ['消费者', 'KOL', '品牌方', '竞品']
  const agentBreakdown = agentTypes.map(t => ({
    type: t,
    actions: Math.round(Math.random() * 200 + 50),
  }))

  // 关键洞察（mock）
  const insights = [
    `首发折扣 ${Math.round(discount * 100)}% 带动转化率提升至 ${(conversion * 100).toFixed(1)}%，比基线高 ${Math.round((conversion - 0.12) * 100)} 个百分点`,
    `${kolCount} 位 KOL 投放在第 5-7 轮形成销售高峰，单日峰值 GMV ${Math.round(rounds[5].newGmv).toLocaleString()} 元`,
    `平均评分 ${rating}/5.0${rating < 4 ? '，建议优化售后体验以提升口碑' : '，口碑表现良好'}`,
  ]

  return {
    id: 'run_' + Math.random().toString(36).slice(2, 10),
    scenarioId: scenario.id,
    scenarioName: scenario.name,
    startedAt: new Date().toISOString(),
    completedAt: new Date(Date.now() + totalRounds * 200).toISOString(),
    totalRounds,
    variables: { ...scenario.variables },
    kpis: {
      gmv: cumGmv,
      orders: cumOrders,
      conversion: +conversion.toFixed(3),
      avg_order_value: Math.round(aov),
      sentiment: +sentiment.toFixed(2),
      rating: +rating,
    },
    rounds,
    agentBreakdown,
    insights,
  }
}

/**
 * 启动一次仿真运行（mock）
 * 返回 run 对象，调用方通过 onProgress 监听进度
 */
export function startRun(scenarioId, { onProgress, onComplete } = {}) {
  const scenario = getScenario(scenarioId)
  if (!scenario) throw new Error('场景不存在')

  const result = generateMockRun(scenario)

  // 模拟逐轮推进
  const totalRounds = result.totalRounds
  let currentRound = 0
  const intervalMs = 350

  const timer = setInterval(() => {
    currentRound++
    const partialRounds = result.rounds.slice(0, currentRound)
    onProgress?.({
      currentRound,
      totalRounds,
      progress: Math.round((currentRound / totalRounds) * 100),
      rounds: partialRounds,
      partialKpis: {
        gmv: partialRounds.reduce((s, r) => s + r.newGmv, 0),
        orders: partialRounds.reduce((s, r) => s + r.newOrders, 0),
      },
    })
    if (currentRound >= totalRounds) {
      clearInterval(timer)
      // 持久化
      cbStore.runs.unshift(result)
      const sc = getScenario(scenarioId)
      if (sc) {
        sc.lastRunAt = new Date().toISOString().slice(0, 10)
        sc.lastKpis = {
          gmv: result.kpis.gmv,
          orders: result.kpis.orders,
          conversion: result.kpis.conversion,
          sentiment: result.kpis.sentiment,
        }
        sc.status = 'completed'
      }
      persist()
      onComplete?.(result)
    }
  }, intervalMs)

  return { runId: result.id, cancel: () => clearInterval(timer) }
}
