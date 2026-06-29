<template>
  <div class="yiji-page">
    <div class="yiji-header">
      <div class="yiji-bar">
        <el-radio-group v-model="filterType" size="default">
          <el-radio-button value="all">全部</el-radio-button>
          <el-radio-button value="yi">宜</el-radio-button>
          <el-radio-button value="ji">忌</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          placeholder="搜索宜忌..."
          :prefix-icon="Search"
          clearable
          class="yiji-search"
        />
      </div>
    </div>

    <div v-if="visibleCards.length === 0" class="yiji-empty">无匹配项</div>

    <div class="yiji-cards">
      <div
        v-for="card in visibleCards"
        :key="card.dateStr"
        class="yiji-card"
        @click="openCreate(card)"
      >
        <div class="card-date">{{ card.display }}</div>
        <div v-if="!card.matched || card.matched === 'yi'" class="card-row yi-row">
          <span class="row-label">宜</span>
          <span class="row-text">{{ card.yi.join(' ') || '无' }}</span>
        </div>
        <div v-if="!card.matched || card.matched === 'ji'" class="card-row ji-row">
          <span class="row-label">忌</span>
          <span class="row-text">{{ card.ji.join(' ') || '无' }}</span>
        </div>
      </div>
    </div>

    <el-dialog v-model="showCreateDialog" title="新建备忘" :width="isMobile ? '95%' : '600px'"
      :fullscreen="isMobile" :destroy-on-close="true" :close-on-click-modal="false" align-center>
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
          <el-date-picker v-else v-model="createForm.start_time" type="datetime" placeholder="选择开始时间" style="width:100%" @change="onStartTimeChange" />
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
          <el-input-number v-model="createForm.duration" :min="0.5" :step="0.5" :precision="1" style="width:100%" @change="onDurationChange">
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

    <Teleport to="body">
      <div v-if="showTimePicker" class="scroll-picker-overlay" @click.self="showTimePicker = false">
        <ScrollDateTimePicker
          :visible="true"
          :model-value="createForm.start_time ? new Date(createForm.start_time) : null"
          @update:model-value="onTimePicked"
          @cancel="showTimePicker = false"
        />
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Search, Clock } from '@element-plus/icons-vue'
import { Solar, Lunar } from 'lunar-typescript'
import { memoApi, statusApi, channelApi, labelApi } from '../api'
import { ElMessage } from 'element-plus'
import ScrollDateTimePicker from '../components/ScrollDateTimePicker.vue'

const windowWidth = ref(window.innerWidth)
const isMobile = computed(() => windowWidth.value < 768)

function onResize() { windowWidth.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

const keyword = ref('')
const filterType = ref<'all' | 'yi' | 'ji'>('all')

const statuses = ref<any[]>([])
const channels = ref<any[]>([])
const labels = ref<any[]>([])

const showCreateDialog = ref(false)
const creating = ref(false)
const createFormRef = ref()
const showTimePicker = ref(false)
const reminderInput = ref(null as any)

const createForm = ref({
  title: '', content: '', start_time: null as any, due_date: null as any, duration: 1, status_id: 0,
  reminder_times: [] as any[], channel_ids: [] as number[], label_ids: [] as number[],
})

const createRules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
}

function formatDate(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

interface YiJiCard {
  dateStr: string
  display: string
  yi: string[]
  ji: string[]
  matched: 'yi' | 'ji' | null
}

const cards = computed<YiJiCard[]>(() => {
  const result: YiJiCard[] = []
  const now = new Date()
  for (let i = 0; i < 30; i++) {
    const d = new Date(now)
    d.setDate(d.getDate() + i)
    const dateStr = formatDate(d)
    const [y, m, dd] = dateStr.split('-')
    const solar = Solar.fromYmd(parseInt(y), parseInt(m), parseInt(dd))
    const lunar = solar.getLunar()
    const yi = (lunar.getDayYi() || []) as string[]
    const ji = (lunar.getDayJi() || []) as string[]
    const weekNames = ['日', '一', '二', '三', '四', '五', '六']
    const weekDay = weekNames[d.getDay()]
    const display = i === 0
      ? `今天 ${parseInt(m)}月${parseInt(dd)}日 周${weekDay}`
      : i === 1
      ? `明天 ${parseInt(m)}月${parseInt(dd)}日 周${weekDay}`
      : `${parseInt(m)}月${parseInt(dd)}日 周${weekDay}`
    result.push({ dateStr, display, yi, ji, matched: null })
  }
  return result
})

const visibleCards = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return cards.value
    .filter((card) => {
      if (!kw) return true
      if (filterType.value === 'ji') {
        return card.ji.some(item => item.toLowerCase().includes(kw))
      }
      if (filterType.value === 'yi') {
        return card.yi.some(item => item.toLowerCase().includes(kw))
      }
      return card.yi.some(item => item.toLowerCase().includes(kw)) ||
             card.ji.some(item => item.toLowerCase().includes(kw))
    })
    .map((card) => {
      if (!kw) return card
      if (filterType.value === 'ji') {
        return {
          ...card,
          matched: 'ji' as const,
          ji: card.ji.filter(item => item.toLowerCase().includes(kw)),
        }
      }
      if (filterType.value === 'yi') {
        return {
          ...card,
          matched: 'yi' as const,
          yi: card.yi.filter(item => item.toLowerCase().includes(kw)),
        }
      }
      const matchedYi = card.yi.filter(item => item.toLowerCase().includes(kw))
      const matchedJi = card.ji.filter(item => item.toLowerCase().includes(kw))
      const yiHasMatch = matchedYi.length > 0
      const jiHasMatch = matchedJi.length > 0
      if (yiHasMatch && jiHasMatch) {
        return { ...card, matched: null, yi: matchedYi, ji: matchedJi }
      }
      if (yiHasMatch) {
        return { ...card, matched: 'yi' as const, yi: matchedYi }
      }
      return { ...card, matched: 'ji' as const, ji: matchedJi }
    })
})

function toLocalISOString(d: Date | null | string): string | null {
  if (!d) return null
  if (typeof d === 'string') return d
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function formatDisplayTime(val: any): string {
  if (!val) return ''
  if (val instanceof Date) {
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${val.getFullYear()}-${pad(val.getMonth() + 1)}-${pad(val.getDate())} ${pad(val.getHours())}:${pad(val.getMinutes())}`
  }
  const s = typeof val === 'string' ? val : String(val)
  return s.slice(0, 16)?.replace('T', ' ') || s
}

function onTimePicked(val: Date | null) {
  showTimePicker.value = false
  if (val) {
    createForm.value.start_time = val
    calcDueDate()
  }
}

function onStartTimeChange() {
  calcDueDate()
}

function calcDueDate() {
  if (!createForm.value.start_time || !createForm.value.duration) return
  const start = new Date(createForm.value.start_time)
  const due = new Date(start.getTime() + createForm.value.duration * 3600000)
  const pad = (n: number) => String(n).padStart(2, '0')
  createForm.value.due_date = `${due.getFullYear()}-${pad(due.getMonth() + 1)}-${pad(due.getDate())}T${pad(due.getHours())}:${pad(due.getMinutes())}:${pad(due.getSeconds())}`
}

function onDurationChange() {
  calcDueDate()
}

function addReminderTime(val: any) {
  if (val) {
    createForm.value.reminder_times.push(toLocalISOString(val))
    reminderInput.value = null
  }
}

function channelLabel(type: string) {
  const map: Record<string, string> = { wecom: '企业微信', wecom_bot: '企微机器人', dingtalk: '钉钉', email: '邮件', bark: 'Bark', pushplus: 'PushPlus' }
  return map[type] || type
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

async function loadMeta() {
  try { statuses.value = (await statusApi.list()).data.items } catch {}
  try { channels.value = (await channelApi.list()).data.items } catch {}
  try { labels.value = (await labelApi.list()).data.items } catch {}
}

function openCreate(card: YiJiCard) {
  const [y, m, d] = card.dateStr.split('-')
  const now = new Date()
  const startTime = new Date(parseInt(y), parseInt(m) - 1, parseInt(d), now.getHours(), now.getMinutes())
  createForm.value.title = ''
  createForm.value.content = ''
  createForm.value.start_time = startTime
  createForm.value.due_date = null
  createForm.value.duration = 1
  createForm.value.status_id = statuses.value[0]?.id || 0
  createForm.value.reminder_times = []
  createForm.value.channel_ids = channels.value.length > 0 ? [channels.value[0].id] : []
  createForm.value.label_ids = []
  calcDueDate()
  showCreateDialog.value = true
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
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '创建失败')
  } finally { creating.value = false }
}

onMounted(() => loadMeta())
</script>

<style scoped>
.yiji-page {
  padding: 8px;
}
.yiji-header {
  margin-bottom: 16px;
}
.yiji-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}
.yiji-bar :deep(.el-radio-group) {
  flex-shrink: 0;
}
.yiji-search {
  flex: 1;
  min-width: 0;
}
.yiji-empty {
  text-align: center;
  color: #999;
  padding: 60px 0;
  font-size: 15px;
}
.yiji-cards {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.yiji-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  overflow: hidden;
  cursor: pointer;
  transition: box-shadow 0.2s;
  -webkit-tap-highlight-color: transparent;
}
.yiji-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}
.card-date {
  padding: 12px 16px;
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
  border-bottom: 1px solid #f0f0f0;
}
.card-row {
  display: flex;
  padding: 10px 16px;
  font-size: 14px;
  line-height: 1.6;
}
.row-label {
  flex-shrink: 0;
  width: 28px;
  font-weight: 600;
}
.yi-row .row-label {
  color: #67c23a;
}
.ji-row .row-label {
  color: #f56c6c;
}
.row-text {
  flex: 1;
  color: #606266;
}

.datetime-picker-trigger {
  padding: 0 11px;
  height: 40px;
  display: flex;
  align-items: center;
  border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
  background: var(--el-fill-color-blank);
  color: #c0c4cc;
  cursor: pointer;
  width: 100%;
  box-sizing: border-box;
}
.form-yiji {
  padding: 4px 12px 12px;
  font-size: 13px;
  line-height: 1.8;
}
.yiji-line {
  display: flex;
  align-items: baseline;
  gap: 6px;
}
.yiji-tag {
  display: inline-block;
  width: 18px;
  height: 18px;
  line-height: 18px;
  text-align: center;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  flex-shrink: 0;
}
.yiji-tag.yi { background: #67c23a; }
.yiji-tag.ji { background: #f56c6c; }

.scroll-picker-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 2060;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

@media (min-width: 768px) {
  .yiji-page {
    padding: 16px;
  }
}
</style>
