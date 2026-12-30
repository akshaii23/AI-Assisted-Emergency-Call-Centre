import { api } from './api'

export const analyticsService = {
  categories: ()                              => api.get('/api/analytics/categories'),
  priorities: ()                              => api.get('/api/analytics/priorities'),
  statuses:   ()                              => api.get('/api/analytics/statuses'),
  trends:     (period: string, n: number)     => api.get('/api/analytics/trends', { params: { period, n } }),
}
