import type { FilterState, IncidentStatus, IncidentType, PrioritySuggestion } from '../../types/index'

interface IncidentFiltersProps {
  filters: FilterState
  onChange: (update: Partial<FilterState>) => void
}

const STATUS_OPTIONS: { value: IncidentStatus | ''; label: string }[] = [
  { value: '', label: 'All statuses' },
  { value: 'new',       label: 'New' },
  { value: 'reviewing', label: 'Reviewing' },
  { value: 'verified',  label: 'Verified' },
  { value: 'resolved',  label: 'Resolved' },
  { value: 'closed',    label: 'Closed' },
]

const PRIORITY_OPTIONS: { value: PrioritySuggestion | ''; label: string }[] = [
  { value: '', label: 'All priorities' },
  { value: 'critical_review',     label: 'Critical Review' },
  { value: 'urgent_review',       label: 'Urgent Review' },
  { value: 'routine_review',      label: 'Routine Review' },
  { value: 'uncertain_incomplete', label: 'Uncertain/Incomplete' },
]

const TYPE_OPTIONS: { value: IncidentType | ''; label: string }[] = [
  { value: '', label: 'All categories' },
  { value: 'road_accident',    label: 'Road Accident' },
  { value: 'medical_emergency', label: 'Medical Emergency' },
  { value: 'fire',             label: 'Fire' },
  { value: 'natural_disaster', label: 'Natural Disaster' },
  { value: 'crime_security',   label: 'Crime/Security' },
  { value: 'other_unknown',    label: 'Other/Unknown' },
]

export function IncidentFilters({ filters, onChange }: IncidentFiltersProps) {
  const cls = 'text-xs border border-[var(--line)] rounded-lg px-2 py-1.5 bg-[var(--bg)] text-[var(--ink)] focus:outline-none focus:ring-1 focus:ring-calldesk-blue'

  return (
    <div className="flex flex-wrap gap-2 items-center">
      <select
        value={filters.incident_type ?? ''}
        onChange={e => onChange({ incident_type: e.target.value as IncidentType || undefined })}
        className={cls}
      >
        {TYPE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>

      <select
        value={filters.priority_suggestion ?? ''}
        onChange={e => onChange({ priority_suggestion: e.target.value as PrioritySuggestion || undefined })}
        className={cls}
      >
        {PRIORITY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>

      <select
        value={filters.status ?? ''}
        onChange={e => onChange({ status: e.target.value as IncidentStatus || undefined })}
        className={cls}
      >
        {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>

      <input
        type="date"
        value={filters.date_from ?? ''}
        onChange={e => onChange({ date_from: e.target.value || undefined })}
        placeholder="From date"
        className={cls}
      />
      <input
        type="date"
        value={filters.date_to ?? ''}
        onChange={e => onChange({ date_to: e.target.value || undefined })}
        placeholder="To date"
        className={cls}
      />
    </div>
  )
}
