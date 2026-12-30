import { useIncidents } from '../hooks/useIncidents'
import { IncidentFilters } from '../components/incidents/IncidentFilters'
import { IncidentTable } from '../components/incidents/IncidentTable'
import { ErrorMessage } from '../components/common/ErrorMessage'

export function IncidentsPage() {
  const { incidents, total, loading, error, filters, setFilters, setPage } = useIncidents()

  const totalPages = Math.max(1, Math.ceil(total / filters.page_size))

  return (
    <div className="px-5 py-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-heading font-bold text-xl text-[var(--ink)]">Incident Records</h1>
          <p className="text-xs text-[var(--mute)]">{total} total incidents</p>
        </div>
      </div>

      {error && <ErrorMessage message={error} />}

      <IncidentFilters filters={filters} onChange={setFilters} />

      <IncidentTable
        incidents={incidents}
        loading={loading}
        search={filters.search ?? ''}
        onSearchChange={s => setFilters({ search: s || undefined })}
      />

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm">
        <div className="text-[var(--mute)] text-xs">
          Page {filters.page} of {totalPages}
        </div>
        <div className="flex gap-2">
          <button
            disabled={filters.page <= 1}
            onClick={() => setPage(filters.page - 1)}
            className="px-3 py-1.5 rounded-lg border border-[var(--line)] text-[var(--ink)] text-xs hover:bg-[var(--bg)] disabled:opacity-40 transition-colors"
          >
            ← Previous
          </button>
          <button
            disabled={filters.page >= totalPages}
            onClick={() => setPage(filters.page + 1)}
            className="px-3 py-1.5 rounded-lg border border-[var(--line)] text-[var(--ink)] text-xs hover:bg-[var(--bg)] disabled:opacity-40 transition-colors"
          >
            Next →
          </button>
        </div>
      </div>
    </div>
  )
}

export default IncidentsPage
