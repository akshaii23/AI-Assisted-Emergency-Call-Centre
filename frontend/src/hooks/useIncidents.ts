import { useCallback, useEffect, useState } from 'react'
import type { FilterState, Incident, PaginatedResponse } from '../types/index'
import { incidentsService } from '../services/incidents.service'

export function useIncidents(initialFilters?: Partial<FilterState>) {
  const [incidents, setIncidents]   = useState<Incident[]>([])
  const [total, setTotal]           = useState(0)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState<string | null>(null)
  const [filters, setFiltersState]  = useState<FilterState>({
    page: 1,
    page_size: 20,
    ...initialFilters,
  })

  const load = useCallback(async (f: FilterState) => {
    setLoading(true)
    setError(null)
    try {
      const params: Record<string, unknown> = {
        page:      f.page,
        page_size: f.page_size,
      }
      if (f.status)              params.status = f.status
      if (f.incident_type)       params.incident_type = f.incident_type
      if (f.priority_suggestion) params.priority_suggestion = f.priority_suggestion
      if (f.date_from)           params.date_from = f.date_from
      if (f.date_to)             params.date_to   = f.date_to
      if (f.search)              params.search    = f.search

      const res = await incidentsService.list(params)
      const data = res.data as PaginatedResponse<Incident>
      setIncidents(data.items)
      setTotal(data.total)
    } catch {
      setError('Failed to load incidents.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load(filters) }, [filters, load])

  const setFilters = useCallback((update: Partial<FilterState>) => {
    setFiltersState(prev => ({ ...prev, ...update, page: update.page ?? 1 }))
  }, [])

  const setPage = useCallback((page: number) => {
    setFiltersState(prev => ({ ...prev, page }))
  }, [])

  return { incidents, total, loading, error, filters, setFilters, setPage, refresh: () => load(filters) }
}
