<template>
  <div>
    <el-page-header @back="$router.push('/')" title="返回">
      <template #content>
        <span v-if="memo" class="page-title">{{ memo.title }}</span>
      </template>
    </el-page-header>

    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading" :size="32"><Loading /></el-icon>
    </div>

    <template v-else-if="memo">
      <!-- 查看模式 -->
      <template v-if="!editing">
        <div class="detail-card view-mode">
          <div class="detail-header">
            <div class="detail-title-row">
              <h2 class="detail-title">{{ memo.title }}</h2>
              <el-tag v-if="memo.status" :color="memo.status.color" effect="dark" size="small">{{ memo.status.name }}</el-tag>
            </div>
            <div class="detail-actions">
              <el-button type="primary" :icon="Edit" size="small" @click="startEdit">编辑</el-button>
              <el-button type="danger" :icon="Delete" size="small" @click="handleDelete">删除</el-button>
            </div>
          </div>

          <div class="detail-grid" :class="{ 'detail-grid-mobile': isMobile }">
            <div class="detail-item">
              <span class="detail-label">开始时间</span>
              <span class="detail-value">{{ memo.start_time?.slice(0,16)?.replace('T',' ') || '-' }}</span>
            </div>
            <div v-if="startYiJi" class="detail-item detail-full">
              <div class="detail-yiji">
                <div v-if="startYiJi.yi.length" class="yiji-row">
                  <span class="yiji-label yi">宜</span>
                  <span>{{ startYiJi.yi.join(' ') }}</span>
                </div>
                <div v-if="startYiJi.ji.length" class="yiji-row">
                  <span class="yiji-label ji">忌</span>
                  <span>{{ startYiJi.ji.join(' ') }}</span>
                </div>
              </div>
            </div>
            <div class="detail-item">
              <span class="detail-label">结束时间</span>
              <span class="detail-value" :style="{ color: isOverdue(memo.due_date) ? '#f56c6c' : '' }">{{ memo.due_date?.slice(0,16)?.replace('T',' ') || '-' }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">创建时间</span>
              <span class="detail-value">{{ memo.created_at?.slice(0,16)?.replace('T',' ') || '-' }}</span>
            </div>
            <div class="detail-item detail-full">
              <span class="detail-label">提醒时间</span>
              <span v-if="!memo.reminders?.length" class="detail-empty">未设置提醒</span>
              <div v-else class="tag-group">
                <el-tag v-for="r in memo.reminders" :key="r.id" size="small" :type="r.is_enabled ? '' : 'info'">
                  {{ r.remind_at?.slice(0,16)?.replace('T',' ') }}
                  <span v-if="!r.is_enabled">(已禁用)</span>
                </el-tag>
              </div>
            </div>
            <div class="detail-item detail-full">
              <span class="detail-label">通知通道</span>
              <span v-if="!memo.channels?.length" class="detail-empty">未设置</span>
              <div v-else class="tag-group">
                <el-tag v-for="c in memo.channels" :key="c.id" size="small">{{ channelLabel(c.type) }}</el-tag>
              </div>
            </div>
            <div class="detail-item detail-full">
              <span class="detail-label">标签</span>
              <span v-if="!memo.labels?.length" class="detail-empty">未设置</span>
              <div v-else class="tag-group">
                <el-tag v-for="l in memo.labels" :key="l.id" size="small" effect="dark" :color="l.color">{{ l.name }}</el-tag>
              </div>
            </div>
            <div class="detail-item detail-full">
              <span class="detail-label">内容</span>
              <div class="detail-content">{{ memo.content || '暂无内容' }}</div>
            </div>
          </div>
        </div>

        <!-- 备注 -->
        <div class="detail-card comment-section">
          <h3 class="section-title">备注</h3>
          <div v-if="!memo.comments?.length" class="section-empty">暂无备注</div>
          <div v-for="c in memo.comments" :key="c.id" class="comment-item">
            <div class="comment-text">{{ c.content }}</div>
            <div class="comment-time">{{ c.created_at?.slice(0,16)?.replace('T',' ') }}</div>
          </div>
          <div class="comment-input">
            <el-input v-model="newComment" placeholder="添加备注..." @keyup.enter="addComment" />
            <el-button type="primary" @click="addComment" :disabled="!newComment.trim()" size="small">添加</el-button>
          </div>
        </div>
      </template>

      <!-- 编辑模式 -->
      <div v-else class="detail-card edit-mode">
        <div class="edit-header">
          <span class="edit-title">编辑备忘</span>
          <el-button @click="cancelEdit" size="small">取消</el-button>
        </div>
        <el-form :model="editForm" label-width="80px" :label-width-mobile="60">
          <el-form-item label="标题">
            <el-input v-model="editForm.title" />
          </el-form-item>
          <el-form-item label="内容">
            <el-input v-model="editForm.content" type="textarea" :rows="isMobile ? 4 : 5" />
          </el-form-item>
          <el-form-item label="开始时间">
            <el-date-picker v-model="editForm.start_time" type="datetime" placeholder="选择开始时间" style="width:100%" :editable="!isMobile" :teleported="!isMobile" @change="onStartTimeChange" />
          </el-form-item>
          <el-form-item label="持续时长">
            <el-input-number v-model="editForm.duration" :min="0.5" :step="0.5" :precision="1" style="width:100%" @change="onDurationChange">
              <template #suffix>小时</template>
            </el-input-number>
          </el-form-item>
          <el-form-item label="结束时间">
            <el-input :model-value="editForm.due_date ? formatDisplayTime(editForm.due_date) : '自动计算'" disabled placeholder="自动计算" style="width:100%" />
          </el-form-item>
          <el-form-item label="状态">
            <el-select v-model="editForm.status_id" style="width:100%">
              <el-option v-for="s in statuses" :key="s.id" :label="s.name" :value="s.id">
                <span :style="{display:'inline-block',width:'12px',height:'12px',borderRadius:'50%',background:s.color,marginRight:'8px',verticalAlign:'middle'}"></span>
                {{ s.name }}
              </el-option>
            </el-select>
          </el-form-item>
          <el-form-item label="提醒时间">
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">
              <el-tag v-for="(t, i) in editForm.reminder_times" :key="i" closable @close="editForm.reminder_times.splice(i,1)">
                {{ formatDisplayTime(t) }}
              </el-tag>
            </div>
            <el-date-picker v-model="reminderInput" type="datetime" placeholder="添加提醒" @change="addReminder" :editable="!isMobile" :teleported="!isMobile" />
          </el-form-item>
          <el-form-item label="通知通道">
            <el-checkbox-group v-model="editForm.channel_ids">
              <el-checkbox v-for="c in channels" :key="c.id" :label="c.id" :value="c.id">
                {{ channelLabel(c.type) }}
              </el-checkbox>
            </el-checkbox-group>
          </el-form-item>
          <el-form-item label="标签">
            <el-select v-model="editForm.label_ids" multiple placeholder="选择标签" style="width:100%">
              <el-option v-for="l in labels" :key="l.id" :label="l.name" :value="l.id" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleSave" :loading="saving">保存修改</el-button>
            <el-button @click="cancelEdit">取消</el-button>
          </el-form-item>
        </el-form>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, Edit, Delete } from '@element-plus/icons-vue'
import { memoApi, statusApi, channelApi, labelApi } from '../api'
import { Solar, Lunar } from 'lunar-typescript'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const saving = ref(false)
const editing = ref(false)
const memo = ref<any>(null)
const editForm = ref<any>({})
const reminderInput = ref(null as any)
const newComment = ref('')
const statuses = ref<any[]>([])
const channels = ref<any[]>([])
const labels = ref<any[]>([])

const windowWidth = ref(window.innerWidth)
const isMobile = computed(() => windowWidth.value < 768)

const startYiJi = computed(() => {
  if (!memo.value?.start_time) return null
  const dt = memo.value.start_time
  const d = new Date(typeof dt === 'string' ? dt : String(dt))
  const solar = Solar.fromYmd(d.getFullYear(), d.getMonth() + 1, d.getDate())
  const lunar = solar.getLunar()
  return {
    yi: lunar.getDayYi() || [],
    ji: lunar.getDayJi() || [],
  }
})

function onResize() { windowWidth.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

function toLocalISOString(d: Date | null | string): string | null {
  if (!d) return null
  if (typeof d === 'string') return d
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function formatDisplayTime(val: any): string {
  if (!val) return ''
  const s = typeof val === 'string' ? val : String(val)
  return s.slice(0, 16)?.replace('T', ' ') || s
}

async function load() {
  loading.value = true
  try {
    const [memoRes, statusRes, chanRes, labelRes] = await Promise.all([
      memoApi.get(Number(route.params.id)),
      statusApi.list(),
      channelApi.list(),
      labelApi.list(),
    ])
    memo.value = memoRes.data
    statuses.value = statusRes.data.items
    channels.value = chanRes.data.items
    labels.value = labelRes.data.items
  } catch {} finally { loading.value = false }
}

function channelLabel(type: string) {
  const map: Record<string, string> = { wecom: '企业微信', wecom_bot: '企微机器人', dingtalk: '钉钉', email: '邮件', bark: 'Bark', pushplus: 'PushPlus' }
  return map[type] || type
}

function isOverdue(dueDate: string | null): boolean {
  if (!dueDate) return false
  return new Date(dueDate) < new Date()
}

function startEdit() {
  const st = memo.value.start_time ? new Date(memo.value.start_time) : null
  const dd = new Date(memo.value.due_date)
  const dur = st ? Math.round((dd.getTime() - st.getTime()) / 3600000 * 10) / 10 : 1
  editForm.value = {
    title: memo.value.title,
    content: memo.value.content || '',
    start_time: memo.value.start_time || null,
    duration: dur > 0 ? dur : 1,
    due_date: memo.value.due_date,
    status_id: memo.value.status_id,
    reminder_times: (memo.value.reminders || []).map((r: any) => r.remind_at),
    channel_ids: (memo.value.channels || []).map((c: any) => c.id),
    label_ids: (memo.value.labels || []).map((l: any) => l.id),
  }
  editing.value = true
}

function cancelEdit() { editing.value = false }

function addReminder(val: any) {
  if (val) { editForm.value.reminder_times.push(toLocalISOString(val)); reminderInput.value = null }
}

function onDurationChange() { calcDueDate() }

function onStartTimeChange() {
  if (!editForm.value.start_time) return
  const st = new Date(editForm.value.start_time instanceof Date ? editForm.value.start_time : new Date(editForm.value.start_time))
  const times = [
    new Date(st.getTime() - 60 * 60 * 1000),
    new Date(st.getTime() - 30 * 60 * 1000),
    new Date(st.getTime() - 10 * 60 * 1000),
  ]
  editForm.value.reminder_times = times.map(t => toLocalISOString(t))
  calcDueDate()
}

function calcDueDate() {
  if (editForm.value.start_time && editForm.value.duration) {
    const st = new Date(editForm.value.start_time instanceof Date ? editForm.value.start_time : new Date(editForm.value.start_time))
    editForm.value.due_date = toLocalISOString(new Date(st.getTime() + editForm.value.duration * 3600 * 1000))
  }
}

async function handleSave() {
  saving.value = true
  try {
    const { duration, ...rest } = editForm.value
    const payload = {
      ...rest,
      start_time: editForm.value.start_time ? toLocalISOString(editForm.value.start_time) : null,
      due_date: toLocalISOString(editForm.value.due_date),
      reminder_times: editForm.value.reminder_times.map((t: any) => toLocalISOString(t)),
    }
    await memoApi.update(memo.value.id, payload)
    ElMessage.success('保存成功')
    editing.value = false
    await load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '保存失败')
  } finally { saving.value = false }
}

async function handleDelete() {
  try {
    await ElMessageBox.confirm('删除后移入回收站，30天内可恢复。确定删除？', '确认删除', { type: 'warning' })
    await memoApi.delete(memo.value.id)
    ElMessage.success('已移入回收站')
    router.push('/')
  } catch {}
}

async function addComment() {
  if (!newComment.value.trim()) return
  try {
    await memoApi.addComment(memo.value.id, { content: newComment.value })
    ElMessage.success('备注已添加')
    newComment.value = ''
    await load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '添加失败')
  }
}

onMounted(load)
</script>

<style scoped>
.page-title { font-size: 16px; font-weight: 600; }
@media (max-width: 767px) { .page-title { font-size: 14px; } }

.loading-state { text-align: center; padding: 80px 0; }

.detail-card {
  background: #fff; border-radius: 12px; padding: 16px; margin-top: 12px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.view-mode { padding: 16px; }

.detail-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  gap: 8px; margin-bottom: 20px;
}
.detail-title-row { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; }
.detail-title { font-size: 18px; font-weight: 600; margin: 0; word-break: break-all; }
@media (max-width: 767px) { .detail-title { font-size: 16px; } }

.detail-actions { display: flex; gap: 6px; flex-shrink: 0; }

.detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.detail-grid-mobile { grid-template-columns: 1fr; gap: 12px; }
.detail-item { display: flex; flex-direction: column; gap: 4px; }
.detail-full { grid-column: 1 / -1; }
.detail-label { font-size: 12px; color: #909399; }
.detail-value { font-size: 14px; color: #303133; }
.detail-empty { font-size: 14px; color: #999; }
.detail-content { font-size: 14px; color: #303133; white-space: pre-wrap; line-height: 1.7; }
.tag-group { display: flex; gap: 6px; flex-wrap: wrap; }

.section-title { margin: 0 0 12px; font-size: 16px; font-weight: 600; }
.section-empty { text-align: center; color: #999; padding: 16px 0; }

.comment-item { padding: 10px 0; border-bottom: 1px solid #f5f5f5; }
.comment-text { white-space: pre-wrap; font-size: 14px; color: #303133; }
.comment-time { font-size: 12px; color: #999; margin-top: 4px; }
.comment-input { display: flex; gap: 8px; margin-top: 16px; }

.edit-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 16px;
}
.edit-title { font-weight: 600; font-size: 16px; }

@media (max-width: 767px) {
  .detail-card { border-radius: 8px; }
  :deep(.el-form-item__label) { width: 60px !important; }
}
@media (min-width: 768px) {
  .detail-card { padding: 24px; }
  .detail-header { margin-bottom: 24px; }
  .detail-title { font-size: 20px; }
}

.detail-yiji { font-size: 13px; color: #606266; }
.detail-yiji .yiji-row { display: flex; align-items: baseline; gap: 6px; margin-bottom: 2px; }
.detail-yiji .yiji-label { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 4px; font-size: 11px; font-weight: 600; flex-shrink: 0; }
.detail-yiji .yiji-label.yi { background: #f6ffed; color: #52c41a; }
.detail-yiji .yiji-label.ji { background: #fff2f0; color: #f5222d; }
</style>
