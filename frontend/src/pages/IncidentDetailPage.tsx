import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import type { IncidentFull } from '../types/index'
import { incidentsService } from '../services/incidents.service'
import { IncidentDetailPanel } from '../components/incidents/IncidentDetailPanel'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ErrorMessage } from '../components/common/ErrorMessage'

export function IncidentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [incident, setIncident] = useState<IncidentFull | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    if (!id) return
    setLoading(true)
    setError(null)
    try {
      const res = await incidentsService.get(id)
      setIncident(res.data as IncidentFull)
    } catch {
      setError('Could not load incident. It may not exist or you may not have access.')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => { load() }, [load])

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <LoadingSpinner size="lg" />
      </div>
    )
  }

  if (error || !incident) {
    return (
      <div className="px-5 py-5 space-y-4">
        <button
          onClick={() => navigate('/incidents')}
          className="text-sm text-calldesk-blue hover:underline"
        >
          ← Back to incidents
        </button>
        <ErrorMessage message={error ?? 'Incident not found.'} />
      </div>
    )
  }

  return (
    <div className="px-5 py-5">
      <div className="mb-5">
        <button
          onClick={() => navigate('/incidents')}
          className="text-sm text-[var(--mute)] hover:text-calldesk-blue transition-colors"
        >
          ← Back to incidents
        </button>
      </div>
      <IncidentDetailPanel incident={incident} onUpdated={load} />
    </div>
  )
}

export default IncidentDetailPage
