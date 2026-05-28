<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">数据源</h1>
        <p class="cb-page-subtitle">导入业务数据，作为仿真场景的输入</p>
      </div>
      <div class="cb-header-actions">
        <button class="cb-btn cb-btn-primary" @click="$refs.fileInput.click()">
          <span>+</span> 上传 CSV / Excel
        </button>
        <button class="cb-btn" @click="$refs.docInput.click()">
          <span>+</span> 上传文档
        </button>
      </div>
      <input
        ref="fileInput"
        type="file"
        accept=".csv,.xlsx,.xls"
        style="display:none"
        @change="onFileSelected"
      />
      <input
        ref="docInput"
        type="file"
        accept=".md,.txt,.pdf"
        style="display:none"
        @change="onDocSelected"
      />
    </header>

    <div class="cb-data-layout">
      <!-- 左侧：数据集列表 -->
      <aside class="cb-data-list">
        <div class="cb-section-label">已导入数据</div>
        <div
          v-for="ds in datasets"
          :key="ds.id"
          class="cb-data-item"
          :class="{ active: selectedId === ds.id }"
          @click="selectDataset(ds.id)"
        >
          <div class="cb-data-icon" :class="ds.isDoc ? 'doc' : 'csv'">{{ ds.isDoc ? '📄' : '▤' }}</div>
          <div class="cb-data-meta">
            <div class="cb-data-name">{{ ds.name }}</div>
            <div class="cb-data-sub">{{ ds.isDoc ? (ds.textLength + ' 字符') : (ds.rows.toLocaleString() + ' 行') }} · {{ ds.updatedAt }}</div>
          </div>
        </div>

        <div v-if="uploading" class="cb-data-item uploading">
          <div class="cb-data-icon csv">↻</div>
          <div class="cb-data-meta">
            <div class="cb-data-name">{{ uploadingName }}</div>
            <div class="cb-data-sub">上传解析中…</div>
          </div>
        </div>

        <div v-if="datasets.length === 0 && !uploading" class="cb-empty-hint">
          还没有数据，点击右上角上传
        </div>
      </aside>

      <!-- 右侧：详情 -->
      <section class="cb-data-detail">
        <div v-if="!selected" class="cb-empty-state">
          <div class="cb-empty-icon">▤</div>
          <h3>选择左侧数据集查看详情</h3>
          <p>或上传一个新的 CSV / Excel 文件</p>
        </div>

        <template v-else>
          <div class="cb-detail-header">
            <div>
              <h2>{{ selected.name }}</h2>
              <div class="cb-detail-meta">
                <span class="cb-badge">{{ selected.ext || 'CSV' }}</span>
                <span v-if="selected.isDoc">{{ selected.textLength }} 字符</span>
                <span v-else>{{ selected.rows.toLocaleString() }} 行 · {{ selected.columns }} 列</span>
                <span>更新于 {{ selected.updatedAt }}</span>
              </div>
            </div>
            <div class="cb-detail-actions">
              <button
                v-if="selected.mapping && !selected.graphId"
                class="cb-btn cb-btn-accent"
                :disabled="buildingGraph"
                @click="buildGraph"
              >
                {{ buildingGraph ? '构建中…' : '⚡ 构建知识图谱' }}
              </button>
              <span v-if="selected.graphId" class="cb-badge cb-badge-success">✓ 图谱已构建</span>
              <button class="cb-btn cb-btn-primary" @click="goToProfile">
                生成业务画像 →
              </button>
              <button class="cb-btn" @click="useDataset">
                直接创建场景
              </button>
              <button class="cb-btn cb-btn-danger" @click="deleteDataset">
                🗑 删除
              </button>
            </div>
          </div>

          <!-- AI 映射建议 -->
          <div class="cb-card" v-if="selected.mapping">
            <div class="cb-card-header">
              <div class="cb-card-title">✦ AI 实体映射</div>
              <span class="cb-text-muted">LLM 自动识别的实体与关系</span>
            </div>
            <div class="cb-mapping-content">
              <pre class="cb-mapping-pre">{{ JSON.stringify(selected.mapping, null, 2) }}</pre>
            </div>
          </div>

          <!-- 数据预览 -->
          <div class="cb-card" v-if="selected.preview && selected.preview.length">
            <div class="cb-card-header">
              <div class="cb-card-title">数据预览</div>
              <span class="cb-text-muted">前 {{ selected.preview.length }} 行</span>
            </div>
            <div class="cb-table-wrap">
              <table class="cb-table">
                <thead>
                  <tr>
                    <th v-for="col in previewColumns" :key="col">{{ col }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, i) in selected.preview" :key="i">
                    <td v-for="col in previewColumns" :key="col">
                      {{ row[col] }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- 文档预览 -->
          <div class="cb-card" v-else-if="selected.isDoc && selected.textPreview">
            <div class="cb-card-header">
              <div class="cb-card-title">文档内容预览</div>
              <span class="cb-text-muted">{{ selected.textLength }} 字符</span>
            </div>
            <div class="cb-doc-preview">
              <pre class="cb-doc-text">{{ selected.textPreview }}</pre>
            </div>
          </div>

          <div v-else class="cb-card cb-card-placeholder">
            <p>暂无预览数据</p>
          </div>
        </template>
      </section>
    </div>

    <!-- 错误提示 -->
    <div v-if="error" class="cb-toast-error" @click="error = ''">
      {{ error }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { uploadTable, uploadDocument, buildGraphFromTable, deleteDatasource } from '../../api/datasources'
import { session, setDataset } from '../../store/sessionStore'
import { cbStore, listDatasets } from '../../store/cbStore'

const router = useRouter()

// ===== 数据集列表（本地管理） =====
const datasetList = reactive([])
const selectedId = ref('')
const buildingGraph = ref(false)

// 恢复上次上传的数据集（页面导航回来时）+ Demo 数据加载
onMounted(() => {
  // Demo 模式：加载 SAMPLE_DATASETS
  if (cbStore.demoMode) {
    const demoDs = listDatasets()
    demoDs.forEach(ds => {
      if (!datasetList.find(d => d.id === ds.id)) {
        datasetList.push({
          id: ds.id,
          name: ds.name,
          ext: ds.source?.toUpperCase() || 'CSV',
          rows: ds.rows || 0,
          columns: ds.columns || 0,
          preview: ds.preview || [],
          mapping: null,
          updatedAt: ds.updatedAt,
          tags: ds.tags,
        })
      }
    })
    if (datasetList.length > 0 && !selectedId.value) {
      selectedId.value = datasetList[0].id
    }
  }

  if (session.dataset && !datasetList.find(d => d.id === session.dataset.fileId)) {
    const ds = session.dataset
    datasetList.push({
      id: ds.fileId,
      name: ds.filename,
      ext: ds.filename?.split('.').pop()?.toUpperCase() || 'CSV',
      rows: ds.rowCount || 0,
      columns: ds.columns?.length || 0,
      preview: ds.preview || [],
      mapping: ds.mapping || null,
      updatedAt: new Date().toLocaleDateString('zh-CN'),
    })
    selectedId.value = ds.fileId
  }
})
const uploading = ref(false)
const uploadingName = ref('')
const error = ref('')

const datasets = computed(() => datasetList)
const selected = computed(() => datasetList.find(d => d.id === selectedId.value) || null)
const previewColumns = computed(() => {
  if (!selected.value?.preview?.[0]) return []
  return Object.keys(selected.value.preview[0])
})

function selectDataset(id) {
  selectedId.value = id
}

async function onFileSelected(e) {
  const file = e.target.files?.[0]
  if (!file) return
  uploading.value = true
  uploadingName.value = file.name
  error.value = ''

  try {
    const resp = await uploadTable(file)
    // resp 已经被拦截器提取为 {success, data: {...}}
    if (resp.success === false) {
      throw new Error(resp.error || '上传失败')
    }

    const info = resp.data || resp
    const ds = {
      id: info.file_id,
      name: info.filename,
      ext: info.filename?.split('.').pop()?.toUpperCase() || 'CSV',
      rows: info.table_info?.row_count || 0,
      columns: info.table_info?.columns?.length || 0,
      preview: info.table_info?.preview || [],
      mapping: info.mapping || null,
      updatedAt: new Date().toLocaleDateString('zh-CN'),
    }
    datasetList.push(ds)
    selectedId.value = ds.id

    // 存入共享 session store
    setDataset({
      fileId: info.file_id,
      filename: info.filename,
      rowCount: info.table_info?.row_count || 0,
      columns: info.table_info?.columns || [],
      preview: info.table_info?.preview || [],
      mapping: info.mapping || null,
    })

    // 自动构建知识图谱（如果 mapping 可用）
    if (info.mapping) {
      try {
        buildingGraph.value = true
        const gResp = await buildGraphFromTable(info.file_id, info.mapping, info.filename)
        if (gResp.success !== false && gResp.data?.graph_id) {
          ds.graphId = gResp.data.graph_id
          setDataset({ ...session.dataset, graphId: gResp.data.graph_id })
        }
      } catch (gErr) {
        console.warn('自动图谱构建失败（不影响使用）:', gErr)
      } finally {
        buildingGraph.value = false
      }
    }
  } catch (err) {
    error.value = err?.response?.data?.error || err?.message || '上传失败'
  } finally {
    uploading.value = false
    uploadingName.value = ''
    e.target.value = ''
  }
}

function useDataset() {
  router.push({ path: '/scenarios', query: { dataset: selected.value.id } })
}

function goToProfile() {
  // 确保 session 有文件信息供 profile 页使用
  setDataset({
    fileId: selected.value.id,
    filename: selected.value.name,
    rowCount: selected.value.rows || 0,
    columns: selected.value.preview?.[0] ? Object.keys(selected.value.preview[0]).map(c => ({ name: c })) : [],
    preview: selected.value.preview || [],
    mapping: selected.value.mapping || null,
    isDoc: selected.value.isDoc || false,
  })
  router.push({ path: '/profile', query: { fileId: selected.value.id } })
}

async function onDocSelected(e) {
  const file = e.target.files?.[0]
  if (!file) return
  uploading.value = true
  uploadingName.value = file.name
  error.value = ''

  try {
    const resp = await uploadDocument(file, { autoGraph: true })
    if (resp.success === false) {
      throw new Error(resp.error || '上传失败')
    }

    const info = resp.data || resp
    const ds = {
      id: info.file_id,
      name: info.filename,
      ext: info.filename?.split('.').pop()?.toUpperCase() || 'TXT',
      rows: 0,
      columns: 0,
      preview: [],
      mapping: null,
      textLength: info.text_length,
      textPreview: info.preview,
      graphId: info.graph_id || null,
      isDoc: true,
      updatedAt: new Date().toLocaleDateString('zh-CN'),
    }
    datasetList.push(ds)
    selectedId.value = ds.id

    setDataset({
      fileId: info.file_id,
      filename: info.filename,
      graphId: info.graph_id,
      isDoc: true,
    })
  } catch (err) {
    error.value = err?.message || '文档上传失败'
  } finally {
    uploading.value = false
    uploadingName.value = ''
    e.target.value = ''
  }
}

async function buildGraph() {
  if (!selected.value?.mapping) return
  buildingGraph.value = true
  error.value = ''

  try {
    const resp = await buildGraphFromTable(
      selected.value.id,
      selected.value.mapping,
      selected.value.name,
    )
    if (resp.success === false) {
      throw new Error(resp.error || '图谱构建失败')
    }
    // 更新 dataset 的 graphId
    const ds = datasetList.find(d => d.id === selected.value.id)
    if (ds) {
      ds.graphId = resp.data?.graph_id
    }
    // 同步到 session
    setDataset({ ...session.dataset, graphId: resp.data?.graph_id })
  } catch (err) {
    error.value = err?.message || '图谱构建失败'
  } finally {
    buildingGraph.value = false
  }
}

async function deleteDataset() {
  if (!selected.value) return
  const id = selected.value.id
  const name = selected.value.name
  if (!confirm(`确定删除「${name}」吗？`)) return

  try {
    const resp = await deleteDatasource(id)
    if (resp.success === false) throw new Error(resp.error || '删除失败')
    // 从列表中移除
    const idx = datasetList.findIndex(d => d.id === id)
    if (idx !== -1) datasetList.splice(idx, 1)
    selectedId.value = ''
    // 如果 session 里的就是当前的，清除
    if (session.dataset?.fileId === id) {
      setDataset(null)
    }
  } catch (err) {
    error.value = err?.message || '删除失败'
  }
}
</script>

<style scoped>
.cb-page {
  padding: 32px 40px;
  max-width: 1400px;
  margin: 0 auto;
}
.cb-page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 24px;
}
.cb-page-title {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin-bottom: 4px;
}
.cb-page-subtitle {
  color: var(--cb-text-secondary);
  font-size: 13px;
}

.cb-data-layout {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 20px;
}

/* 左侧 */
.cb-data-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.cb-section-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--cb-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 4px 8px 8px;
}
.cb-data-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-data-item:hover {
  border-color: var(--cb-border-strong);
}
.cb-data-item.active {
  border-color: var(--cb-accent);
  background: var(--cb-accent-soft);
}
.cb-data-item.uploading {
  opacity: 0.6;
}
.cb-data-icon {
  width: 32px;
  height: 32px;
  border-radius: var(--cb-radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
}
.cb-data-icon.csv { background: #FEF3C7; color: #92400E; }
.cb-data-meta { flex: 1; min-width: 0; }
.cb-data-name {
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cb-data-sub {
  font-size: 11px;
  color: var(--cb-text-muted);
  margin-top: 2px;
  font-family: var(--cb-font-mono);
}

.cb-empty-hint {
  padding: 20px 12px;
  text-align: center;
  color: var(--cb-text-muted);
  font-size: 12px;
}

/* 右侧 */
.cb-data-detail {
  min-width: 0;
}
.cb-empty-state {
  text-align: center;
  padding: 80px 20px;
  background: var(--cb-surface);
  border: 1px dashed var(--cb-border-strong);
  border-radius: var(--cb-radius);
  color: var(--cb-text-secondary);
}
.cb-empty-icon {
  font-size: 36px;
  color: var(--cb-text-muted);
  margin-bottom: 12px;
}

.cb-detail-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 18px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--cb-border);
}
.cb-detail-header h2 {
  font-size: 19px;
  font-weight: 600;
  margin-bottom: 8px;
}
.cb-detail-meta {
  display: flex;
  gap: 12px;
  align-items: center;
  color: var(--cb-text-secondary);
  font-size: 12px;
}

.cb-text-muted {
  color: var(--cb-text-muted);
  font-size: 12px;
}

/* 映射 */
.cb-mapping-content {
  padding: 12px 16px;
}
.cb-mapping-pre {
  font-family: var(--cb-font-mono);
  font-size: 11px;
  line-height: 1.6;
  color: var(--cb-text-secondary);
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}

/* 表格 */
.cb-table-wrap {
  overflow-x: auto;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
}
.cb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}
.cb-table th {
  text-align: left;
  padding: 10px 12px;
  background: var(--cb-surface-alt);
  font-weight: 500;
  color: var(--cb-text-secondary);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid var(--cb-border);
  white-space: nowrap;
}
.cb-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--cb-border);
  font-family: var(--cb-font-mono);
}
.cb-table tbody tr:last-child td {
  border-bottom: none;
}

.cb-card-placeholder {
  text-align: center;
  color: var(--cb-text-muted);
  padding: 40px;
}

.cb-header-actions {
  display: flex; gap: 8px;
}

.cb-detail-actions {
  display: flex; gap: 8px;
}

/* 文档预览 */
.cb-doc-preview {
  padding: 16px;
  max-height: 400px;
  overflow-y: auto;
}
.cb-doc-text {
  font-size: 13px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--cb-text-primary);
}
.cb-data-icon.doc { background: #DBEAFE; color: #1E40AF; }

/* 删除按钮 */
.cb-btn-danger {
  color: #DC2626;
  border-color: #FECACA;
}
.cb-btn-danger:hover {
  background: #FEF2F2;
  border-color: #DC2626;
}

/* 错误 toast */
.cb-toast-error {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(239, 68, 68, 0.95);
  color: white;
  padding: 10px 20px;
  border-radius: var(--cb-radius);
  font-size: 13px;
  cursor: pointer;
  z-index: 200;
  box-shadow: 0 4px 16px rgba(0,0,0,0.2);
}
</style>
