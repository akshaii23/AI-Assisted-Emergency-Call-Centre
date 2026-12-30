interface EmptyStateProps {
  icon?: string
  title: string
  message?: string
}

export function EmptyState({ icon = '📭', title, message }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="text-4xl mb-3">{icon}</div>
      <div className="font-heading font-semibold text-[var(--ink)] text-lg mb-1">{title}</div>
      {message && <p className="text-sm text-[var(--mute)] max-w-xs">{message}</p>}
    </div>
  )
}
