import { api } from './api'

export const callsService = {
  createSession: ()                           => api.post('/api/test-calls'),
  uploadAudio:   (id: string, form: FormData) => api.post(`/api/test-calls/${id}/audio`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  process:    (id: string) => api.post(`/api/test-calls/${id}/process`),
  getSession: (id: string) => api.get(`/api/test-calls/${id}`),
}
