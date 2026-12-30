import { type FormEvent, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { AuthLayout } from '../layouts/AuthLayout'

export function LoginPage() {
  const { signIn } = useAuth()
  const navigate   = useNavigate()
  const location   = useLocation()
  const from = (location.state as { from?: { pathname: string } })?.from?.pathname ?? '/'

  const [email,    setEmail]    = useState('')
  const [password, setPassword] = useState('')
  const [error,    setError]    = useState<string | null>(null)
  const [loading,  setLoading]  = useState(false)

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await signIn(email, password)
      navigate(from, { replace: true })
    } catch {
      // Generic message — never disclose which field is wrong
      setError('Sign-in failed. Please check your credentials and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout>
      <div className="bg-white border border-gray-200 rounded-2xl p-8 shadow-sm">
        <h1 className="font-heading text-2xl font-bold text-navy mb-1">Operator sign in</h1>
        <p className="text-sm text-gray-500 mb-6">CallDesk AI — Emergency call centre management</p>

        {/* Mandatory simulated system notice */}
        <div className="bg-red-50 border border-calldesk-red rounded-lg p-3 mb-6">
          <p className="text-xs text-calldesk-red font-medium">
            ⚠ This is a simulated emergency reporting system.
            Do not use this application to report real emergencies.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-navy mb-1">
              Email address
            </label>
            <input
              id="email" type="email" autoComplete="email" required
              value={email} onChange={e => setEmail(e.target.value)} disabled={loading}
              className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-white text-navy
                focus:outline-none focus:ring-2 focus:ring-calldesk-blue disabled:opacity-50 text-sm"
              placeholder="operator@example.com"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-navy mb-1">
              Password
            </label>
            <input
              id="password" type="password" autoComplete="current-password" required
              value={password} onChange={e => setPassword(e.target.value)} disabled={loading}
              className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-white text-navy
                focus:outline-none focus:ring-2 focus:ring-calldesk-blue disabled:opacity-50 text-sm"
              placeholder="••••••••"
            />
          </div>

          {error && (
            <div role="alert" className="bg-red-50 border border-calldesk-red rounded-lg p-3">
              <p className="text-sm text-calldesk-red">{error}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !email || !password}
            className="w-full py-2.5 rounded-lg bg-navy text-white font-semibold text-sm
              hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed
              focus:outline-none focus:ring-2 focus:ring-calldesk-blue focus:ring-offset-2"
          >
            {loading ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <p className="text-xs text-gray-400 mt-6 text-center">
          Authorised personnel only. All activity is logged for audit purposes.
        </p>
      </div>
    </AuthLayout>
  )
}

export default LoginPage
