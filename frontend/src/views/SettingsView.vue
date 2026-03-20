<template>
  <div class="settings-container">

    <!-- 导航栏 -->
    <nav class="navbar">
      <div class="nav-brand" @click="$router.push('/')">MIROFISH</div>
      <div class="nav-right">
        <span class="nav-page-label">/ SETTINGS</span>
      </div>
    </nav>

    <div class="page-content">

      <!-- 页头 -->
      <div class="page-header">
        <div class="header-tag">
          <span class="dot">■</span> 系统配置
        </div>
        <h1 class="page-title">API 密钥与模型设置</h1>
        <p class="page-desc">
          配置 LLM 接口后，测试连通性通过即可启用 Agent 推演功能。
        </p>
      </div>

      <!-- ───── 本地模式横幅 ───── -->
      <div class="referral-banner">
        <div class="referral-left">
          <span class="referral-icon">🖥️</span>
          <div>
            <div class="referral-title">本地 Ollama 模式（完全免费）</div>
            <div class="referral-desc">当前使用 qwen3:4b / qwen3:14b 本地推理，零 API 费用，数据不出本机</div>
          </div>
        </div>
      </div>

      <!-- ───── LLM 配置卡片 ───── -->
      <div class="config-card">
        <div class="card-header">
          <span class="card-icon">⚡</span>
          <span class="card-title">LLM 接口配置</span>
          <span class="card-badge" :class="llmStatus">
            {{ llmStatusLabel }}
          </span>
        </div>

        <div class="form-grid">
          <!-- API Key -->
          <div class="form-group full">
            <label class="form-label">
              API Key
              <span class="label-hint">ZenMux 或其他兼容 OpenAI 格式的服务</span>
            </label>
            <div class="input-wrap">
              <input
                :type="showKey ? 'text' : 'password'"
                v-model="llm.api_key"
                class="form-input mono"
                placeholder="sk-..."
                autocomplete="off"
                @input="onLlmChange"
              />
              <button class="eye-btn" @click="showKey = !showKey" title="显示/隐藏">
                {{ showKey ? '🙈' : '👁' }}
              </button>
            </div>
          </div>

          <!-- Base URL -->
          <div class="form-group">
            <label class="form-label">Base URL</label>
            <input
              type="text"
              v-model="llm.base_url"
              class="form-input mono"
              placeholder="https://zenmux.ai/api/v1"
              @input="onLlmChange"
            />
          </div>

          <!-- Model -->
          <div class="form-group">
            <label class="form-label">
              模型名称
              <span class="label-hint">点击选择或手动输入</span>
            </label>
            <div class="input-wrap">
              <input
                type="text"
                v-model="llm.model_name"
                class="form-input mono"
                placeholder="openai/gpt-4.1-mini"
                list="model-list"
                @input="onLlmChange"
              />
              <datalist id="model-list">
                <option v-for="m in KNOWN_MODELS" :key="m" :value="m" />
              </datalist>
            </div>
          </div>
        </div>

        <!-- 测试区域 -->
        <div class="test-area">
          <button
            class="btn btn-test"
            :class="{ loading: testing }"
            :disabled="testing || !canTest"
            @click="handleTest"
          >
            <span v-if="testing" class="spinner">◌</span>
            <span v-else>▶ 测试连接</span>
          </button>

          <!-- 测试结果 -->
          <transition name="fade">
            <div v-if="testResult" class="test-result" :class="testResult.ok ? 'pass' : 'fail'">
              <span class="result-icon">{{ testResult.ok ? '✓' : '✗' }}</span>
              <span v-if="testResult.ok" class="result-text">
                连接成功 · {{ testResult.latency_ms }}ms · 模型回复: "{{ testResult.reply }}"
              </span>
              <span v-else class="result-text">{{ testResult.error }}</span>
            </div>
          </transition>
        </div>
      </div>

      <!-- ───── 模型角色分配卡片 ───── -->
      <div class="config-card">
        <div class="card-header">
          <span class="card-icon">🧠</span>
          <span class="card-title">模型角色分配</span>
          <span class="card-badge local">三角色独立配置</span>
        </div>

        <!-- Ollama URL -->
        <div class="ollama-row">
          <span class="ollama-label">Ollama 地址</span>
          <input
            type="text"
            v-model="ollamaBaseUrl"
            class="form-input mono ollama-input"
            placeholder="http://localhost:11434/v1"
            @input="llmDirty = true"
          />
          <button class="btn-probe" :class="{ probing: probingOllama }" @click="probeOllama">
            <span v-if="probingOllama" class="spinner">◌</span>
            <span v-else>⟳ 检测</span>
          </button>
        </div>
        <div v-if="ollamaStatus" class="ollama-status" :class="ollamaStatus.ok ? 'pass' : 'fail'">
          {{ ollamaStatus.ok ? `✓ 检测到 ${ollamaStatus.count} 个本地模型` : `✗ ${ollamaStatus.error}` }}
        </div>

        <!-- 推荐说明 -->
        <div class="rec-banner">
          <div class="rec-title">📋 推荐配置（基于你的本地模型）</div>
          <div class="rec-grid">
            <div class="rec-item">
              <span class="rec-role">文件分析</span>
              <span class="rec-tip">上传文档生成本体，需要理解长文本 → <b>ZenMux gpt-4.1-mini</b> 或本地 <b>qwen3.5:35b</b>（推荐切本地节省配额）</span>
            </div>
            <div class="rec-item">
              <span class="rec-role">Agent 角色</span>
              <span class="rec-tip">模拟用户行为，需要速度 → <b>ZenMux gpt-4.1-mini</b> 或本地 <b>qwen3.5:35b</b></span>
            </div>
            <div class="rec-item">
              <span class="rec-role">推理 / 图谱</span>
              <span class="rec-tip">实体提取，需要精度 → <b>ZenMux gpt-4.1-mini</b> 或本地 <b>qwen3.5:35b</b></span>
            </div>
            <div class="rec-item">
              <span class="rec-role">报告生成</span>
              <span class="rec-tip">长文写作，需要质量 → <b>ZenMux gpt-4o / claude-opus-4</b> 或本地 <b>qwen3.5:35b</b></span>
            </div>
          </div>
          <div class="rec-note">⚠ qwen3:4b / deepseek-r1:1.5b / gemma 系列能力有限，不推荐用于生产。nomic-embed-text 仅用于嵌入，不可用于聊天。</div>
        </div>

        <!-- 三个角色选择器 -->
        <div class="roles-grid">
          <div v-for="role in ROLES" :key="role.key" class="role-card">
            <div class="role-header">
              <span class="role-icon">{{ role.icon }}</span>
              <span class="role-name">{{ role.label }}</span>
            </div>
            <div class="role-desc">{{ role.desc }}</div>

            <!-- Provider 切换 -->
            <div class="provider-tabs">
              <button
                class="tab-btn"
                :class="{ active: roles[role.key].provider === 'zenmux' }"
                @click="setProvider(role.key, 'zenmux')"
              >☁ ZenMux</button>
              <button
                class="tab-btn"
                :class="{ active: roles[role.key].provider === 'ollama' }"
                @click="setProvider(role.key, 'ollama')"
              >⚡ Ollama</button>
            </div>

            <!-- Model 选择 -->
            <div class="model-select-wrap">
              <input
                type="text"
                v-model="roles[role.key].model"
                class="form-input mono"
                :placeholder="roles[role.key].provider === 'ollama' ? '如: qwen3.5:35b' : '如: openai/gpt-4.1-mini'"
                :list="`model-list-${role.key}`"
                @input="llmDirty = true"
              />
              <datalist :id="`model-list-${role.key}`">
                <option
                  v-for="m in (roles[role.key].provider === 'ollama' ? ollamaModels : ZENMUX_MODELS)"
                  :key="m"
                  :value="m"
                />
              </datalist>
            </div>

            <div class="role-active-hint">
              <span class="hint-dot" :class="roles[role.key].provider"></span>
              {{ roles[role.key].provider === 'ollama' ? '本地推理' : 'ZenMux 云端' }}
              · {{ roles[role.key].model || '未选择' }}
            </div>
          </div>
        </div>
      </div>

      <!-- ───── Zep 图谱配置卡片 ───── -->
      <div class="config-card">
        <div class="card-header">
          <span class="card-icon">🕸</span>
          <span class="card-title">知识图谱记忆</span>
          <span class="card-badge" :class="zepMode === 'cloud' ? 'pass' : 'local'">
            {{ zepMode === 'cloud' ? 'Zep Cloud' : '本地 SQLite' }}
          </span>
        </div>

        <div class="zep-info" v-if="zepMode === 'local'">
          <div class="info-row">
            <span class="info-icon">✓</span>
            <span>当前使用本地知识图谱（SQLite + LLM 提取），无需任何注册。</span>
          </div>
          <div class="info-row muted">
            <span class="info-icon">ℹ</span>
            <span>如需切换为 Zep Cloud（更强图谱能力），填入下方 API Key 并保存。</span>
          </div>
        </div>

        <div class="form-grid">
          <div class="form-group full">
            <label class="form-label">
              Zep API Key
              <span class="label-hint">可选 · 留空则使用本地模式</span>
            </label>
            <div class="input-wrap">
              <input
                :type="showZepKey ? 'text' : 'password'"
                v-model="zep.api_key"
                class="form-input mono"
                placeholder="留空 → 本地 SQLite 模式（推荐）"
                autocomplete="off"
              />
              <button class="eye-btn" @click="showZepKey = !showZepKey" title="显示/隐藏">
                {{ showZepKey ? '🙈' : '👁' }}
              </button>
              <button
                v-if="zep.api_key && zep.api_key_set"
                class="clear-btn"
                @click="clearZepKey"
                title="清除并切回本地模式"
              >✕ 切回本地</button>
            </div>
          </div>
        </div>
      </div>

      <!-- ───── Agent 功能开关 ───── -->
      <div class="config-card agent-card" :class="{ locked: !agentUnlocked }">
        <div class="card-header">
          <span class="card-icon">🤖</span>
          <span class="card-title">Agent 推演功能</span>
          <div class="toggle-wrap">
            <button
              class="toggle-btn"
              :class="{ on: agentEnabled, disabled: !agentUnlocked }"
              :disabled="!agentUnlocked"
              @click="agentEnabled = !agentEnabled"
            >
              <span class="toggle-knob"></span>
            </button>
            <span class="toggle-label">{{ agentEnabled ? '已启用' : '已禁用' }}</span>
          </div>
        </div>

        <div v-if="!agentUnlocked" class="lock-tip">
          <span class="lock-icon">🔒</span>
          请先完成上方「测试连接」并通过后，方可启用 Agent 功能。
        </div>
        <div v-else class="unlock-tip">
          <span class="unlock-icon">🔓</span>
          LLM 连接已验证，Agent 推演功能可正常使用。
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="action-row">
        <button class="btn btn-secondary" @click="$router.push('/')">
          ← 返回主页
        </button>
        <button
          class="btn btn-primary"
          :disabled="saving || !canSave"
          @click="handleSave"
        >
          <span v-if="saving" class="spinner">◌</span>
          <span v-else>💾 保存配置</span>
        </button>
      </div>

      <!-- 保存结果 -->
      <transition name="fade">
        <div v-if="saveMsg" class="save-msg" :class="saveMsg.ok ? 'pass' : 'fail'">
          {{ saveMsg.ok ? '✓ ' : '✗ ' }}{{ saveMsg.text }}
        </div>
      </transition>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getSettings, testSettings, saveSettings, getOllamaModels } from '../api/settings'

// ── ZenMux 已知模型 ──
const KNOWN_MODELS = [
  'openai/gpt-4.1-mini',
  'openai/gpt-4.1-nano',
  'openai/gpt-4o',
  'openai/gpt-5',
  'openai/o4-mini',
  'anthropic/claude-opus-4',
]
const ZENMUX_MODELS = KNOWN_MODELS

// ── 角色定义 ──
const ROLES = [
  { key: 'analysis',  icon: '📂', label: '文件分析',    desc: '上传文档后生成本体定义（实体/关系类型提取），需要理解长文本。' },
  { key: 'agent',     icon: '🤖', label: 'Agent 模型',  desc: '用于社交仿真中角色扮演与行为决策，追求速度与并发。' },
  { key: 'reasoning', icon: '🔍', label: '推理 / 图谱',  desc: '用于知识图谱实体提取与关系推断，追求准确性。' },
  { key: 'report',    icon: '📄', label: '报告生成',     desc: '用于撰写长格式分析报告，追求文本质量。' },
]

// ── 表单状态 ──
const llm = ref({ api_key: '', base_url: '', model_name: '' })
const zep = ref({ api_key: '', api_key_set: false })
const zepMode = ref('local')

// ── 角色模型分配 ──
const roles = ref({
  analysis:  { provider: 'zenmux', model: 'openai/gpt-4.1-mini' },
  agent:     { provider: 'zenmux', model: 'openai/gpt-4.1-mini' },
  reasoning: { provider: 'zenmux', model: 'openai/gpt-4.1-mini' },
  report:    { provider: 'zenmux', model: 'openai/gpt-4o' },
})
const ollamaBaseUrl   = ref('http://localhost:11434/v1')
const ollamaModels    = ref([])
const probingOllama   = ref(false)
const ollamaStatus    = ref(null)

const showKey    = ref(false)
const showZepKey = ref(false)

// ── 测试状态 ──
const testing    = ref(false)
const testResult = ref(null)
const llmDirty   = ref(false)   // 表单是否被修改过（需要重新测试）

// ── Agent 开关 ──
const agentUnlocked = ref(false)
const agentEnabled  = ref(false)

// ── 保存状态 ──
const saving  = ref(false)
const saveMsg = ref(null)

// ── 计算属性 ──
const llmStatus = computed(() => {
  if (agentUnlocked) return 'pass'
  if (llm.value.api_key) return 'pending'
  return 'idle'
})
const llmStatusLabel = computed(() => {
  if (agentUnlocked.value) return '已验证'
  if (testResult.value?.ok === false) return '验证失败'
  if (llm.value.api_key) return '待验证'
  return '未配置'
})

const canTest = computed(() =>
  (llm.value.api_key || '').trim().length > 0 &&
  (llm.value.base_url || '').trim().length > 0 &&
  (llm.value.model_name || '').trim().length > 0
)

const canSave = computed(() => llmDirty.value || zep.value.api_key !== '')

// ── 初始化：加载已保存配置 ──
onMounted(async () => {
  try {
    const res = await getSettings()
    const d = res.data
    llm.value.api_key    = d.llm.api_key_set ? '••••••••' : ''
    llm.value.base_url   = d.llm.base_url
    llm.value.model_name = d.llm.model_name
    zep.value.api_key    = d.zep.api_key_set ? '••••••••' : ''
    zep.value.api_key_set = d.zep.api_key_set
    zepMode.value = d.zep.mode
    // 角色模型
    if (d.roles) {
      for (const key of ['analysis', 'agent', 'reasoning', 'report']) {
        if (d.roles[key]) {
          roles.value[key].provider = d.roles[key].provider || 'zenmux'
          roles.value[key].model    = d.roles[key].model    || roles.value[key].model
        }
      }
    }
    if (d.ollama_base_url) ollamaBaseUrl.value = d.ollama_base_url
  } catch (e) {
    console.error('加载设置失败', e)
  }
  // 静默探测 Ollama
  probeOllama(true)
})

// ── 探测 Ollama ──
async function probeOllama(silent = false) {
  if (!silent) probingOllama.value = true
  ollamaStatus.value = null
  try {
    const res = await getOllamaModels()
    ollamaModels.value = res.data.models || []
    if (!silent) {
      ollamaStatus.value = { ok: true, count: ollamaModels.value.length }
      setTimeout(() => { ollamaStatus.value = null }, 4000)
    }
  } catch (e) {
    if (!silent) {
      ollamaStatus.value = { ok: false, error: 'Ollama 未运行或地址有误' }
    }
  } finally {
    probingOllama.value = false
  }
}

function setProvider(roleKey, provider) {
  roles.value[roleKey].provider = provider
  llmDirty.value = true
  // 切换时给一个合理的默认模型
  if (provider === 'ollama' && ollamaModels.value.length > 0) {
    // 优先推荐 qwen3.5:35b
    roles.value[roleKey].model = ollamaModels.value.find(m => m.includes('qwen3.5')) || ollamaModels.value[0]
  } else if (provider === 'zenmux') {
    const defaults = { analysis: 'openai/gpt-4.1-mini', agent: 'openai/gpt-4.1-mini', reasoning: 'openai/gpt-4.1-mini', report: 'openai/gpt-4o' }
    roles.value[roleKey].model = defaults[roleKey]
  }
}

function onLlmChange() {
  llmDirty.value   = true
  testResult.value = null
  agentUnlocked.value = false
  agentEnabled.value  = false
}

// ── 测试连接 ──
async function handleTest() {
  testing.value    = true
  testResult.value = null
  try {
    const res = await testSettings({
      api_key:    llm.value.api_key,
      base_url:   llm.value.base_url,
      model_name: llm.value.model_name,
    })
    testResult.value    = { ok: true, ...res.data }
    agentUnlocked.value = true
    agentEnabled.value  = true
  } catch (e) {
    const msg = e.response?.data?.error || e.message || '连接失败'
    testResult.value    = { ok: false, error: msg }
    agentUnlocked.value = false
    agentEnabled.value  = false
  } finally {
    testing.value = false
  }
}

// ── 清除 Zep Key ──
function clearZepKey() {
  zep.value.api_key     = ''
  zep.value.api_key_set = false
  zepMode.value         = 'local'
  llmDirty.value        = true
}

// ── 保存配置 ──
async function handleSave() {
  saving.value  = true
  saveMsg.value = null
  try {
    const payload = {
      llm: {
        api_key:    llm.value.api_key,
        base_url:   llm.value.base_url,
        model_name: llm.value.model_name,
      },
      zep: {
        api_key:   zep.value.api_key,
        clear_key: zep.value.api_key === '' && zep.value.api_key_set,
      },
      roles: {
        analysis:  { provider: roles.value.analysis.provider,  model: roles.value.analysis.model },
        agent:     { provider: roles.value.agent.provider,     model: roles.value.agent.model },
        reasoning: { provider: roles.value.reasoning.provider, model: roles.value.reasoning.model },
        report:    { provider: roles.value.report.provider,    model: roles.value.report.model },
      },
      ollama_base_url: ollamaBaseUrl.value,
    }
    await saveSettings(payload)
    saveMsg.value = { ok: true, text: '配置已保存，立即生效。' }
    llmDirty.value = false
    // 刷新 zep 模式显示
    zepMode.value = zep.value.api_key && !zep.value.api_key.includes('•')
      ? 'cloud' : zep.value.api_key_set ? 'cloud' : 'local'
    setTimeout(() => { saveMsg.value = null }, 4000)
  } catch (e) {
    const msg = e.response?.data?.error || e.message || '保存失败'
    saveMsg.value = { ok: false, text: msg }
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
/* ── 推荐横幅 ── */
.referral-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  background: linear-gradient(135deg, #1a0e00 0%, #110800 100%);
  border: 1px solid #3a2200;
  border-radius: 8px;
  padding: 18px 24px;
  margin-bottom: 20px;
}
.referral-left {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  min-width: 0;
}
.referral-icon { font-size: 22px; flex-shrink: 0; }
.referral-title {
  font-size: 14px;
  font-weight: 600;
  color: #ffb347;
  margin-bottom: 3px;
}
.referral-desc {
  font-size: 12px;
  color: #7a5a30;
}
.referral-btn {
  flex-shrink: 0;
  background: #FF4500;
  color: #fff;
  text-decoration: none;
  padding: 9px 18px;
  border-radius: 5px;
  font-size: 12px;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
  transition: background 0.2s, transform 0.15s;
  display: flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}
.referral-btn:hover {
  background: #e03e00;
  transform: translateY(-1px);
}
.referral-arrow { font-size: 13px; }

/* ── 全局容器 ── */
.settings-container {
  min-height: 100vh;
  background: #000;
  color: #fff;
  font-family: 'Space Grotesk', 'Noto Sans SC', sans-serif;
}

/* ── 导航栏 ── */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
  height: 56px;
  border-bottom: 1px solid #222;
  position: sticky;
  top: 0;
  background: #000;
  z-index: 100;
}
.nav-brand {
  font-family: 'JetBrains Mono', monospace;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 4px;
  cursor: pointer;
}
.nav-brand:hover { color: #FF4500; }
.nav-page-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #555;
  letter-spacing: 2px;
}

/* ── 页面内容 ── */
.page-content {
  max-width: 760px;
  margin: 0 auto;
  padding: 48px 24px 80px;
}

/* ── 页头 ── */
.page-header { margin-bottom: 40px; }
.header-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #555;
  letter-spacing: 2px;
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.dot { color: #FF4500; }
.page-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 12px;
  letter-spacing: -0.5px;
}
.page-desc {
  font-size: 14px;
  color: #666;
  margin: 0;
  line-height: 1.6;
}

/* ── 配置卡片 ── */
.config-card {
  background: #0a0a0a;
  border: 1px solid #222;
  border-radius: 8px;
  padding: 28px;
  margin-bottom: 20px;
  transition: border-color 0.2s;
}
.config-card:hover { border-color: #333; }
.config-card.locked { opacity: 0.7; }

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 24px;
}
.card-icon { font-size: 16px; }
.card-title {
  font-size: 15px;
  font-weight: 600;
  flex: 1;
}

/* 状态徽章 */
.card-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 1px;
  padding: 3px 9px;
  border-radius: 20px;
  text-transform: uppercase;
}
.card-badge.pass    { background: #0d2b0d; color: #4caf50; border: 1px solid #2d5a2d; }
.card-badge.fail    { background: #2b0d0d; color: #ef5350; border: 1px solid #5a2d2d; }
.card-badge.pending { background: #1a1a00; color: #ffc107; border: 1px solid #4a4000; }
.card-badge.idle    { background: #111; color: #555; border: 1px solid #222; }
.card-badge.local   { background: #0d1a2b; color: #42a5f5; border: 1px solid #1a3a5a; }

/* ── 表单 ── */
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.form-group { display: flex; flex-direction: column; gap: 8px; }
.form-group.full { grid-column: 1 / -1; }

.form-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: #888;
  display: flex;
  gap: 8px;
  align-items: center;
}
.label-hint {
  font-size: 10px;
  text-transform: none;
  letter-spacing: 0;
  color: #444;
  font-weight: 400;
}

.input-wrap {
  display: flex;
  gap: 8px;
  align-items: center;
}
.form-input {
  flex: 1;
  background: #111;
  border: 1px solid #2a2a2a;
  border-radius: 5px;
  color: #fff;
  padding: 10px 14px;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s;
  min-width: 0;
}
.form-input.mono { font-family: 'JetBrains Mono', monospace; }
.form-input:focus { border-color: #FF4500; }
.form-input::placeholder { color: #333; }

.eye-btn, .clear-btn {
  background: #111;
  border: 1px solid #2a2a2a;
  border-radius: 5px;
  color: #888;
  padding: 8px 11px;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
  transition: border-color 0.2s, color 0.2s;
  flex-shrink: 0;
}
.eye-btn:hover, .clear-btn:hover {
  border-color: #444;
  color: #fff;
}
.clear-btn { color: #ef5350; border-color: #3a1a1a; }
.clear-btn:hover { background: #1a0a0a; }

/* ── 测试区域 ── */
.test-area {
  margin-top: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.test-result {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 14px;
  border-radius: 5px;
  font-size: 13px;
  flex: 1;
  min-width: 0;
}
.test-result.pass { background: #0d2b0d; border: 1px solid #2d5a2d; color: #81c784; }
.test-result.fail { background: #2b0d0d; border: 1px solid #5a2d2d; color: #ef9a9a; }
.result-icon { font-size: 14px; flex-shrink: 0; }
.result-text {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ── Zep 信息 ── */
.zep-info { margin-bottom: 20px; }
.info-row {
  display: flex;
  gap: 10px;
  padding: 8px 0;
  font-size: 13px;
  color: #888;
  border-bottom: 1px solid #111;
  align-items: flex-start;
}
.info-row:last-child { border-bottom: none; }
.info-row.muted { color: #555; }
.info-icon { flex-shrink: 0; font-style: normal; }

/* ── Agent 开关 ── */
.agent-card { border-color: #1a1a1a; }
.toggle-wrap { display: flex; align-items: center; gap: 10px; }
.toggle-btn {
  width: 44px;
  height: 24px;
  border-radius: 12px;
  background: #222;
  border: 1px solid #333;
  cursor: pointer;
  position: relative;
  transition: background 0.25s;
  padding: 0;
  flex-shrink: 0;
}
.toggle-btn.on { background: #FF4500; border-color: #FF4500; }
.toggle-btn.disabled { opacity: 0.4; cursor: not-allowed; }
.toggle-knob {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  transition: transform 0.25s;
  display: block;
}
.toggle-btn.on .toggle-knob { transform: translateX(20px); }
.toggle-label { font-size: 12px; color: #666; }
.toggle-btn.on + .toggle-label { color: #FF4500; font-weight: 600; }

.lock-tip, .unlock-tip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-radius: 5px;
  font-size: 13px;
}
.lock-tip   { background: #0f0f0f; color: #555; border: 1px dashed #222; }
.unlock-tip { background: #0d2b0d; color: #81c784; border: 1px solid #2d5a2d; }
.lock-icon, .unlock-icon { font-size: 15px; flex-shrink: 0; }

/* ── 操作按钮 ── */
.action-row {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 32px;
}
.btn {
  padding: 11px 24px;
  border-radius: 5px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
}
.btn:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-test {
  background: #111;
  border: 1px solid #333;
  color: #fff;
  padding: 10px 20px;
}
.btn-test:hover:not(:disabled) { border-color: #FF4500; color: #FF4500; }
.btn-test.loading { border-color: #FF4500; color: #FF4500; }

.btn-secondary {
  background: #111;
  border: 1px solid #2a2a2a;
  color: #888;
}
.btn-secondary:hover { border-color: #444; color: #fff; }

.btn-primary {
  background: #FF4500;
  color: #fff;
}
.btn-primary:hover:not(:disabled) { background: #e03e00; }

/* ── 保存结果 ── */
.save-msg {
  margin-top: 12px;
  padding: 11px 16px;
  border-radius: 5px;
  font-size: 13px;
  text-align: center;
}
.save-msg.pass { background: #0d2b0d; color: #81c784; border: 1px solid #2d5a2d; }
.save-msg.fail { background: #2b0d0d; color: #ef9a9a; border: 1px solid #5a2d2d; }

/* ── Ollama 行 ── */
.ollama-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.ollama-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: #888;
  white-space: nowrap;
  flex-shrink: 0;
}
.ollama-input { flex: 1; }
.btn-probe {
  background: #111;
  border: 1px solid #2a2a2a;
  border-radius: 5px;
  color: #888;
  padding: 9px 14px;
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: border-color 0.2s, color 0.2s;
}
.btn-probe:hover, .btn-probe.probing { border-color: #FF4500; color: #FF4500; }
.ollama-status {
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
  padding: 6px 10px;
  border-radius: 4px;
  margin-bottom: 16px;
}
.ollama-status.pass { background: #0d2b0d; color: #81c784; border: 1px solid #2d5a2d; }
.ollama-status.fail { background: #2b0d0d; color: #ef9a9a; border: 1px solid #5a2d2d; }

/* ── 推荐说明 ── */
.rec-banner {
  background: #0a0e18;
  border: 1px solid #1a2030;
  border-radius: 6px;
  padding: 16px 18px;
  margin-bottom: 24px;
}
.rec-title {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: #42a5f5;
  margin-bottom: 12px;
}
.rec-grid { display: flex; flex-direction: column; gap: 8px; margin-bottom: 10px; }
.rec-item { display: flex; align-items: flex-start; gap: 10px; font-size: 12px; }
.rec-role {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #888;
  white-space: nowrap;
  min-width: 80px;
  padding-top: 1px;
}
.rec-tip { color: #555; line-height: 1.5; }
.rec-tip b { color: #aaa; }
.rec-note {
  font-size: 11px;
  color: #444;
  border-top: 1px solid #1a2030;
  padding-top: 10px;
  line-height: 1.6;
}

/* ── 角色卡片网格 ── */
.roles-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (max-width: 700px) { .roles-grid { grid-template-columns: 1fr; } }

.role-card {
  background: #050505;
  border: 1px solid #1a1a1a;
  border-radius: 6px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: border-color 0.2s;
}
.role-card:hover { border-color: #2a2a2a; }

.role-header { display: flex; align-items: center; gap: 8px; }
.role-icon { font-size: 16px; }
.role-name {
  font-size: 13px;
  font-weight: 600;
  color: #ccc;
}
.role-desc { font-size: 11px; color: #444; line-height: 1.5; }

.provider-tabs { display: flex; gap: 6px; }
.tab-btn {
  flex: 1;
  padding: 6px 0;
  border-radius: 4px;
  font-size: 11px;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid #222;
  background: #111;
  color: #555;
  transition: all 0.2s;
}
.tab-btn.active { background: #1a1a00; color: #FF4500; border-color: #3a2a00; }
.tab-btn:hover:not(.active) { border-color: #333; color: #888; }

.model-select-wrap { position: relative; }

.role-active-hint {
  font-size: 10px;
  font-family: 'JetBrains Mono', monospace;
  color: #333;
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hint-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}
.hint-dot.zenmux { background: #FF4500; }
.hint-dot.ollama  { background: #42a5f5; }

/* ── 旋转动画 ── */
.spinner {
  display: inline-block;
  animation: spin 1s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* ── 过渡 ── */
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* ── 响应式 ── */
@media (max-width: 600px) {
  .form-grid { grid-template-columns: 1fr; }
  .page-content { padding: 32px 16px 60px; }
  .action-row { flex-direction: column; }
}
</style>
