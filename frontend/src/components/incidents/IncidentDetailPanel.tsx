import { useCallback, useState } from 'react'
import type { IncidentFull, IncidentPatch, IncidentStatus } from '../../types/index'
import { incidentsService } from '../../services/incidents.service'
import { PriorityBadge } from '../common/PriorityBadge'
import { StatusBadge } from '../common/StatusBadge'
import { ErrorMessage } from '../common/ErrorMessage'
import { formatAbsolute, formatRelative } from '../../utils/dateUtils'

interface IncidentDetailPanelProps {
  incident: IncidentFull
  onUpdated: () => void
}

const STATUS_OPTIONS: IncidentStatus[] = ['new', 'reviewing', 'verified', 'resolved', 'closed']

function labelOf(s: string) {
  return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function IncidentDetailPanel({ incident, onUpdated }: IncidentDetailPanelProps) {
  const [status, setStatus]     = useState<IncidentStatus>(incident.status)
  const [notes, setNotes]       = useState('')
  const [saving, setSaving]     = useState(false)
  const [saveError, setSaveErr] = useState<string | null>(null)

  const analysis = incident.ai_analyses?.[0]
  const transcript = incident.transcripts?.[0]

  const handleSave = useCallback(async () => {
    setSaving(true)
    setSaveErr(null)
    try {
      const patch: IncidentPatch = {}
      if (status !== incident.status) patch.status = status
      if (Object.keys(patch).length > 0) await incidentsService.patch(incident.id, patch)
      await incidentsService.addAction(incident.id, {
        action_type: status !== incident.status ? 'status_change' : 'note_added',
        notes: notes || undefined,
        old_status: incident.status,
        new_status: status !== incident.status ? status : undefined,
      })
      setNotes('')
      onUpdated()
    } catch {
      setSaveErr('Failed to save changes.')
    } finally {
      setSaving(false)
    }
  }, [incident, status, notes, onUpdated])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <PriorityBadge priority={incident.priority_suggestion} />
            <StatusBadge status={incident.status} />
            {incident.needs_human_review && (
              <span className="text-xs bg-calldesk-red text-white px-2 py-0.5 rounded-full font-semibold">⚠ Human Review Required</span>
            )}
          </div>
          <div className="font-heading font-bold text-xl text-[var(--ink)]">{labelOf(incident.incident_type)}</div>
          <div className="text-xs text-[var(--mute)]">{incident.id} · {formatRelative(incident.created_at)}</div>
        </div>
      </div>

      {/* Human review banner */}
      {incident.needs_human_review && (
        <div className="bg-calldesk-red text-white rounded-xl px-4 py-3 font-semibold text-sm">
          ⚠ This incident has been flagged for human review. Verify all AI suggestions before taking action.
        </div>
      )}

      {/* Two-column grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left column */}
        <div className="space-y-5">
          {/* Caller details */}
          <section>
            <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">Caller Details</h3>
            <dl className="grid grid-cols-2 gap-2 text-sm">
              <div>
                <dt className="text-xs text-[var(--mute)]">Name</dt>
                <dd className="font-medium text-[var(--ink)]">{incident.caller_name ?? <span className="italic text-[var(--mute)]">Not provided</span>}</dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--mute)]">Phone</dt>
                <dd className="font-medium text-[var(--ink)]">{incident.caller_phone ?? <span className="italic text-[var(--mute)]">Not provided</span>}</dd>
              </div>
            </dl>
          </section>

          {/* AI Summary */}
          {analysis?.summary && (
            <section>
              <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">AI Summary</h3>
              <div className="bg-[var(--bg)] rounded-lg p-3 text-sm text-[var(--ink)]">{analysis.summary}</div>
            </section>
          )}

          {/* Extracted info */}
          <section>
            <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">Extracted Information</h3>
            <dl className="grid grid-cols-2 gap-2 text-sm">
              <div>
                <dt className="text-xs text-[var(--mute)]">Category</dt>
                <dd className="font-medium text-[var(--ink)]">{labelOf(incident.incident_type)}</dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--mute)]">Priority</dt>
                <dd className="font-medium text-[var(--ink)]">{labelOf(incident.priority_suggestion)}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-xs text-[var(--mute)]">Location</dt>
                <dd className="font-medium text-[var(--ink)] flex items-center gap-2">
                  {incident.location_text ?? <span className="italic text-[var(--mute)]">Not specified</span>}
                  {!incident.coordinates_verified && incident.location_text && (
                    <span className="text-xs text-amber bg-amber-50 px-1.5 py-0.5 rounded">unverified</span>
                  )}
                </dd>
              </div>
              {incident.people_involved && (
                <div className="col-span-2">
                  <dt className="text-xs text-[var(--mute)]">People Involved</dt>
                  <dd className="font-medium text-[var(--ink)]">{incident.people_involved}</dd>
                </div>
              )}
              {incident.description && (
                <div className="col-span-2">
                  <dt className="text-xs text-[var(--mute)]">Description</dt>
                  <dd className="text-[var(--ink)]">{incident.description}</dd>
                </div>
              )}
            </dl>
          </section>

          {/* Missing info */}
          {analysis?.missing_information && analysis.missing_information.length > 0 && (
            <section>
              <h3 className="text-xs font-semibold text-amber-600 uppercase tracking-wide mb-2">Missing Information</h3>
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
                <ul className="list-disc list-inside text-sm text-amber-700 space-y-1">
                  {analysis.missing_information.map((m, i) => <li key={i}>{m}</li>)}
                </ul>
              </div>
            </section>
          )}

          {/* Uncertainties */}
          {analysis?.uncertainties && analysis.uncertainties.length > 0 && (
            <section>
              <h3 className="text-xs font-semibold text-calldesk-blue uppercase tracking-wide mb-2">Uncertainties</h3>
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <ul className="list-disc list-inside text-sm text-blue-700 space-y-1">
                  {analysis.uncertainties.map((u, i) => <li key={i}>{u}</li>)}
                </ul>
              </div>
            </section>
          )}

          {/* Transcript */}
          {transcript && (
            <section>
              <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">Original Transcript</h3>
              <pre className="bg-[var(--bg)] rounded-lg p-3 text-xs text-[var(--ink)] whitespace-pre-wrap overflow-y-auto max-h-48 font-mono">
                {transcript.transcript_text}
              </pre>
              <div className="text-xs text-[var(--mute)] mt-1">Model: {transcript.speech_model} · Language: {transcript.language ?? 'unknown'}</div>
            </section>
          )}
        </div>

        {/* Right column */}
        <div className="space-y-5">
          {/* Operator actions */}
          <section className="bg-[var(--bg)] rounded-xl p-4 space-y-3">
            <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Operator Actions</h3>
            <div>
              <label className="text-xs text-[var(--mute)] block mb-1">Status</label>
              <select
                value={status}
                onChange={e => setStatus(e.target.value as IncidentStatus)}
                className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--panel)] text-[var(--ink)]"
              >
                {STATUS_OPTIONS.map(s => <option key={s} value={s}>{labelOf(s)}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-[var(--mute)] block mb-1">Notes</label>
              <textarea
                value={notes}
                onChange={e => setNotes(e.target.value)}
                rows={4}
                placeholder="Add an operator note…"
                className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--panel)] text-[var(--ink)] resize-none"
              />
            </div>
            {saveError && <ErrorMessage message={saveError} />}
            <button
              onClick={handleSave}
              disabled={saving}
              className="w-full bg-navy text-white rounded-xl py-2.5 font-semibold text-sm hover:opacity-90 disabled:opacity-50 transition-opacity"
            >
              {saving ? 'Saving…' : 'Save Changes'}
            </button>
          </section>

          {/* Action history */}
          {incident.actions && incident.actions.length > 0 && (
            <section>
              <h3 className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">Action History</h3>
              <ul className="space-y-3">
                {[...incident.actions].reverse().map(action => (
                  <li key={action.id} className="text-sm border-l-2 border-[var(--line)] pl-3">
                    <div className="text-xs text-[var(--mute)]">
                      {labelOf(action.action_type)} · {formatAbsolute(action.created_at)}
                    </div>
                    {action.old_status && action.new_status && (
                      <div className="text-[var(--ink)]">{labelOf(action.old_status)} → {labelOf(action.new_status)}</div>
                    )}
                    {action.notes && <div className="text-[var(--ink)] italic">"{action.notes}"</div>}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </div>
    </div>
  )
}
