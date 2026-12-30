interface StatCardProps {
  label: string
  value: number | string
  variant?: 'red' | 'amber' | 'teal' | 'blue' | 'navy' | 'green'
  loading?: boolean
}

const BORDER_CLASSES: Record<NonNullable<StatCardProps['variant']>, string> = {
  red:   'border-l-calldesk-red',
  amber: 'border-l-amber',
  teal:  'border-l-teal',
  blue:  'border-l-calldesk-blue',
  navy:  'border-l-navy',
  green: 'border-l-green-500',
}

export function StatCard({ label, value, variant = 'navy', loading = false }: StatCardProps) {
  return (
    <div className={`bg-[var(--panel)] rounded-xl p-4 border-l-4 ${BORDER_CLASSES[variant]} shadow-sm`}>
      <div className="text-xs text-[var(--mute)] font-medium uppercase tracking-wide mb-1">{label}</div>
      {loading ? (
        <div className="h-8 w-16 bg-[var(--line)] rounded animate-pulse" />
      ) : (
        <div className="font-heading font-bold text-2xl text-[var(--ink)]">{value}</div>
      )}
    </div>
  )
}
