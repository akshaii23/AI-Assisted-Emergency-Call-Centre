import { type ReactNode, useEffect } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Sidebar } from '../components/common/Sidebar'
import { TopBar } from '../components/common/TopBar'
import { useDashboard } from '../hooks/useDashboard'

function LoadingSpinner() {
  return (
    <div className="min-h-screen bg-[var(--bg)] flex items-center justify-center">
      <div className="w-8 h-8 border-4 border-teal border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

function ForbiddenPage() {
  return (
    <div className="min-h-screen bg-[var(--bg)] flex items-center justify-center p-4">
      <div className="text-center">
        <div className="text-6xl font-heading font-bold text-calldesk-red mb-4">403</div>
        <div className="font-heading text-xl text-navy mb-2">Access Denied</div>
        <p className="text-gray-500">
          You do not have permission to view this page. Contact your administrator.
        </p>
      </div>
    </div>
  )
}

interface AuthGuardProps {
  children: ReactNode
  requiredRole?: 'operator' | 'administrator'
}

export function AuthGuard({ children, requiredRole }: AuthGuardProps) {
  const { session, profile, loading } = useAuth()
  const location = useLocation()

  if (loading) return <LoadingSpinner />

  if (!session) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (requiredRole === 'administrator' && profile?.role !== 'administrator') {
    return <ForbiddenPage />
  }

  if (
    requiredRole === 'operator' &&
    profile?.role !== 'operator' &&
    profile?.role !== 'administrator'
  ) {
    return <ForbiddenPage />
  }

  return <>{children}</>
}

// Apply persisted theme on mount
function ThemeInit() {
  useEffect(() => {
    const saved = localStorage.getItem('calldesk-theme')
    if (saved === 'dark') {
      document.documentElement.setAttribute('data-theme', 'dark')
    } else if (saved === 'light') {
      document.documentElement.setAttribute('data-theme', '')
    } else {
      // respect system preference
      if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
        document.documentElement.setAttribute('data-theme', 'dark')
      }
    }
  }, [])
  return null
}

function AppShell({ children }: { children: ReactNode }) {
  const { summary } = useDashboard()
  return (
    <div className="flex h-screen overflow-hidden bg-[var(--bg)]">
      <ThemeInit />
      <Sidebar summary={summary} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  )
}

export function AppLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-[var(--bg)]">
      {children}
    </div>
  )
}

export function AuthenticatedLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell>
      {children}
    </AppShell>
  )
}
