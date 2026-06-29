<template>
  <div class="cal-page">
    <div class="cal-card">
      <div class="cal-toolbar">
        <div class="cal-toolbar-left">
          <el-button-group>
            <el-button :type="view==='month'?'primary':''" size="small" @click="view='month'">月</el-button>
            <el-button :type="view==='week'?'primary':''" size="small" @click="view='week'">周</el-button>
            <el-button :type="view==='day'?'primary':''" size="small" @click="view='day'">日</el-button>
          </el-button-group>
          <el-button size="small" round @click="goToday">今天</el-button>
        </div>
        <div class="cal-toolbar-right">
          <el-button :icon="ArrowLeft" circle size="small" @click="prev" />
          <span class="cal-header-title">{{ headerTitle }}</span>
          <el-button :icon="ArrowRight" circle size="small" @click="next" />
        </div>
      </div>

      <!-- 月视图 -->
      <div v-if="view==='month'" class="month-view-wrap">
        <div class="weekday-header">
          <span v-for="d in weekDays" :key="d" :class="{ 'weekend-label': d==='六'||d==='日' }" style="text-align:left;display:block">{{ d }}</span>
        </div>
        <div class="month-grid">
          <div v-for="i in firstDayOfWeek" :key="'empty'+i" class="day-cell empty" />
          <div v-for="day in monthDays" :key="day.date"
            class="day-cell"
            :class="{ 'day-today': day.date===todayStr, 'day-selected': day.date===selectedDate }"
            @click="selectDate(day.date)">
            <div class="day-top">
              <span class="day-num" :class="{ 'day-today-badge': day.date===todayStr, 'day-weekend': isWeekend(day.date) }">{{ parseInt(day.date.slice(8)) }}</span>
              <span v-if="day.count>0" class="day-badge">{{ day.count }}</span>
            </div>
            <div class="day-lunar">
              <span v-for="(f, fi) in getSolarFestivals(day.date)" :key="'sf'+fi" class="day-festival day-festival-solar">{{ f }}</span>
              <span v-for="(f, fi) in getLunarFestivals(day.date)" :key="'lf'+fi" class="day-festival day-festival-lunar">{{ f }}</span>
              <span class="day-lunar-text" :class="{ 'day-lunar-first': isLunarFirstDay(day.date) }">{{ getLunarDayText(day.date) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 周视图 / 日视图 -->
      <div v-else class="cal-list-view">
        <div v-if="loading" class="loading-wrap">
          <el-icon class="is-loading" :size="24"><Loading /></el-icon>
        </div>
        <div v-for="day in viewData" :key="day.date" class="cal-day-group">
          <div class="view-day-header">
            <span class="view-date">{{ day.date }}</span>
            <span class="view-weekday">{{ day.weekday }}</span>
            <span v-if="getJieQiText(day.date)" class="view-jieqi">{{ getJieQiText(day.date) }}</span>
            <span class="view-lunar">{{ getLunarMonthDay(day.date) }}</span>
            <span v-for="(f, fi) in getDayFestivals(day.date)" :key="'vf'+fi" class="view-festival">{{ f }}</span>
          </div>
          <el-empty v-if="!day.memos||day.memos.length===0" description="暂无备忘" :image-size="48" />
          <div v-for="m in day.memos" :key="m.id"
            class="cal-memo-item"
            @click="$router.push(`/memo/${m.id}`)">
            <div class="cal-memo-left">
              <span class="cal-memo-time" :style="{ color: isOverdue(m.due_date) ? '#f56c6c' : '#909399' }">{{ m.due_date?.slice(11,16) || '' }}</span>
              <span class="cal-memo-title">{{ m.title }}</span>
            </div>
            <el-tag v-if="m.status" :color="m.status.color" effect="dark" size="small" style="border:none">{{ m.status.name }}</el-tag>
          </div>
        </div>
      </div>
    </div>

    <!-- 日期详情弹窗 -->
    <el-dialog v-model="dateDetailVisible" :width="isMobile ? '95%' : '540px'" :close-on-click-modal="false">
      <template #header>
        <div class="dialog-title">
          <span class="dialog-date">{{ selectedDate }}</span>
          <span class="dialog-weekday">{{ getWeekDay(selectedDate) }}</span>
          <span class="dialog-lunar">{{ getLunarMonthDay(selectedDate) }}</span>
          <span v-if="getJieQiText(selectedDate)" class="dialog-jieqi">{{ getJieQiText(selectedDate) }}</span>
          <span v-for="(f, fi) in getDayFestivals(selectedDate)" :key="'df'+fi" class="dialog-festival">{{ f }}</span>
        </div>
        <div style="font-size:12px;color:#909399;margin-top:4px">备忘列表</div>
        <div v-if="yiJi.yi.length || yiJi.ji.length" class="dialog-yiji">
          <div v-if="yiJi.yi.length" class="yiji-row">
            <span class="yiji-label yi">宜</span>
            <span class="yiji-text">{{ yiJi.yi.join(' ') }}</span>
          </div>
          <div v-if="yiJi.ji.length" class="yiji-row">
            <span class="yiji-label ji">忌</span>
            <span class="yiji-text">{{ yiJi.ji.join(' ') }}</span>
          </div>
        </div>
      </template>
      <el-empty v-if="!dateMemos||dateMemos.length===0" description="当天暂无备忘" :image-size="48" />
      <div v-for="m in dateMemos" :key="m.id" class="detail-memo-card" @click="goMemoDetail(m.id)">
        <div class="detail-memo-header">
          <span class="detail-memo-title">{{ m.title }}</span>
          <el-popover :visible="calStatusPopVisible === m.id" placement="bottom" :width="150" trigger="click" @click.stop>
            <template #reference>
              <el-tag v-if="m.status"
                :color="m.status.color" effect="dark" size="small"
                style="border:none;cursor:pointer"
                @click.stop="calStatusPopVisible = calStatusPopVisible === m.id ? 0 : m.id"
              >
                {{ m.status.name }}
              </el-tag>
              <span v-else style="color:#999;cursor:pointer" @click.stop="calStatusPopVisible = m.id">-</span>
            </template>
            <div class="status-pop-list">
              <div v-for="s in statuses" :key="s.id" class="status-pop-item"
                :class="{ active: m.status?.id === s.id }"
                @click.stop="calQuickUpdateStatus(m, s.id)"
              >{{ s.name }}</div>
            </div>
          </el-popover>
        </div>
        <div v-if="m.content" class="detail-memo-content">{{ m.content }}</div>
        <div class="detail-memo-meta">
          <span class="detail-memo-time" :style="{ color: isOverdue(m.due_date) ? '#f56c6c' : '' }">
            <el-icon style="margin-right:2px" :size="13"><Clock /></el-icon>
            {{ m.start_time ? m.start_time.slice(0,16).replace('T',' ') + ' ~ ' : '' }}{{ m.due_date?.slice(0,16)?.replace('T',' ') || '-' }}
          </span>
        </div>
        <div v-if="m.labels?.length || m.channels?.length || m.reminders?.length" class="detail-memo-footer">
          <el-tag v-for="l in m.labels" :key="l.id" size="small" effect="dark" :color="l.color">{{ l.name }}</el-tag>
          <el-tag v-for="c in m.channels" :key="c.id" size="small" type="info">{{ channelLabel(c.type) }}</el-tag>
        </div>
      </div>
    </el-dialog>

    <div class="cal-quote-section">
      <div class="cal-quote-card">
        <div class="cal-quote-bubble">
          <span class="cal-quote-icon">"</span>
          <span class="cal-quote-content" :class="{ 'quote-refreshing': quoteLoading }">{{ currentQuote.text }}</span>
          <span class="cal-quote-icon cal-quote-icon-end">"</span>
        </div>
        <div class="cal-quote-footer">
          <span class="cal-quote-author">—— {{ currentQuote.author }}</span>
          <el-button :icon="Refresh" text size="small" class="cal-quote-refresh" @click="refreshQuote" :loading="quoteLoading" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight, Clock, Loading, Refresh } from '@element-plus/icons-vue'
import { calendarApi, memoApi, statusApi } from '../api'
import { Solar, Lunar } from 'lunar-typescript'

const weekDays = ['一','二','三','四','五','六','日']
const router = useRouter()
const view = ref<'month'|'week'|'day'>('month')
const todayStr = getTodayStr()
const year = ref(new Date().getFullYear())
const month = ref(new Date().getMonth() + 1)
const selectedDate = ref(todayStr)
const monthDays = ref<any[]>([])
const firstDayOfWeek = ref(0)
const viewData = ref<any[]>([])
const loading = ref(false)

const LOCAL_QUOTES = [
  { text: '千里之行，始于足下。', author: '老子' },
  { text: '业精于勤，荒于嬉。', author: '韩愈' },
  { text: '学而不思则罔，思而不学则殆。', author: '孔子' },
  { text: '三人行，必有我师焉。', author: '孔子' },
  { text: '温故而知新，可以为师矣。', author: '孔子' },
  { text: '天行健，君子以自强不息。', author: '《周易》' },
  { text: '知之为知之，不知为不知，是知也。', author: '孔子' },
  { text: '工欲善其事，必先利其器。', author: '孔子' },
  { text: '不积跬步，无以至千里。', author: '荀子' },
  { text: '己所不欲，勿施于人。', author: '孔子' },
  { text: '知之者不如好之者，好之者不如乐之者。', author: '孔子' },
  { text: '博学之，审问之，慎思之，明辨之，笃行之。', author: '《中庸》' },
  { text: '锲而不舍，金石可镂。', author: '荀子' },
  { text: '穷则变，变则通，通则久。', author: '《周易》' },
  { text: '山重水复疑无路，柳暗花明又一村。', author: '陆游' },
  { text: '路漫漫其修远兮，吾将上下而求索。', author: '屈原' },
  { text: '宝剑锋从磨砺出，梅花香自苦寒来。', author: '《警世贤文》' },
  { text: '纸上得来终觉浅，绝知此事要躬行。', author: '陆游' },
  { text: '莫等闲，白了少年头，空悲切。', author: '岳飞' },
  { text: '行到水穷处，坐看云起时。', author: '王维' },
  { text: '海纳百川，有容乃大。', author: '林则徐' },
  { text: '天生我材必有用，千金散尽还复来。', author: '李白' },
  { text: '长风破浪会有时，直挂云帆济沧海。', author: '李白' },
  { text: '少壮不努力，老大徒伤悲。', author: '《长歌行》' },
  { text: '读书破万卷，下笔如有神。', author: '杜甫' },
  { text: '人生自古谁无死，留取丹心照汗青。', author: '文天祥' },
  { text: '欲穷千里目，更上一层楼。', author: '王之涣' },
  { text: '不畏浮云遮望眼，自缘身在最高层。', author: '王安石' },
  { text: '山不在高，有仙则名。', author: '刘禹锡' },
  { text: '前人栽树，后人乘凉。', author: '俗语' },
]

const currentQuote = ref<{ text: string; author: string }>({ text: '', author: '' })
const quoteLoading = ref(false)

function getRandomQuote() {
  const i = Math.floor(Math.random() * LOCAL_QUOTES.length)
  return LOCAL_QUOTES[i]
}

async function fetchRemoteQuote() {
  try {
    const resp = await fetch('https://v1.hitokoto.cn/?c=a&c=b&c=c&c=d&c=e&c=f&c=g&c=h&c=i&c=j&c=k&c=l', { signal: AbortSignal.timeout(5000) })
    if (!resp.ok) throw new Error('fail')
    const data = await resp.json()
    if (data.hitokoto) {
      return { text: data.hitokoto, author: data.from || '佚名' }
    }
  } catch {}
  return null
}

async function refreshQuote() {
  quoteLoading.value = true
  const remote = await fetchRemoteQuote()
  currentQuote.value = remote || getRandomQuote()
  quoteLoading.value = false
}

const dateDetailVisible = ref(false)
const dateMemos = ref<any[]>([])
const calStatusPopVisible = ref(0)
const statuses = ref<any[]>([])

const dateDetailTitle = computed(() => {
  const lunarInfo = getLunarMonthDay(selectedDate.value)
  const jieQi = getJieQiText(selectedDate.value)
  const festivals = getDayFestivals(selectedDate.value)
  let title = `${selectedDate.value} ${getWeekDay(selectedDate.value)}`
  if (lunarInfo) title += ' ' + lunarInfo
  if (jieQi) title += ' ' + jieQi
  if (festivals.length) title += ' ' + festivals.join(' ')
  return title + ' 备忘列表'
})

const headerTitle = computed(() => {
  if (view.value === 'month') return `${year.value}年${month.value}月`
  if (view.value === 'week') {
    const d = new Date(selectedDate.value + 'T12:00:00')
    const start = new Date(d.getFullYear(), 0, 1)
    const days = Math.floor((d.getTime() - start.getTime()) / 86400000)
    const offset = (start.getDay() + 6) % 7
    const wk = Math.floor((days + offset) / 7) + 1
    return `${year.value}年${month.value}月 第${wk}周`
  }
  return selectedDate.value
})

function getTodayStr(): string {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
}

function fmtLocal(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`
}

function getWeekDay(dateStr: string): string {
  return weekDays[new Date(dateStr).getDay() === 0 ? 6 : new Date(dateStr).getDay() - 1]
}

function isWeekend(dateStr: string): boolean {
  const d = new Date(dateStr).getDay()
  return d === 0 || d === 6
}

function getSolar(dateStr: string): Solar {
  const parts = dateStr.split('-').map(Number)
  return Solar.fromYmd(parts[0], parts[1], parts[2])
}

function getSolarFestivals(dateStr: string): string[] {
  return getSolar(dateStr).getFestivals()
}

const lunarCache = new Map<string, Lunar>()
function getLunar(dateStr: string): Lunar {
  if (!lunarCache.has(dateStr)) {
    lunarCache.set(dateStr, getSolar(dateStr).getLunar())
  }
  return lunarCache.get(dateStr)!
}

function getLunarFestivals(dateStr: string): string[] {
  return getLunar(dateStr).getFestivals()
}

function getJieQiText(dateStr: string): string {
  return getLunar(dateStr).getJieQi()
}

function getLunarDayText(dateStr: string): string {
  return getLunar(dateStr).getDayInChinese()
}

function isLunarFirstDay(dateStr: string): boolean {
  return getLunarDayText(dateStr) === '初一'
}

function getLunarMonthDay(dateStr: string): string {
  const l = getLunar(dateStr)
  return l.getMonthInChinese() + '月' + l.getDayInChinese()
}

const yiJi = computed(() => {
  const l = getLunar(selectedDate.value)
  return {
    yi: l.getDayYi() || [],
    ji: l.getDayJi() || [],
  }
})

function getDayFestivals(dateStr: string): string[] {
  const solarFestivals = getSolarFestivals(dateStr)
  const lunarFestivals = getLunarFestivals(dateStr)
  const jieQi = getJieQiText(dateStr)
  const all = [...solarFestivals, ...lunarFestivals]
  if (jieQi) all.push(jieQi)
  return all
}

const channelLabels: Record<string, string> = { wecom: '企业微信', wecom_bot: '企微机器人', dingtalk: '钉钉', email: '邮件', bark: 'Bark', pushplus: 'PushPlus' }
function channelLabel(type: string) { return channelLabels[type] || type }

function isOverdue(dueDate: string | null): boolean {
  if (!dueDate) return false
  return new Date(dueDate) < new Date()
}

function goMemoDetail(id: number) {
  dateDetailVisible.value = false
  router.push(`/memo/${id}`)
}

async function loadStatuses() {
  try {
    const res = await statusApi.list()
    statuses.value = res.data.items || []
  } catch {}
}

async function calQuickUpdateStatus(memo: any, statusId: number) {
  calStatusPopVisible.value = 0
  if (memo.status?.id === statusId) return
  try {
    await memoApi.patchStatus(memo.id, statusId)
    memo.status = statuses.value.find(s => s.id === statusId) || memo.status
    ElMessage.success('状态已更新')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '更新失败')
  }
}

// Mobile detection
const windowWidth = ref(window.innerWidth)
const isMobile = computed(() => windowWidth.value < 768)
function onResize() { windowWidth.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

function goToday() {
  const d = new Date()
  year.value = d.getFullYear()
  month.value = d.getMonth() + 1
  selectedDate.value = getTodayStr()
  loadData()
}

function prev() {
  if (view.value === 'month') { month.value--; if (month.value < 1) { month.value = 12; year.value-- } }
  else { const d = new Date(selectedDate.value + 'T12:00:00'); d.setDate(d.getDate() - (view.value==='week'?7:1)); selectedDate.value = fmtLocal(d) }
  loadData()
}

function next() {
  if (view.value === 'month') { month.value++; if (month.value > 12) { month.value = 1; year.value++ } }
  else { const d = new Date(selectedDate.value + 'T12:00:00'); d.setDate(d.getDate() + (view.value==='week'?7:1)); selectedDate.value = fmtLocal(d) }
  loadData()
}

async function selectDate(date: string) {
  selectedDate.value = date
  try {
    const res = await calendarApi.day(date)
    dateMemos.value = res.data.memos || []
    dateDetailVisible.value = true
  } catch {}
}

async function loadMonth() {
  try {
    const res = await calendarApi.month(year.value, month.value)
    monthDays.value = res.data.days
    firstDayOfWeek.value = res.data.first_day_of_week
  } catch {}
}

async function loadWeekOrDay() {
  loading.value = true
  try {
    const isWeek = view.value === 'week'
    const res = isWeek ? await calendarApi.week(selectedDate.value) : await calendarApi.day(selectedDate.value)
    const weekDayNames = ['周一','周二','周三','周四','周五','周六','周日']
    if (isWeek) {
      viewData.value = (res.data.days || []).map((d: any) => {
        const wd = new Date(d.date).getDay()
        return { ...d, weekday: weekDayNames[wd] }
      })
    } else {
      viewData.value = [{
        date: selectedDate.value,
        weekday: weekDayNames[new Date(selectedDate.value).getDay()],
        memos: res.data.memos || [],
      }]
    }
  } catch {} finally { loading.value = false }
}

async function loadData() {
  lunarCache.clear()
  if (view.value === 'month') await loadMonth()
  else await loadWeekOrDay()
}

watch(view, loadData)
onMounted(() => { loadStatuses(); loadData(); refreshQuote() })
</script>

<style scoped>
.cal-page { padding: 4px; }
@media (min-width: 768px) { .cal-page { padding: 8px 16px; } }

.cal-card {
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 2px 16px rgba(0,0,0,.06);
  padding: 10px 12px;
}
@media (max-width: 767px) { .cal-card { border-radius: 12px; padding: 8px; } }

.cal-toolbar {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 8px; gap: 8px; flex-wrap: wrap;
}
.cal-toolbar-left { display: flex; align-items: center; gap: 8px; }
.cal-toolbar-right { display: flex; align-items: center; gap: 8px; }
.cal-header-title {
  font-size: 14px; font-weight: 700; color: #303133;
  min-width: 100px; text-align: center; white-space: nowrap;
}
@media (min-width: 768px) { .cal-header-title { font-size: 16px; min-width: 120px; } }

.weekday-header {
  display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px;
  font-weight: 600; font-size: 12px;
  padding: 4px 8px; margin-bottom: 2px;
  border-bottom: 1px solid #eef1f6; color: #606266;
}
.weekday-header span { text-align: left; }
.weekend-label { color: #e6a23c; }

.month-view-wrap {  }
.month-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; padding: 0 8px; }

.day-cell {
  border-radius: 6px; padding: 4px 0; min-height: 68px;
  cursor: pointer; overflow: hidden;
  transition: all .18s;
  border: 1px solid transparent;
}
.day-cell:hover {
  background: #f0f5ff;
  transform: translateY(-1px);
  box-shadow: 0 3px 10px rgba(64,158,255,.12);
}
.day-cell.empty { background: #fafbfc; cursor: default; }
.day-cell.empty:hover { background: #fafbfc; transform: none; box-shadow: none; }
.day-cell.day-today {
  background: linear-gradient(135deg, #e6f4ff 0%, #d6edff 100%);
  border-color: #91caff;
}
.day-cell.day-selected {
  background: linear-gradient(135deg, #bae0ff 0%, #91caff 100%);
  border-color: #69b1ff;
}

.day-top {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 4px;
}
.day-num {
  font-size: 13px; font-weight: 600; color: #303133;
  width: 22px; height: 22px; display: flex; align-items: center; justify-content: center;
}
.day-num.day-today-badge {
  background: #1677ff; color: #fff; border-radius: 50%;
}
.day-num.day-weekend { color: #e6a23c; }
.day-num.day-weekend.day-today-badge { color: #fff; }
.day-badge {
  font-size: 10px; font-weight: 600; color: #1677ff;
  background: #e6f4ff; border-radius: 10px;
  padding: 1px 5px; line-height: 16px;
}

.day-lunar { font-size: 11px; line-height: 1.4; }
.day-festival {
  display: block; border-radius: 3px; padding: 1px 4px;
  margin: 1px 0; font-size: 11px; white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis;
}
.day-festival-solar { background: #fff7e6; color: #d48806; }
.day-festival-lunar { background: #fff1f0; color: #cf1322; }
.day-lunar-text { color: #bbb; font-size: 11px; }
.day-lunar-first { color: #d48806; font-weight: 600; }

/* 周/日视图 */
.cal-list-view { min-height: 300px; }
.loading-wrap { text-align: center; padding: 60px 0; color: #bbb; }
.cal-day-group { margin-bottom: 24px; }

.cal-memo-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 14px; margin-bottom: 6px;
  background: #fafbfc; border-radius: 10px; cursor: pointer;
  transition: all .15s;
}
.cal-memo-item:hover {
  background: #f0f5ff;
  transform: translateX(2px);
}
.cal-memo-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
.cal-memo-time { font-size: 12px; font-weight: 500; white-space: nowrap; flex-shrink: 0; }
.cal-memo-title {
  font-size: 14px; font-weight: 500; color: #303133;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}

.view-day-header {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  margin-bottom: 10px; padding: 0 2px;
}
.view-date { font-size: 18px; font-weight: 700; color: #303133; }
.view-weekday { font-size: 13px; color: #909399; }
.view-jieqi { color: #d46b08; font-size: 13px; font-weight: 500; }
.view-lunar { color: #bbb; font-size: 12px; }
.view-festival { color: #cf1322; font-size: 12px; }

@media (max-width: 767px) {
  .weekday-header { padding: 4px; }
  .month-grid { padding: 0 4px; }
  .day-cell { padding: 4px 0; min-height: 56px; }
  .day-num { font-size: 12px; width: 20px; height: 20px; }
  .day-lunar { font-size: 10px; }
  .day-badge { font-size: 10px; padding: 0 5px; }
  .day-festival { font-size: 10px; }
  .cal-memo-item { padding: 10px 12px; }
  .cal-memo-title { font-size: 13px; }
  .view-date { font-size: 16px; }
  .cal-card { padding: 8px; }
  .cal-page { padding: 4px; }
}

/* 日期详情弹窗 */
.dialog-title { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.dialog-date { font-size: 20px; font-weight: 700; color: #303133; }
.dialog-weekday { font-size: 14px; color: #909399; }
.dialog-lunar { font-size: 13px; color: #bbb; }
.dialog-jieqi { font-size: 13px; color: #d46b08; font-weight: 500; }
.dialog-festival { font-size: 12px; color: #cf1322; background: #fff1f0; padding: 2px 6px; border-radius: 4px; }

.dialog-yiji { margin-top: 6px; font-size: 12px; }
.yiji-row { display: flex; align-items: baseline; gap: 6px; margin-bottom: 2px; }
.yiji-label { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 4px; font-size: 11px; font-weight: 600; flex-shrink: 0; }
.yiji-label.yi { background: #f6ffed; color: #52c41a; }
.yiji-label.ji { background: #fff2f0; color: #f5222d; }
.yiji-text { color: #606266; line-height: 1.6; }

.detail-memo-card {
  padding: 14px; border-radius: 10px; cursor: pointer;
  margin-bottom: 8px; background: #fafbfc;
  transition: all .15s;
}
.detail-memo-card:hover { background: #f0f5ff; transform: translateX(2px); }
.detail-memo-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.detail-memo-title { font-weight: 600; font-size: 15px; color: #303133; }
.detail-memo-content {
  font-size: 13px; color: #666; margin: 6px 0; line-height: 1.6;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.detail-memo-meta { font-size: 12px; color: #999; margin-top: 6px; display: flex; gap: 8px; align-items: center; }
.detail-memo-time { color: #999; display: flex; align-items: center; }
.detail-memo-footer { margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }

/* 状态弹窗 */
.status-pop-list { display: flex; flex-direction: column; gap: 4px; }
.status-pop-item {
  padding: 10px 14px; border-radius: 8px; font-size: 13px;
  color: #303133; background: #f5f7fa; cursor: pointer;
  text-align: center; transition: all .15s;
}
.status-pop-item:hover { background: #e6f0ff; }
.status-pop-item.active { background: #409eff; color: #fff; }

.cal-quote-section {
  padding: 10px 0;
}
.cal-quote-card {
  background: linear-gradient(135deg, #d8cff0, #c4daf8);
  border-radius: 16px; padding: 14px 16px 8px;
  box-shadow: 0 2px 12px rgba(102, 80, 248, 0.08);
}
.cal-quote-bubble {
  display: flex; align-items: flex-start; gap: 4px;
}
.cal-quote-icon {
  font-size: 28px; color: #bbaeff; line-height: 1; flex-shrink: 0;
  font-family: Georgia, serif;
}
.cal-quote-icon-end {
  align-self: flex-end; margin-bottom: -2px;
}
.cal-quote-content {
  flex: 1; font-size: 15px; color: #444;
  line-height: 1.7; text-align: center;
  transition: opacity .3s;
}
.cal-quote-content.quote-refreshing { opacity: 0.4; }
.cal-quote-footer {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  margin-top: 8px;
}
.cal-quote-author {
  font-size: 13px; color: #999;
}
.cal-quote-refresh {
  flex-shrink: 0; font-size: 15px; opacity: 0.5;
}
.cal-quote-refresh:hover { opacity: 1; }
</style>
