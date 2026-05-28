<template>
  <div class="cb-app-shell">
    <!-- 侧边栏 -->
    <aside class="cb-sidebar">
      <div class="cb-brand" @click="$router.push('/')">
        <div class="cb-brand-mark">◆</div>
        <div class="cb-brand-name">Crystal Ball</div>
      </div>

      <nav class="cb-nav">
        <router-link
          v-for="item in primaryNav"
          :key="item.to"
          :to="item.to"
          class="cb-nav-item"
          active-class="active"
        >
          <span class="cb-nav-icon">{{ item.icon }}</span>
          <span class="cb-nav-label">{{ item.label }}</span>
          <span v-if="item.dot" class="cb-nav-dot">✓</span>
        </router-link>

        <!-- 项目内二级导航 -->
        <template v-if="session.currentProject">
          <div class="cb-nav-section">
            <div class="cb-nav-section-label">{{ session.currentProject.name }}</div>
          </div>
          <router-link
            v-for="item in projectNav"
            :key="item.to"
            :to="item.to"
            class="cb-nav-item cb-nav-sub"
            active-class="active"
          >
            <span class="cb-nav-icon">{{ item.icon }}</span>
            <span class="cb-nav-label">{{ item.label }}</span>
            <span v-if="item.dot" class="cb-nav-dot">✓</span>
          </router-link>
        </template>
      </nav>

      <div class="cb-sidebar-footer">
        <div class="cb-divider"></div>

        <!-- Demo 模式开关 -->
        <label class="cb-mode-toggle" :title="cbStore.demoMode ? '当前使用本地 mock 数据' : '当前调真实后端'">
          <span class="cb-mode-text">
            <span class="cb-mode-mark" :class="{ live: !cbStore.demoMode }">{{ cbStore.demoMode ? '●' : '◉' }}</span>
            {{ cbStore.demoMode ? 'Demo 模式' : 'Live 模式' }}
          </span>
          <input type="checkbox" :checked="!cbStore.demoMode" @change="toggleMode" />
          <span class="cb-mode-switch"></span>
        </label>

        <div class="cb-version">v0.2 · preview</div>
      </div>
    </aside>

    <!-- 主内容 -->
    <main class="cb-main">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { cbStore, setDemoMode } from '../../store/cbStore'
import { session, setCurrentProject } from '../../store/sessionStore'

const router = useRouter()

function toggleMode(e) {
  const toDemo = !e.target.checked
  setDemoMode(toDemo)
  setCurrentProject(null)
  router.push('/projects')
}

const primaryNav = computed(() => [
  { to: '/',            icon: '◆', label: '首页' },
  { to: '/projects',   icon: '📁', label: '项目' },
  { to: '/config',     icon: '⚙', label: '配置中心' },
])

const projectNav = computed(() => [
  { to: `/projects/${session.currentProject?.id}`, icon: '📋', label: '概览' },
  { to: '/datasources', icon: '▤', label: '数据源',   dot: !!session.dataset },
  { to: '/profile',    icon: '✦', label: '业务画像', dot: !!session.profile },
  { to: '/scenarios',  icon: '◇', label: '场景' },
  { to: '/runs',       icon: '◴', label: '运行历史', dot: !!session.lastRun },
  { to: '/compare',    icon: '⇄', label: '方案对比' },
])
</script>

<style scoped>
.cb-app-shell {
  display: flex;
  min-height: 100vh;
  background: var(--cb-bg);
}

/* === 侧边栏 === */
.cb-sidebar {
  width: var(--cb-sidebar-w);
  background: var(--cb-surface);
  border-right: 1px solid var(--cb-border);
  display: flex;
  flex-direction: column;
  padding: 16px 12px;
  position: sticky;
  top: 0;
  height: 100vh;
}

.cb-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 8px 20px;
  cursor: pointer;
  user-select: none;
}
.cb-brand-mark {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  background: linear-gradient(135deg, var(--cb-accent), #8B5CF6);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}
.cb-brand-name {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.cb-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
}

.cb-nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: var(--cb-radius-sm);
  color: var(--cb-text-secondary);
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s ease;
}
.cb-nav-item:hover {
  background: var(--cb-surface-alt);
  color: var(--cb-text);
}
.cb-nav-item.active {
  background: var(--cb-accent-soft);
  color: var(--cb-accent);
}
.cb-nav-icon {
  width: 18px;
  text-align: center;
  font-size: 14px;
}
.cb-nav-dot {
  margin-left: auto;
  font-size: 10px;
  color: var(--cb-accent);
  opacity: 0.8;
}

.cb-nav-section {
  margin-top: 16px;
  padding: 0 10px 4px;
}
.cb-nav-section-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--cb-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cb-nav-sub {
  padding-left: 22px;
  font-size: 12px;
}

.cb-sidebar-footer {
  padding-top: 12px;
}
.cb-divider {
  height: 1px;
  background: var(--cb-border);
  margin-bottom: 12px;
}
.cb-nav-item.legacy {
  font-size: 12px;
  opacity: 0.7;
}
.cb-version {
  padding: 8px 10px;
  font-size: 11px;
  color: var(--cb-text-muted);
  font-family: var(--cb-font-mono);
}

/* === Demo / Live \u6a21\u5f0f\u5f00\u5173 === */
.cb-mode-toggle {
  position: relative;
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 10px;
  margin-bottom: 6px;
  cursor: pointer;
  user-select: none;
}
.cb-mode-toggle input { position: absolute; opacity: 0; pointer-events: none; }
.cb-mode-text {
  display: flex; align-items: center; gap: 6px;
  font-size: 12px;
  color: var(--cb-text-secondary);
}
.cb-mode-mark {
  font-size: 10px;
  color: var(--cb-text-muted);
}
.cb-mode-mark.live { color: var(--cb-success); }
.cb-mode-switch {
  position: relative;
  width: 28px; height: 16px;
  background: var(--cb-border);
  border-radius: 999px;
  transition: background 0.2s ease;
}
.cb-mode-switch::after {
  content: '';
  position: absolute;
  top: 2px; left: 2px;
  width: 12px; height: 12px;
  background: white;
  border-radius: 50%;
  transition: transform 0.2s ease;
  box-shadow: 0 1px 2px rgba(0,0,0,0.15);
}
.cb-mode-toggle input:checked ~ .cb-mode-switch {
  background: var(--cb-success);
}
.cb-mode-toggle input:checked ~ .cb-mode-switch::after {
  transform: translateX(12px);
}

/* === 主内容 === */
.cb-main {
  flex: 1;
  min-width: 0;
}
</style>
