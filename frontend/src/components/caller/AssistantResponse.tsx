interface AssistantResponseProps {
  text: string | null
  audioUrl: string | null
}

export function AssistantResponse({ text, audioUrl }: AssistantResponseProps) {
  if (!text && !audioUrl) return null

  return (
    <div className="bg-blue-50 border border-calldesk-blue rounded-xl p-4 space-y-3">
      <div className="flex items-center gap-2">
        <div className="w-7 h-7 rounded-full bg-calldesk-blue flex items-center justify-center shrink-0">
          <span className="text-white text-xs font-bold">AI</span>
        </div>
        <span className="text-sm font-semibold text-calldesk-blue">Assistant</span>
      </div>
      {text && <p className="text-sm text-navy">{text}</p>}
      {audioUrl && (
        <audio controls src={audioUrl} autoPlay className="w-full mt-2" />
      )}
    </div>
  )
}
