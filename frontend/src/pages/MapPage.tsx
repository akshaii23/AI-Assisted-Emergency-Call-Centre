import { useEffect, useState } from 'react'
import type { Incident, PaginatedResponse } from '../types/index'
import { incidentsService } from '../services/incidents.service'
import { IncidentMap } from '../components/map/IncidentMap'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'

export function MapPage() {
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    incidentsService.list({ coordinates_verified: true, page: 1, page_size: 200 })
      .then(res => {
        const data = res.data as PaginatedResponse<Incident>
        setIncidents(data.items)
      })
      .catch(() => setError('Failed to load map data.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="flex items-center justify-center py-20"><LoadingSpinner size="lg" /></div>
  }

  if (error) {
    return <div className="p-5"><ErrorMessage message={error} /></div>
  }

  if (incidents.length === 0) {
    return (
      <div className="flex items-center justify-center h-full">
        <EmptyState icon="🗺" title="No verified locations" message="Incidents with operator-verified coordinates will appear here." />
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col">
      <div className="px-5 py-3 shrink-0 border-b border-[var(--line)]">
        <span className="text-xs text-[var(--mute)]">{incidents.length} verified location{incidents.length !== 1 ? 's' : ''} shown</span>
      </div>
      <div className="flex-1">
        <IncidentMap incidents={incidents} />
      </div>
    </div>
  )
}

export default MapPage
