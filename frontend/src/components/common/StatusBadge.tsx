import type { IncidentStatus } from '../../types/index'

const STATUS_CLASSES: Record<IncidentStatus, string> = {
  new:       'bg-blue-100 text-blue-800',
  reviewing: 'bg-amber-100 text-amber-800',
  verified:  'bg-teal-100 text-teal-800',
  resolved:  'bg-green-100 text-green-800',
  closed:    'bg-gray-100 text-gray-700',
}

const STATUS_LABELS: Record<IncidentStatus, string> = {
  new:       'New',
  reviewing: 'Reviewing',
  verified:  'Verified',
  resolved:  'Resolved',
  closed:    'Closed',
}

export function StatusBadge({ status }: { status: IncidentStatus }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold ${STATUS_CLASSES[status]}`}>
      {STATUS_LABELS[status]}
    </span>
  )
}
