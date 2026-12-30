import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import type { IncidentFull, IncidentPatch, IncidentStatus, IncidentType, PrioritySuggestion } from '../../types/index'
import { incidentsService } from '../../services/incidents.service'
import { PriorityBadge } from '../common/PriorityBadge'
import { StatusBadge } from '../common/StatusBadge'
import { LoadingSpinner } from '../common/LoadingSpinner'
import { ErrorMessage } from '../common/ErrorMessage'
import { formatAbsolute, formatRelative } from '../../utils/dateUtils'
import { useAuth } from '../../context/AuthContext'

interface IncidentDetailProps {
  incidentId: string | null
  onUpdated?: () => void
}

const STATUS_OPTIONS: IncidentStatus[] = ['new', 'reviewing', 'verified', 'resolved', 'closed']
const PRIORITY_OPTIONS: PrioritySuggestion[] = ['critical_review', 'urgent_review', 'routine_review', 'uncertain_incomplete']
const TYPE_OPTIONS: IncidentType[] = ['road_accident', 'medical_emergency', 'fire', 'natural_disaster', 'crime_security', 'other_unknown']

function labelOf(s: string) {
  return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function IncidentDetail({ incidentId, onUpdated }: IncidentDetailProps) {
  const { profile } = useAuth()
  const [incident, setIncident] = useState<IncidentFull | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form state
  const [status, setStatus] = useState<IncidentStatus>('new')
  const [notes, setNotes]   = useState('')
  const [saving, setSaving]  = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  const load = useCallback(async (id: string) => {
    setLoading(true)
    setError(null)
    try {
      const res = await incidentsService.get(id)
      const data = res.data as IncidentFull
      setIncident(data)
      setStatus(data.status)
      setNotes('')
    } catch {
      setError('Could not load incident details.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (incidentId) load(incidentId)
    else setIncident(null)
  }, [incidentId, load])

  const handleSave = async () => {
    if (!incident) return
    setSaving(true)
    setSaveError(null)
    try {
      const patch: IncidentPatch = {}
      if (status !== incident.status) patch.status = status

      if (Object.keys(patch).length > 0) {
        await incidentsService.patch(incident.id, patch)
      }

      await incidentsService.addAction(incident.id, {
        action_type: status !== incident.status ? 'status_change' : 'note_added',
        notes: notes || undefined,
        old_status: incident.status,
        new_status: status !== incident.status ? status : undefined,
      })

      await load(incident.id)
      onUpdated?.()
    } catch {
      setSaveError('Failed to save changes.')
    } finally {
      setSaving(false)
    }
  }

  if (!incidentId) {
    return (
      <div className="flex items-center justify-center h-full text-[var(--mute)] text-sm p-8 text-center">
        Select an incident from the queue to view details.
      </div>
    )
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full p-8">
        <LoadingSpinner />
      </div>
    )
  }

  if (error || !incident) {
    return <div className="p-4"><ErrorMessage message={error ?? 'Incident not found.'} /></div>
  }

  const analysis = incident.ai_analyses?.[0]

  return (
    <div className="overflow-y-auto h-full p-4 space-y-4 text-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-mono text-xs text-[var(--mute)]">{incident.id.slice(0, 8)}</span>
            <PriorityBadge priority={incident.priority_suggestion} />
            <StatusBadge status={incident.status} />
          </div>
          <div className="font-heading font-bold text-[var(--ink)] text-base mt-1">{labelOf(incident.incident_type)}</div>
          <div className="text-xs text-[var(--mute)]">{formatRelative(incident.created_at)}</div>
        </div>
        <Link
          to={`/incidents/${incident.id}`}
          className="text-xs text-calldesk-blue hover:underline shrink-0"
        >
          Full detail →
        </Link>
      </div>

      {/* Human review warning */}
      {incident.needs_human_review && (
        <div className="bg-calldesk-red text-white rounded-lg px-3 py-2 font-semibold text-xs flex items-center gap-2">
          ⚠ This incident requires human review before any action is taken.
        </div>
      )}

      {/* AI Summary */}
      {analysis?.summary && (
        <div className="bg-[var(--bg)] rounded-lg p-3">
          <div className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-1">AI Summary</div>
          <p className="text-[var(--ink)]">{analysis.summary}</p>
        </div>
      )}

      {/* Extracted details */}
      <div className="grid grid-cols-2 gap-2 text-xs">
        <div>
          <span className="text-[var(--mute)]">Type</span>
          <div className="font-medium text-[var(--ink)]">{labelOf(incident.incident_type)}</div>
        </div>
        <div>
          <span className="text-[var(--mute)]">Priority</span>
          <div className="font-medium text-[var(--ink)]">{labelOf(incident.priority_suggestion)}</div>
        </div>
        <div className="col-span-2">
          <span className="text-[var(--mute)]">Location</span>
          <div className="font-medium text-[var(--ink)] flex items-center gap-1">
            {incident.location_text ?? <span className="text-[var(--mute)] italic">Not specified</span>}
            {!incident.coordinates_verified && incident.location_text && (
              <span className="text-xs text-amber bg-amber-50 px-1 rounded">unverified</span>
            )}
          </div>
        </div>
        {incident.caller_name && (
          <div>
            <span className="text-[var(--mute)]">Caller</span>
            <div className="font-medium text-[var(--ink)]">{incident.caller_name}</div>
          </div>
        )}
        {incident.caller_phone && (
          <div>
            <span className="text-[var(--mute)]">Phone</span>
            <div className="font-medium text-[var(--ink)]">{incident.caller_phone}</div>
          </div>
        )}
        {incident.people_involved && (
          <div className="col-span-2">
            <span className="text-[var(--mute)]">People involved</span>
            <div className="font-medium text-[var(--ink)]">{incident.people_involved}</div>
          </div>
        )}
      </div>

      {/* Missing info */}
      {analysis?.missing_information && analysis.missing_information.length > 0 && (
        <div className="border border-amber-200 bg-amber-50 rounded-lg p-3">
          <div className="text-xs font-semibold text-amber-700 mb-1">Missing Information</div>
          <ul className="list-disc list-inside text-xs text-amber-700 space-y-0.5">
            {analysis.missing_information.map((m, i) => <li key={i}>{m}</li>)}
          </ul>
        </div>
      )}

      {/* Uncertainties */}
      {analysis?.uncertainties && analysis.uncertainties.length > 0 && (
        <div className="border border-blue-200 bg-blue-50 rounded-lg p-3">
          <div className="text-xs font-semibold text-blue-700 mb-1">Uncertainties</div>
          <ul className="list-disc list-inside text-xs text-blue-700 space-y-0.5">
            {analysis.uncertainties.map((u, i) => <li key={i}>{u}</li>)}
          </ul>
        </div>
      )}

      {/* Operator action form */}
      <div className="border border-[var(--line)] rounded-lg p-3 space-y-3 bg-[var(--panel)]">
        <div className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Operator Actions</div>
        <div>
          <label className="text-xs text-[var(--mute)] block mb-1">Status</label>
          <select
            value={status}
            onChange={e => setStatus(e.target.value as IncidentStatus)}
            className="w-full text-xs border border-[var(--line)] rounded px-2 py-1.5 bg-[var(--bg)] text-[var(--ink)]"
          >
            {STATUS_OPTIONS.map(s => (
              <option key={s} value={s}>{labelOf(s)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-[var(--mute)] block mb-1">Notes</label>
          <textarea
            value={notes}
            onChange={e => setNotes(e.target.value)}
            rows={3}
            placeholder="Add operator note…"
            className="w-full text-xs border border-[var(--line)] rounded px-2 py-1.5 bg-[var(--bg)] text-[var(--ink)] resize-none"
          />
        </div>
        {saveError && <ErrorMessage message={saveError} />}
        <button
          onClick={handleSave}
          disabled={saving}
          className="w-full bg-navy text-white text-xs font-semibold py-2 rounded-lg hover:opacity-90 disabled:opacity-50 transition-opacity"
        >
          {saving ? 'Saving…' : 'Save Changes'}
        </button>
      </div>

      {/* Action history */}
      {incident.actions && incident.actions.length > 0 && (
        <div>
          <div className="text-xs font-semibold text-[var(--mute)] uppercase tracking-wide mb-2">Action History</div>
          <ul className="space-y-2">
            {[...incident.actions].reverse().map(action => (
              <li key={action.id} className="text-xs border-l-2 border-[var(--line)] pl-3">
                <div className="flex items-center gap-1 text-[var(--mute)]">
                  <span>{labelOf(action.action_type)}</span>
                  <span>·</span>
                  <span>{formatAbsolute(action.created_at)}</span>
                </div>
                {action.old_status && action.new_status && (
                  <div className="text-[var(--ink)]">{labelOf(action.old_status)} → {labelOf(action.new_status)}</div>
                )}
                {action.notes && <div className="text-[var(--ink)] italic">"{action.notes}"</div>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
