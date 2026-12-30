import type { CallSessionStatus } from '../../types/index'
import { LoadingSpinner } from '../common/LoadingSpinner'

interface ProcessingStatusProps {
  status: CallSessionStatus | 'submitting' | null
  error?: string | null
}

const STEPS: { key: CallSessionStatus | 'submitting'; label: string }[] = [
  { key: 'pending',      label: 'Audio uploaded' },
  { key: 'transcribing', label: 'Transcribing audio' },
  { key: 'analysing',    label: 'Analysing with AI' },
  { key: 'completed',    label: 'Complete' },
]

const ORDER: Record<string, number> = {
  submitting:  0,
  pending:     1,
  transcribing:2,
  analysing:   3,
  completed:   4,
  partial:     4,
  pending_ai:  3,
  failed:      -1,
}

export function ProcessingStatus({ status, error }: ProcessingStatusProps) {
  if (!status) return null

  const currentOrder = ORDER[status] ?? 0
  const isFailed = status === 'failed'

  return (
    <div className="bg-[var(--bg)] rounded-xl p-4 space-y-3">
      <div className="text-sm font-semibold text-[var(--ink)]">Processing call…</div>
      <ol className="space-y-2">
        {STEPS.map(({ key, label }) => {
          const stepOrder = ORDER[key] ?? 0
          const done    = !isFailed && currentOrder > stepOrder
          const active  = !isFailed && currentOrder === stepOrder
          const failed  = isFailed && stepOrder <= currentOrder

          return (
            <li key={key} className="flex items-center gap-3">
              <div className="w-5 h-5 flex items-center justify-center shrink-0">
                {done    && <span className="text-teal font-bold text-sm">✓</span>}
                {active  && <LoadingSpinner size="sm" />}
                {failed  && <span className="text-calldesk-red font-bold text-sm">✗</span>}
                {!done && !active && !failed && (
                  <div className="w-3 h-3 rounded-full border-2 border-[var(--line)]" />
                )}
              </div>
              <span className={`text-sm ${done ? 'text-teal' : active ? 'text-[var(--ink)] font-semibold' : 'text-[var(--mute)]'}`}>
                {label}
              </span>
            </li>
          )
        })}
      </ol>
      {isFailed && error && (
        <p className="text-xs text-calldesk-red">{error}</p>
      )}
    </div>
  )
}
