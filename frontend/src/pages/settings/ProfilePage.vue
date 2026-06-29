<template>
  <div class="profile-page">
    <div class="profile-container">
      <!-- 用户头像区 -->
      <div class="profile-header">
        <div class="avatar-circle">{{ (user?.nickname || user?.username || 'U')[0].toUpperCase() }}</div>
        <div class="profile-name">{{ user?.nickname || user?.username || '-' }}</div>
        <div class="profile-role">{{ user?.role === 'admin' ? '管理员' : '用户' }}</div>
      </div>

      <!-- 个人信息 -->
      <div class="info-card">
        <div class="card-label">个人信息</div>
        <el-form :model="form" label-width="70px" class="profile-form">
          <el-form-item label="昵称">
            <el-input v-model="form.nickname" placeholder="请输入昵称" />
          </el-form-item>
          <div class="info-row">
            <span class="info-label">邮箱</span>
            <span class="info-value">{{ user?.email || '未设置' }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">手机</span>
            <span class="info-value">{{ user?.phone || '未设置' }}</span>
          </div>
          <el-button type="primary" @click="save" :loading="saving" style="width:100%;margin-top:4px">
            保存修改
          </el-button>
        </el-form>
      </div>

      <!-- 功能入口 -->
      <div class="info-card">
        <div class="card-label">功能设置</div>
        <div class="menu-item" @click="$router.push('/settings/channels')">
          <span>通知通道</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
        <div class="menu-item" @click="$router.push('/settings/statuses')">
          <span>状态定义</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
        <div class="menu-item" @click="$router.push('/settings/labels')">
          <span>标签定义</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
        <div class="menu-item" @click="$router.push('/settings/dnd')">
          <span>勿扰模式</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
        <div class="menu-item" @click="$router.push('/trash')">
          <span>删除记录</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
      </div>

      <!-- 修改密码 -->
      <div class="info-card">
        <div class="card-label">修改密码</div>
        <el-form :model="pwdForm" ref="pwdRef" :rules="pwdRules" label-width="85px" class="profile-form">
          <el-form-item label="原密码" prop="old_password">
            <el-input v-model="pwdForm.old_password" type="password" show-password placeholder="输入原密码" />
          </el-form-item>
          <el-form-item label="新密码" prop="new_password">
            <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="至少6位" />
          </el-form-item>
          <el-form-item label="确认密码" prop="confirm">
            <el-input v-model="pwdForm.confirm" type="password" show-password placeholder="再次输入" />
          </el-form-item>
          <el-button type="primary" @click="changePwd" :loading="changing" style="width:100%;margin-top:4px">
            修改密码
          </el-button>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowRight } from '@element-plus/icons-vue'
import { useAuthStore } from '../../stores/auth'
import { userApi } from '../../api'

const auth = useAuthStore()
const user = ref<any>(null)
const saving = ref(false)
const changing = ref(false)
const form = ref({ nickname: '' })
const pwdForm = ref({ old_password: '', new_password: '', confirm: '' })
const pwdRef = ref()
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码' }],
  new_password: [{ required: true, min: 6, message: '密码至少6位' }],
  confirm: [{ required: true, validator: (_: any, v: string, cb: any) => v === pwdForm.value.new_password ? cb() : cb(new Error('两次密码不一致')) }],
}

onMounted(async () => { await auth.fetchUser(); user.value = auth.user; form.value.nickname = user.value?.nickname || '' })
async function save() { saving.value = true; try { await userApi.updateMe({ nickname: form.value.nickname }); ElMessage.success('已保存'); auth.fetchUser() } catch {} finally { saving.value = false } }
async function changePwd() { const v = await pwdRef.value.validate().catch(() => false); if (!v) return; changing.value = true; try { await userApi.changePassword({ old_password: pwdForm.value.old_password, new_password: pwdForm.value.new_password }); ElMessage.success('密码已修改'); pwdForm.value = { old_password: '', new_password: '', confirm: '' } } catch (e: any) { ElMessage.error(e.response?.data?.detail?.message || '修改失败') } finally { changing.value = false } }
</script>

<style scoped>
.profile-page { padding-bottom: 16px; }
.profile-container { max-width: 520px; margin: 0 auto; }

.profile-header {
  text-align: center;
  padding: 16px 0 12px;
}
.avatar-circle {
  width: 56px; height: 56px; border-radius: 50%;
  background: linear-gradient(135deg, #1677ff, #69b1ff);
  color: #fff; font-size: 22px; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
  margin: 0 auto 8px;
  box-shadow: 0 3px 10px rgba(22,119,255,.25);
}
.profile-name {
  font-size: 17px; font-weight: 600; color: #303133;
}
.profile-role {
  font-size: 12px; color: #909399; margin-top: 2px;
  background: #f0f5ff; display: inline-block;
  padding: 1px 10px; border-radius: 10px;
}

.info-card {
  background: #fff;
  border-radius: 14px;
  padding: 14px 18px;
  box-shadow: 0 2px 12px rgba(0,0,0,.04);
  margin-bottom: 14px;
}
.card-label {
  font-size: 12px; font-weight: 600; color: #a0a4ab;
  margin-bottom: 10px; letter-spacing: .5px;
}

.profile-form :deep(.el-form-item) { margin-bottom: 12px; }
.profile-form :deep(.el-form-item__label) { font-size: 13px; color: #606266; text-align: left; justify-content: flex-start; }

.info-row {
  display: flex; align-items: center; gap: 10px;
  padding: 6px 0; margin-bottom: 8px;
}
.info-label {
  font-size: 13px; color: #606266; width: 70px; flex-shrink: 0;
}
.info-value {
  font-size: 14px; color: #303133;
}

.menu-item {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 4px; cursor: pointer; font-size: 14px; color: #303133;
  border-top: 1px solid #f8f8f8;
  transition: background .12s;
}
.menu-item:first-child { border-top: none; }
.menu-item:hover { background: #fafbfc; margin: 0 -4px; padding-left: 8px; padding-right: 8px; border-radius: 8px; }
.menu-item:active { background: #f0f5ff; }

@media (max-width: 767px) {
  .profile-page { padding: 0 4px 16px; }
  .profile-container { max-width: none; }
  .info-card { border-radius: 12px; padding: 12px 14px; margin-bottom: 10px; }
}
</style>
