interface ErrorMessageProps {
  message: string
  onDismiss?: () => void
}

export function ErrorMessage({ message, onDismiss }: ErrorMessageProps) {
  return (
    <div role="alert" className="flex items-start gap-3 bg-red-50 border border-red-300 rounded-lg p-3">
      <span className="text-calldesk-red mt-0.5">⚠</span>
      <p className="text-sm text-calldesk-red flex-1">{message}</p>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="text-calldesk-red hover:opacity-70 text-xs font-medium"
          aria-label="Dismiss error"
        >
          ✕
        </button>
      )}
    </div>
  )
}
