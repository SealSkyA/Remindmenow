import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../pages/LoginPage.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    redirect: '/login',
  },
  {
    path: '/',
    component: () => import('../components/layout/AppLayout.vue'),
    children: [
      { path: '', name: 'Dashboard', component: () => import('../pages/DashboardPage.vue') },
      { path: 'calendar', name: 'Calendar', component: () => import('../pages/CalendarPage.vue') },
      { path: 'yiji', name: 'YiJi', component: () => import('../pages/YiJiPage.vue') },
      { path: 'memo/:id', name: 'MemoDetail', component: () => import('../pages/MemoDetailPage.vue') },
      { path: 'trash', name: 'Trash', component: () => import('../pages/TrashPage.vue') },
      { path: 'settings/profile', name: 'Profile', component: () => import('../pages/settings/ProfilePage.vue') },
      { path: 'settings/channels', name: 'Channels', component: () => import('../pages/settings/ChannelConfigPage.vue') },
      { path: 'settings/statuses', name: 'Statuses', component: () => import('../pages/settings/StatusManagePage.vue') },
      { path: 'settings/labels', name: 'Labels', component: () => import('../pages/settings/LabelManagePage.vue') },
      { path: 'settings/dnd', name: 'Dnd', component: () => import('../pages/settings/DndSettingsPage.vue') },
      { path: 'admin/users', name: 'AdminUsers', component: () => import('../pages/settings/AdminUsersPage.vue'), meta: { requiresAuth: true, admin: true } },
    ],
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.guest && token) {
    next('/')
  } else if (to.meta.admin) {
    const auth = useAuthStore()
    if (auth.user?.role !== 'admin') {
      next('/')
    } else {
      next()
    }
  } else {
    next()
  }
})

export default router
