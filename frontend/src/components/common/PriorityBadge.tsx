import type { PrioritySuggestion } from '../../types/index'
import { getPriorityLabel, getPriorityBadgeClass } from '../../utils/priorityUtils'

export function PriorityBadge({ priority }: { priority: PrioritySuggestion }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold ${getPriorityBadgeClass(priority)}`}>
      {getPriorityLabel(priority)}
    </span>
  )
}
