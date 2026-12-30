import { useCallback, useState } from 'react'
import type { ProcessResult } from '../types/index'
import { callsService } from '../services/calls.service'

type CallState = 'idle' | 'submitting' | 'processing' | 'followup' | 'complete' | 'error'

export function useCallSession() {
  const [callState, setCallState] = useState<CallState>('idle')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [result, setResult] = useState<ProcessResult | null>(null)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const submit = useCallback(async (audioBlob: Blob, filename = 'recording.webm') => {
    setCallState('submitting')
    setErrorMsg(null)
    try {
      // 1. Create session
      const createRes = await callsService.createSession()
      const id: string = createRes.data.session_id
      setSessionId(id)

      // 2. Upload audio
      const form = new FormData()
      form.append('file', audioBlob, filename)
      await callsService.uploadAudio(id, form)

      // 3. Trigger processing
      setCallState('processing')
      const procRes = await callsService.process(id)
      const data = procRes.data as ProcessResult
      setResult(data)

      if (data.status === 'followup' || (data.followup_text && data.processing_status !== 'completed')) {
        setCallState('followup')
      } else {
        setCallState('complete')
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'An error occurred during call processing.'
      setErrorMsg(msg)
      setCallState('error')
    }
  }, [])

  const reset = useCallback(() => {
    setCallState('idle')
    setSessionId(null)
    setResult(null)
    setErrorMsg(null)
  }, [])

  return { callState, sessionId, result, errorMsg, submit, reset }
}
