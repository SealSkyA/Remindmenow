<template>
  <div>
    <h3 style="margin-bottom:16px">免打扰设置</h3>
    <el-card class="dnd-card">
      <el-form :model="form">
        <el-form-item label="免打扰">
          <el-switch v-model="form.is_enabled" />
        </el-form-item>
        <el-form-item label="开始时间" v-if="form.is_enabled">
          <el-time-picker v-model="startTime" format="HH:mm" value-format="HH:mm" placeholder="开始时间" />
        </el-form-item>
        <el-form-item label="结束时间" v-if="form.is_enabled">
          <el-time-picker v-model="endTime" format="HH:mm" value-format="HH:mm" placeholder="结束时间" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="save" :loading="saving">保存设置</el-button>
        </el-form-item>
      </el-form>
      <el-alert title="在免打扰时段内，系统不会发送任何提醒通知" type="info" :closable="false" style="margin-top:12px" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { userApi } from '../../api'

const saving = ref(false)
const form = ref({ is_enabled: false, start_time: '', end_time: '' })
const startTime = ref('')
const endTime = ref('')

onMounted(async () => {
  try {
    const res = await userApi.getDnd()
    form.value = res.data
    startTime.value = res.data.start_time || ''
    endTime.value = res.data.end_time || ''
  } catch {}
})

async function save() {
  saving.value = true
  try {
    await userApi.setDnd({
      is_enabled: form.value.is_enabled,
      start_time: startTime.value || undefined,
      end_time: endTime.value || undefined,
    })
    ElMessage.success('设置已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '保存失败')
  } finally { saving.value = false }
}
</script>

<style scoped>
.dnd-card { max-width: 500px; }
@media (max-width: 767px) { .dnd-card { max-width: none; } }
</style>
