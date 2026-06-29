<template>
  <div class="auth-page">
    <div class="auth-bg"></div>
    <div class="auth-container" style="text-align:center">
      <p style="color:#909399">正在跳转...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
const router = useRouter()
onMounted(() => router.replace('/login'))
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #f0f5ff;
  position: relative;
  overflow: hidden;
  padding: 16px;
  box-sizing: border-box;
}
.auth-bg {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(64, 158, 255, 0.12) 0%, transparent 60%),
    radial-gradient(ellipse 60% 80% at 80% 90%, rgba(64, 158, 255, 0.10) 0%, transparent 60%);
}
</style>
