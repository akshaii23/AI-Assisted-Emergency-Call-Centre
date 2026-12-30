import { NavLink } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import type { DashboardSummary } from '../../types/index'

interface SidebarProps {
  summary?: DashboardSummary | null
}

const NAV_ITEMS = [
  { path: '/',            label: 'Dashboard',        icon: '⊞' },
  { path: '/live-call',   label: 'Live Call Demo',   icon: '📞' },
  { path: '/incidents',   label: 'Incident Records', icon: '📋' },
  { path: '/map',         label: 'Map View',         icon: '🗺' },
  { path: '/duplicates',  label: 'Duplicate Reports',icon: '⚠' },
  { path: '/transcripts', label: 'Call Transcripts', icon: '📝' },
  { path: '/analytics',  label: 'Analytics',        icon: '📊' },
]

export function Sidebar({ summary }: SidebarProps) {
  const { isAdmin } = useAuth()

  return (
    <aside className="w-60 shrink-0 bg-[var(--panel)] border-r border-[var(--line)] flex flex-col h-full">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-4 border-b border-[var(--line)]">
        <div className="w-8 h-8 rounded-lg bg-calldesk-red flex items-center justify-center shrink-0">
          <span className="text-white font-bold text-base leading-none">+</span>
        </div>
        <div>
          <div className="font-heading font-bold text-navy dark:text-dark-ink text-sm leading-tight">CallDesk AI</div>
          <div className="text-xs text-[var(--mute)]">Emergency Management</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {NAV_ITEMS.map(({ path, label, icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-navy text-white font-semibold'
                  : 'text-[var(--ink)] hover:bg-[var(--bg)]'
              }`
            }
          >
            <span className="text-base w-5 text-center">{icon}</span>
            <span className="flex-1">{label}</span>
            {path === '/incidents' && summary && summary.new_incidents > 0 && (
              <span className="bg-calldesk-red text-white text-xs font-bold px-1.5 py-0.5 rounded-full">
                {summary.new_incidents}
              </span>
            )}
          </NavLink>
        ))}

        {isAdmin && (
          <NavLink
            to="/admin"
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-navy text-white font-semibold'
                  : 'text-[var(--ink)] hover:bg-[var(--bg)]'
              }`
            }
          >
            <span className="text-base w-5 text-center">👤</span>
            <span>User Management</span>
          </NavLink>
        )}
      </nav>

      {/* Human-in-control notice */}
      <div className="px-4 py-4 border-t border-[var(--line)]">
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
          <p className="text-xs text-amber-800 font-medium leading-relaxed">
            🧑 <strong>Human in control</strong> — The AI suggests category and urgency. Only an authorised operator can dispatch.
          </p>
        </div>
      </div>
    </aside>
  )
}
