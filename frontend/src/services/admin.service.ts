import { api } from './api'

export const adminService = {
  listUsers:  ()                              => api.get('/api/admin/users'),
  createUser: (body: unknown)                 => api.post('/api/admin/users', body),
  updateUser: (id: string, body: unknown)     => api.patch(`/api/admin/users/${id}`, body),
}
