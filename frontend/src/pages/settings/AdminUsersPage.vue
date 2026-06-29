<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h3>用户管理</h3>
      <el-input v-model="keyword" placeholder="搜索用户" style="width:200px" clearable @change="load" :prefix-icon="Search" />
    </div>

    <el-card>
      <el-table :data="users" style="width:100%">
        <el-table-column label="昵称" min-width="100">
          <template #default="{ row }">{{ row.nickname || '-' }}</template>
        </el-table-column>
        <el-table-column label="邮箱/手机" min-width="150">
          <template #default="{ row }">{{ row.email || row.phone || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'warning'" size="small">
              {{ row.is_active ? '已激活' : '未激活' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="到期时间" width="170">
          <template #default="{ row }">{{ row.expires_at?.slice(0,10) || '永久' }}</template>
        </el-table-column>
        <el-table-column label="注册时间" width="170">
          <template #default="{ row }">{{ row.created_at?.slice(0,16)?.replace('T',' ') || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="260">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="row.is_active ? deactivate(row) : activate(row)">
              {{ row.is_active ? '禁用' : '激活' }}
            </el-button>
            <el-button link size="small" @click="showExpiry(row)">到期</el-button>
            <el-button link size="small" type="warning" @click="resetPwd(row)">重置密码</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div style="margin-top:16px;text-align:right">
        <el-pagination v-model:current-page="page" :page-size="20" :total="total"
          layout="prev, pager, next" @current-change="load" small />
      </div>
    </el-card>

    <el-dialog v-model="expiryVisible" title="设置到期时间" :width="isMobile ? '95%' : '400px'">
      <el-form label-width="80px">
        <el-form-item label="到期时间">
          <el-date-picker v-model="expiryDate" type="date" placeholder="留空表示永久" style="width:100%"
            value-format="YYYY-MM-DD" :editable="!isMobile" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="expiryVisible = false">取消</el-button>
        <el-button type="primary" @click="saveExpiry" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { adminApi } from '../../api'

const users = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')

const expiryVisible = ref(false)
const expiryDate = ref<string | null>(null)
const expiryUserId = ref(0)
const saving = ref(false)

const windowWidth = ref(window.innerWidth)
const isMobile = ref(false)

function checkMobile() {
  windowWidth.value = window.innerWidth
  isMobile.value = windowWidth.value < 768
}

async function load() {
  try {
    const res = await adminApi.listUsers({ page: page.value, size: 20, keyword: keyword.value })
    users.value = res.data.items
    total.value = res.data.total
  } catch {}
}

async function activate(u: any) {
  try {
    await adminApi.activate(u.id)
    ElMessage.success('已激活')
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  }
}

async function deactivate(u: any) {
  try {
    await adminApi.deactivate(u.id)
    ElMessage.success('已禁用')
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  }
}

function showExpiry(u: any) {
  expiryUserId.value = u.id
  expiryDate.value = u.expires_at?.slice(0, 10) || null
  expiryVisible.value = true
}

async function saveExpiry() {
  saving.value = true
  try {
    await adminApi.setExpiry(expiryUserId.value, expiryDate.value)
    ElMessage.success('到期时间已更新')
    expiryVisible.value = false
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  } finally { saving.value = false }
}

async function resetPwd(u: any) {
  try {
    await ElMessageBox.confirm(`确定重置 "${u.nickname || u.email || u.phone}" 的密码为 123456 吗？`, '提示', {
      type: 'warning',
      confirmButtonText: '确定',
      cancelButtonText: '取消',
    })
  } catch { return }
  try {
    await adminApi.resetPassword(u.id)
    ElMessage.success('密码已重置为 123456')
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  }
}

onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
  load()
})
</script>
