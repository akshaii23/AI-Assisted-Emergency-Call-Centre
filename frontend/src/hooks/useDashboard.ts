import { useCallback, useEffect, useRef, useState } from 'react'
import type { DashboardSummary } from '../types/index'
import { dashboardService } from '../services/dashboard.service'

export function useDashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetch = useCallback(async () => {
    try {
      const res = await dashboardService.summary()
      setSummary(res.data as DashboardSummary)
      setError(null)
    } catch {
      setError('Failed to load dashboard data.')
    } finally {
      setLoading(false)
    }
  }, [])

  const startPolling = useCallback(() => {
    fetch()
    intervalRef.current = setInterval(fetch, 30_000)
  }, [fetch])

  const stopPolling = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current)
  }, [])

  useEffect(() => {
    startPolling()

    const handleVisibility = () => {
      if (document.visibilityState === 'hidden') {
        stopPolling()
      } else {
        startPolling()
      }
    }
    document.addEventListener('visibilitychange', handleVisibility)

    return () => {
      stopPolling()
      document.removeEventListener('visibilitychange', handleVisibility)
    }
  }, [startPolling, stopPolling])

  return { summary, loading, error, refresh: fetch }
}
