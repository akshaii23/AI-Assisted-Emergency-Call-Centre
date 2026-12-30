import { useRef, useState } from 'react'
import { validateAudioFile, DEFAULT_MAX_MB, DEFAULT_ALLOWED_MIME } from '../../utils/audioUtils'

interface AudioUploaderProps {
  onFileSelected: (file: File) => void
  maxMb?: number
  allowedMime?: string[]
}

export function AudioUploader({ onFileSelected, maxMb = DEFAULT_MAX_MB, allowedMime = DEFAULT_ALLOWED_MIME }: AudioUploaderProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const { valid, error: err } = validateAudioFile(file, maxMb, allowedMime)
    if (!valid) {
      setError(err ?? 'Invalid file.')
      return
    }
    setError(null)
    onFileSelected(file)
  }

  return (
    <div className="space-y-2">
      <input
        ref={inputRef}
        type="file"
        accept="audio/wav,audio/mpeg,audio/webm,audio/ogg"
        className="hidden"
        onChange={handleChange}
      />
      <button
        onClick={() => inputRef.current?.click()}
        className="flex items-center gap-2 px-5 py-2.5 rounded-xl border-2 border-calldesk-blue text-calldesk-blue font-semibold text-sm hover:bg-blue-50 transition-colors"
      >
        📂 Upload Audio
      </button>
      {error && (
        <p role="alert" className="text-xs text-calldesk-red">{error}</p>
      )}
    </div>
  )
}
