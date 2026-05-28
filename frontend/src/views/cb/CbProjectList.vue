<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">我的项目</h1>
        <p class="cb-page-sub">每个项目对应一个数据源，在项目内创建场景、调整变量、对比结果</p>
      </div>
      <button class="cb-btn cb-btn-primary" @click="showCreate = true">+ 新建项目</button>
    </header>

    <!-- 项目列表 -->
    <div class="cb-project-grid" v-if="projects.length">
      <div
        v-for="proj in projects"
        :key="proj.id"
        class="cb-project-card"
        @click="enterProject(proj)"
      >
        <div class="cb-project-card-top">
          <div class="cb-project-name">{{ proj.name }}</div>
          <button class="cb-btn cb-btn-ghost cb-btn-sm cb-delete-btn" @click.stop="confirmDelete(proj)">×</button>
        </div>
        <div class="cb-project-meta">
          <span>📊 {{ proj.datasourceName || '未关联数据源' }}</span>
          <span>• {{ getScenarioCount(proj.id) }} 个场景</span>
          <span>• {{ getRunCount(proj.id) }} 次运行</span>
        </div>
        <div class="cb-project-time">创建于 {{ formatDate(proj.createdAt) }}</div>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-else class="cb-empty-state">
      <div class="cb-empty-icon">📁</div>
      <div class="cb-empty-text">还没有项目</div>
      <p class="cb-empty-hint">创建项目 → 上传数据 → 生成画像 → 配置场景 → 运行预测</p>
      <button class="cb-btn cb-btn-primary" @click="showCreate = true">创建第一个项目</button>
    </div>

    <!-- 创建弹窗 -->
    <div v-if="showCreate" class="cb-modal-mask" @click.self="showCreate = false">
      <div class="cb-modal">
        <div class="cb-modal-header">
          <h3>新建项目</h3>
          <button class="cb-modal-close" @click="showCreate = false">×</button>
        </div>
        <div class="cb-modal-body">
          <div class="cb-form-group">
            <label class="cb-label">项目名称</label>
            <input v-model="newName" class="cb-input" placeholder="例如：2024Q1 母婴电商分析" />
          </div>
          <p class="cb-form-hint">创建后可在项目内上传数据源</p>
        </div>
        <div class="cb-modal-footer">
          <button class="cb-btn" @click="showCreate = false">取消</button>
          <button class="cb-btn cb-btn-primary" :disabled="!newName.trim()" @click="doCreate">创建</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { cbStore, listProjects, createProject, deleteProject, listProjectScenarios, listProjectRuns } from '../../store/cbStore'
import { session, setCurrentProject } from '../../store/sessionStore'

const router = useRouter()
const showCreate = ref(false)
const newName = ref('')

const projects = computed(() => listProjects())

function getScenarioCount(projId) {
  return listProjectScenarios(projId).length
}

function getRunCount(projId) {
  return listProjectRuns(projId).length
}

function enterProject(proj) {
  setCurrentProject(proj)
  router.push(`/projects/${proj.id}`)
}

function doCreate() {
  if (!newName.value.trim()) return
  const proj = createProject({ name: newName.value.trim() })
  newName.value = ''
  showCreate.value = false
  enterProject(proj)
}

function confirmDelete(proj) {
  if (confirm(`确定删除项目「${proj.name}」？关联的场景和运行记录将一并删除。`)) {
    deleteProject(proj.id)
    if (session.currentProject?.id === proj.id) {
      setCurrentProject(null)
    }
  }
}

function formatDate(t) {
  if (!t) return '-'
  return new Date(t).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.cb-page { padding: 28px 36px; max-width: 1200px; margin: 0 auto; }
.cb-page-header {
  display: flex; justify-content: space-between; align-items: flex-end;
  margin-bottom: 24px;
}
.cb-page-title { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }
.cb-page-sub { color: var(--cb-text-muted); font-size: 13px; margin-top: 4px; }

.cb-project-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}
.cb-project-card {
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius);
  padding: 18px 20px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.cb-project-card:hover {
  border-color: var(--cb-accent);
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.1);
  transform: translateY(-1px);
}
.cb-project-card-top {
  display: flex; justify-content: space-between; align-items: flex-start;
  margin-bottom: 10px;
}
.cb-project-name { font-size: 15px; font-weight: 600; }
.cb-delete-btn { opacity: 0; transition: opacity 0.15s; }
.cb-project-card:hover .cb-delete-btn { opacity: 1; }
.cb-project-meta { font-size: 12px; color: var(--cb-text-muted); display: flex; gap: 6px; margin-bottom: 6px; }
.cb-project-time { font-size: 11px; color: var(--cb-text-muted); }

.cb-empty-state {
  text-align: center; padding: 80px 0;
  display: flex; flex-direction: column; align-items: center; gap: 12px;
}
.cb-empty-icon { font-size: 48px; }
.cb-empty-text { font-size: 16px; font-weight: 500; color: var(--cb-text-secondary); }
.cb-empty-hint { font-size: 13px; color: var(--cb-text-muted); }

/* Modal */
.cb-modal-mask {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, 0.4);
  display: flex; align-items: center; justify-content: center; z-index: 100;
}
.cb-modal {
  background: var(--cb-surface); border-radius: var(--cb-radius);
  width: 420px; max-width: 90vw;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}
.cb-modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--cb-border);
}
.cb-modal-header h3 { font-size: 14px; font-weight: 600; }
.cb-modal-close { background: none; border: none; cursor: pointer; font-size: 20px; color: var(--cb-text-muted); }
.cb-modal-body { padding: 20px; }
.cb-modal-footer {
  display: flex; justify-content: flex-end; gap: 8px;
  padding: 12px 20px; border-top: 1px solid var(--cb-border);
}
.cb-form-group { margin-bottom: 12px; }
.cb-label { display: block; font-size: 12px; font-weight: 500; margin-bottom: 6px; color: var(--cb-text-secondary); }
.cb-form-hint { font-size: 12px; color: var(--cb-text-muted); margin: 0; }
</style>
