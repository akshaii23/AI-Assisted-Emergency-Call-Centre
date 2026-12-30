import { useEffect, useRef } from 'react'
import { useAudioRecorder } from '../../hooks/useAudioRecorder'

interface AudioRecorderProps {
  onRecordingReady: (blob: Blob) => void
}

export function AudioRecorder({ onRecordingReady }: AudioRecorderProps) {
  const { recordingState, durationSeconds, audioBlob, startRecording, stopRecording } = useAudioRecorder()
  const prevBlobRef = useRef<Blob | null>(null)

  useEffect(() => {
    if (audioBlob && audioBlob !== prevBlobRef.current) {
      prevBlobRef.current = audioBlob
      onRecordingReady(audioBlob)
    }
  }, [audioBlob, onRecordingReady])

  const mins = String(Math.floor(durationSeconds / 60)).padStart(2, '0')
  const secs = String(durationSeconds % 60).padStart(2, '0')

  return (
    <div className="space-y-4">
      {/* Waveform visualiser */}
      <div className="flex items-end justify-center gap-0.5 h-14 py-1">
        {Array.from({ length: 34 }).map((_, i) => {
          const isActive = recordingState === 'recording'
          const height = isActive
            ? Math.sin((Date.now() / 150 + i * 0.7)) * 0.5 + 0.5
            : 0.15
          return (
            <div
              key={i}
              className={`w-1.5 rounded-full transition-all duration-100 ${isActive ? 'bg-calldesk-red' : 'bg-[var(--line)]'}`}
              style={{ height: `${Math.max(8, height * 48)}px` }}
            />
          )
        })}
      </div>

      {/* Duration */}
      <div className="text-center font-mono text-2xl font-bold text-[var(--ink)]">
        {mins}:{secs}
      </div>

      {/* Controls */}
      <div className="flex gap-3 justify-center">
        <button
          onClick={startRecording}
          disabled={recordingState === 'recording'}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-calldesk-red text-white font-semibold text-sm hover:opacity-90 disabled:opacity-40 transition-opacity"
        >
          🎙 Start Recording
        </button>
        <button
          onClick={stopRecording}
          disabled={recordingState !== 'recording'}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy text-white font-semibold text-sm hover:opacity-90 disabled:opacity-40 transition-opacity"
        >
          ⏹ Stop
        </button>
      </div>
    </div>
  )
}
