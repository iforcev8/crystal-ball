import { createRouter, createWebHistory } from 'vue-router'

// === Crystal Ball ===
import CbLayout from '../views/cb/CbLayout.vue'
import CbHome from '../views/cb/CbHome.vue'
import CbProjectList from '../views/cb/CbProjectList.vue'
import CbProjectDashboard from '../views/cb/CbProjectDashboard.vue'
import CbScenarioList from '../views/cb/CbScenarioList.vue'
import CbScenarioConfig from '../views/cb/CbScenarioConfig.vue'
import CbDataSources from '../views/cb/CbDataSources.vue'
import CbProfile from '../views/cb/CbProfile.vue'
import CbRunMonitor from '../views/cb/CbRunMonitor.vue'
import CbReport from '../views/cb/CbReport.vue'
import CbCompare from '../views/cb/CbCompare.vue'
import CbRunHistory from '../views/cb/CbRunHistory.vue'
import CbConfig from '../views/cb/CbConfig.vue'

const routes = [
  {
    path: '/',
    component: CbLayout,
    children: [
      { path: '',                            name: 'CbHome',             component: CbHome },
      { path: 'projects',                   name: 'CbProjects',         component: CbProjectList },
      { path: 'projects/:projectId',        name: 'CbProjectDashboard', component: CbProjectDashboard, props: true },
      { path: 'scenarios',                  name: 'CbScenarios',        component: CbScenarioList },
      { path: 'scenarios/:id',              name: 'CbScenarioConfig',   component: CbScenarioConfig, props: true },
      { path: 'scenarios/:id/run',          name: 'CbRunMonitor',       component: CbRunMonitor, props: true },
      { path: 'datasources',               name: 'CbData',             component: CbDataSources },
      { path: 'profile',                    name: 'CbProfile',          component: CbProfile },
      { path: 'compare',                    name: 'CbCompare',          component: CbCompare },
      { path: 'runs',                       name: 'CbRuns',             component: CbRunHistory },
      { path: 'runs/:runId',                name: 'CbReport',           component: CbReport, props: true },
      { path: 'config',                     name: 'CbConfig',           component: CbConfig },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
