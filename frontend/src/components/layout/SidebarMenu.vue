<template>
  <div>
    <div class="sidebar-brand">
      <el-icon :size="22" style="margin-right:6px"><Timer /></el-icon>
      即刻提醒
    </div>
    <el-menu
      :default-active="route.path"
      background-color="#001529"
      text-color="#ffffff99"
      active-text-color="#fff"
      router
      style="border-right:none"
      @select="emit('navigate')"
    >
      <el-menu-item index="/">
        <el-icon><Odometer /></el-icon>
        <span>待办总览</span>
      </el-menu-item>
      <el-menu-item index="/calendar">
        <el-icon><Calendar /></el-icon>
        <span>日历视图</span>
      </el-menu-item>
      <el-menu-item index="/yiji">
        <el-icon><Sunny /></el-icon>
        <span>宜忌事宜</span>
      </el-menu-item>
      <el-menu-item index="/settings/profile">
        <el-icon><User /></el-icon>
        <span>个人信息</span>
      </el-menu-item>
      <el-menu-item index="/settings/channels">
        <el-icon><Message /></el-icon>
        <span>通知通道</span>
      </el-menu-item>
      <el-menu-item index="/settings/statuses">
        <el-icon><Flag /></el-icon>
        <span>状态定义</span>
      </el-menu-item>
      <el-menu-item index="/settings/labels">
        <el-icon><CollectionTag /></el-icon>
        <span>标签定义</span>
      </el-menu-item>
      <el-menu-item index="/settings/dnd">
        <el-icon><Moon /></el-icon>
        <span>勿扰模式</span>
      </el-menu-item>
      <el-menu-item index="/trash">
        <el-icon><Delete /></el-icon>
        <span>删除记录</span>
      </el-menu-item>
      <el-menu-item v-if="auth.user?.role==='admin'" index="/admin/users">
        <el-icon><Setting /></el-icon>
        <span>用户管理</span>
      </el-menu-item>
    </el-menu>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const auth = useAuthStore()
const emit = defineEmits<{ navigate: [] }>()
</script>

<style scoped>
.sidebar-brand {
  height: 56px; display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 17px; font-weight: bold;
  border-bottom: 1px solid rgba(255,255,255,0.1);
  position: sticky; top: 0; background: #001529; z-index: 1;
}
</style>
