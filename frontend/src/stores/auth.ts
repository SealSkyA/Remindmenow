import { defineStore } from 'pinia'
import { ref } from 'vue'
import { authApi, userApi } from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<any>(null)
  const isLoggedIn = ref(!!localStorage.getItem('access_token'))

  async function login(account: string, password: string) {
    const res = await authApi.login({ account, password })
    localStorage.setItem('access_token', res.data.access_token)
    localStorage.setItem('refresh_token', res.data.refresh_token)
    isLoggedIn.value = true
    await fetchUser()
    return res.data.force_password_change
  }

  async function register(data: { email?: string; phone?: string; password: string }) {
    const res = await authApi.register(data)
    localStorage.setItem('access_token', res.data.access_token)
    localStorage.setItem('refresh_token', res.data.refresh_token)
    isLoggedIn.value = true
    await fetchUser()
  }

  async function fetchUser() {
    try {
      const res = await userApi.getMe()
      user.value = res.data
    } catch { /* ignored */ }
  }

  async function logout() {
    try { await authApi.logout() } catch { /* ignored */ }
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    isLoggedIn.value = false
    user.value = null
  }

  return { user, isLoggedIn, login, register, fetchUser, logout }
})
