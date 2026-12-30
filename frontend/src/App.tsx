import { lazy, Suspense } from 'react'
import { Routes, Route } from 'react-router-dom'
import { AuthGuard, AuthenticatedLayout } from './layouts/AppLayout'
import { AuthLayout } from './layouts/AuthLayout'
import { LoadingSpinner } from './components/common/LoadingSpinner'

// Lazy-load pages for code splitting
const LoginPage          = lazy(() => import('./pages/LoginPage'))
const DashboardPage      = lazy(() => import('./pages/DashboardPage'))
const LiveCallPage       = lazy(() => import('./pages/LiveCallPage'))
const IncidentsPage      = lazy(() => import('./pages/IncidentsPage'))
const IncidentDetailPage = lazy(() => import('./pages/IncidentDetailPage'))
const MapPage            = lazy(() => import('./pages/MapPage'))
const DuplicatesPage     = lazy(() => import('./pages/DuplicatesPage'))
const TranscriptsPage    = lazy(() => import('./pages/TranscriptsPage'))
const AnalyticsPage      = lazy(() => import('./pages/AnalyticsPage'))
const AdminPage          = lazy(() => import('./pages/AdminPage'))

function PageFallback() {
  return (
    <div className="flex items-center justify-center h-full py-20">
      <LoadingSpinner size="lg" />
    </div>
  )
}

function App() {
  return (
    <Suspense fallback={<PageFallback />}>
      <Routes>
        {/* Unauthenticated */}
        <Route path="/login" element={
          <AuthLayout>
            <LoginPage />
          </AuthLayout>
        } />

        {/* Public — Live Call Demo (no login required) */}
        <Route path="/live-call" element={
          <div className="min-h-screen bg-[var(--bg)]">
            <LiveCallPage />
          </div>
        } />

        {/* Authenticated operator routes */}
        <Route path="/" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <DashboardPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/incidents" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <IncidentsPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/incidents/:id" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <IncidentDetailPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/map" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <MapPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/duplicates" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <DuplicatesPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/transcripts" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <TranscriptsPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        <Route path="/analytics" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <AnalyticsPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        {/* Admin-only route */}
        <Route path="/admin" element={
          <AuthGuard requiredRole="administrator">
            <AuthenticatedLayout>
              <AdminPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />

        {/* Catch-all → dashboard */}
        <Route path="*" element={
          <AuthGuard requiredRole="operator">
            <AuthenticatedLayout>
              <DashboardPage />
            </AuthenticatedLayout>
          </AuthGuard>
        } />
      </Routes>
    </Suspense>
  )
}

export default App
