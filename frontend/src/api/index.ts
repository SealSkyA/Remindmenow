import api from './client'

export const authApi = {
  register: (data: { email?: string; phone?: string; password: string }) =>
    api.post('/auth/register', data),
  login: (data: { account: string; password: string }) =>
    api.post('/auth/login', data),
  logout: () => api.post('/auth/logout'),
  refresh: (refresh_token: string) =>
    api.post('/auth/refresh', null, { params: { refresh_token } }),
}

export const memoApi = {
  list: (params?: Record<string, any>) =>
    api.get('/memos', { params }),
  create: (data: any) => api.post('/memos', data),
  get: (id: number) => api.get(`/memos/${id}`),
  update: (id: number, data: any) => api.put(`/memos/${id}`, data),
  delete: (id: number) => api.delete(`/memos/${id}`),
  restore: (id: number) => api.post(`/memos/${id}/restore`),
  patchStatus: (id: number, status_id: number) => api.put(`/memos/${id}`, { status_id }),
  statistics: () => api.get('/memos/statistics'),
  addComment: (memoId: number, data: { content: string }) =>
    api.post(`/memos/${memoId}/comments`, data),
}

export const calendarApi = {
  month: (year: number, month: number) =>
    api.get('/calendar/month', { params: { year, month } }),
  week: (date: string) =>
    api.get('/calendar/week', { params: { date } }),
  day: (date: string) =>
    api.get('/calendar/day', { params: { date } }),
}

export const reminderApi = {
  list: (memoId?: number) =>
    api.get('/reminders', { params: memoId ? { memo_id: memoId } : {} }),
  create: (memoId: number, data: { remind_at: string }) =>
    api.post('/reminders', data, { params: { memo_id: memoId } }),
  delete: (id: number) => api.delete(`/reminders/${id}`),
  toggle: (id: number) => api.patch(`/reminders/${id}/toggle`),
  snooze: (id: number, minutes: number) =>
    api.post(`/reminders/${id}/snooze`, { minutes }),
}

export const channelApi = {
  list: () => api.get('/channels'),
  create: (data: { type: string; config: Record<string, any> }) =>
    api.post('/channels', data),
  update: (id: number, data: any) => api.put(`/channels/${id}`, data),
  delete: (id: number) => api.delete(`/channels/${id}`),
  verify: (id: number) => api.post(`/channels/${id}/verify`),
}

export const statusApi = {
  list: () => api.get('/statuses'),
  create: (data: { name: string; color: string }) =>
    api.post('/statuses', data),
  update: (id: number, data: { name?: string; color?: string }) =>
    api.put(`/statuses/${id}`, data),
  delete: (id: number) => api.delete(`/statuses/${id}`),
}

export const labelApi = {
  list: () => api.get('/labels'),
  create: (data: { name: string; color: string }) =>
    api.post('/labels', data),
  update: (id: number, data: { name?: string; color?: string }) =>
    api.put(`/labels/${id}`, data),
  delete: (id: number) => api.delete(`/labels/${id}`),
}

export const userApi = {
  getMe: () => api.get('/users/me'),
  updateMe: (data: any) => api.put('/users/me', data),
  changePassword: (data: { old_password: string; new_password: string }) =>
    api.put('/users/me/password', data),
  forceChangePassword: (data: { new_password: string }) =>
    api.put('/users/me/force-change-password', data),
  getNotifications: (params?: any) =>
    api.get('/users/me/notifications', { params }),
  markRead: (id: number) => api.patch(`/users/me/notifications/${id}/read`),
  clearNotifications: () => api.delete('/users/me/notifications'),
  setDnd: (data: { is_enabled: boolean; start_time?: string; end_time?: string }) =>
    api.patch('/users/me/dnd', data),
  getDnd: () => api.get('/users/me/dnd'),
}

export const adminApi = {
  listUsers: (params?: any) => api.get('/admin/users', { params }),
  activate: (id: number) => api.put(`/admin/users/${id}/activate`),
  deactivate: (id: number) => api.put(`/admin/users/${id}/deactivate`),
  setExpiry: (id: number, expires_at: string | null) =>
    api.put(`/admin/users/${id}/expiry`, { expires_at }),
  resetPassword: (id: number) =>
    api.put(`/admin/users/${id}/reset-password`),
}
