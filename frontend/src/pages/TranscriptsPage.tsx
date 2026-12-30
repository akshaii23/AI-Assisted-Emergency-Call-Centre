import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import type { PaginatedResponse, Transcript } from '../types/index'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { formatAbsolute } from '../utils/dateUtils'

export function TranscriptsPage() {
  const [transcripts, setTranscripts] = useState<Transcript[]>([])
  const [total, setTotal]             = useState(0)
  const [page, setPage]               = useState(1)
  const [loading, setLoading]         = useState(true)
  const [error, setError]             = useState<string | null>(null)
  const pageSize = 20

  useEffect(() => {
    setLoading(true)
    api.get('/api/transcripts', { params: { page, page_size: pageSize } })
      .then(res => {
        const data = res.data as PaginatedResponse<Transcript>
        setTranscripts(data.items)
        setTotal(data.total)
      })
      .catch(() => setError('Failed to load transcripts.'))
      .finally(() => setLoading(false))
  }, [page])

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <div className="px-5 py-5 space-y-4">
      <div>
        <h1 className="font-heading font-bold text-xl text-[var(--ink)]">Call Transcripts</h1>
        <p className="text-xs text-[var(--mute)]">{total} total transcripts</p>
      </div>

      {error && <ErrorMessage message={error} />}

      {loading ? (
        <div className="flex items-center justify-center py-16"><LoadingSpinner /></div>
      ) : transcripts.length === 0 ? (
        <EmptyState icon="📝" title="No transcripts" message="Transcripts will appear here once audio is processed." />
      ) : (
        <div className="space-y-3">
          {transcripts.map(t => (
            <div key={t.id} className="bg-[var(--panel)] rounded-xl p-4 border border-[var(--line)] space-y-3">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div>
                  <span className="font-mono text-xs text-[var(--mute)]">Transcript {t.id.slice(0, 8)}</span>
                  <div className="text-xs text-[var(--mute)]">
                    {t.speech_model} · {t.language ?? 'unknown language'} · {formatAbsolute(t.created_at)}
                  </div>
                </div>
                <Link to={`/incidents/${t.incident_id}`} className="text-xs text-calldesk-blue hover:underline">
                  View incident →
                </Link>
              </div>
              <pre className="bg-[var(--bg)] rounded-lg p-3 text-xs font-mono text-[var(--ink)] whitespace-pre-wrap max-h-40 overflow-y-auto">
                {t.transcript_text}
              </pre>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm">
        <div className="text-[var(--mute)] text-xs">Page {page} of {totalPages}</div>
        <div className="flex gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage(p => p - 1)}
            className="px-3 py-1.5 rounded-lg border border-[var(--line)] text-xs text-[var(--ink)] hover:bg-[var(--bg)] disabled:opacity-40 transition-colors"
          >
            ← Previous
          </button>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage(p => p + 1)}
            className="px-3 py-1.5 rounded-lg border border-[var(--line)] text-xs text-[var(--ink)] hover:bg-[var(--bg)] disabled:opacity-40 transition-colors"
          >
            Next →
          </button>
        </div>
      </div>
    </div>
  )
}

export default TranscriptsPage
