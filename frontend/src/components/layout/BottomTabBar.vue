<template>
  <div class="bottom-tab-bar">
    <div
      v-for="tab in tabs"
      :key="tab.path"
      class="tab-item"
      :class="{ active: route.path === tab.path || route.path.startsWith(tab.path + '/') }"
      @click="$router.push(tab.path)"
    >
      <el-icon :size="22"><component :is="tab.icon" /></el-icon>
      <span class="tab-label">{{ tab.label }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { Odometer, Calendar, Sunny, User } from '@element-plus/icons-vue'

const route = useRoute()

const tabs = [
  { path: '/', label: '待办', icon: Odometer },
  { path: '/calendar', label: '日历', icon: Calendar },
  { path: '/yiji', label: '宜忌', icon: Sunny },
  { path: '/settings/profile', label: '我的', icon: User },
]
</script>

<style scoped>
.bottom-tab-bar {
  display: flex;
  background: #fff;
  border-top: 1px solid #eee;
  padding-bottom: env(safe-area-inset-bottom, 0);
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  height: 56px;
  box-shadow: 0 -2px 8px rgba(0,0,0,0.06);
}
.tab-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  color: #999;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  transition: color 0.2s;
}
.tab-item.active { color: #409eff; }
.tab-label { font-size: 10px; line-height: 1; }
</style>
