import type { Incident } from '../../types/index'
import { PriorityBadge } from '../common/PriorityBadge'
import { StatusBadge } from '../common/StatusBadge'
import { formatRelative } from '../../utils/dateUtils'
import { EmptyState } from '../common/EmptyState'

const PRIORITY_ORDER: Record<string, number> = {
  critical_review: 0,
  urgent_review:   1,
  routine_review:  2,
  uncertain_incomplete: 3,
}

interface IncidentQueueProps {
  incidents: Incident[]
  selectedId: string | null
  onSelect: (incident: Incident) => void
  loading?: boolean
}

function incidentTypeLabel(t: string) {
  return t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function IncidentQueue({ incidents, selectedId, onSelect, loading }: IncidentQueueProps) {
  const sorted = [...incidents].sort((a, b) => {
    const pd = (PRIORITY_ORDER[a.priority_suggestion] ?? 9) - (PRIORITY_ORDER[b.priority_suggestion] ?? 9)
    if (pd !== 0) return pd
    return new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
  })

  if (loading) {
    return (
      <div className="space-y-2 p-2">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="h-14 bg-[var(--bg)] rounded-lg animate-pulse" />
        ))}
      </div>
    )
  }

  if (sorted.length === 0) {
    return <EmptyState icon="✅" title="No incidents" message="All clear — no incidents in the queue." />
  }

  return (
    <ul className="divide-y divide-[var(--line)]" role="listbox" aria-label="Incident queue">
      {sorted.map(inc => (
        <li
          key={inc.id}
          role="option"
          aria-selected={inc.id === selectedId}
          tabIndex={0}
          onClick={() => onSelect(inc)}
          onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && onSelect(inc)}
          className={`px-3 py-3 cursor-pointer transition-colors hover:bg-[var(--bg)] focus:outline-none focus:bg-[var(--bg)] ${
            inc.id === selectedId ? 'bg-soft border-l-2 border-l-calldesk-blue' : ''
          }`}
        >
          <div className="flex items-start gap-2">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className="text-xs font-mono text-[var(--mute)]">{inc.id.slice(0, 8)}</span>
                {inc.needs_human_review && (
                  <span className="text-xs bg-calldesk-red text-white px-1.5 py-0 rounded-full font-semibold">! Review</span>
                )}
              </div>
              <div className="text-sm font-medium text-[var(--ink)] truncate">{incidentTypeLabel(inc.incident_type)}</div>
              <div className="text-xs text-[var(--mute)] truncate">{inc.location_text ?? 'Location unknown'}</div>
            </div>
            <div className="flex flex-col items-end gap-1 shrink-0">
              <PriorityBadge priority={inc.priority_suggestion} />
              <StatusBadge status={inc.status} />
              <span className="text-xs text-[var(--mute)]">{formatRelative(inc.created_at)}</span>
            </div>
          </div>
        </li>
      ))}
    </ul>
  )
}
