<template>
  <el-container class="app-root">
    <!-- 桌面侧边栏 -->
    <el-aside v-if="!isMobile" class="app-sidebar" :style="{width: isTablet ? '180px' : '220px'}">
      <SidebarMenu />
    </el-aside>

    <el-container class="app-right" :style="isMobile ? { paddingBottom: '56px' } : {}">
      <el-header class="app-header">
        <div class="header-left">
          <span class="header-title">{{ pageTitle }}</span>
        </div>
        <div class="header-actions">
          <el-badge :value="unreadCount" :hidden="unreadCount===0" @click="showNotifications">
            <el-button :icon="Bell" circle size="small" />
          </el-badge>
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="28">{{ auth.user?.nickname?.[0] || 'U' }}</el-avatar>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="channels">通知通道</el-dropdown-item>
                <el-dropdown-item command="statuses">状态定义</el-dropdown-item>
                <el-dropdown-item command="labels">标签定义</el-dropdown-item>
                <el-dropdown-item command="dnd">勿扰模式</el-dropdown-item>
                <el-dropdown-item command="trash">删除记录</el-dropdown-item>
                <el-dropdown-item v-if="auth.user?.role==='admin'" command="adminUsers">用户管理</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="app-main" :style="isMobile ? { padding: '8px' } : {}">
        <router-view />
      </el-main>
    </el-container>

    <!-- 移动端底部标签栏 -->
    <BottomTabBar v-if="isMobile" />

    <el-dialog v-model="notifVisible" :width="isMobile ? '95%' : '500px'">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span style="font-size:16px;font-weight:600">通知消息</span>
          <el-button text type="danger" size="small" @click="handleClearNotifs">清空全部</el-button>
        </div>
      </template>
      <div v-if="notifications.length===0" class="notif-empty">暂无通知</div>
      <div v-for="n in notifications" :key="n.id" class="notif-item" :style="{opacity: n.is_read ? 0.5 : 1}" @click="goMemo(n)">
        <div class="notif-title">{{ n.title }}</div>
        <div class="notif-summary">{{ n.summary }}</div>
        <div class="notif-time">{{ n.created_at?.slice(0,16)?.replace('T',' ') }}</div>
      </div>
    </el-dialog>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Bell } from '@element-plus/icons-vue'
import { useAuthStore } from '../../stores/auth'
import { userApi } from '../../api'
import SidebarMenu from './SidebarMenu.vue'
import BottomTabBar from './BottomTabBar.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const pageTitle = computed(() => {
  const p = route.path
  if (p === '/') return '待办总览'
  if (p === '/calendar') return '日历视图'
  if (p === '/yiji') return '宜忌事宜'
  if (p === '/trash') return '删除记录'
  if (p === '/settings/profile') return '个人信息'
  if (p === '/settings/channels') return '通知通道'
  if (p === '/settings/statuses') return '状态定义'
  if (p === '/settings/labels') return '标签定义'
  if (p === '/settings/dnd') return '勿扰模式'
  if (p === '/admin/users') return '用户管理'
  if (p.startsWith('/memo/')) return '备忘详情'
  return '即刻提醒'
})

const windowWidth = ref(window.innerWidth)
const isMobile = computed(() => windowWidth.value < 768)
const isTablet = computed(() => windowWidth.value >= 768 && windowWidth.value < 1024)

function onResize() { windowWidth.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

const unreadCount = ref(0)
const notifications = ref<any[]>([])
const notifVisible = ref(false)

async function loadNotifs() {
  try {
    const res = await userApi.getNotifications()
    unreadCount.value = res.data.unread
    notifications.value = res.data.items || []
  } catch {}
}

function showNotifications() { loadNotifs(); notifVisible.value = true }
function goMemo(n: any) { notifVisible.value = false; if (n.memo_id) router.push(`/memo/${n.memo_id}`) }
async function handleClearNotifs() {
  try {
    await userApi.clearNotifications()
    notifications.value = []
    unreadCount.value = 0
  } catch {}
}
async function handleCommand(cmd: string) {
  if (cmd === 'logout') { await auth.logout(); router.push('/login') }
  else if (cmd === 'profile') router.push('/settings/profile')
  else if (cmd === 'channels') router.push('/settings/channels')
  else if (cmd === 'statuses') router.push('/settings/statuses')
  else if (cmd === 'labels') router.push('/settings/labels')
  else if (cmd === 'dnd') router.push('/settings/dnd')
  else if (cmd === 'trash') router.push('/trash')
  else if (cmd === 'adminUsers') router.push('/admin/users')
}

onMounted(async () => { await auth.fetchUser(); loadNotifs() })
watch(() => route.path, loadNotifs)
</script>

<style scoped>
.app-root { height: 100vh; overflow: hidden; }
.app-sidebar { height: 100vh; overflow-y: auto; overflow-x: hidden; background: #001529; flex-shrink: 0; }
.app-right { flex-direction: column; overflow: hidden; flex: 1; min-width: 0; }
.app-header {
  height: 48px; min-height: 48px;
  display: flex; align-items: center; justify-content: space-between;
  background: #fff; padding: 0 12px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
  z-index: 10; position: relative;
}
@media (min-width: 768px) { .app-header { padding: 0 24px; height: 60px; min-height: 60px; } }
.header-left { display: flex; align-items: center; gap: 8px; }
.header-title { font-size: 16px; font-weight: 600; white-space: nowrap; }
@media (min-width: 768px) { .header-title { font-size: 16px; font-weight: 500; } }
.header-actions { display: flex; align-items: center; gap: 12px; }
.user-info { cursor: pointer; display: flex; align-items: center; }
.app-main { background: linear-gradient(180deg, #f8fafc 0%, #f0f2f5 100%); padding: 12px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; -webkit-overflow-scrolling: touch; }
@media (min-width: 768px) { .app-main { padding: 12px; } }
.notif-empty { text-align: center; color: #999; padding: 40px 0; }
.notif-item { padding: 12px; border-bottom: 1px solid #f0f0f0; cursor: pointer; }
.notif-title { font-weight: 500; }
.notif-summary { font-size: 13px; color: #666; margin-top: 4px; }
.notif-time { font-size: 12px; color: #999; margin-top: 4px; }
</style>
