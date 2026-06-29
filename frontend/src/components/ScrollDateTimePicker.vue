<template>
  <div class="scroll-picker-overlay" @click.self="$emit('cancel')">
    <div class="scroll-picker-card">
      <div class="picker-header">
        <span class="picker-cancel" @click="$emit('cancel')">取消</span>
        <span class="picker-title">选择开始时间</span>
        <div class="picker-header-right">
          <span class="picker-mode-toggle" @click="showNative = !showNative">
            {{ showNative ? '滑轮选择' : '手动输入' }}
          </span>
          <span class="picker-confirm" @click="handleConfirm">保存</span>
        </div>
      </div>
      <template v-if="!showNative">
        <div class="picker-weekday">{{ weekdayLabel }}</div>
        <div class="picker-quick-days">
          <div v-for="qd in quickDays" :key="qd.key"
            class="quick-day-item" :class="{ active: qd.isSelected, today: qd.label === '今天' }"
            @click="jumpToDay(qd.date)">
            <span class="quick-day-label">{{ qd.label }}</span>
            <span class="quick-day-weekday">周{{ qd.weekday }}</span>
          </div>
        </div>
        <div v-if="selYiJi" class="picker-yiji">
          <div v-if="selYiJi.yi.length" class="picker-yiji-line">
            <span class="picker-yiji-tag yi">宜</span>
            <span>{{ selYiJi.yi.join(' ') }}</span>
          </div>
          <div v-if="selYiJi.ji.length" class="picker-yiji-line">
            <span class="picker-yiji-tag ji">忌</span>
            <span>{{ selYiJi.ji.join(' ') }}</span>
          </div>
        </div>
        <div class="picker-columns">
          <div class="picker-column" ref="yearCol">
            <div class="picker-highlight"></div>
            <div class="picker-list" @scroll="onScroll('year', $event)">
              <div class="picker-spacer"></div>
              <div v-for="y in years" :key="y" class="picker-item" :class="{ active: y === sel.year }">{{ y }}年</div>
              <div class="picker-spacer"></div>
            </div>
          </div>
          <div class="picker-column" ref="monthCol">
            <div class="picker-highlight"></div>
            <div class="picker-list" @scroll="onScroll('month', $event)">
              <div class="picker-spacer"></div>
              <div v-for="m in months" :key="m" class="picker-item" :class="{ active: m === sel.month }">{{ pad(m) }}月</div>
              <div class="picker-spacer"></div>
            </div>
          </div>
          <div class="picker-column" ref="dayCol">
            <div class="picker-highlight"></div>
            <div class="picker-list" @scroll="onScroll('day', $event)">
              <div class="picker-spacer"></div>
              <div v-for="d in daysInMonth" :key="d" class="picker-item" :class="{ active: d === sel.day }">{{ pad(d) }}日</div>
              <div class="picker-spacer"></div>
            </div>
          </div>
          <div class="picker-column picker-column-time" ref="hourCol">
            <div class="picker-highlight picker-highlight-time"></div>
            <div class="picker-list" @scroll="onScroll('hour', $event)">
              <div class="picker-spacer"></div>
              <div v-for="h in 24" :key="h-1" class="picker-item" :class="{ active: h-1 === sel.hour }">{{ pad(h-1) }}时</div>
              <div class="picker-spacer"></div>
            </div>
          </div>
          <div class="picker-column picker-column-time" ref="minuteCol">
            <div class="picker-highlight picker-highlight-time"></div>
            <div class="picker-list" @scroll="onScroll('minute', $event)">
              <div class="picker-spacer"></div>
              <div v-for="m in 60" :key="m-1" class="picker-item" :class="{ active: m-1 === sel.minute }">{{ pad(m-1) }}分</div>
              <div class="picker-spacer"></div>
            </div>
          </div>
        </div>
        <div class="picker-hint">上下滑动并点击数值选择时间</div>
      </template>
      <template v-else>
        <div class="native-picker-area">
           <el-date-picker ref="nativePickerRef" v-model="nativeDate" type="datetime" placeholder="选择日期时间" style="width:100%" teleported popper-class="scroll-picker-popper" @change="onNativeChange" />
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { Solar, Lunar } from 'lunar-typescript'

const props = defineProps<{ modelValue: Date | string | null; visible: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: Date]; cancel: []; confirm: [value: Date] }>()

const WEEKDAY_NAMES = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']

const pad = (n: number) => String(n).padStart(2, '0')

const yearCol = ref<HTMLElement>()
const monthCol = ref<HTMLElement>()
const dayCol = ref<HTMLElement>()
const hourCol = ref<HTMLElement>()
const minuteCol = ref<HTMLElement>()

const showNative = ref(false)
const nativeDate = ref<Date | null>(null)
const nativePickerRef = ref<any>(null)

const selYiJi = computed(() => {
  const s = sel.value
  const solar = Solar.fromYmd(s.year, s.month, s.day)
  const lunar = solar.getLunar()
  return {
    yi: lunar.getDayYi() || [],
    ji: lunar.getDayJi() || [],
  }
})

const currentYear = new Date().getFullYear()
const years = Array.from({ length: 51 }, (_, i) => currentYear - 25 + i)
const months = Array.from({ length: 12 }, (_, i) => i + 1)

const WEEKDAY_SHORT = ['日', '一', '二', '三', '四', '五', '六']

const quickDays = computed(() => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return Array.from({ length: 14 }, (_, i) => {
    const d = new Date(today.getTime() + i * 86400000)
    return {
      key: `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`,
      date: d,
      year: d.getFullYear(),
      month: d.getMonth() + 1,
      day: d.getDate(),
      weekday: WEEKDAY_SHORT[d.getDay()],
      label: i === 0 ? '今天' : i === 1 ? '明天' : `${d.getMonth() + 1}/${d.getDate()}`,
      isSelected: d.getFullYear() === sel.value.year &&
                  d.getMonth() + 1 === sel.value.month &&
                  d.getDate() === sel.value.day,
    }
  })
})

const ITEM_H = 44

const daysInMonth = computed(() => {
  const d = new Date(sel.value.year, sel.value.month, 0)
  return d.getDate()
})

const weekdayLabel = computed(() => {
  const d = new Date(sel.value.year, sel.value.month - 1, sel.value.day)
  return `${sel.value.year}年${sel.value.month}月${sel.value.day}日 ${WEEKDAY_NAMES[d.getDay()]}`
})

function nowValues() {
  const n = new Date()
  return {
    year: n.getFullYear(),
    month: n.getMonth() + 1,
    day: n.getDate(),
    hour: n.getHours(),
    minute: n.getMinutes(),
  }
}

const sel = ref(nowValues())

function clampDay() {
  const max = daysInMonth.value
  if (sel.value.day > max) sel.value.day = max
}

watch(() => sel.value.month, clampDay)
watch(() => sel.value.year, clampDay)

function initFromDate(d: Date) {
  sel.value.year = d.getFullYear()
  sel.value.month = d.getMonth() + 1
  sel.value.day = d.getDate()
  sel.value.hour = d.getHours()
  sel.value.minute = d.getMinutes()
  clampDay()
}

function selToDate() {
  return new Date(sel.value.year, sel.value.month - 1, sel.value.day, sel.value.hour, sel.value.minute, 0)
}

function jumpToDay(d: Date) {
  sel.value.year = d.getFullYear()
  sel.value.month = d.getMonth() + 1
  sel.value.day = d.getDate()
  clampDay()
  nextTick(() => scrollAll())
}

function colIndex(col: string, value: number): number {
  if (col === 'year') {
    const i = years.indexOf(value)
    return i < 0 ? 0 : i
  }
  if (col === 'month' || col === 'day') return value - 1
  return value
}

function scrollTo(col: string, value: number) {
  const refs: Record<string, HTMLElement | undefined> = {
    year: yearCol.value, month: monthCol.value, day: dayCol.value,
    hour: hourCol.value, minute: minuteCol.value,
  }
  const el = refs[col]
  if (!el) return
  const list = el.querySelector('.picker-list') as HTMLElement
  if (!list) return
  const index = colIndex(col, value)
  list.scrollTo({ top: index * ITEM_H, behavior: 'instant' })
}

function scrollAll(col?: string) {
  if (col !== 'year') scrollTo('year', sel.value.year)
  if (col !== 'month') scrollTo('month', sel.value.month)
  if (col !== 'day') scrollTo('day', sel.value.day)
  if (col !== 'hour') scrollTo('hour', sel.value.hour)
  if (col !== 'minute') scrollTo('minute', sel.value.minute)
}

let scrollTimer: ReturnType<typeof setTimeout> | null = null

function onScroll(col: string, e: Event) {
  const target = e.target as HTMLElement
  const index = Math.round(target.scrollTop / ITEM_H)
  let value: number
  if (col === 'year') {
    value = years[Math.min(index, years.length - 1)]
  } else if (col === 'month') {
    value = Math.max(1, Math.min(12, index + 1))
  } else if (col === 'day') {
    value = Math.max(1, Math.min(daysInMonth.value, index + 1))
  } else if (col === 'hour') {
    value = Math.max(0, Math.min(23, index))
  } else {
    value = Math.max(0, Math.min(59, index))
  }
  ;(sel.value as any)[col] = value
  if (col === 'year' || col === 'month') {
    clampDay()
    nextTick(() => scrollAll(col))
  }
  if (scrollTimer) clearTimeout(scrollTimer)
  scrollTimer = setTimeout(() => {
    target.scrollTo({ top: index * ITEM_H, behavior: 'smooth' })
  }, 80)
}

function onNativeChange(val: Date | null) {
  if (!val) return
  initFromDate(val)
}

watch(showNative, (v) => {
  if (v) {
    nativeDate.value = selToDate()
    nextTick(() => {
      nativePickerRef.value?.focus()
    })
  }
})

onMounted(() => {
  showNative.value = false
  const d = props.modelValue ? new Date(props.modelValue) : new Date()
  initFromDate(d)
  nativeDate.value = d
  nextTick(() => scrollAll())
})

function handleConfirm() {
  const d = selToDate()
  emit('update:modelValue', d)
  emit('confirm', d)
}
</script>

<style scoped>
.scroll-picker-overlay {
  position: fixed; inset: 0; z-index: 2060;
  background: rgba(0,0,0,.4);
  display: flex; align-items: flex-end; justify-content: center;
}
.scroll-picker-card {
  width: 100%; max-width: 480px;
  background: #f0ebf8;
  border-radius: 16px 16px 0 0;
  padding-bottom: env(safe-area-inset-bottom, 12px);
  animation: slideUp .25s ease;
}
@keyframes slideUp { from { transform: translateY(100%) } to { transform: translateY(0) } }
.picker-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 18px 10px;
  border-bottom: 1px solid #e0d8f0;
}
.picker-cancel { color: #888; font-size: 15px; cursor: pointer }
.picker-title { font-size: 16px; font-weight: 600; color: #333 }
.picker-header-right { display: flex; align-items: center; gap: 14px; }
.picker-mode-toggle {
  font-size: 13px; color: #1677ff; cursor: pointer; user-select: none;
}
.picker-confirm { color: #1677ff; font-size: 15px; font-weight: 600; cursor: pointer }
.picker-weekday {
  text-align: center; font-size: 15px; font-weight: 600; color: #555;
  padding: 10px 18px 4px;
}
.picker-quick-days {
  display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px;
  padding: 8px 10px;
}
.quick-day-item {
  display: flex; flex-direction: column; align-items: center;
  padding: 4px 2px; border-radius: 8px;
  cursor: pointer; user-select: none;
  transition: background .15s;
}
.quick-day-item.active {
  background: #1677ff; color: #fff;
}
.quick-day-item.today {
  border: 1px solid #1677ff;
}
.quick-day-item.today.active {
  border-color: transparent;
}
.quick-day-label { font-size: 12px; font-weight: 500; line-height: 1.3; }
.quick-day-weekday { font-size: 10px; opacity: 0.7; line-height: 1.3; }
.quick-day-item.active .quick-day-weekday { opacity: 1; }
.picker-yiji {
  font-size: 13px; color: #606266; padding: 0 14px 4px;
  text-align: left;
}
.picker-yiji-line { display: flex; align-items: baseline; gap: 6px; margin-bottom: 2px; }
.picker-yiji-tag { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 4px; font-size: 11px; font-weight: 600; flex-shrink: 0; }
.picker-yiji-tag.yi { background: #f6ffed; color: #52c41a; }
.picker-yiji-tag.ji { background: #fff2f0; color: #f5222d; }
.picker-columns {
  display: flex; justify-content: center; gap: 4px;
  padding: 12px 12px 16px; position: relative;
}
.picker-column {
  flex: 1; max-width: 90px; position: relative; height: 220px;
}
.picker-highlight {
  position: absolute; top: 50%; left: 4px; right: 4px;
  height: 44px; transform: translateY(-50%);
  background: #fff; border-radius: 10px;
  z-index: 0; pointer-events: none;
  box-shadow: 0 1px 4px rgba(0,0,0,.06);
}
.picker-highlight-time {
  background: #e8f4fd;
  box-shadow: 0 1px 4px rgba(22,119,255,.1);
}
.picker-column-time .picker-item.active {
  color: #1677ff;
}
.picker-list {
  height: 100%; overflow-y: auto;
  scroll-snap-type: y mandatory;
  -webkit-overflow-scrolling: touch;
  position: relative; z-index: 1;
  scrollbar-width: none;
}
.picker-list::-webkit-scrollbar { display: none }
.picker-spacer { height: 88px }
.picker-item {
  height: 44px; display: flex; align-items: center; justify-content: center;
  scroll-snap-align: center;
  font-size: 17px; color: #999;
  transition: color .15s, font-weight .15s;
  user-select: none;
}
.picker-item.active { color: #333; font-weight: 600; font-size: 18px }
.picker-hint {
  text-align: center; font-size: 12px; color: #aaa;
  padding: 0 18px 12px;
}
.native-picker-area {
  padding: 20px 18px 24px;
}
</style>

<style>
.scroll-picker-popper {
  z-index: 3000 !important;
}
</style>
