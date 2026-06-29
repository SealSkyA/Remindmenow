<template>
  <div>
    <h3 style="margin-bottom:16px">回收站</h3>
    <el-alert title="备忘删除后保留30天，过期自动清除" type="info" :closable="false" style="margin-bottom:16px" />
    <el-card>
      <div v-if="loading" style="text-align:center;padding:40px"><el-icon class="is-loading"><Loading /></el-icon></div>
      <el-empty v-else-if="memos.length===0" description="回收站为空" />
      <div v-else class="table-wrap">
        <el-table :data="memos" style="width:100%">
          <el-table-column prop="title" label="标题" min-width="120" show-overflow-tooltip />
          <el-table-column label="内容" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">{{ row.content || '-' }}</template>
          </el-table-column>
          <el-table-column label="删除时间" width="180">
            <template #default="{ row }">{{ row.deleted_at?.slice(0,16)?.replace('T',' ') || '-' }}</template>
          </el-table-column>
          <el-table-column label="操作">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="restoreMemo(row)">恢复</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { memoApi } from '../api'

const loading = ref(true)
const memos = ref<any[]>([])

async function load() {
  loading.value = true
  try {
    const res = await memoApi.list({ trashed: true })
    memos.value = res.data.items
  } catch {} finally { loading.value = false }
}

async function restoreMemo(memo: any) {
  try {
    await memoApi.restore(memo.id)
    ElMessage.success('备忘已恢复')
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '恢复失败')
  }
}

onMounted(load)
</script>

<style scoped>
.table-wrap { overflow-x: auto; }
</style>
