import type { PrioritySuggestion } from '../types/index'

export function getPriorityLabel(p: PrioritySuggestion): string {
  switch (p) {
    case 'critical_review':     return 'Critical Review'
    case 'urgent_review':       return 'Urgent Review'
    case 'routine_review':      return 'Routine Review'
    case 'uncertain_incomplete': return 'Uncertain/Incomplete'
  }
}

export function getPriorityColour(p: PrioritySuggestion): string {
  switch (p) {
    case 'critical_review':     return '#d62839'
    case 'urgent_review':       return '#e8920c'
    case 'routine_review':      return '#0f8b8d'
    case 'uncertain_incomplete': return '#2f5bd8'
  }
}

export function getPriorityBorderClass(p: PrioritySuggestion): string {
  switch (p) {
    case 'critical_review':     return 'border-l-4 border-red-600'
    case 'urgent_review':       return 'border-l-4 border-amber-500'
    case 'routine_review':      return 'border-l-4 border-teal-600'
    case 'uncertain_incomplete': return 'border-l-4 border-blue-600'
  }
}

export function getPriorityBadgeClass(p: PrioritySuggestion): string {
  switch (p) {
    case 'critical_review':     return 'bg-red-100 text-red-800'
    case 'urgent_review':       return 'bg-amber-100 text-amber-800'
    case 'routine_review':      return 'bg-teal-100 text-teal-800'
    case 'uncertain_incomplete': return 'bg-blue-100 text-blue-800'
  }
}
