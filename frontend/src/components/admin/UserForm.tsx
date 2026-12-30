import { type FormEvent, useState } from 'react'
import type { Profile } from '../../context/AuthContext'
import { adminService } from '../../services/admin.service'
import { ErrorMessage } from '../common/ErrorMessage'
import { ConfirmDialog } from '../common/ConfirmDialog'

interface UserFormProps {
  user?: Profile | null   // null = create mode
  onClose: () => void
  onSaved: () => void
}

export function UserForm({ user, onClose, onSaved }: UserFormProps) {
  const isEdit = !!user
  const [fullName, setFullName]   = useState(user?.full_name ?? '')
  const [email, setEmail]         = useState(user?.email ?? '')
  const [password, setPassword]   = useState('')
  const [role, setRole]           = useState<'operator' | 'administrator'>(user?.role ?? 'operator')
  const [saving, setSaving]       = useState(false)
  const [error, setError]         = useState<string | null>(null)
  const [confirmRole, setConfirmRole] = useState(false)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    if (isEdit && role !== user!.role) {
      setConfirmRole(true)
      return
    }
    await save()
  }

  const save = async () => {
    setSaving(true)
    setError(null)
    setConfirmRole(false)
    try {
      if (isEdit) {
        await adminService.updateUser(user!.id, { full_name: fullName, role })
      } else {
        await adminService.createUser({ full_name: fullName, email, password, role })
      }
      onSaved()
    } catch {
      setError('Failed to save user.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/40 p-4" role="dialog" aria-modal>
        <div className="bg-[var(--panel)] rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4">
          <h2 className="font-heading font-bold text-[var(--ink)] text-lg">
            {isEdit ? 'Edit user' : 'Create operator'}
          </h2>

          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label className="text-xs text-[var(--mute)] block mb-1">Full name</label>
              <input
                value={fullName} onChange={e => setFullName(e.target.value)}
                className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--bg)] text-[var(--ink)]"
                placeholder="Jane Smith"
              />
            </div>
            {!isEdit && (
              <>
                <div>
                  <label className="text-xs text-[var(--mute)] block mb-1">Email</label>
                  <input
                    type="email" required value={email} onChange={e => setEmail(e.target.value)}
                    className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--bg)] text-[var(--ink)]"
                    placeholder="operator@example.com"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--mute)] block mb-1">Temporary password</label>
                  <input
                    type="password" required value={password} onChange={e => setPassword(e.target.value)}
                    className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--bg)] text-[var(--ink)]"
                    placeholder="••••••••"
                  />
                </div>
              </>
            )}
            <div>
              <label className="text-xs text-[var(--mute)] block mb-1">Role</label>
              <select
                value={role}
                onChange={e => setRole(e.target.value as 'operator' | 'administrator')}
                className="w-full text-sm border border-[var(--line)] rounded-lg px-3 py-2 bg-[var(--bg)] text-[var(--ink)]"
              >
                <option value="operator">Operator</option>
                <option value="administrator">Administrator</option>
              </select>
            </div>

            {error && <ErrorMessage message={error} />}

            <div className="flex gap-3 justify-end pt-2">
              <button type="button" onClick={onClose} className="px-4 py-2 rounded-lg border border-[var(--line)] text-sm text-[var(--ink)] hover:bg-[var(--bg)] transition-colors">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="px-4 py-2 rounded-lg bg-navy text-white text-sm font-semibold hover:opacity-90 disabled:opacity-50 transition-opacity">
                {saving ? 'Saving…' : isEdit ? 'Save Changes' : 'Create User'}
              </button>
            </div>
          </form>
        </div>
      </div>

      {confirmRole && (
        <ConfirmDialog
          title="Change user role?"
          message={`You are changing this user's role from ${user!.role} to ${role}. This will affect their access immediately.`}
          confirmLabel="Yes, change role"
          onConfirm={save}
          onCancel={() => setConfirmRole(false)}
          dangerous
        />
      )}
    </>
  )
}
