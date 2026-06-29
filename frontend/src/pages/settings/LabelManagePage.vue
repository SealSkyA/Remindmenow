<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h3>标签定义管理</h3>
      <el-button type="primary" @click="showCreate=true">新建标签</el-button>
    </div>
    <el-card>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <div v-for="l in labels" :key="l.id"
          style="display:flex;align-items:center;gap:8px;padding:6px 14px;border-radius:20px"
          :style="{background:l.color+'20',border:'1px solid '+l.color}">
          <span :style="{width:'8px',height:'8px',borderRadius:'50%',background:l.color}"></span>
          <span>{{ l.name }}</span>
          <el-button link type="primary" :icon="Edit" size="small" @click="editLabel(l)" />
          <el-button link type="danger" :icon="Delete" size="small" @click="delLabel(l)" />
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showCreate" :title="editingId?'编辑标签':'新建标签'" :width="dialogWidth">
      <el-form :model="form" ref="formRef" :rules="rules">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="标签名称" />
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
import { labelApi } from '../../api'

const labels = ref<any[]>([])
const showCreate = ref(false)
const saving = ref(false)
const editingId = ref(0)
const formRef = ref()
const form = ref({ name: '', color: '#1677ff' })
const rules = { name: [{ required: true, message: '请输入标签名称' }] }

async function load() {
  try { labels.value = (await labelApi.list()).data.items } catch {}
}

function editLabel(l: any) {
  editingId.value = l.id
  form.value = { name: l.name, color: l.color }
  showCreate.value = true
}

async function delLabel(l: any) {
  try {
    await ElMessageBox.confirm('确定删除该标签？', '确认', { type: 'warning' })
    await labelApi.delete(l.id)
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
      await labelApi.update(editingId.value, form.value)
    } else {
      await labelApi.create(form.value)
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
