import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

const ROUTE_META: Record<string, { title: string; subtitle: string }> = {
  '/':            { title: 'Dashboard',          subtitle: 'Live incident overview' },
  '/live-call':   { title: 'Live Call Demo',      subtitle: 'Simulated caller interface' },
  '/incidents':   { title: 'Incident Records',   subtitle: 'Search and manage incidents' },
  '/map':         { title: 'Map View',            subtitle: 'Verified incident locations' },
  '/duplicates':  { title: 'Duplicate Reports',  subtitle: 'Possible duplicate incidents' },
  '/transcripts': { title: 'Call Transcripts',   subtitle: 'Audio transcription records' },
  '/analytics':  { title: 'Analytics',           subtitle: 'Incident statistics and trends' },
  '/admin':       { title: 'User Management',    subtitle: 'Operator accounts and roles' },
}

function getRouteMeta(pathname: string) {
  if (ROUTE_META[pathname]) return ROUTE_META[pathname]
  if (pathname.startsWith('/incidents/')) return { title: 'Incident Detail', subtitle: 'Full incident record' }
  return { title: 'CallDesk AI', subtitle: '' }
}

export function TopBar() {
  const { profile, signOut } = useAuth()
  const location = useLocation()
  const [now, setNow] = useState(new Date())

  const meta = getRouteMeta(location.pathname)

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 30_000)
    return () => clearInterval(id)
  }, [])

  const timeStr = now.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
  const dateStr = now.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })

  const toggleTheme = () => {
    const html = document.documentElement
    const isDark = html.getAttribute('data-theme') === 'dark'
    html.setAttribute('data-theme', isDark ? '' : 'dark')
    localStorage.setItem('calldesk-theme', isDark ? 'light' : 'dark')
  }

  return (
    <header className="h-14 bg-[var(--panel)] border-b border-[var(--line)] flex items-center px-5 gap-4 shrink-0">
      <div className="flex-1">
        <div className="flex items-baseline gap-2">
          <span className="font-heading font-bold text-[var(--ink)] text-base">{meta.title}</span>
          {meta.subtitle && (
            <span className="text-xs text-[var(--mute)] hidden sm:inline">{meta.subtitle}</span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="text-xs text-[var(--mute)] hidden md:block text-right">
          <div className="font-semibold">{timeStr}</div>
          <div>{dateStr}</div>
        </div>

        <button
          onClick={toggleTheme}
          className="p-1.5 rounded-lg hover:bg-[var(--bg)] transition-colors text-[var(--mute)] text-sm"
          aria-label="Toggle dark mode"
          title="Toggle dark mode"
        >
          🌙
        </button>

        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-full bg-navy text-white text-xs font-bold flex items-center justify-center uppercase">
            {profile?.full_name?.[0] ?? profile?.email?.[0] ?? '?'}
          </div>
          <span className="text-xs text-[var(--ink)] font-medium hidden sm:block max-w-28 truncate">
            {profile?.full_name ?? profile?.email}
          </span>
        </div>

        <button
          onClick={() => signOut()}
          className="text-xs text-[var(--mute)] hover:text-calldesk-red transition-colors px-2 py-1 rounded"
          title="Sign out"
        >
          Sign out
        </button>
      </div>
    </header>
  )
}
