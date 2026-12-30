// Enums / union types
export type CallSessionStatus =
  | 'pending'
  | 'transcribing'
  | 'analysing'
  | 'completed'
  | 'failed'
  | 'partial'
  | 'pending_ai'

export type IncidentStatus =
  | 'new'
  | 'reviewing'
  | 'verified'
  | 'resolved'
  | 'closed'

export type IncidentType =
  | 'road_accident'
  | 'medical_emergency'
  | 'fire'
  | 'natural_disaster'
  | 'crime_security'
  | 'other_unknown'

export type PrioritySuggestion =
  | 'critical_review'
  | 'urgent_review'
  | 'routine_review'
  | 'uncertain_incomplete'

// Interfaces

export interface Profile {
  id: string
  full_name: string | null
  email: string
  role: 'operator' | 'administrator'
  created_at: string
}

export interface CallSession {
  id: string
  started_at: string
  ended_at: string | null
  audio_path: string | null
  consent: boolean
  processing_status: CallSessionStatus
  language: string | null
  incident_id?: string | null
}

export interface Incident {
  id: string
  call_session_id: string
  caller_name: string | null
  caller_phone: string | null
  incident_type: IncidentType
  location_text: string | null
  latitude: number | null
  longitude: number | null
  coordinates_verified: boolean
  description: string | null
  people_involved: string | null
  priority_suggestion: PrioritySuggestion
  status: IncidentStatus
  needs_human_review: boolean
  assigned_to: string | null
  possible_duplicate_of: string | null
  created_at: string
  updated_at: string
}

export interface Transcript {
  id: string
  incident_id: string
  transcript_text: string
  speech_model: string
  language: string | null
  created_at: string
}

export interface AIAnalysis {
  id: string
  incident_id: string
  model_name: string
  summary: string
  extracted_json: Record<string, unknown>
  category_suggestion: IncidentType
  priority_suggestion: PrioritySuggestion
  needs_human_review: boolean
  missing_information: string[]
  uncertainties: string[]
  created_at: string
}

export interface IncidentAction {
  id: string
  incident_id: string
  operator_id: string
  action_type: string
  notes: string | null
  old_status: string | null
  new_status: string | null
  created_at: string
}

export interface IncidentFull extends Incident {
  transcripts: Transcript[]
  ai_analyses: AIAnalysis[]
  actions: IncidentAction[]
}

export interface IncidentPatch {
  incident_type?: IncidentType
  location_text?: string
  latitude?: number
  longitude?: number
  coordinates_verified?: boolean
  description?: string
  people_involved?: string
  priority_suggestion?: PrioritySuggestion
  status?: IncidentStatus
  assigned_to?: string
  needs_human_review?: boolean
}

export interface IncidentActionCreate {
  action_type: string
  notes?: string
  old_status?: string
  new_status?: string
}

export interface DashboardSummary {
  total_incidents: number
  new_incidents: number
  critical_review_count: number
  urgent_review_count: number
  resolved_incidents: number
  needs_human_review_count: number
  incident_queue: Incident[]
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface FilterState {
  status?: IncidentStatus
  incident_type?: IncidentType
  priority_suggestion?: PrioritySuggestion
  date_from?: string
  date_to?: string
  search?: string
  page: number
  page_size: number
}

export interface ChartDataset {
  label: string
  data: number[]
  backgroundColor?: string | string[]
  borderColor?: string | string[]
}

export interface CategoryCount {
  incident_type: IncidentType
  count: number
}

export interface PriorityCount {
  priority_suggestion: PrioritySuggestion
  count: number
}

export interface StatusCount {
  status: IncidentStatus
  count: number
}

export interface TrendPoint {
  period: string
  count: number
}

export interface ProcessResult {
  incident_id: string | null
  transcript: string | null
  ai_analysis: Record<string, unknown> | null
  followup_text: string | null
  tts_audio_url: string | null
  status: string
  processing_status: CallSessionStatus
}
