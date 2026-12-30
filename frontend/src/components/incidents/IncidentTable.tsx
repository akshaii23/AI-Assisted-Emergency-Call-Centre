import { useNavigate } from 'react-router-dom'
import type { Incident } from '../../types/index'
import { PriorityBadge } from '../common/PriorityBadge'
import { StatusBadge } from '../common/StatusBadge'
import { LoadingSpinner } from '../common/LoadingSpinner'
import { EmptyState } from '../common/EmptyState'
import { formatRelative } from '../../utils/dateUtils'

interface IncidentTableProps {
  incidents: Incident[]
  loading: boolean
  search: string
  onSearchChange: (s: string) => void
}

function typeLabel(t: string) {
  return t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function IncidentTable({ incidents, loading, search, onSearchChange }: IncidentTableProps) {
  const navigate = useNavigate()

  return (
    <div className="bg-[var(--panel)] rounded-xl border border-[var(--line)] overflow-hidden">
      {/* Search bar */}
      <div className="px-4 py-3 border-b border-[var(--line)]">
        <input
          type="text"
          value={search}
          onChange={e => onSearchChange(e.target.value)}
          placeholder="Search by ID or location…"
          className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--bg)] text-[var(--ink)] focus:outline-none focus:ring-1 focus:ring-calldesk-blue"
        />
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16">
          <LoadingSpinner />
        </div>
      ) : incidents.length === 0 ? (
        <EmptyState icon="🔍" title="No incidents found" message="Try adjusting your filters." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-[var(--bg)] border-b border-[var(--line)]">
              <tr>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">ID</th>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Category</th>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Location</th>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Priority</th>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Status</th>
                <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Reported</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--line)]">
              {incidents.map(inc => (
                <tr
                  key={inc.id}
                  onClick={() => navigate(`/incidents/${inc.id}`)}
                  className="cursor-pointer hover:bg-[var(--bg)] transition-colors"
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-xs text-[var(--mute)]">{inc.id.slice(0, 8)}</span>
                      {inc.needs_human_review && (
                        <span className="text-xs bg-calldesk-red text-white px-1.5 rounded-full font-semibold">!</span>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3 font-medium text-[var(--ink)]">{typeLabel(inc.incident_type)}</td>
                  <td className="px-4 py-3 text-[var(--mute)] max-w-xs truncate">{inc.location_text ?? '—'}</td>
                  <td className="px-4 py-3"><PriorityBadge priority={inc.priority_suggestion} /></td>
                  <td className="px-4 py-3"><StatusBadge status={inc.status} /></td>
                  <td className="px-4 py-3 text-xs text-[var(--mute)]">{formatRelative(inc.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
