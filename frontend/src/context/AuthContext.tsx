/**
 * AuthContext — global authentication state for CallDesk AI.
 *
 * SECURITY: Uses the ANON key only (VITE_SUPABASE_ANON_KEY).
 * The service-role key is NEVER used in the frontend.
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { createClient, type Session, type SupabaseClient } from '@supabase/supabase-js'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------
export interface Profile {
  id: string
  full_name: string | null
  email: string
  role: 'operator' | 'administrator'
  created_at: string
}

interface AuthContextValue {
  session:    Session | null
  profile:    Profile | null
  isOperator: boolean
  isAdmin:    boolean
  loading:    boolean
  signIn:     (email: string, password: string) => Promise<void>
  signOut:    () => Promise<void>
}

// ---------------------------------------------------------------------------
// Supabase client singleton — anon key only, safe for browser
// ---------------------------------------------------------------------------
const supabaseUrl  = (import.meta.env.VITE_SUPABASE_URL  as string) ?? ''
const supabaseAnon = (import.meta.env.VITE_SUPABASE_ANON_KEY as string) ?? ''

export const supabase: SupabaseClient = createClient(supabaseUrl, supabaseAnon)

// ---------------------------------------------------------------------------
// Context
// ---------------------------------------------------------------------------
const AuthContext = createContext<AuthContextValue | undefined>(undefined)

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)
  const [loading, setLoading] = useState(true)

  const fetchProfile = useCallback(async (userId: string): Promise<Profile | null> => {
    const { data, error } = await supabase
      .from('profiles')
      .select('id, full_name, email, role, created_at')
      .eq('id', userId)
      .single()
    if (error) return null
    return data as Profile
  }, [])

  useEffect(() => {
    supabase.auth.getSession().then(async ({ data: { session: s } }) => {
      setSession(s)
      if (s?.user) setProfile(await fetchProfile(s.user.id))
      setLoading(false)
    })

    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      async (_event, s) => {
        setSession(s)
        if (s?.user) {
          setProfile(await fetchProfile(s.user.id))
        } else {
          setProfile(null)
        }
        setLoading(false)
      }
    )
    return () => subscription.unsubscribe()
  }, [fetchProfile])

  const signIn = useCallback(async (email: string, password: string) => {
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) throw new Error('Invalid credentials. Please check your email and password.')
  }, [])

  const signOut = useCallback(async () => {
    await supabase.auth.signOut()
    setSession(null)
    setProfile(null)
  }, [])

  const isOperator = profile?.role === 'operator' || profile?.role === 'administrator'
  const isAdmin    = profile?.role === 'administrator'

  return (
    <AuthContext.Provider value={{ session, profile, isOperator, isAdmin, loading, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
