import { api } from './api'

export const incidentsService = {
  list:      (params?: Record<string, unknown>) => api.get('/api/incidents', { params }),
  get:       (id: string)                       => api.get(`/api/incidents/${id}`),
  patch:     (id: string, body: unknown)        => api.patch(`/api/incidents/${id}`, body),
  addAction: (id: string, body: unknown)        => api.post(`/api/incidents/${id}/actions`, body),
}
