import { useEffect, useState } from 'react'
import type { CategoryCount, PriorityCount, StatusCount, TrendPoint } from '../types/index'
import { analyticsService } from '../services/analytics.service'
import { CategoryChart } from '../components/analytics/CategoryChart'
import { PriorityChart } from '../components/analytics/PriorityChart'
import { StatusChart } from '../components/analytics/StatusChart'
import { TrendChart } from '../components/analytics/TrendChart'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ErrorMessage } from '../components/common/ErrorMessage'

export function AnalyticsPage() {
  const [categories, setCategories] = useState<CategoryCount[]>([])
  const [priorities, setPriorities] = useState<PriorityCount[]>([])
  const [statuses, setStatuses]     = useState<StatusCount[]>([])
  const [trends, setTrends]         = useState<TrendPoint[]>([])
  const [trendPeriod, setTrendPeriod] = useState<'day' | 'week' | 'month'>('day')
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    Promise.all([
      analyticsService.categories(),
      analyticsService.priorities(),
      analyticsService.statuses(),
    ])
      .then(([c, p, s]) => {
        setCategories(c.data as CategoryCount[])
        setPriorities(p.data as PriorityCount[])
        setStatuses(s.data as StatusCount[])
      })
      .catch(() => setError('Failed to load analytics.'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    analyticsService.trends(trendPeriod, 30)
      .then(res => setTrends(res.data as TrendPoint[]))
      .catch(() => {/* non-fatal */})
  }, [trendPeriod])

  if (loading) return <div className="flex items-center justify-center py-20"><LoadingSpinner size="lg" /></div>
  if (error)   return <div className="p-5"><ErrorMessage message={error} /></div>

  const total    = categories.reduce((s, c) => s + c.count, 0)
  const critical = priorities.find(p => p.priority_suggestion === 'critical_review')?.count ?? 0
  const resolved = statuses.find(s => s.status === 'resolved')?.count ?? 0
  const newCount = statuses.find(s => s.status === 'new')?.count ?? 0

  return (
    <div className="px-5 py-5 space-y-6">
      <h1 className="font-heading font-bold text-xl text-[var(--ink)]">Analytics</h1>

      {/* Summary tiles */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: 'Total Incidents', value: total,    colour: 'border-l-navy' },
          { label: 'New',             value: newCount,  colour: 'border-l-calldesk-blue' },
          { label: 'Critical',        value: critical,  colour: 'border-l-calldesk-red' },
          { label: 'Resolved',        value: resolved,  colour: 'border-l-green-500' },
        ].map(c => (
          <div key={c.label} className={`bg-[var(--panel)] rounded-xl p-4 border-l-4 ${c.colour} shadow-sm`}>
            <div className="text-xs text-[var(--mute)] font-medium uppercase tracking-wide mb-1">{c.label}</div>
            <div className="font-heading font-bold text-2xl text-[var(--ink)]">{c.value}</div>
          </div>
        ))}
      </div>

      {/* Charts grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)]">
          <div className="font-heading font-semibold text-sm text-[var(--ink)] mb-3">Incidents by Category</div>
          <CategoryChart data={categories} />
        </div>

        <div className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)]">
          <div className="font-heading font-semibold text-sm text-[var(--ink)] mb-3">Incidents by Priority</div>
          <PriorityChart data={priorities} />
        </div>

        <div className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)]">
          <div className="font-heading font-semibold text-sm text-[var(--ink)] mb-3">Incidents by Status</div>
          <StatusChart data={statuses} />
        </div>

        <div className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)]">
          <div className="font-heading font-semibold text-sm text-[var(--ink)] mb-3">Incident Trend</div>
          <TrendChart data={trends} period={trendPeriod} onPeriodChange={setTrendPeriod} />
        </div>
      </div>
    </div>
  )
}

export default AnalyticsPage
