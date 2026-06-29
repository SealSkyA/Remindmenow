<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h3>状态定义管理</h3>
      <el-button type="primary" @click="showCreate=true">新建状态</el-button>
    </div>
    <el-card>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <div v-for="s in statuses" :key="s.id"
          style="display:flex;align-items:center;gap:8px;padding:8px 16px;background:#fafafa;border-radius:8px">
          <span :style="{width:'12px',height:'12px',borderRadius:'50%',background:s.color}"></span>
          <span>{{ s.name }}</span>
          <el-tag v-if="s.is_preset" size="small" type="info">预设</el-tag>
          <template v-if="!s.is_preset">
            <el-button link type="primary" :icon="Edit" size="small" @click="editStatus(s)" />
            <el-button link type="danger" :icon="Delete" size="small" @click="delStatus(s)" />
          </template>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showCreate" :title="editingId?'编辑状态':'新建状态'" :width="dialogWidth">
      <el-form :model="form" ref="formRef" :rules="rules">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="状态名称" />
        </el-form-item>
        <el-form-item label="颜色">
          <el-color-picker v-model="form.color" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate=false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">
          {{ editingId ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Edit, Delete } from '@element-plus/icons-vue'
import { statusApi } from '../../api'

const statuses = ref<any[]>([])
const showCreate = ref(false)
const saving = ref(false)
const editingId = ref(0)
const formRef = ref()
const form = ref({ name: '', color: '#1677ff' })
const rules = { name: [{ required: true, message: '请输入状态名称' }] }

async function load() {
  try { statuses.value = (await statusApi.list()).data.items } catch {}
}

function editStatus(s: any) {
  editingId.value = s.id
  form.value = { name: s.name, color: s.color }
  showCreate.value = true
}

async function delStatus(s: any) {
  try {
    await ElMessageBox.confirm('删除后相关备忘将自动转为"待办"状态，确定删除？', '确认', { type: 'warning' })
    await statusApi.delete(s.id)
    ElMessage.success('已删除')
    load()
  } catch {}
}

async function handleSave() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    if (editingId.value) {
      await statusApi.update(editingId.value, form.value)
    } else {
      await statusApi.create(form.value)
    }
    ElMessage.success(editingId.value ? '更新成功' : '创建成功')
    showCreate.value = false
    editingId.value = 0
    form.value = { name: '', color: '#1677ff' }
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '操作失败')
  } finally { saving.value = false }
}

onMounted(load)
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

const windowWidth = ref(window.innerWidth)
function onResize() { windowWidth.value = window.innerWidth }
const dialogWidth = computed(() => windowWidth.value < 768 ? '95%' : '400px')
</script>

<style scoped>
</style>
