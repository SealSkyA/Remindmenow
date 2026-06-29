<template>
  <div class="dashboard-page">
    <!-- 统计卡片 -->
    <div class="stats-row" :class="{ 'stats-mobile': isMobile }">
      <div class="stat-card stat-todo" :class="{ 'stat-active': statFilter === 'today_todo' }" @click="toggleStatFilter('today_todo')">
        <div class="stat-icon"><el-icon :size="isMobile?18:22"><Calendar /></el-icon></div>
        <div class="stat-num">{{ stats.today_total }}</div>
        <div class="stat-label">今日待办</div>
      </div>
      <div class="stat-card stat-due" :class="{ 'stat-active': statFilter === 'today_due' }" @click="toggleStatFilter('today_due')">
        <div class="stat-icon"><el-icon :size="isMobile?18:22"><Clock /></el-icon></div>
        <div class="stat-num">{{ stats.today_due }}</div>
        <div class="stat-label">今日截止</div>
      </div>
      <div class="stat-card stat-overdue" :class="{ 'stat-active': statFilter === 'overdue' }" @click="toggleStatFilter('overdue')">
        <div class="stat-icon"><el-icon :size="isMobile?18:22"><WarningFilled /></el-icon></div>
        <div class="stat-num" :class="{ 'stat-danger': stats.overdue > 0 }">{{ stats.overdue }}</div>
        <div class="stat-label">已逾期</div>
      </div>
    </div>

    <!-- 筛选提示 -->
    <div v-if="statFilter" class="stat-filter-tag">
      <el-tag closable size="small" @close="clearStatFilter">{{ statFilterLabel }}</el-tag>
    </div>

    <!-- 工具栏 -->
    <div class="toolbar" :class="{ 'toolbar-mobile': isMobile }">
      <el-input v-model="keyword" placeholder="搜索备忘..." class="search-input" clearable @input="loadMemos" size="large">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="statusFilter" placeholder="状态筛选" clearable class="filter-select" @change="loadMemos" size="large">
        <el-option v-for="s in statuses" :key="s.name" :label="s.name" :value="s.name" />
      </el-select>
      <template v-if="!isMobile">
        <el-button type="primary" size="large" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>新建备忘
        </el-button>
        <el-button v-if="selectedIds.size > 0" type="danger" size="large" @click="batchDelete">
          <el-icon><Delete /></el-icon>删除 ({{ selectedIds.size }})
        </el-button>
      </template>
    </div>

    <!-- 桌面端表格 -->
    <el-card v-if="!isMobile" class="table-card" shadow="never">
      <div v-if="loading" class="loading-wrap">
        <el-icon class="is-loading" :size="32"><Loading /></el-icon>
      </div>
      <el-empty v-else-if="memos.length===0" description="暂无备忘" />
      <div v-else class="table-wrap">
        <el-table :data="memos" stripe style="width:100%" @selection-change="onSelectionChange" ref="tableRef">
          <el-table-column type="selection" width="40" />
          <el-table-column prop="title" label="标题" min-width="140" show-overflow-tooltip>
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="$router.push(`/memo/${row.id}`)">{{ row.title }}</el-button>
            </template>
          </el-table-column>
          <el-table-column label="内容" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">{{ row.content || '-' }}</template>
          </el-table-column>
          <el-table-column label="开始时间" width="160">
            <template #default="{ row }">{{ row.start_time?.slice(0,16)?.replace('T',' ') || '-' }}</template>
          </el-table-column>
          <el-table-column label="结束时间" width="160">
            <template #default="{ row }">
              <span :style="{ color: isOverdue(row.due_date) ? '#f56c6c' : '' }">{{ row.due_date?.slice(0,16)?.replace('T',' ') || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="120">
            <template #default="{ row }">
              <el-popover :visible="statusPopVisible === row.id" placement="bottom" :width="160" trigger="click">
                <template #reference>
                  <el-tag v-if="row.status"
                    :color="row.status.color" effect="dark" size="small"
                    style="border:none;cursor:pointer"
                    @click="statusPopVisible = statusPopVisible === row.id ? 0 : row.id"
                  >{{ row.status.name }}</el-tag>
                  <span v-else style="color:#999;cursor:pointer" @click="statusPopVisible = row.id">-</span>
                </template>
                <div class="status-pop-list">
                  <div v-for="s in statuses" :key="s.id" class="status-pop-item"
                    :class="{ active: row.status?.id === s.id }"
                    @click="quickUpdateStatus(row, s.id)">{{ s.name }}</div>
                </div>
              </el-popover>
            </template>
          </el-table-column>
          <el-table-column label="提醒" width="120" show-overflow-tooltip>
            <template #default="{ row }">
              <span v-if="!row.reminders?.length" style="color:#999">-</span>
              <span v-else>{{ row.reminders[0].remind_at?.slice(0,16)?.replace('T',' ') }}{{ row.reminders.length>1 ? ' +'+(row.reminders.length-1) : '' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="通知" width="120">
            <template #default="{ row }">
              <span v-if="!row.channels?.length" style="color:#999">-</span>
              <el-tag v-for="c in row.channels" :key="c.id" size="small" style="margin-right:4px">{{ channelLabel(c.type) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="标签" width="140">
            <template #default="{ row }">
              <span v-if="!row.labels?.length" style="color:#999">-</span>
              <el-tag v-for="l in row.labels" :key="l.id" size="small" effect="dark" :color="l.color" style="margin-right:4px">{{ l.name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div style="margin-top:16px;text-align:right">
          <el-pagination v-model:current-page="page" :page-size="10" :total="total"
            layout="total, prev, pager, next, jumper" @current-change="onPageChange" small />
        </div>
      </div>
    </el-card>

    <!-- 移动端卡片列表 -->
    <div v-else class="mobile-card-list">
      <div v-if="loading" class="loading-wrap">
        <el-icon class="is-loading" :size="32"><Loading /></el-icon>
      </div>
      <el-empty v-else-if="memos.length===0" description="暂无备忘" />
      <template v-else>
        <div v-for="memo in memos" :key="memo.id" class="memo-card" @click="$router.push(`/memo/${memo.id}`)">
          <div class="card-row">
            <div class="card-checkbox" @click.stop>
              <el-checkbox :model-value="selectedIds.has(memo.id)" @change="toggleSelect(memo.id)" />
            </div>
            <div class="card-body">
              <el-tag v-if="memo.status" :color="memo.status.color" effect="dark" size="small" class="card-status"
                @click.stop="openStatusPop(memo.id)">
                {{ memo.status.name }}
              </el-tag>
              <div class="card-top">
                <h3 class="card-title">{{ memo.title }}</h3>
              </div>
            <div class="card-meta">
              <span v-if="memo.content" class="card-content">{{ memo.content }}</span>
              <span class="card-due" :style="{ color: isOverdue(memo.due_date) ? '#f56c6c' : '' }">
                {{ memo.start_time ? memo.start_time.slice(0,16).replace('T',' ') + ' ~ ' : '' }}{{ memo.due_date?.slice(0,16)?.replace('T',' ') || '-' }}
              </span>
            </div>
            <div v-if="memo.reminders?.length || memo.labels?.length" class="card-tags">
              <el-tag v-for="l in memo.labels" :key="l.id" size="small" effect="dark" :color="l.color">{{ l.name }}</el-tag>
              <span v-if="memo.reminders?.length" class="card-reminder">
                <el-icon style="color:#909399"><Clock /></el-icon>
                {{ memo.reminders[0].remind_at?.slice(0,16)?.replace('T',' ') }}{{ memo.reminders.length>1 ? ' +'+(memo.reminders.length-1) : '' }}
              </span>
            </div>
            </div>
          </div>
          <div class="card-actions" @click.stop>
            <el-button size="small" @click.stop="openEdit(memo)">编辑</el-button>
          </div>
        </div>
        <div style="text-align:center;margin:16px 0">
          <el-pagination v-model:current-page="page" :page-size="10" :total="total"
            layout="total, prev, pager, next, jumper" @current-change="onPageChange" small />
        </div>
      </template>
    </div>

    <!-- 移动端悬浮按钮 FAB -->
    <div v-if="isMobile" class="fab-area">
      <el-button v-if="selectedIds.size > 0" class="fab-btn-delete" type="danger" :icon="Delete" circle size="large" @click="batchDelete" />
      <el-button class="fab-btn" type="primary" :icon="Plus" circle size="large" @click="showCreateDialog = true" />
    </div>

    <!-- 状态快速切换弹层 (移动端用) -->
    <div v-if="isMobile && statusPopVisible" class="status-overlay" @click="statusPopVisible = 0">
      <div class="status-sheet" @click.stop>
        <div class="status-sheet-header">切换状态</div>
        <div class="status-sheet-items">
          <div v-for="s in statuses" :key="s.id" class="status-sheet-item"
            @click="quickUpdateStatusMobile(s.id)">{{ s.name }}</div>
        </div>
      </div>
    </div>

    <!-- 编辑备忘对话框 -->
    <el-dialog v-model="showEditDialog" title="编辑备忘" :width="isMobile ? '95%' : '600px'"
      :fullscreen="isMobile" :destroy-on-close="true">
      <el-form :model="editForm" ref="editFormRef" :rules="editRules" label-width="80px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="editForm.title" placeholder="备忘标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="editForm.content" type="textarea" :rows="3" placeholder="备忘内容（可选）" />
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <div v-if="isMobile" class="datetime-picker-trigger" @click.stop="showEditTimePicker = true">
            {{ editForm.start_time ? formatDisplayTime(editForm.start_time) : '选择开始时间' }}
          </div>
          <el-date-picker v-else v-model="editForm.start_time" type="datetime" placeholder="选择开始时间" style="width:100%" @change="onStartTimeChange('edit')" />
        </el-form-item>
        <div v-if="editYiJi" class="form-yiji">
          <div v-if="editYiJi.yi.length" class="yiji-line">
            <span class="yiji-tag yi">宜</span>
            <span>{{ editYiJi.yi.join(' ') }}</span>
          </div>
          <div v-if="editYiJi.ji.length" class="yiji-line">
            <span class="yiji-tag ji">忌</span>
            <span>{{ editYiJi.ji.join(' ') }}</span>
          </div>
        </div>
        <el-form-item label="持续时长">
          <el-input-number v-model="editForm.duration" :min="0.5" :step="0.5" :precision="1" style="width:100%" @change="onDurationChange('edit')">
            <template #suffix>小时</template>
          </el-input-number>
        </el-form-item>
        <el-form-item label="结束时间" prop="due_date">
          <el-input :model-value="editForm.due_date ? formatDisplayTime(editForm.due_date) : '自动计算'" disabled placeholder="自动计算" style="width:100%" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editForm.status_id" style="width:100%">
            <el-option v-for="s in statuses" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="提醒时间">
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <el-tag v-for="(t, i) in editForm.reminder_times" :key="i" closable @close="editForm.reminder_times.splice(i,1)">
              {{ formatDisplayTime(t) }}
            </el-tag>
          </div>
          <el-date-picker v-model="editReminderInput" type="datetime" placeholder="添加提醒时间" @change="addEditReminder" style="width:100%;margin-top:8px" />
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
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="handleEditSave" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新建备忘对话框 - 移动端全屏 -->
    <el-dialog v-model="showCreateDialog" title="新建备忘" :width="isMobile ? '95%' : '600px'"
      :fullscreen="isMobile" :destroy-on-close="true" :close-on-click-modal="false" @opened="resetCreateForm" @closed="resetCreateForm">
      <el-form :model="createForm" ref="createFormRef" :rules="createRules" label-width="80px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="createForm.title" placeholder="备忘标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="createForm.content" type="textarea" :rows="3" placeholder="备忘内容（可选）" />
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <div v-if="isMobile" class="datetime-picker-trigger" @click.stop="showTimePicker = true">
            {{ createForm.start_time ? formatDisplayTime(createForm.start_time) : '选择开始时间' }}
          </div>
          <el-date-picker v-else v-model="createForm.start_time" type="datetime" placeholder="选择开始时间" style="width:100%" @change="onStartTimeChange('create')" />
        </el-form-item>
        <div v-if="createYiJi" class="form-yiji">
          <div v-if="createYiJi.yi.length" class="yiji-line">
            <span class="yiji-tag yi">宜</span>
            <span>{{ createYiJi.yi.join(' ') }}</span>
          </div>
          <div v-if="createYiJi.ji.length" class="yiji-line">
            <span class="yiji-tag ji">忌</span>
            <span>{{ createYiJi.ji.join(' ') }}</span>
          </div>
        </div>
        <el-form-item label="持续时长">
          <el-input-number v-model="createForm.duration" :min="0.5" :step="0.5" :precision="1" style="width:100%" @change="onDurationChange('create')">
            <template #suffix>小时</template>
          </el-input-number>
        </el-form-item>
        <el-form-item label="结束时间" prop="due_date">
          <el-input :model-value="createForm.due_date ? formatDisplayTime(createForm.due_date) : '自动计算'" disabled placeholder="自动计算" style="width:100%" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="createForm.status_id" style="width:100%">
            <el-option v-for="s in statuses" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="提醒时间">
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <el-tag v-for="(t, i) in createForm.reminder_times" :key="i" closable @close="createForm.reminder_times.splice(i,1)">
              {{ formatDisplayTime(t) }}
            </el-tag>
          </div>
          <el-date-picker v-model="reminderInput" type="datetime" placeholder="添加提醒时间" @change="addReminderTime" style="width:100%;margin-top:8px" />
        </el-form-item>
        <el-form-item label="通知通道">
          <el-checkbox-group v-model="createForm.channel_ids">
            <el-checkbox v-for="c in channels" :key="c.id" :label="c.id" :value="c.id">
              {{ channelLabel(c.type) }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="createForm.label_ids" multiple placeholder="选择标签" style="width:100%">
            <el-option v-for="l in labels" :key="l.id" :label="l.name" :value="l.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate" :loading="creating">创建</el-button>
      </template>
    </el-dialog>

    <!-- 时间选择滑轮 - 创建 -->
    <ScrollDateTimePicker v-if="showTimePicker" v-model="createForm.start_time" :visible="showTimePicker"
      @confirm="(d) => { showTimePicker = false; onStartTimeChange('create') }"
      @cancel="showTimePicker = false" />

    <!-- 时间选择滑轮 - 编辑 -->
    <ScrollDateTimePicker v-if="showEditTimePicker" v-model="editForm.start_time" :visible="showEditTimePicker"
      @confirm="(d) => { showEditTimePicker = false; onStartTimeChange('edit') }"
      @cancel="showEditTimePicker = false" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Loading, Search, Clock, Delete, Calendar, WarningFilled } from '@element-plus/icons-vue'
import { memoApi, statusApi, channelApi, labelApi } from '../api'
import ScrollDateTimePicker from '../components/ScrollDateTimePicker.vue'
import { Solar, Lunar } from 'lunar-typescript'

const loading = ref(true)
const memos = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const statusFilter = ref('')
const statFilter = ref('')
const selectedIds = ref(new Set<number>())
const tableRef = ref()
const stats = ref({ today_total: 0, today_due: 0, overdue: 0 })
const statuses = ref<any[]>([])
const channels = ref<any[]>([])
const labels = ref<any[]>([])

const showCreateDialog = ref(false)
const creating = ref(false)
const showTimePicker = ref(false)
const showEditTimePicker = ref(false)
const createFormRef = ref()
const createForm = ref({
  title: '', content: '', start_time: null as any, due_date: null as any, duration: 1, status_id: 0,
  reminder_times: [] as any[], channel_ids: [] as number[], label_ids: [] as number[],
})
const reminderInput = ref(null as any)

const showEditDialog = ref(false)
const saving = ref(false)
const editingMemoId = ref(0)
const statusPopVisible = ref(0)
const quickStatusMemoId = ref(0)
const editFormRef = ref()
const editForm = ref({
  title: '', content: '', start_time: null as any, due_date: null as any, duration: 1, status_id: 0,
  reminder_times: [] as any[], channel_ids: [] as number[], label_ids: [] as number[],
})
const editReminderInput = ref(null as any)

const createRules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
}
const editRules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
}

function getYiJi(dt: any) {
  if (!dt) return null
  const d = dt instanceof Date ? dt : new Date(dt)
  if (isNaN(d.getTime())) return null
  const solar = Solar.fromYmd(d.getFullYear(), d.getMonth() + 1, d.getDate())
  const lunar = solar.getLunar()
  return {
    yi: lunar.getDayYi() || [],
    ji: lunar.getDayJi() || [],
  }
}

const createYiJi = computed(() => getYiJi(createForm.value.start_time))
const editYiJi = computed(() => getYiJi(editForm.value.start_time))

const windowWidth = ref(window.innerWidth)
const isMobile = computed(() => windowWidth.value < 768)

function onResize() { windowWidth.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

async function loadMemos() {
  page.value = 1
  selectedIds.value = new Set()
  await fetchMemos()
}

function onPageChange(p: number) {
  page.value = p
  fetchMemos()
}

async function fetchMemos() {
  loading.value = true
  try {
    const params: any = { page: page.value, size: 10, trashed: false }
    if (statusFilter.value) params.status = statusFilter.value
    if (keyword.value) params.keyword = keyword.value
    if (statFilter.value === 'overdue') params.overdue = true
    else if (statFilter.value === 'today_todo') params.today = 'todo'
    else if (statFilter.value === 'today_due') params.today = 'due'
    const res = await memoApi.list(params)
    memos.value = res.data.items
    total.value = res.data.total
    selectedIds.value = new Set()
  } catch {} finally { loading.value = false }
}

function onSelectionChange(rows: any[]) {
  selectedIds.value = new Set(rows.map(r => r.id))
}

function toggleSelect(id: number) {
  const next = new Set(selectedIds.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  selectedIds.value = next
}

async function batchDelete() {
  const count = selectedIds.value.size
  if (count === 0) return
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${count} 条备忘吗？`, '批量删除', { type: 'warning' })
  } catch { return }
  try {
    for (const id of selectedIds.value) {
      await memoApi.delete(id)
    }
    ElMessage.success(`已删除 ${count} 条备忘`)
    selectedIds.value = new Set()
    await fetchMemos()
    loadStats()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '删除失败')
  }
}

function channelLabel(type: string) {
  const map: Record<string, string> = { wecom: '企业微信', wecom_bot: '企微机器人', dingtalk: '钉钉', email: '邮件', bark: 'Bark', pushplus: 'PushPlus' }
  return map[type] || type
}

function isOverdue(dueDate: string | null): boolean {
  if (!dueDate) return false
  return new Date(dueDate) < new Date()
}

async function loadStats() {
  try { stats.value = (await memoApi.statistics()).data } catch {}
}

const statFilterLabelMap: Record<string, string> = {
  today_todo: '筛选: 今日待办', today_due: '筛选: 今日截止', overdue: '筛选: 已逾期',
}

const statFilterLabel = computed(() => statFilterLabelMap[statFilter.value] || '')

function toggleStatFilter(key: string) {
  if (statFilter.value === key) { clearStatFilter(); return }
  statFilter.value = key
  statusFilter.value = ''
  loadMemos()
}

function clearStatFilter() {
  statFilter.value = ''
  loadMemos()
}

async function loadMeta() {
  try { statuses.value = (await statusApi.list()).data.items } catch {}
  try { channels.value = (await channelApi.list()).data.items } catch {}
  try { labels.value = (await labelApi.list()).data.items } catch {}
}

function calcDueDate(form: 'create' | 'edit') {
  const target = form === 'create' ? createForm.value : editForm.value
  if (!target.start_time || !target.duration) return
  const st = typeof target.start_time === 'string' ? new Date(target.start_time) : new Date(target.start_time)
  target.due_date = new Date(st.getTime() + target.duration * 3600000)
}

function onDurationChange(form: 'create' | 'edit') { calcDueDate(form) }

function onStartTimeChange(form: 'create' | 'edit') {
  const target = form === 'create' ? createForm.value : editForm.value
  if (!target.start_time) return
  const st = new Date(target.start_time instanceof Date ? target.start_time : new Date(target.start_time))
  const times = [
    new Date(st.getTime() - 60 * 60 * 1000),
    new Date(st.getTime() - 30 * 60 * 1000),
    new Date(st.getTime() - 10 * 60 * 1000),
  ]
  target.reminder_times = times.map(t => toLocalISOString(t))
  calcDueDate(form)
}

function addReminderTime(val: any) {
  if (val) {
    createForm.value.reminder_times.push(toLocalISOString(val))
    reminderInput.value = null
  }
}

function resetCreateForm() {
  createForm.value = {
    title: '', content: '', start_time: null, due_date: null, duration: 1, status_id: statuses.value[0]?.id || 0,
    reminder_times: [], channel_ids: channels.value.length > 0 ? [channels.value[0].id] : [], label_ids: [],
  }
}

function toLocalISOString(d: Date | null | string): string | null {
  if (!d) return null
  if (typeof d === 'string') return d
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function formatDisplayTime(val: any): string {
  if (!val) return ''
  if (val instanceof Date) {
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${val.getFullYear()}-${pad(val.getMonth()+1)}-${pad(val.getDate())} ${pad(val.getHours())}:${pad(val.getMinutes())}`
  }
  const s = typeof val === 'string' ? val : String(val)
  return s.slice(0, 16)?.replace('T', ' ') || s
}

async function handleCreate() {
  const valid = await createFormRef.value.validate().catch(() => false)
  if (!valid) return
  creating.value = true
  try {
    await memoApi.create({
      ...createForm.value,
      start_time: createForm.value.start_time ? toLocalISOString(createForm.value.start_time) : null,
      due_date: toLocalISOString(createForm.value.due_date),
      reminder_times: createForm.value.reminder_times.map((t: any) => toLocalISOString(t)),
    })
    ElMessage.success('备忘创建成功')
    showCreateDialog.value = false
    await Promise.all([fetchMemos(), loadStats()])
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '创建失败')
  } finally { creating.value = false }
}

async function openEdit(memo: any) {
  editingMemoId.value = memo.id
  const st = memo.start_time ? new Date(memo.start_time) : null
  const dd = new Date(memo.due_date)
  const dur = st ? Math.round((dd.getTime() - st.getTime()) / 3600000 * 10) / 10 : 1
  editForm.value = {
    title: memo.title,
    content: memo.content || '',
    start_time: memo.start_time || null,
    due_date: memo.due_date,
    duration: dur > 0 ? dur : 1,
    status_id: memo.status_id,
    reminder_times: (memo.reminders || []).map((r: any) => r.remind_at),
    channel_ids: (memo.channels || []).map((c: any) => c.id),
    label_ids: (memo.labels || []).map((l: any) => l.id),
  }
  showEditDialog.value = true
}

function addEditReminder(val: any) {
  if (val) {
    editForm.value.reminder_times.push(toLocalISOString(val))
    editReminderInput.value = null
  }
}

async function handleEditSave() {
  const valid = await editFormRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    await memoApi.update(editingMemoId.value, {
      ...editForm.value,
      start_time: editForm.value.start_time ? toLocalISOString(editForm.value.start_time) : null,
      due_date: toLocalISOString(editForm.value.due_date),
      reminder_times: editForm.value.reminder_times.map((t: any) => toLocalISOString(t)),
    })
    ElMessage.success('备忘更新成功')
    showEditDialog.value = false
    await Promise.all([fetchMemos(), loadStats()])
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '更新失败')
  } finally { saving.value = false }
}

async function quickUpdateStatus(memo: any, statusId: number) {
  statusPopVisible.value = 0
  if (memo.status?.id === statusId) return
  try {
    await memoApi.patchStatus(memo.id, statusId)
    ElMessage.success('状态已更新')
    await fetchMemos()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '更新失败')
  }
}

async function quickUpdateStatusMobile(statusId: number) {
  const memo = memos.value.find(m => m.id === quickStatusMemoId.value)
  if (memo) await quickUpdateStatus(memo, statusId)
  statusPopVisible.value = 0
}

function openStatusPop(memoId: number) {
  quickStatusMemoId.value = memoId
  statusPopVisible.value = statusPopVisible.value === memoId ? 0 : memoId
}

onMounted(() => {
  loadMeta().then(() => {
    if (statuses.value.length > 0) createForm.value.status_id = statuses.value[0].id
  })
  fetchMemos()
  loadStats()
})
</script>

<style scoped>
.dashboard-page { min-height: 100%; }

/* 统计卡片 */
.stats-row { display: flex; gap: 10px; margin-bottom: 14px; }
.stats-mobile { gap: 8px; margin-bottom: 10px; }
.stat-card {
  flex: 1; border-radius: 14px; padding: 14px 10px;
  text-align: center; cursor: pointer; position: relative; overflow: hidden;
  transition: transform 0.2s, box-shadow 0.2s;
  -webkit-tap-highlight-color: transparent;
}
.stat-card:active { transform: scale(0.96); }
.stat-todo { background: linear-gradient(135deg, #ecf5ff, #d9ecff); color: #409eff; }
.stat-due { background: linear-gradient(135deg, #f0f9eb, #e1f3d8); color: #67c23a; }
.stat-overdue { background: linear-gradient(135deg, #fef0f0, #fde2e2); color: #f56c6c; }
.stat-active {
  box-shadow: 0 2px 12px rgba(0,0,0,0.1);
  transform: translateY(-2px);
}
.stat-icon { margin-bottom: 2px; display: flex; justify-content: center; }
.stat-num { font-size: 26px; font-weight: 800; line-height: 1.2; }
.stats-mobile .stat-card { padding: 12px 6px; border-radius: 12px; }
.stats-mobile .stat-num { font-size: 22px; }
.stat-label { font-size: 12px; font-weight: 500; opacity: 0.75; margin-top: 1px; }
.stat-danger { color: #f56c6c !important; }

.stat-filter-tag { margin-bottom: 10px; }

/* 工具栏 */
.toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
.toolbar-mobile { margin-bottom: 10px; gap: 6px; }
.search-input { flex: 1; min-width: 0; }
.filter-select { width: 110px; flex-shrink: 0; }
.toolbar :deep(.el-button--large) { border-radius: 10px; font-weight: 500; }

/* 表格 */
.table-card {
  border-radius: 14px; border: none;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.table-wrap { overflow-x: auto; }
.loading-wrap { text-align: center; padding: 60px 0; }

/* 移动端卡片 */
.mobile-card-list { margin-bottom: 80px; }
.memo-card {
  background: #fff; border-radius: 14px; padding: 14px;
  margin-bottom: 10px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  cursor: pointer; transition: transform 0.15s, box-shadow 0.15s;
}
.memo-card:active { transform: scale(0.98); box-shadow: 0 1px 4px rgba(0,0,0,0.06); }
.card-row { display: flex; gap: 10px; align-items: flex-start; }
.card-checkbox { flex-shrink: 0; padding-top: 2px; }
.card-body { display: flex; flex-direction: column; gap: 6px; position: relative; flex: 1; min-width: 0; }
.card-status { position: absolute; top: 0; right: 0; z-index: 2; }
.card-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.card-title { font-size: 15px; font-weight: 600; color: #303133; margin: 0; word-break: break-all; flex: 1; padding-right: 8px; }
.card-meta { display: flex; flex-direction: column; gap: 2px; }
.card-content { font-size: 13px; color: #606266; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.card-due { font-size: 12px; color: #909399; }
.card-tags { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; margin-top: 2px; }
.card-reminder {
  font-size: 12px; color: #909399; margin-left: auto;
  display: flex; align-items: center; gap: 2px; white-space: nowrap;
}
.card-actions {
  display: flex; gap: 8px; justify-content: flex-end;
  padding-top: 10px; margin-top: 10px; border-top: 1px solid #f5f7fa;
}

/* FAB */
.fab-area {
  position: fixed; bottom: 76px; right: 16px;
  z-index: 50; display: flex; flex-direction: column; gap: 12px; align-items: center;
}
.fab-btn, .fab-btn-delete {
  width: 54px; height: 54px; border-radius: 50%;
  box-shadow: 0 4px 16px rgba(64,158,255,0.35);
  transition: transform 0.2s, box-shadow 0.2s;
}
.fab-btn:active, .fab-btn-delete:active { transform: scale(0.92); }
.fab-btn-delete { box-shadow: 0 4px 16px rgba(245,108,108,0.35); }

/* 状态弹窗 (桌面端popover) */
.status-pop-list { display: flex; flex-direction: column; gap: 4px; }
.status-pop-item {
  padding: 8px 12px; border-radius: 8px; font-size: 13px;
  color: #303133; background: #f5f7fa; cursor: pointer;
  text-align: center; line-height: 1.4;
  transition: background 0.15s;
}
.status-pop-item:hover { background: #e6f0ff; }
.status-pop-item.active { background: #409eff; color: #fff; }

.status-overlay {
  position: fixed; inset: 0; z-index: 200;
  background: rgba(0,0,0,0.3); display: flex; align-items: flex-end;
}
.status-sheet {
  width: 100%; background: #fff; border-radius: 16px 16px 0 0;
  padding: 20px 16px; padding-bottom: env(safe-area-inset-bottom, 16px);
  animation: slideUp 0.25s ease;
}
@keyframes slideUp {
  from { transform: translateY(100%); }
  to { transform: translateY(0); }
}
.status-sheet-header { text-align: center; font-size: 14px; color: #909399; margin-bottom: 16px; }
.status-sheet-items { display: flex; flex-direction: column; gap: 8px; }
.status-sheet-item {
  padding: 14px 16px; border-radius: 10px; font-size: 15px;
  color: #303133; background: #f5f7fa; cursor: pointer;
  text-align: center; line-height: 1.4; transition: background 0.15s;
}
.status-sheet-item:active { background: #409eff; color: #fff; }

@media (min-width: 768px) {
  .stats-row { gap: 14px; margin-bottom: 18px; }
  .stats-row .stat-card { padding: 20px 16px; border-radius: 16px; }
  .stats-row .stat-num { font-size: 30px; }
  .toolbar { margin-bottom: 18px; }
}

/* 弹窗表单 */
.dashboard-page :deep(.el-dialog) { text-align: left; border-radius: 0; }
.dashboard-page :deep(.el-dialog__body) { text-align: left; }
.dashboard-page :deep(.el-form-item__content) { justify-content: flex-start !important; }
.dashboard-page :deep(.el-date-editor) { width: 100% !important; }
.dashboard-page :deep(.el-date-editor .el-input__wrapper) { position: relative; }
.dashboard-page :deep(.el-date-editor .el-input__prefix) {
  position: absolute; left: 6px; top: 50%;
  transform: translateY(-50%);
}

.datetime-picker-trigger {
  width: 100%; height: 40px; display: flex; align-items: center;
  padding: 0 12px; border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
  background: var(--el-fill-color-blank);
  font-size: 14px; color: var(--el-text-color-regular);
  cursor: pointer;
  user-select: none;
}

.form-yiji { font-size: 13px; color: #606266; padding: 0 0 8px 80px; }
.form-yiji .yiji-line { display: flex; align-items: baseline; gap: 6px; margin-bottom: 2px; }
.form-yiji .yiji-tag { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 4px; font-size: 11px; font-weight: 600; flex-shrink: 0; }
.form-yiji .yiji-tag.yi { background: #f6ffed; color: #52c41a; }
.form-yiji .yiji-tag.ji { background: #fff2f0; color: #f5222d; }
</style>
