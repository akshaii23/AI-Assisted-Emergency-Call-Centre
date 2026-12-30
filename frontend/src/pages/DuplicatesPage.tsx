import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { PriorityBadge } from '../components/common/PriorityBadge'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { formatRelative } from '../utils/dateUtils'
import type { Incident } from '../types/index'

interface DuplicatePair {
  incident: Incident
  duplicate_of: Incident
  matched_fields: string[]
  similarity_score: number
}

export function DuplicatesPage() {
  const [pairs, setPairs] = useState<DuplicatePair[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.get('/api/duplicates')
      .then(res => setPairs(res.data as DuplicatePair[]))
      .catch(() => setError('Failed to load duplicate reports.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="flex items-center justify-center py-20"><LoadingSpinner size="lg" /></div>
  if (error) return <div className="p-5"><ErrorMessage message={error} /></div>

  if (pairs.length === 0) {
    return (
      <div className="flex items-center justify-center h-full">
        <EmptyState icon="✅" title="No duplicate incidents" message="No incidents have been flagged as possible duplicates." />
      </div>
    )
  }

  function typeLabel(t: string) {
    return t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
  }

  return (
    <div className="px-5 py-5 space-y-4">
      <div>
        <h1 className="font-heading font-bold text-xl text-[var(--ink)]">Duplicate Reports</h1>
        <p className="text-xs text-[var(--mute)]">{pairs.length} possible duplicate pair{pairs.length !== 1 ? 's' : ''}</p>
      </div>

      <div className="space-y-4">
        {pairs.map((pair, i) => (
          <div key={i} className="bg-[var(--panel)] rounded-xl border border-amber-300 p-4 space-y-3">
            <div className="flex items-center gap-2 text-amber-700 font-semibold text-sm">
              ⚠ Possible duplicate incident detected.
              {pair.similarity_score != null && (
                <span className="text-xs font-normal text-amber-600">({Math.round(pair.similarity_score * 100)}% similar)</span>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {[pair.incident, pair.duplicate_of].map((inc, idx) => (
                <div key={idx} className="bg-[var(--bg)] rounded-lg p-3 space-y-2 text-sm">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-xs text-[var(--mute)]">{inc.id.slice(0, 8)}</span>
                    <PriorityBadge priority={inc.priority_suggestion} />
                    {idx === 0 && <span className="text-xs bg-calldesk-blue text-white px-1.5 py-0.5 rounded-full">Newer</span>}
                    {idx === 1 && <span className="text-xs bg-gray-400 text-white px-1.5 py-0.5 rounded-full">Original</span>}
                  </div>
                  <div className="font-semibold text-[var(--ink)]">{typeLabel(inc.incident_type)}</div>
                  <div className="text-xs text-[var(--mute)]">{inc.location_text ?? 'No location'}</div>
                  <div className="text-xs text-[var(--mute)]">{formatRelative(inc.created_at)}</div>
                  <Link to={`/incidents/${inc.id}`} className="text-xs text-calldesk-blue hover:underline font-medium">
                    View incident →
                  </Link>
                </div>
              ))}
            </div>

            {pair.matched_fields && pair.matched_fields.length > 0 && (
              <div className="text-xs text-[var(--mute)]">
                Matched on: {pair.matched_fields.join(', ')}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default DuplicatesPage
