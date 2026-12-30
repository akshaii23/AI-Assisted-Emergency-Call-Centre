import { useState } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import { StatCard } from '../components/common/StatCard'
import { IncidentQueue } from '../components/dashboard/IncidentQueue'
import { IncidentDetail } from '../components/dashboard/IncidentDetail'
import { DashboardMap } from '../components/dashboard/DashboardMap'
import { ErrorMessage } from '../components/common/ErrorMessage'
import type { Incident } from '../types/index'

export function DashboardPage() {
  const { summary, loading, error, refresh } = useDashboard()
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const incidents: Incident[] = summary?.incident_queue ?? []

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {error && <div className="p-4"><ErrorMessage message={error} /></div>}

      {/* Stat cards */}
      <div className="px-5 py-4 grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 shrink-0">
        <StatCard label="Total"          value={summary?.total_incidents ?? 0}         variant="navy"  loading={loading} />
        <StatCard label="New"            value={summary?.new_incidents ?? 0}           variant="blue"  loading={loading} />
        <StatCard label="Critical"       value={summary?.critical_review_count ?? 0}   variant="red"   loading={loading} />
        <StatCard label="Urgent"         value={summary?.urgent_review_count ?? 0}     variant="amber" loading={loading} />
        <StatCard label="Resolved"       value={summary?.resolved_incidents ?? 0}      variant="green" loading={loading} />
        <StatCard label="Needs Review"   value={summary?.needs_human_review_count ?? 0} variant="red"  loading={loading} />
      </div>

      {/* Main content */}
      <div className="flex-1 flex overflow-hidden px-5 pb-5 gap-4">
        {/* Queue */}
        <div className="w-72 bg-[var(--panel)] rounded-xl overflow-hidden flex flex-col border border-[var(--line)] shrink-0">
          <div className="px-3 py-2.5 border-b border-[var(--line)] flex items-center justify-between">
            <span className="font-heading font-semibold text-sm text-[var(--ink)]">Incident Queue</span>
            <button
              onClick={refresh}
              className="text-xs text-[var(--mute)] hover:text-calldesk-blue transition-colors"
              title="Refresh"
            >
              ↻
            </button>
          </div>
          <div className="flex-1 overflow-y-auto">
            <IncidentQueue
              incidents={incidents}
              selectedId={selectedId}
              onSelect={inc => setSelectedId(inc.id)}
              loading={loading}
            />
          </div>
        </div>

        {/* Detail panel */}
        <div className="flex-1 bg-[var(--panel)] rounded-xl overflow-hidden border border-[var(--line)] flex flex-col">
          <div className="px-4 py-2.5 border-b border-[var(--line)]">
            <span className="font-heading font-semibold text-sm text-[var(--ink)]">Incident Detail</span>
          </div>
          <div className="flex-1 overflow-hidden">
            <IncidentDetail
              incidentId={selectedId}
              onUpdated={refresh}
            />
          </div>
        </div>

        {/* Map */}
        <div className="w-72 shrink-0 flex flex-col gap-4">
          <div className="bg-[var(--panel)] rounded-xl p-3 border border-[var(--line)]">
            <div className="font-heading font-semibold text-sm text-[var(--ink)] mb-2">Location Map</div>
            <DashboardMap incidents={incidents} heightPx={280} />
          </div>
        </div>
      </div>
    </div>
  )
}

export default DashboardPage
