<template>
  <div class="cb-home">
    <header class="cb-home-hero">
      <div class="cb-home-mark">◆</div>
      <h1 class="cb-home-title">Crystal Ball</h1>
      <p class="cb-home-subtitle">智能业务模拟与决策支持平台</p>
    </header>

    <!-- 当前项目 -->
    <div v-if="session.currentProject" class="cb-home-project-bar" @click="$router.push(`/projects/${session.currentProject.id}`)">
      <span class="cb-home-project-icon">📁</span>
      <span class="cb-home-project-name">{{ session.currentProject.name }}</span>
      <span class="cb-home-project-arrow">→</span>
    </div>

    <section class="cb-home-steps">
      <div
        v-for="(step, idx) in steps"
        :key="step.route"
        class="cb-home-card"
        :class="{ done: step.done }"
        @click="$router.push(step.route)"
      >
        <span class="cb-home-card-num">{{ idx + 1 }}</span>
        <span class="cb-home-card-icon">{{ step.icon }}</span>
        <div class="cb-home-card-body">
          <div class="cb-home-card-title">{{ step.title }}</div>
          <div class="cb-home-card-desc">{{ step.desc }}</div>
        </div>
        <span v-if="step.done" class="cb-home-card-check">✓</span>
        <span v-else class="cb-home-card-arrow">→</span>
      </div>
    </section>

    <footer class="cb-home-footer">
      <p>创建项目 → 上传数据 → 生成画像 → 配置场景 → 运行模拟 → 对比结果</p>
    </footer>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { session } from '../../store/sessionStore'
import { listScenarios, listRuns, listProjects } from '../../store/cbStore'

const steps = computed(() => [
  {
    icon: '📁',
    title: '创建项目',
    desc: '创建项目来组织数据源、场景和运行结果',
    route: '/projects',
    done: listProjects().length > 0,
  },
  {
    icon: '▤',
    title: '上传数据源',
    desc: '支持 CSV 表格和文档，自动构建业务知识图谱',
    route: '/datasources',
    done: !!session.dataset,
  },
  {
    icon: '✦',
    title: '生成业务画像',
    desc: '基于数据自动提取关键业务因子和行业特征',
    route: '/profile',
    done: !!session.profile,
  },
  {
    icon: '◇',
    title: '配置模拟场景',
    desc: '设定假设条件，选择模拟引擎，调整变量参数',
    route: '/scenarios',
    done: listScenarios().length > 0,
  },
  {
    icon: '◴',
    title: '运行 & 对比',
    desc: '运行模拟并在项目内对比不同变量的结果',
    route: session.lastRun ? `/runs/${session.lastRun.runId}` : '/runs',
    done: !!session.lastRun,
  },
])
</script>

<style scoped>
.cb-home {
  max-width: 720px;
  margin: 0 auto;
  padding: 80px 24px 48px;
}

.cb-home-hero {
  text-align: center;
  margin-bottom: 56px;
}

.cb-home-mark {
  font-size: 48px;
  color: var(--cb-accent);
  margin-bottom: 12px;
}

.cb-home-title {
  font-size: 32px;
  font-weight: 700;
  color: var(--cb-text);
  margin: 0 0 8px;
}

.cb-home-subtitle {
  font-size: 15px;
  color: var(--cb-text-secondary);
  margin: 0;
}

.cb-home-steps {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.cb-home-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px 24px;
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: 12px;
  cursor: pointer;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.cb-home-card:hover {
  border-color: var(--cb-accent);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.cb-home-card.done {
  border-color: var(--cb-success, #34c759);
}

.cb-home-card-num {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--cb-accent);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cb-home-card.done .cb-home-card-num {
  background: var(--cb-success, #34c759);
}

.cb-home-card-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.cb-home-card-body {
  flex: 1;
}

.cb-home-card-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--cb-text);
  margin-bottom: 4px;
}

.cb-home-card-desc {
  font-size: 13px;
  color: var(--cb-text-secondary);
}

.cb-home-card-check {
  color: var(--cb-success, #34c759);
  font-size: 18px;
  font-weight: 700;
}

.cb-home-card-arrow {
  color: var(--cb-text-secondary);
  font-size: 18px;
}

.cb-home-footer {
  text-align: center;
  margin-top: 48px;
  color: var(--cb-text-secondary);
  font-size: 13px;
}

.cb-home-project-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 20px;
  margin-bottom: 24px;
  background: var(--cb-accent-soft, rgba(99,102,241,0.08));
  border: 1px solid var(--cb-accent);
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.15s;
}
.cb-home-project-bar:hover { background: rgba(99,102,241,0.12); }
.cb-home-project-icon { font-size: 18px; }
.cb-home-project-name { flex: 1; font-size: 14px; font-weight: 600; }
.cb-home-project-arrow { color: var(--cb-accent); font-size: 16px; }
</style>
