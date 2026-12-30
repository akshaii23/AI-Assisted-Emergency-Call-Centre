import { useState } from 'react'
import { AudioRecorder } from '../components/caller/AudioRecorder'
import { AudioUploader } from '../components/caller/AudioUploader'
import { AudioPlayer } from '../components/caller/AudioPlayer'
import { ProcessingStatus } from '../components/caller/ProcessingStatus'
import { AssistantResponse } from '../components/caller/AssistantResponse'
import { useCallSession } from '../hooks/useCallSession'
import type { CallSessionStatus } from '../types/index'
import { Link } from 'react-router-dom'

type AudioSource = { blob: Blob; name: string } | null

function labelOf(s: string) {
  return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function LiveCallPage() {
  const [audioSource, setAudioSource] = useState<AudioSource>(null)
  const { callState, result, errorMsg, submit, reset } = useCallSession()

  const handleRecord = (blob: Blob) => setAudioSource({ blob, name: 'recording.webm' })
  const handleUpload = (file: File) => setAudioSource({ blob: file, name: file.name })

  const handleSubmit = async () => {
    if (!audioSource) return
    await submit(audioSource.blob, audioSource.name)
  }

  const isProcessing = callState === 'submitting' || callState === 'processing'
  const statusForStepper: CallSessionStatus | 'submitting' | null =
    callState === 'submitting' ? 'pending'
    : callState === 'processing' ? 'analysing'
    : callState === 'followup'  ? 'completed'
    : callState === 'complete'  ? 'completed'
    : callState === 'error'     ? 'failed'
    : null

  const analysis = result?.ai_analysis as Record<string, unknown> | null

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-5">
      {/* Mandatory warning banner */}
      <div className="bg-calldesk-red text-white rounded-xl px-4 py-3 font-semibold text-sm flex items-center gap-3">
        ⚠ This is a simulated emergency reporting system. Do not use this application to report real emergencies.
      </div>

      {/* Title */}
      <div>
        <h1 className="font-heading font-bold text-2xl text-[var(--ink)]">Live Call Demo</h1>
        <p className="text-sm text-[var(--mute)]">Record or upload fictional emergency audio to demonstrate the full AI processing pipeline.</p>
      </div>

      {/* Audio input (hide once processing starts) */}
      {callState === 'idle' && (
        <div className="bg-[var(--panel)] rounded-xl p-5 border border-[var(--line)] space-y-5">
          <div>
            <div className="text-sm font-semibold text-[var(--ink)] mb-3">Record audio</div>
            <AudioRecorder onRecordingReady={handleRecord} />
          </div>
          <div className="border-t border-[var(--line)] pt-4">
            <div className="text-sm font-semibold text-[var(--ink)] mb-3">Or upload a file</div>
            <AudioUploader onFileSelected={handleUpload} />
          </div>
        </div>
      )}

      {/* Audio preview */}
      {callState === 'idle' && audioSource && (
        <div className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)] space-y-3">
          <AudioPlayer blob={audioSource.blob} label={`Ready: ${audioSource.name}`} />
          <div className="flex gap-2">
            <button
              onClick={handleSubmit}
              disabled={isProcessing}
              className="flex-1 bg-navy text-white rounded-xl py-2.5 font-semibold text-sm hover:opacity-90 disabled:opacity-50 transition-opacity"
            >
              Submit Recording
            </button>
            <button
              onClick={() => setAudioSource(null)}
              className="px-4 py-2.5 rounded-xl border border-[var(--line)] text-[var(--ink)] text-sm hover:bg-[var(--bg)] transition-colors"
            >
              Clear
            </button>
          </div>
        </div>
      )}

      {/* Processing stepper */}
      {statusForStepper && (
        <ProcessingStatus
          status={statusForStepper}
          error={errorMsg}
        />
      )}

      {/* Assistant response */}
      {(callState === 'followup' || callState === 'complete') && result && (
        <AssistantResponse
          text={result.followup_text}
          audioUrl={result.tts_audio_url}
        />
      )}

      {/* AI extracted details */}
      {(callState === 'complete' || callState === 'followup') && result && analysis && (
        <div className="bg-[var(--panel)] rounded-xl p-5 border border-[var(--line)] space-y-3">
          <div className="font-heading font-semibold text-[var(--ink)]">AI Extracted Details</div>
          <div className="grid grid-cols-2 gap-3 text-sm">
            {(['incident_type', 'location_text', 'caller_name', 'caller_phone', 'people_involved', 'injuries_reported'] as const).map(key => (
              analysis[key] != null && (
                <div key={key}>
                  <div className="text-xs text-[var(--mute)] mb-0.5">{labelOf(key)}</div>
                  <div className="font-medium text-[var(--ink)]">{String(analysis[key])}</div>
                </div>
              )
            ))}
            {analysis.summary && (
              <div className="col-span-2">
                <div className="text-xs text-[var(--mute)] mb-0.5">Summary</div>
                <div className="text-[var(--ink)]">{String(analysis.summary)}</div>
              </div>
            )}
          </div>
          {result.incident_id && (
            <Link
              to={`/incidents/${result.incident_id}`}
              className="block text-center text-sm text-calldesk-blue hover:underline font-medium mt-2"
            >
              View incident record →
            </Link>
          )}
        </div>
      )}

      {/* Error state */}
      {callState === 'error' && (
        <div className="bg-red-50 border border-calldesk-red rounded-xl p-4 space-y-3">
          <p className="text-sm text-calldesk-red font-semibold">Processing failed</p>
          {errorMsg && <p className="text-xs text-calldesk-red">{errorMsg}</p>}
          <button
            onClick={reset}
            className="text-sm text-navy underline"
          >
            Try again
          </button>
        </div>
      )}

      {/* New call button after complete */}
      {(callState === 'complete' || callState === 'followup') && (
        <button
          onClick={() => { reset(); setAudioSource(null) }}
          className="w-full border border-[var(--line)] rounded-xl py-2.5 text-sm font-semibold text-[var(--ink)] hover:bg-[var(--bg)] transition-colors"
        >
          Start New Call
        </button>
      )}
    </div>
  )
}

export default LiveCallPage
