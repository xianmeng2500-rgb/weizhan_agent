<template>
  <div class="login-page">
    <div class="login-left">
      <div class="brand">
        <h1>微站管理后台</h1>
        <p>一站式微站搭建与管理平台</p>
      </div>
    </div>
    <div class="login-right">
      <div class="login-card">
        <h2 class="login-title">欢迎登录</h2>
        <p class="login-subtitle">请输入您的账号信息</p>

        <el-tabs v-model="activeTab" class="login-tabs" stretch>
          <!-- 账号密码登录 -->
          <el-tab-pane label="账号密码" name="password">
            <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" @submit.prevent="handleLogin" size="large">
              <el-form-item prop="username">
                <el-input v-model="pwdForm.username" placeholder="请输入用户名" :prefix-icon="User" />
              </el-form-item>
              <el-form-item prop="password">
                <el-input v-model="pwdForm.password" type="password" placeholder="请输入密码" :prefix-icon="Lock" show-password @keyup.enter="handleLogin" />
              </el-form-item>
              <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="handleLogin">
                登 录
              </el-button>
            </el-form>

            <!-- 演示账号：方便客户直接复制登录体验 -->
            <div class="demo-box">
              <div class="demo-box__hd">
                <el-icon><UserFilled /></el-icon>
                <span>体验账号</span>
              </div>
              <div class="demo-box__row">
                <span class="demo-box__label">账号</span>
                <span class="demo-box__value">{{ demoAccount.username }}</span>
                <el-button link type="primary" size="small" @click="copyText(demoAccount.username)">复制</el-button>
              </div>
              <div class="demo-box__row">
                <span class="demo-box__label">密码</span>
                <span class="demo-box__value">{{ demoAccount.password }}</span>
                <el-button link type="primary" size="small" @click="copyText(demoAccount.password)">复制</el-button>
              </div>
              <el-button size="small" class="demo-box__fill" @click="fillDemo">一键填入并登录</el-button>
            </div>
          </el-tab-pane>

          <!-- 邮箱验证码登录 -->
          <el-tab-pane label="邮箱验证码" name="code">
            <el-form ref="codeFormRef" :model="codeForm" :rules="codeRules" @submit.prevent="handleLoginByCode" size="large">
              <el-form-item prop="email">
                <el-input v-model="codeForm.email" placeholder="请输入注册邮箱" :prefix-icon="Message" />
              </el-form-item>
              <el-form-item prop="code">
                <el-input v-model="codeForm.code" placeholder="请输入验证码" :prefix-icon="Key" @keyup.enter="handleLoginByCode">
                  <template #append>
                    <el-button :disabled="countdown > 0" :loading="sending" @click="sendCode('login')">
                      {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
                    </el-button>
                  </template>
                </el-input>
              </el-form-item>
              <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="handleLoginByCode">
                登 录
              </el-button>
            </el-form>
          </el-tab-pane>

          <!-- 邮箱注册 -->
          <el-tab-pane v-if="registerEnabled" label="注册账号" name="register">
            <el-form ref="regFormRef" :model="regForm" :rules="regRules" @submit.prevent="handleRegister" size="large" label-position="top" class="reg-form">
              <el-form-item prop="email" label="邮箱">
                <el-input v-model="regForm.email" placeholder="请输入邮箱" :prefix-icon="Message" />
              </el-form-item>
              <el-form-item prop="code" label="验证码">
                <el-input v-model="regForm.code" placeholder="请输入验证码" :prefix-icon="Key">
                  <template #append>
                    <el-button :disabled="countdown > 0" :loading="sending" @click="sendCode('register')">
                      {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
                    </el-button>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item prop="nickname" label="昵称（选填）">
                <el-input v-model="regForm.nickname" placeholder="不填默认使用邮箱前缀" />
              </el-form-item>
              <el-form-item prop="password" label="设置密码（选填）">
                <el-input v-model="regForm.password" type="password" placeholder="设置后也可用账号密码登录" show-password />
              </el-form-item>
              <el-form-item prop="recommend_code" label="推广码（选填）">
                <el-input v-model="regForm.recommend_code" placeholder="如有推荐人可填写" />
              </el-form-item>
              <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="handleRegister">
                注册并登录
              </el-button>
            </el-form>
          </el-tab-pane>
        </el-tabs>

        <div class="login-tip">
          <el-icon><InfoFilled /></el-icon>
          <span>如需帮助请联系:18391087372</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, InfoFilled, UserFilled, Message, Key } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { FormInstance } from 'element-plus'
import { useAuthStore } from '@/store/auth'
import api from '@/api'

const router = useRouter()
const auth = useAuthStore()

const activeTab = ref('password')
const loading = ref(false)
const sending = ref(false)
const countdown = ref(0)
const registerEnabled = ref(true)
let countdownTimer: number | undefined

const pwdFormRef = ref<FormInstance>()
const codeFormRef = ref<FormInstance>()
const regFormRef = ref<FormInstance>()

const pwdForm = reactive({ username: '', password: '' })
const codeForm = reactive({ email: '', code: '' })
const regForm = reactive({ email: '', code: '', nickname: '', password: '', recommend_code: '' })

const emailRule = [
  { required: true, message: '请输入邮箱', trigger: 'blur' },
  { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
]
const codeRule = [
  { required: true, message: '请输入验证码', trigger: 'blur' },
  { pattern: /^\d{4,10}$/, message: '验证码为 4-10 位数字', trigger: 'blur' },
]

const pwdRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}
const codeRules = { email: emailRule, code: codeRule }
const regRules = {
  email: emailRule,
  code: codeRule,
  password: [{ pattern: /^$|^\S{6,64}$/, message: '密码至少 6 位', trigger: 'blur' }],
}

/** 演示账号（与 backend/seed_demo.py 保持一致） */
const demoAccount = { username: 'demo_admin', password: 'Demo@123456' }

/** 复制文本：优先 Clipboard API，非 HTTPS 环境降级到 execCommand */
async function copyText(text: string) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
    } else {
      const ta = document.createElement('textarea')
      ta.value = text
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      document.body.removeChild(ta)
    }
    ElMessage.success('已复制')
  } catch {
    ElMessage.error('复制失败，请手动选中复制')
  }
}

function fillDemo() {
  pwdForm.username = demoAccount.username
  pwdForm.password = demoAccount.password
  handleLogin()
}

function showError(e: any, fallback: string) {
  const detail = e?.response?.data?.detail
  ElMessage.error({ message: detail || fallback, zIndex: 3000 })
}

async function afterLogin(res: any, message = '登录成功') {
  auth.setAuth(res.access_token, res.nickname, res.role)
  await auth.fetchMe()
  ElMessage.success(message)
  router.push('/dashboard')
}

/** 发送邮箱验证码；调试模式下后端会回传验证码并自动填入 */
async function sendCode(purpose: 'login' | 'register') {
  const email = (purpose === 'login' ? codeForm.email : regForm.email).trim()
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
    ElMessage.warning('请先输入正确的邮箱地址')
    return
  }
  sending.value = true
  try {
    const res: any = await api.post('/auth/send-code', { email, purpose }, { skipErrorToast: true } as any)
    ElMessage.success(res.message || '验证码已发送')
    if (res.debug_code) {
      if (purpose === 'login') codeForm.code = res.debug_code
      else regForm.code = res.debug_code
      ElMessage.info(`调试模式验证码：${res.debug_code}`)
    }
    startCountdown(Math.min(Number(res.expires_in) || 60, 60))
  } catch (e: any) {
    showError(e, '验证码发送失败')
  } finally {
    sending.value = false
  }
}

function startCountdown(seconds: number) {
  if (countdownTimer) window.clearInterval(countdownTimer)
  countdown.value = seconds
  countdownTimer = window.setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0 && countdownTimer) {
      window.clearInterval(countdownTimer)
      countdownTimer = undefined
    }
  }, 1000)
}

async function handleLogin() {
  const valid = await pwdFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    // skipErrorToast: 登录失败的提示由本页显式处理（避免依赖全局拦截器）
    const res: any = await api.post('/auth/login', pwdForm, { skipErrorToast: true } as any)
    await afterLogin(res)
  } catch (e: any) {
    showError(e, '登录失败，请检查账号密码')
  } finally {
    loading.value = false
  }
}

async function handleLoginByCode() {
  const valid = await codeFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const res: any = await api.post('/auth/login-by-code', codeForm, { skipErrorToast: true } as any)
    await afterLogin(res)
  } catch (e: any) {
    showError(e, '登录失败，请检查邮箱与验证码')
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  const valid = await regFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const payload: any = {
      email: regForm.email.trim(),
      code: regForm.code,
      nickname: regForm.nickname || undefined,
      password: regForm.password || undefined,
      recommend_code: regForm.recommend_code || undefined,
    }
    const res: any = await api.post('/auth/register', payload, { skipErrorToast: true } as any)
    await afterLogin(res, '注册成功，已自动登录')
  } catch (e: any) {
    showError(e, '注册失败，请检查邮箱与验证码')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    const res: any = await api.get('/auth/registration-status', { skipErrorToast: true } as any)
    // 仅当后端明确关闭自助注册时隐藏；接口异常 / 未部署(404) 时保持显示
    registerEnabled.value = res?.enabled !== false
  } catch {
    // 后端未重启或新接口 404 时，不要吞掉注册入口
    registerEnabled.value = true
  }
})

onUnmounted(() => {
  if (countdownTimer) window.clearInterval(countdownTimer)
})
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
}

/* 左侧品牌区 */
.login-left {
  flex: 1;
  background: linear-gradient(135deg, #1890ff 0%, #001529 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}
.login-left::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.08) 1px, transparent 1px);
  background-size: 30px 30px;
}
.brand {
  text-align: center;
  color: #fff;
  z-index: 1;
  padding: 40px;
}
.brand h1 {
  font-size: 32px;
  font-weight: 700;
  margin-bottom: 12px;
  letter-spacing: 2px;
}
.brand p {
  font-size: 16px;
  opacity: 0.8;
  letter-spacing: 1px;
}

/* 右侧表单区 */
.login-right {
  width: 480px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  /* 注册表单较长时允许滚动，避免内容被居中裁剪 */
  overflow-y: auto;
  padding: 24px 0;
}
.login-card {
  width: 360px;
  padding: 20px;
  flex-shrink: 0;
  margin: auto 0;
}
.login-title {
  font-size: 26px;
  font-weight: 700;
  color: #1a1a2e;
  margin-bottom: 8px;
}
.login-subtitle {
  font-size: 14px;
  color: #909399;
  margin-bottom: 20px;
}
.login-tabs :deep(.el-tabs__header) {
  margin-bottom: 20px;
}
.login-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  letter-spacing: 4px;
  margin-top: 8px;
}
.reg-form :deep(.el-form-item__label) {
  padding-bottom: 2px;
}
.login-tip {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #c0c4cc;
  font-size: 12px;
  justify-content: center;
}

/* 演示账号 */
.demo-box {
  margin-top: 18px;
  padding: 12px 14px;
  border: 1px dashed #d0d7de;
  border-radius: 8px;
  background: #fafcff;
}
.demo-box__hd {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #409eff;
  margin-bottom: 8px;
}
.demo-box__row {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 28px;
  font-size: 13px;
}
.demo-box__label {
  width: 32px;
  color: #909399;
  flex-shrink: 0;
}
.demo-box__value {
  flex: 1;
  color: #303133;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  user-select: all;
}
.demo-box__fill {
  width: 100%;
  margin-top: 10px;
}

/* 响应式 */
@media (max-width: 768px) {
  .login-left {
    display: none;
  }
  .login-right {
    width: 100%;
  }
}
</style>
