/**
 * Axios instance for CallDesk AI backend communication.
 * Injects the Supabase JWT on every request.
 * On 401 response: signs out and redirects to /login.
 */
import axios, { type AxiosInstance } from 'axios'
import { supabase } from '../context/AuthContext'

export const api: AxiosInstance = axios.create({
  baseURL: (import.meta.env.VITE_API_URL as string) ?? 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
})

// Inject JWT
api.interceptors.request.use(
  async (config) => {
    const { data: { session } } = await supabase.auth.getSession()
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Handle auth failures
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      await supabase.auth.signOut()
      const path = window.location.pathname + window.location.search
      window.location.href = `/login?redirect=${encodeURIComponent(path)}`
    }
    return Promise.reject(error)
  }
)

export default api
