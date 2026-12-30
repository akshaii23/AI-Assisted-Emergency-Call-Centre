import { useEffect, useState } from 'react'
import type { Profile } from '../context/AuthContext'
import { adminService } from '../services/admin.service'
import { UserTable } from '../components/admin/UserTable'
import { UserForm } from '../components/admin/UserForm'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { EmptyState } from '../components/common/EmptyState'

export function AdminPage() {
  const [users, setUsers]       = useState<Profile[]>([])
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState<string | null>(null)
  const [editing, setEditing]   = useState<Profile | null | false>(false) // false = closed, null = create, Profile = edit

  const load = () => {
    setLoading(true)
    adminService.listUsers()
      .then(res => setUsers(res.data as Profile[]))
      .catch(() => setError('Failed to load users.'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  return (
    <div className="px-5 py-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-heading font-bold text-xl text-[var(--ink)]">User Management</h1>
          <p className="text-xs text-[var(--mute)]">Manage operator accounts and roles</p>
        </div>
        <button
          onClick={() => setEditing(null)}
          className="px-4 py-2 bg-navy text-white text-sm font-semibold rounded-xl hover:opacity-90 transition-opacity"
        >
          + Create Operator
        </button>
      </div>

      {error && <ErrorMessage message={error} />}

      {loading ? (
        <div className="flex items-center justify-center py-16"><LoadingSpinner /></div>
      ) : users.length === 0 ? (
        <EmptyState icon="👤" title="No users" message="Create the first operator account." />
      ) : (
        <UserTable users={users} onEdit={u => setEditing(u)} />
      )}

      {editing !== false && (
        <UserForm
          user={editing}
          onClose={() => setEditing(false)}
          onSaved={() => { setEditing(false); load() }}
        />
      )}
    </div>
  )
}

export default AdminPage
