import { useEffect, useRef, useState } from 'react'

interface AudioPlayerProps {
  blob?: Blob | null
  url?: string | null
  label?: string
}

export function AudioPlayer({ blob, url, label = 'Your recording' }: AudioPlayerProps) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null)
  const prevBlobRef = useRef<Blob | null>(null)

  useEffect(() => {
    if (blob && blob !== prevBlobRef.current) {
      if (objectUrl) URL.revokeObjectURL(objectUrl)
      const u = URL.createObjectURL(blob)
      prevBlobRef.current = blob
      setObjectUrl(u)
    }
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [blob])

  const src = url ?? objectUrl
  if (!src) return null

  return (
    <div className="space-y-1">
      <div className="text-xs text-[var(--mute)]">{label}</div>
      <audio controls src={src} className="w-full" />
    </div>
  )
}
