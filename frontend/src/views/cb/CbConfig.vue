<template>
  <div class="cb-page">
    <header class="cb-page-header">
      <div>
        <h1 class="cb-page-title">配置中心</h1>
        <p class="cb-page-subtitle">管理大模型连接、仿真参数等系统设置</p>
      </div>
    </header>

    <!-- LLM 配置 -->
    <div class="cb-card">
      <div class="cb-card-header">
        <div class="cb-card-title">◆ 大模型配置</div>
        <span class="cb-badge" :class="config.llm?.api_key_set ? 'cb-badge-success' : 'cb-badge-warn'">
          {{ config.llm?.api_key_set ? '已配置' : '未配置' }}
        </span>
      </div>

      <div class="cb-form-grid">
        <div class="cb-form-group">
          <label class="cb-label">API Base URL</label>
          <input
            v-model="form.base_url"
            class="cb-input"
            placeholder="https://api.openai.com/v1"
          />
        </div>

        <div class="cb-form-group">
          <label class="cb-label">模型名称</label>
          <input
            v-model="form.model_name"
            class="cb-input"
            placeholder="gpt-4 / qwen-plus / claude-3"
          />
        </div>

        <div class="cb-form-group">
          <label class="cb-label">API Key</label>
          <input
            v-model="form.api_key"
            class="cb-input"
            type="password"
            placeholder="sk-xxxxxxxx（留空则不修改）"
          />
        </div>
      </div>

      <div class="cb-card-actions">
        <button class="cb-btn" :disabled="testing" @click="testConnection">
          {{ testing ? '测试中…' : '🔗 测试连接' }}
        </button>
        <button class="cb-btn cb-btn-primary" :disabled="saving" @click="saveLLM">
          {{ saving ? '保存中…' : '保存' }}
        </button>
      </div>

      <div v-if="testResult" class="cb-test-result" :class="{ success: testResult.success }">
        {{ testResult.success ? `✓ 连接成功: ${testResult.response}` : `✗ ${testResult.error}` }}
      </div>
    </div>

    <!-- 仿真配置 -->
    <div class="cb-card">
      <div class="cb-card-header">
        <div class="cb-card-title">◇ 仿真引擎配置</div>
      </div>

      <div class="cb-form-grid">
        <div class="cb-form-group">
          <label class="cb-label">默认仿真轮次</label>
          <input
            v-model.number="simForm.default_max_rounds"
            class="cb-input"
            type="number"
            min="1"
            max="100"
          />
          <span class="cb-hint">1-100 轮</span>
        </div>
      </div>

      <div class="cb-card-actions">
        <button class="cb-btn cb-btn-primary" @click="saveSimulation">保存</button>
      </div>
    </div>

    <!-- 消息提示 -->
    <div v-if="message" class="cb-toast" :class="{ error: messageIsError }" @click="message = ''">
      {{ message }}
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getConfig, updateLLMConfig, testLLMConnection, updateSimulationConfig } from '../../api/config'

const config = ref({})
const form = reactive({ base_url: '', model_name: '', api_key: '' })
const simForm = reactive({ default_max_rounds: 10 })
const testing = ref(false)
const saving = ref(false)
const testResult = ref(null)
const message = ref('')
const messageIsError = ref(false)

onMounted(async () => {
  try {
    const resp = await getConfig()
    config.value = resp.data || {}
    form.base_url = config.value.llm?.base_url || ''
    form.model_name = config.value.llm?.model_name || ''
    simForm.default_max_rounds = config.value.simulation?.default_max_rounds || 10
  } catch (e) {
    showMsg('加载配置失败: ' + e.message, true)
  }
})

async function testConnection() {
  testing.value = true
  testResult.value = null
  try {
    const resp = await testLLMConnection({
      api_key: form.api_key || undefined,
      base_url: form.base_url || undefined,
      model_name: form.model_name || undefined,
    })
    testResult.value = { success: true, response: resp.data?.response }
  } catch (e) {
    testResult.value = { success: false, error: e.message }
  } finally {
    testing.value = false
  }
}

async function saveLLM() {
  saving.value = true
  try {
    const payload = {}
    if (form.api_key) payload.api_key = form.api_key
    if (form.base_url) payload.base_url = form.base_url
    if (form.model_name) payload.model_name = form.model_name
    await updateLLMConfig(payload)
    showMsg('LLM 配置已保存')
    form.api_key = ''  // 清空密钥输入
    // 刷新状态
    const resp = await getConfig()
    config.value = resp.data || {}
  } catch (e) {
    showMsg('保存失败: ' + e.message, true)
  } finally {
    saving.value = false
  }
}

async function saveSimulation() {
  try {
    await updateSimulationConfig({ default_max_rounds: simForm.default_max_rounds })
    showMsg('仿真配置已保存')
  } catch (e) {
    showMsg('保存失败: ' + e.message, true)
  }
}

function showMsg(text, isError = false) {
  message.value = text
  messageIsError.value = isError
  setTimeout(() => { message.value = '' }, 4000)
}
</script>

<style scoped>
.cb-page {
  padding: 32px 40px;
  max-width: 900px;
  margin: 0 auto;
}
.cb-page-header {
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
.cb-card {
  background: var(--cb-surface);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius);
  padding: 24px;
  margin-bottom: 20px;
}
.cb-card-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}
.cb-card-title {
  font-weight: 600;
  font-size: 16px;
}
.cb-form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}
.cb-form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.cb-form-group:last-child:nth-child(odd) {
  grid-column: span 2;
}
.cb-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--cb-text-secondary);
}
.cb-input {
  padding: 8px 12px;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  font-size: 14px;
  background: var(--cb-bg);
  transition: border-color 0.15s;
}
.cb-input:focus {
  outline: none;
  border-color: var(--cb-accent);
}
.cb-hint {
  font-size: 12px;
  color: var(--cb-text-tertiary);
}
.cb-card-actions {
  display: flex;
  gap: 10px;
  padding-top: 8px;
}
.cb-test-result {
  margin-top: 12px;
  padding: 10px 14px;
  border-radius: var(--cb-radius-sm);
  font-size: 13px;
  background: #fee2e2;
  color: #991b1b;
}
.cb-test-result.success {
  background: #dcfce7;
  color: #166534;
}
.cb-badge-success {
  background: #dcfce7;
  color: #166534;
}
.cb-badge-warn {
  background: #fef3c7;
  color: #92400e;
}
.cb-toast {
  position: fixed;
  bottom: 24px;
  right: 24px;
  padding: 12px 20px;
  background: #166534;
  color: white;
  border-radius: var(--cb-radius-sm);
  font-size: 14px;
  cursor: pointer;
  z-index: 100;
}
.cb-toast.error {
  background: #991b1b;
}
</style>
