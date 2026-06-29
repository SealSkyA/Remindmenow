<template>
  <div class="auth-page">
    <div class="auth-bg"></div>
    <div class="auth-container">
      <div class="auth-brand">
        <div class="brand-icon">
          <svg viewBox="0 0 64 64" width="48" height="48">
            <circle cx="32" cy="32" r="28" fill="none" stroke="#fff" stroke-width="3"/>
            <line x1="32" y1="32" x2="32" y2="16" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
            <line x1="32" y1="32" x2="42" y2="32" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
            <circle cx="32" cy="32" r="3" fill="#fff"/>
          </svg>
        </div>
        <h1 class="brand-title">即刻提醒</h1>
        <p class="brand-slogan">时效助手，你的时间智能管家</p>
      </div>

      <div class="auth-card">
        <div class="auth-tabs">
          <span :class="{ active: !isRegister }" @click="isRegister = false">登录</span>
          <span :class="{ active: isRegister }" @click="isRegister = true">注册</span>
        </div>

        <template v-if="!isRegister">
          <el-form ref="loginRef" :model="loginForm" :rules="loginRules" @submit.prevent="handleLogin">
            <el-form-item prop="account">
              <el-input v-model="loginForm.account" placeholder="手机号 / 邮箱" size="large" :prefix-icon="User" clearable />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="loginForm.password" type="password" placeholder="密码" size="large" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item class="remember-row">
              <el-checkbox v-model="rememberPwd">记住密码</el-checkbox>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" native-type="submit" :loading="loading" size="large" class="submit-btn">登 录</el-button>
            </el-form-item>
          </el-form>
        </template>

        <template v-else>
          <el-form :model="regForm" :rules="regRules" ref="regRef" @submit.prevent="handleRegister">
            <el-form-item prop="account">
              <el-input v-model="regForm.account" placeholder="手机号 / 邮箱" size="large" :prefix-icon="User" clearable />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="regForm.password" type="password" placeholder="密码（至少6位）" size="large" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item prop="confirmPassword">
              <el-input v-model="regForm.confirmPassword" type="password" placeholder="确认密码" size="large" :prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" native-type="submit" :loading="loading" size="large" class="submit-btn">注 册</el-button>
            </el-form-item>
          </el-form>
        </template>
      </div>
    </div>

    <el-dialog v-model="forceChangeVisible" title="修改默认密码" :width="isMobile ? '95%' : '420px'"
      :close-on-click-modal="false" :close-on-press-escape="false" :show-close="false">
      <p style="color:#909399;margin:0 0 16px">您的密码为系统默认密码，为保障账号安全，请设置新密码后继续使用。</p>
      <el-form :model="newPwdForm" :rules="newPwdRules" ref="newPwdRef" @submit.prevent="handleForceChange">
        <el-form-item prop="password">
          <el-input v-model="newPwdForm.password" type="password" placeholder="新密码（至少6位）" size="large" :prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item prop="confirmPassword">
          <el-input v-model="newPwdForm.confirmPassword" type="password" placeholder="确认新密码" size="large" :prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="changingPwd" size="large" style="width:100%">修改密码</el-button>
        </el-form-item>
      </el-form>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { userApi } from '../api'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const isRegister = ref(false)

const windowWidth = ref(window.innerWidth)
const isMobile = ref(false)

function checkMobile() {
  windowWidth.value = window.innerWidth
  isMobile.value = windowWidth.value < 768
}

const loginForm = ref({ account: '', password: '' })
const rememberPwd = ref(false)
const loginRef = ref()
const loginRules = {
  account: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const regForm = ref({ account: '', password: '', confirmPassword: '' })
const regRef = ref()

const isEmail = (v: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)
const isPhone = (v: string) => /^1[3-9]\d{9}$/.test(v)

const regRules = {
  account: [
    { required: true, message: '请输入手机号或邮箱', trigger: 'blur' },
    { validator: (_: any, v: string, cb: any) => isEmail(v) || isPhone(v) ? cb() : cb(new Error('账号格式不正确')), trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: (_: any, v: string, cb: any) => v === regForm.value.password ? cb() : cb(new Error('两次密码不一致')), trigger: 'blur' },
  ],
}

const forceChangeVisible = ref(false)
const newPwdForm = ref({ password: '', confirmPassword: '' })
const newPwdRef = ref()
const changingPwd = ref(false)
const newPwdRules = {
  password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: (_: any, v: string, cb: any) => v === newPwdForm.value.password ? cb() : cb(new Error('两次密码不一致')), trigger: 'blur' },
  ],
}

async function handleLogin() {
  const valid = await loginRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const forceChange = await auth.login(loginForm.value.account, loginForm.value.password)
    if (forceChange) {
      forceChangeVisible.value = true
      newPwdForm.value = { password: '', confirmPassword: '' }
    } else {
      if (rememberPwd.value) {
        saveCredentials(loginForm.value.account, loginForm.value.password)
      } else {
        removeCredentials()
      }
      ElMessage.success('登录成功')
      router.push('/')
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '登录失败')
  } finally {
    loading.value = false
  }
}

const CRED_KEY = 'jktx_cred'

function saveCredentials(account: string, password: string) {
  const payload = btoa(encodeURIComponent(JSON.stringify({ a: account, p: password })))
  localStorage.setItem(CRED_KEY, payload)
}

function removeCredentials() {
  localStorage.removeItem(CRED_KEY)
}

function loadCredentials() {
  const raw = localStorage.getItem(CRED_KEY)
  if (!raw) return
  try {
    const data = JSON.parse(decodeURIComponent(atob(raw)))
    if (data.a && data.p) {
      loginForm.value.account = data.a
      loginForm.value.password = data.p
      rememberPwd.value = true
    }
  } catch {}
}

async function handleForceChange() {
  const valid = await newPwdRef.value.validate().catch(() => false)
  if (!valid) return
  changingPwd.value = true
  try {
    await userApi.forceChangePassword({ new_password: newPwdForm.value.password })
    ElMessage.success('密码修改成功')
    forceChangeVisible.value = false
    router.push('/')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  } finally {
    changingPwd.value = false
  }
}

async function handleRegister() {
  const valid = await regRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const payload: any = { password: regForm.value.password }
    if (isEmail(regForm.value.account)) payload.email = regForm.value.account
    else payload.phone = regForm.value.account
    await auth.register(payload)
    ElMessage.success('注册成功')
    router.push('/')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '注册失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
  loadCredentials()
})
onUnmounted(() => window.removeEventListener('resize', checkMobile))
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #f0f5ff;
  position: relative;
  overflow: hidden;
  padding: 16px;
  box-sizing: border-box;
}

.auth-bg {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(64, 158, 255, 0.12) 0%, transparent 60%),
    radial-gradient(ellipse 60% 80% at 80% 90%, rgba(64, 158, 255, 0.10) 0%, transparent 60%),
    radial-gradient(ellipse 50% 50% at 50% 50%, rgba(103, 126, 234, 0.06) 0%, transparent 70%);
}

.auth-container {
  position: relative;
  width: 100%;
  max-width: 400px;
  z-index: 1;
}

.auth-brand {
  text-align: center;
  margin-bottom: 28px;
}

.brand-icon {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, #409eff, #6366f1);
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  box-shadow: 0 8px 24px rgba(64, 158, 255, 0.25);
}

.brand-title {
  font-size: 26px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 6px;
  letter-spacing: 2px;
}

.brand-slogan {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.auth-card {
  background: #fff;
  border-radius: 16px;
  padding: 28px 28px 24px;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.06), 0 1px 3px rgba(0, 0, 0, 0.04);
}

.auth-tabs {
  display: flex;
  margin-bottom: 24px;
  border-radius: 10px;
  background: #f5f7fa;
  padding: 3px;
}

.auth-tabs span {
  flex: 1;
  text-align: center;
  padding: 9px 0;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 500;
  color: #909399;
  cursor: pointer;
  transition: all 0.25s;
}

.auth-tabs span.active {
  background: #fff;
  color: #409eff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  letter-spacing: 4px;
  border-radius: 10px;
}

.auth-links {
  text-align: center;
  margin-top: -8px;
}

.remember-row {
  margin-bottom: 8px;
}

.remember-row :deep(.el-form-item__content) {
  justify-content: flex-start;
}

@media (max-width: 767px) {
  .auth-brand { margin-bottom: 20px; }
  .brand-icon { width: 52px; height: 52px; border-radius: 14px; }
  .brand-title { font-size: 22px; }
  .auth-card { padding: 22px 20px 20px; border-radius: 14px; }
  .submit-btn { height: 42px; font-size: 15px; }
}
</style>
